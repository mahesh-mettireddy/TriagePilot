# TriagePilot PRO — Requirements

---

# Functional Requirements

## FR-01: Voice and Text Intake

The system shall accept incident tickets via two input modes:
- **Browser (text):** Direct textarea input
- **Browser (voice):** Web Speech API (`SpeechRecognition`) captures speech and populates the textarea in real time
- **Server (voice):** UI sends base64-encoded audio/webm to `POST /api/voice/transcribe`; server calls Gemini 2.5 Flash multimodal to produce a text transcript; result populates the ticket textarea
- Fallback: if Gemini transcription is unavailable, the Web Speech API result is passed as text directly with no server round-trip

Both paths produce identical downstream behavior — voice is not a second-class citizen.

---

## FR-02: 4-Way Cross-Examination

The investigation engine shall cross-examine every claim against four independent evidence domains:

1. **Client Claim** — the ticket text as submitted (after PII scrub)
2. **Logs/Ledger** — application and infrastructure logs, transaction ledger entries
3. **Pinned Git AST** — static code snapshot at the relevant commit SHA, analyzed via AST
4. **Runbooks** — internal knowledge base articles and operational runbooks

A claim that appears in only one domain cannot reach HIGH trust.

---

## FR-03: Deterministic PII Scrubbing and Prompt-Injection Quarantine

Before any evidence or ticket text reaches an LLM:
- `engine/masking.py` shall redact PII (account numbers, names, card numbers, phone numbers, email addresses) using pattern-based rules — no LLM involved
- `engine/masking.py` shall detect and quarantine prompt-injection patterns (instruction overrides, role-reassignment strings, jailbreak templates)
- Quarantined content is logged to the audit chain but never forwarded to any LLM

This step is mandatory and cannot be bypassed by any configuration flag.

---

## FR-04: 5-Specialist Parallel ADK Swarm

The engine shall run five specialists concurrently:
- **HistoryAgent** — git history, blame, diffs
- **KnowledgeAgent** — runbooks and KB articles
- **LogsAgent** — application/infra logs and ledger
- **CodeAgent** — pinned AST code analysis
- **RecordAgent** — client transaction records

Total tool calls across all specialists: **12-call budget** (enforced; exceeding it terminates the swarm and uses results collected so far).

---

## FR-05: 3-Tier Evidentiary Truth Grading

Each `EvidenceCard` returned by a specialist shall receive one of three grades, assigned deterministically by `engine/verifier.py`:

| Grade | Condition |
|---|---|
| `CAUSE_REPRODUCED` | Code or log directly reproduces the described failure |
| `CLAIM_SUPPORTED` | Two or more independent sources corroborate the claim |
| `SOURCE_VALIDATED` | Single source confirms the claim exists in the record |

Cards that cannot reach `SOURCE_VALIDATED` are assigned grade `DROPPED` and are excluded from the final report and trust calculation.

---

## FR-06: Provenance-Deduplicated Trust Scoring with Hard Conclusion Gates

`engine/trust.py` shall compute trust score T using:

```
T = clamp(
    0.40·c_ver + 0.25·c_div + 0.20·c_spec + 0.15·c_time
    − 0.30·p_contra − 0.20·p_unver,
    0, 1
)
```

Provenance hashes shall deduplicate evidence so the same underlying fact cited by multiple agents does not inflate `c_div`.

`engine/policy.py` shall enforce hard gates:
- T ≥ 0.70 → **HIGH**
- 0.45 ≤ T < 0.70 → **MEDIUM**
- T < 0.45 → **ABSTAIN**

No LLM output can override a gate decision.

---

## FR-07: Allowlisted NextCheck Selector

`engine/next_check.py` shall select the next recommended action from an enumerated allowlist of exactly 12 values:

```
CHK-01  CHK-02  CHK-03  CHK-04  CHK-05  CHK-06
CHK-07  CHK-08  CHK-09  CHK-10  CHK-11  CHK-12
```

No free-text NextCheck values may be emitted. If no CHK-* value fits, the selector returns `CHK-12` (escalate to human).

---

## FR-08: Multi-Turn Human-in-the-Loop (HITL)

The system shall support continued investigation via four HITL interaction types:

| Type | Trigger | Effect |
|---|---|---|
| `CLIENT_REPLY` | New information from the client | Re-runs relevant specialists with updated context |
| `DEV_STEER` | Engineer redirects investigation focus | Replanner selects different specialists |
| `EVIDENCE_UPDATE` | New log file or document attached | Verifier re-grades affected cards |
| `Live Code Fix` | Engineer patches code and requests re-analysis | CodeAgent re-runs against new AST snapshot |

Each HITL turn appends a new audit entry and may revise trust score and conclusion.

