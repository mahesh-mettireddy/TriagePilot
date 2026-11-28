# TriagePilot PRO — System Design

---

# Component Map

## API Layer (`api/`)

| File | Responsibility |
|---|---|
| `api/main.py` | FastAPI app entrypoint; SSE streaming endpoint; static UI serving; all REST route registration |
| `api/voice.py` | `POST /api/voice/transcribe` — receives base64 audio/webm, calls engine/voice.py, returns `{text, confidence, source}` |
| `api/metrics.py` | `GET /api/metrics/telemetry` — raw TelemetrySnapshot list; `GET /api/metrics/roi` — aggregated ROI summary |
| `api/a2a.py` | Google A2A protocol JSON-RPC endpoints (`tasks/send`, `tasks/get`, `tasks/cancel`) |
| `api/sse.py` | SSE event stream helpers; chunked verdict streaming to UI |
| `api/ratelimit.py` | Per-IP rate limiting middleware (token bucket) |

## Engine Layer (`engine/`) — Domain Core

**LLM-dependent components:**

| File | Responsibility | LLM |
|---|---|---|
| `engine/ai_runtime.py` | Google AI client with 4-tier model failover chain (Gemini → HF → Groq → Deterministic) | All tiers |
| `engine/planner.py` | Ticket classification + specialist selection; determines which of the 5 specialists to invoke | Gemini Flash |
| `engine/agents/specialists.py` | 5 deterministic hexagonal specialists (HistoryAgent, KnowledgeAgent, LogsAgent, CodeAgent, RecordAgent); runs concurrently | Tool calls only |
| `engine/agents/hypothesis_agent.py` | Semantic reconciliation across specialist outputs; resolves contradictions | Gemini Pro |
| `engine/agents/report_agent.py` | Final report synthesis from verified, trust-scored evidence | Gemini Flash |
| `engine/voice.py` | Gemini audio transcription with text passthrough fallback | Gemini Flash |

**Deterministic components (no LLM):**

| File | Responsibility |
|---|---|
| `engine/verifier.py` | Citation verifier — grades each EvidenceCard (CAUSE_REPRODUCED / CLAIM_SUPPORTED / SOURCE_VALIDATED / DROPPED) |
| `engine/reconcile.py` | TIME_MISMATCH and STALE_DOC_FLAG detector; flags temporal inconsistencies |
| `engine/trust.py` | Provenance-deduplicated trust scorer; computes T from the 6-component formula |
| `engine/policy.py` | Hard conclusion gate enforcer (HIGH / MEDIUM / ABSTAIN based on T) |
| `engine/next_check.py` | Allowlisted NextCheck selector; maps investigation state to one of 12 CHK-* values |
| `engine/masking.py` | PII scrubber (regex-based) + prompt-injection quarantine |
| `engine/leakcheck.py` | Output scanner — ensures no PII or secrets appear in the report before it reaches the client |
| `engine/audit.py` | SHA-256 hash-chain ledger; appends audit entries to Firestore (prod) or JSON file (local) |
| `engine/telemetry.py` | TelemetrySnapshot dataclass, compute_roi(), TelemetryStore (in-memory + optional Firestore) |

## UI Layer (`ui/src/`)

| Path | Responsibility |
|---|---|
| `ui/src/screens/CockpitScreen.tsx` | Main investigation UI: ticket textarea, voice input widget, SSE verdict stream |
| `ui/src/screens/EvalScreen.tsx` | Fixture queue runner + ROI telemetry panel |
| `ui/src/components/VoiceInputWidget.tsx` | Mic button, waveform indicator, Web Speech API integration, audio upload |
| `ui/src/components/RouterBar.tsx` | Shows active LLM tier (Gemini / HF / Groq / Deterministic) |
| `ui/src/components/EvidenceCard.tsx` | Renders a single evidence card with grade badge and source citation |
| `ui/src/components/TrustMeter.tsx` | Visual trust score gauge with HIGH/MEDIUM/ABSTAIN zone markers |

---

# Voice Intake Flow

```
1. User clicks mic button in VoiceInputWidget
2. Browser starts MediaRecorder (audio/webm, 500 KB limit enforced client-side)
   └─ Simultaneously: Web Speech API begins live transcript preview in textarea
3. User clicks stop (or silence timeout triggers stop)
4. UI encodes audio blob as base64
5. UI sends POST /api/voice/transcribe with { audio_b64, mime_type }
6. api/voice.py calls engine/voice.py
7. engine/voice.py calls Gemini 2.5 Flash multimodal with transcription prompt
8. Returns { text, confidence, source: "gemini" }
   └─ Fallback path: if Gemini unavailable, engine/voice.py returns
      { text: <Web Speech result>, confidence: null, source: "webspeech" }
9. UI replaces textarea content with authoritative transcript
10. User reviews + submits → normal investigation pipeline begins
```

---

# Data Flow (Full Investigation)

