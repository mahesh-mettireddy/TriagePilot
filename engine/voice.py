"""
engine/voice.py
---------------
Voice intake module for TriagePilot.

Accepts raw base64-encoded audio and returns a transcription result.
The primary path sends audio to Gemini 2.5 Flash via the existing
AIRuntime multimodal pipeline.  When the caller has already performed
transcription on the client side (Web Speech API), it passes the text
directly and this module acts as a server-side sanitisation handler.

Typical usage::

    transcriber = VoiceTranscriber()
    result = await transcriber.transcribe(audio_b64="...", mime_type="audio/webm")
    print(result.text, result.confidence, result.source)
"""

from __future__ import annotations

import base64
import json
import logging
import re
from dataclasses import dataclass
from typing import Literal

from engine.ai_runtime import get_ai_runtime

logger = logging.getLogger("triagepilot.voice")

__all__ = [
    "VoiceTranscriptResult",
    "VoiceTranscriber",
]

# ---------------------------------------------------------------------------
# Sanitisation helper
# ---------------------------------------------------------------------------
# engine.masking.mask_for_model is the preferred sanitiser; fall back to a
# simple control-character strip when the masking module is unavailable.
try:
    from engine.masking import mask_for_model as _mask

    def sanitize_text(text: str) -> str:
        """Sanitise transcript text using the project masking pipeline."""
        return _mask(text, max_chars=4000)

except Exception:  # pragma: no cover
    _CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

    def sanitize_text(text: str) -> str:  # type: ignore[misc]
        """Strip control characters from transcript text."""
        return _CONTROL_CHARS_RE.sub("", text)[:4000]


# ---------------------------------------------------------------------------
# System prompt sent to Gemini for audio transcription
# ---------------------------------------------------------------------------
_TRANSCRIPTION_SYSTEM_PROMPT = (
    "You are a highly accurate speech transcription assistant. "
    "The user will supply an audio clip. "
    "Listen carefully and transcribe every spoken word verbatim. "
    "Return ONLY valid JSON — no markdown fences, no commentary — "
    'in this exact schema: {"text": "<transcribed words>", "confidence": <0.0–1.0>}. '
    "Set confidence to a value between 0.0 and 1.0 reflecting how certain you are "
    "of the transcription accuracy. "
    "If the audio is silent or unintelligible, return "
    '{"text": "", "confidence": 0.0}.'
)

# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class VoiceTranscriptResult:
    """Immutable result returned by :class:`VoiceTranscriber`.

    Attributes:
        text:       The transcribed (and sanitised) text.
        confidence: Float in [0, 1] reflecting transcription confidence.
        source:     Provenance tag indicating which path produced the result.
    """

    text: str
    confidence: float
    source: Literal["gemini", "webspeech_passthrough", "empty"]


# ---------------------------------------------------------------------------
# Transcriber
# ---------------------------------------------------------------------------

class VoiceTranscriber:
    """Transcribe base64-encoded audio using Gemini 2.5 Flash multimodal.

    If ``passthrough_text`` is provided to :meth:`transcribe`, the Gemini
    call is skipped and the text is sanitised and returned directly
    (Web Speech API fallback path).

    Parameters
    ----------
    None — the transcriber picks up the AI runtime singleton automatically.
    """

    def __init__(self) -> None:
        self._runtime = get_ai_runtime()

    async def transcribe(
        self,
        audio_b64: str,
        mime_type: str = "audio/webm",
        *,
        passthrough_text: str | None = None,
    ) -> VoiceTranscriptResult:
        """Transcribe audio or sanitise a client-side transcript.

        Parameters
        ----------
        audio_b64:
            Base64-encoded audio bytes (any format Gemini supports).
        mime_type:
            MIME type of the audio payload, e.g. ``"audio/webm"``.
        passthrough_text:
            When provided the Gemini call is skipped entirely.  The text is
            sanitised and returned with ``source="webspeech_passthrough"``.
            Callers set this when the browser's Web Speech API already
            produced a transcript and the server only needs to sanitise it.

        Returns
        -------
        VoiceTranscriptResult
        """
        # ------------------------------------------------------------------
        # Web Speech API passthrough — client already did the transcription
        # ------------------------------------------------------------------
        if passthrough_text is not None:
            clean = sanitize_text(passthrough_text).strip()
            if not clean:
                return VoiceTranscriptResult(text="", confidence=0.0, source="empty")
            return VoiceTranscriptResult(
                text=clean,
                confidence=1.0,
                source="webspeech_passthrough",
            )

        # ------------------------------------------------------------------
        # Decode audio bytes
        # ------------------------------------------------------------------
        try:
            audio_bytes = base64.b64decode(audio_b64)
        except Exception as exc:
            logger.warning("VoiceTranscriber: base64 decode failed: %s", exc)
            return VoiceTranscriptResult(text="", confidence=0.0, source="empty")

        if not audio_bytes:
            return VoiceTranscriptResult(text="", confidence=0.0, source="empty")

        # ------------------------------------------------------------------
        # Gemini 2.5 Flash multimodal transcription
        # ------------------------------------------------------------------
        try:
            from google.genai import types as genai_types  # type: ignore[import]

            config = genai_types.GenerateContentConfig(
                system_instruction=_TRANSCRIPTION_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.0,
            )
        except ImportError:
            # google-genai not installed; return empty
            logger.warning("VoiceTranscriber: google-genai not available, returning empty result")
            return VoiceTranscriptResult(text="", confidence=0.0, source="empty")

        model = self._runtime.status.models[0] if self._runtime.status.models else "gemini-2.5-flash"

        raw = await self._runtime.generate_multimodal_json(
            model=model,
            prompt="Transcribe the attached audio.",
            image_bytes=audio_bytes,
            mime_type=mime_type,
            config=config,
            operation="voice_transcription",
        )

        if not raw:
            return VoiceTranscriptResult(text="", confidence=0.0, source="empty")

        # ------------------------------------------------------------------
        # Parse JSON response
        # ------------------------------------------------------------------
        try:
            parsed = json.loads(raw)
            text = str(parsed.get("text", "")).strip()
            confidence = float(parsed.get("confidence", 0.0))
            confidence = max(0.0, min(1.0, confidence))
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.warning("VoiceTranscriber: JSON parse failed (%s); raw=%r", exc, raw[:200])
            # Treat the entire raw string as the transcript with low confidence
            text = raw.strip()
            confidence = 0.5

        clean_text = sanitize_text(text).strip()
        if not clean_text:
            return VoiceTranscriptResult(text="", confidence=0.0, source="empty")

        return VoiceTranscriptResult(
            text=clean_text,
            confidence=confidence,
            source="gemini",
        )