---

## FR-09: Principled Abstention and Conclusion Withdrawal

When T < 0.45, the system shall:
- Emit `conclusion: ABSTAIN` (never a verdict label)
- Include a `withdrawal_reason` explaining which evidence gap caused the abstention
- Provide a `next_steps` list drawn from the CHK-* allowlist
- Not emit a `root_cause` field

A previously issued MEDIUM or HIGH verdict can be withdrawn if new HITL evidence drops T below 0.45. The withdrawal is recorded in the audit chain with the original verdict preserved for traceability.

---

## FR-10: SHA-256 Hash-Chained Audit Ledger

Every investigation event (verdict issued, evidence added, HITL turn, withdrawal) shall be appended to an immutable audit ledger:
- Each entry contains: `investigation_id`, `timestamp`, `event_type`, `payload_hash`, `previous_hash`
- Chain integrity: `entry_hash = sha256(previous_hash + payload_hash)`
- Storage: Firestore (production), append-only JSON file (local/fixture mode)
- The ledger is readable via `GET /api/audit/{investigation_id}`

---

## FR-11: LLM 4-Tier Failover

The LLM client (`engine/ai_runtime.py`) shall attempt models in order:

1. **Gemini 2.5 Flash** — primary (all reasoning, planning, synthesis, voice transcription)
2. **HF Router** — Hugging Face Inference Router; activates on Gemini quota error or timeout
3. **Groq** — activates on HF Router failure
4. **Deterministic** — rule-based verdict with no LLM; activates when all three LLM tiers fail

The active tier is recorded in `TelemetrySnapshot.model_used`. Fallover is transparent to callers — all tiers return the same response schema.

---

## FR-12: Telemetry and ROI Metrics

Every completed investigation shall record a `TelemetrySnapshot` containing:
- `wall_ms` — end-to-end pipeline latency
- `tokens` — total LLM tokens consumed
- `cost_usd` — estimated cost
- `escalation_prevented` — boolean
- `time_saved_minutes` — estimated time saved vs. manual L1→L2→L3 waterfall
- `model_used` — active LLM tier

Aggregated metrics shall be available at:
- `GET /api/metrics/telemetry` — raw snapshot list
- `GET /api/metrics/roi` — aggregated ROI summary

---

# Non-Functional Requirements

## NFR-01: Latency

Pipeline p95 end-to-end latency < **8 seconds** in fixture mode (pre-loaded test data, no live external calls). Measured from ticket submission to first SSE verdict event.

## NFR-02: Zero 500 Errors

The API shall never return HTTP 500. The deterministic fallback tier (FR-11) guarantees a verdict is always produced, even with no API keys configured and no network access.

## NFR-03: Citation Validity

100% of citations in a shipped report must be verified by `engine/verifier.py`. The verifier drops unverified cards; the report agent must not re-introduce them. Validated on every test run.

## NFR-04: No False HIGH Conclusions

0% false HIGH-trust conclusions on wrong root cause in the fixture test suite. The trust formula and hard gate (FR-06) enforce this; it is validated by `eval/` ground-truth comparison.

## NFR-05: Repository Size

Repo size < **10 MB**. No model weights, no video files, no binary blobs except the clientrepo git bundle. Enforced by `.gitignore` and checked in CI.

## NFR-06: Voice Payload Size

Voice audio payloads to `POST /api/voice/transcribe` must be < **500 KB** per request. The UI shall enforce this client-side before upload and the server shall reject oversized payloads with HTTP 413.

---

# Hackathon-Specific Requirements

## HK-01 (BUILD 2036)

- The application shall be live-deployed on Google Cloud Run with a public URL
- The `/api/metrics/roi` endpoint shall return non-zero data demonstrating measurable ROI
- The UI shall display a telemetry panel showing latency, cost, and escalation_prevented counts in real time

## HK-02 (Kiroween 2026)

- The `/.kiro/` directory shall be committed at the repository root
- `/.kiro/` shall not appear in `.gitignore` or any `.git/info/exclude` file
- This directory shall contain `steering/`, `spec/`, and `hooks/` subdirectories as specified
- Category: **Frankenstein** — combining voice intake (Web Speech + Gemini), ADK swarm, deterministic verification, and A2A protocol into one coherent agent

## HK-03 (Build with Google Gemini)

- Gemini 2.5 Flash shall be the primary LLM for all reasoning, planning, synthesis, and voice transcription
- Voice intake shall demonstrate Gemini multimodal audio capability (`POST /api/voice/transcribe`)
- Every investigation shall produce an auditable decision trail readable from the audit ledger
- The UI shall credit Gemini as the active model when it is used (visible in the RouterBar component)