```
Ticket / Voice Input
        │
        ▼
  masking.py ──────────────────── PII scrub + prompt-injection quarantine
        │
        ▼
  planner.py ──────────────────── Classify ticket, select specialists (Gemini Flash)
        │
        ▼
  specialists.py ──────────────── 5 specialists run concurrently (asyncio.gather)
  ┌─────┬──────┬──────┬────────┐
  │Hist │Know  │Logs  │Code  │Rec│   Each returns []EvidenceCard
  └─────┴──────┴──────┴──────┴──┘
        │
        ▼
  verifier.py ─────────────────── Grade each card; DROP unverified
        │
        ▼
  reconcile.py ────────────────── Flag TIME_MISMATCH, STALE_DOC
        │
        ▼
  hypothesis_agent.py ─────────── Semantic reconciliation (Gemini Pro)
        │
        ▼
  trust.py ────────────────────── Compute T (provenance-deduplicated, deterministic)
        │
        ▼
  policy.py ───────────────────── Enforce gate: HIGH / MEDIUM / ABSTAIN
        │
        ▼
  next_check.py ───────────────── Select CHK-* from allowlist
        │
        ▼
  report_agent.py ─────────────── Synthesize report (Gemini Flash)
        │
        ▼
  leakcheck.py ────────────────── Scan output for PII / secrets
        │
        ▼
  audit.py ────────────────────── Append SHA-256 hash-chain entry
        │
        ▼
  SSE stream ──────────────────── Chunk report to UI
        │
        ▼
  UI renders EvidenceCards + TrustMeter + RouterBar
```

---

# Key Data Schemas

## EvidenceCard
```python
@dataclass
class EvidenceCard:
    card_id: str                  # uuid4
    specialist: str               # "HistoryAgent" | "KnowledgeAgent" | ...
    grade: str                    # "CAUSE_REPRODUCED" | "CLAIM_SUPPORTED" |
                                  # "SOURCE_VALIDATED" | "DROPPED"
    source_ref: str               # file path, log line, commit SHA, doc URL
    content: str                  # evidence text (PII-scrubbed)
    provenance_hash: str          # sha256(source_ref + content) for dedup
    timestamp_evidence: str | None  # ISO-8601 timestamp from the evidence itself
```

## TelemetrySnapshot
```python
@dataclass
class TelemetrySnapshot:
    investigation_id: str
    wall_ms: float
    tokens: int
    cost_usd: float
    escalation_prevented: bool
    time_saved_minutes: float
    model_used: str               # "gemini-2.5-flash" | "hf-router" | "groq" | "deterministic"
    trust_score: float
    conclusion: str               # "HIGH" | "MEDIUM" | "ABSTAIN"
    timestamp: str                # ISO-8601
```

## AuditEntry
```python
@dataclass
class AuditEntry:
    entry_id: str                 # uuid4
    investigation_id: str
    timestamp: str                # ISO-8601
    event_type: str               # "verdict_issued" | "evidence_added" | "hitl_turn" | "withdrawal"
    payload_hash: str             # sha256(json(event_payload))
    previous_hash: str            # hash of prior entry (genesis entry uses "0" * 64)
    entry_hash: str               # sha256(previous_hash + payload_hash)
```

---

# API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/api/investigate` | Submit ticket; returns SSE stream of investigation events |
| `POST` | `/api/voice/transcribe` | Transcribe audio to text via Gemini |
| `POST` | `/api/hitl/{investigation_id}` | Submit HITL turn (CLIENT_REPLY, DEV_STEER, etc.) |
| `GET` | `/api/audit/{investigation_id}` | Retrieve audit chain entries |
| `GET` | `/api/metrics/telemetry` | Raw TelemetrySnapshot list |
| `GET` | `/api/metrics/roi` | Aggregated ROI metrics |
| `POST` | `/a2a/tasks/send` | A2A protocol task submission |
| `GET` | `/a2a/tasks/{task_id}` | A2A protocol task status |
| `POST` | `/a2a/tasks/{task_id}/cancel` | A2A protocol task cancellation |
| `GET` | `/health` | Liveness check |

---

# Error Handling Contract

| Scenario | Behavior |
|---|---|
| Gemini API quota exceeded | ai_runtime.py falls over to HF Router; records `model_used="hf-router"` |
| All LLM tiers unavailable | Deterministic fallback runs; HTTP 200 with `model_used="deterministic"` |
| Audio payload > 500 KB | HTTP 413 before transcription is attempted |
| PII detected in output by leakcheck.py | Report is withheld; HTTP 200 with `{error: "output_leak_detected", investigation_id}` |
| Trust score < 0.45 | HTTP 200 with `conclusion: "ABSTAIN"`; never HTTP 500 |
| Verifier drops all evidence cards | Deterministic fallback verdict with `conclusion: "ABSTAIN"` and `trust_score: 0.0` |
