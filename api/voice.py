"""
api/voice.py
------------
FastAPI router for voice intake endpoints.

Exposes a single endpoint:

``POST /api/voice/transcribe``
    Accepts a base64-encoded audio payload, calls :class:`VoiceTranscriber`,
    and returns the transcript text, confidence, and source tag.

Rate limiting: 10 requests per minute per remote IP.
Maximum audio payload: 500 KB (base64-encoded, checked before decode).
"""

from __future__ import annotations

import logging
import re
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from slowapi.util import get_remote_address

from api.ratelimit import limiter
from engine.voice import VoiceTranscriber

logger = logging.getLogger("triagepilot.api.voice")

router = APIRouter(prefix="/api/voice", tags=["voice"])

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_MAX_AUDIO_B64_BYTES: int = 500 * 1024  # 500 KB of base64 text
"""Upper bound on the base64-encoded audio string length before decoding."""

_NONPRINTABLE_RE = re.compile(r"[^\x09\x0a\x0d\x20-\x7e\x80-\xff]")
"""Strip control characters from text fields (keep tab, LF, CR, printable ASCII, and Latin-1)."""


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class TranscribeRequest(BaseModel):
    """Body for ``POST /api/voice/transcribe``.

    Attributes:
        audio_b64:  Base64-encoded audio bytes.
        mime_type:  MIME type of the audio, e.g. ``"audio/webm"``.
    """

    audio_b64: str = Field(..., description="Base64-encoded audio bytes.")
    mime_type: str = Field(
        default="audio/webm",
        description='MIME type of the audio payload, e.g. "audio/webm".',
    )

    @field_validator("audio_b64")
    @classmethod
    def _check_size(cls, v: str) -> str:
        if len(v.encode()) > _MAX_AUDIO_B64_BYTES:
            raise ValueError(
                f"audio_b64 exceeds maximum allowed size of {_MAX_AUDIO_B64_BYTES // 1024} KB"
            )
        return v

    @field_validator("mime_type")
    @classmethod
    def _sanitize_mime(cls, v: str) -> str:
        # Strip non-printable chars; keep only the first 128 characters.
        return _NONPRINTABLE_RE.sub("", v)[:128].strip()


class TranscribeResponse(BaseModel):
    """Response body for ``POST /api/voice/transcribe``.

    Attributes:
        text:       Transcribed (and sanitised) text.
        confidence: Float in [0, 1] reflecting transcription confidence.
        source:     Provenance tag: ``"gemini"``, ``"webspeech_passthrough"``,
                    or ``"empty"``.
    """

    text: str
    confidence: float
    source: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/transcribe",
    response_model=TranscribeResponse,
    summary="Transcribe base64-encoded audio via Gemini 2.5 Flash.",
    response_description="Transcribed text with confidence and source provenance.",
)
@limiter.limit("10/minute")
async def transcribe_audio(
    request: Request,  # required by slowapi for IP extraction
    body: TranscribeRequest,
) -> TranscribeResponse:
    """Transcribe a base64-encoded audio clip.

    The audio is decoded and forwarded to Gemini 2.5 Flash multimodal.
    If the ``audio_b64`` field is empty the endpoint returns an empty
    transcript rather than raising an error.

    Rate limit: **10 requests per minute per IP**.
    Maximum payload: **500 KB** (base64-encoded).

    Args:
        request: Injected FastAPI ``Request`` object (used by the rate limiter).
        body:    Validated request body.

    Returns:
        :class:`TranscribeResponse` with ``text``, ``confidence``, and
        ``source``.

    Raises:
        HTTPException 422: Pydantic validation failure (payload too large,
            invalid MIME type, etc.).
        HTTPException 500: Unexpected server-side error.
    """
    logger.debug(
        "transcribe_audio called from %s, mime=%s, b64_len=%d",
        get_remote_address(request),
        body.mime_type,
        len(body.audio_b64),
    )

    try:
        transcriber = VoiceTranscriber()
        result = await transcriber.transcribe(
            audio_b64=body.audio_b64,
            mime_type=body.mime_type,
        )
    except Exception as exc:
        logger.exception("Unexpected error in transcribe_audio: %s", exc)
        raise HTTPException(status_code=500, detail="Audio transcription failed.") from exc

    return TranscribeResponse(
        text=result.text,
        confidence=result.confidence,
        source=result.source,
    )
