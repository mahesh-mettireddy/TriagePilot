# TriagePilot PRO — Architecture Steering

## Architectural Pattern

**Hexagonal Architecture (Ports and Adapters)**

The domain core (engine/) has zero knowledge of FastAPI, Firestore, React, or any external service. All I/O crosses a port via an adapter. This means the full pipeline is testable with file fixtures and no network, and any adapter (Gemini → Groq, Firestore → JSON) can be swapped without touching domain logic.

```
┌─────────────────────────────────────────────────────┐
│                   Driving Adapters                  │
│   FastAPI REST  │  SSE Stream  │  A2A JSON-RPC      │
└──────────────────────┬──────────────────────────────┘
                       │  Ports
┌──────────────────────▼──────────────────────────────┐
│                   Domain Core (engine/)             │
│  planner → swarm → verifier → reconcile → trust    │
│  → policy → next_check → report → leakcheck → audit│
└──────────────────────┬──────────────────────────────┘
                       │  Ports
┌──────────────────────▼──────────────────────────────┐
│                  Driven Adapters                    │
│  Gemini API  │  Firestore  │  Git  │  HF/Groq       │
└─────────────────────────────────────────────────────┘
```

---

## 5-Specialist ADK Parallel Swarm

All five specialists run concurrently (asyncio gather). Each has a 12-call tool budget total across the swarm.

| Specialist | Evidence Domain | Key Tools |
|---|---|---|
| **HistoryAgent** | Git commit log, blame, diff | `git_log`, `git_show`, `git_blame` |
| **KnowledgeAgent** | Internal runbooks, KB articles, docs | `search_docs`, `fetch_doc` |
| **LogsAgent** | Application/infra logs, ledger entries | `query_logs`, `grep_logs` |
| **CodeAgent** | AST analysis, pinned code snapshot | `read_code`, `get_ast_node` |
| **RecordAgent** | Client transaction records, claim data | `get_record`, `compare_records` |

Each specialist returns a list of `EvidenceCard` objects with `grade`, `source_ref`, `content`, and `provenance_hash`.

---

## 3-Tier Evidentiary Truth Ladder

```
CAUSE_REPRODUCED   ← Highest: code/log directly reproduces the described failure
CLAIM_SUPPORTED    ← Middle:  multiple independent sources corroborate the claim
SOURCE_VALIDATED   ← Base:    single source confirms the claim exists in the record
```

Evidence cards are graded by deterministic rules in `verifier.py` before any LLM touches them. Cards that cannot reach SOURCE_VALIDATED are DROPPED and never reach the report.

---

## Trust Formula

```
T = clamp(
    0.40 · c_ver    +   # verified citation weight
    0.25 · c_div    +   # source diversity (independent corroboration)
    0.20 · c_spec   +   # claim specificity (exact values, not vague)
    0.15 · c_time   −   # temporal alignment (evidence matches incident window)
    0.30 · p_contra −   # penalty: contradicting evidence present
    0.20 · p_unver,     # penalty: unverified claims in report
    0, 1
)
```

All six components are computed deterministically in `engine/trust.py`. Provenance hashes deduplicate evidence so the same underlying fact cited by two agents does not inflate `c_div`.

---

## Hard Conclusion Gates

| Trust Score | Conclusion |
|---|---|
| T ≥ 0.70 | **HIGH** — verdict issued with full citations |
| 0.45 ≤ T < 0.70 | **MEDIUM** — verdict issued, caveats appended |
| T < 0.45 | **ABSTAIN** — no verdict; NextCheck directs human investigation |

Gates are enforced in `engine/policy.py`. An LLM cannot override a gate — if the LLM synthesizes HIGH but `trust.py` returns T = 0.38, the gate forces ABSTAIN.

---

## Full Pipeline

```
Ticket/Voice Input
  → masking.py          (PII scrub + prompt-injection quarantine)
  → planner.py          (ticket classification + specialist selection)
  → specialists.py      (5-specialist parallel ADK swarm)
  → verifier.py         (deterministic citation verification)
  → reconcile.py        (TIME_MISMATCH / STALE_DOC_FLAG detection)
  → hypothesis_agent.py (semantic reconciliation — Gemini Pro)
  → trust.py            (provenance-deduplicated trust scoring)
  → policy.py           (hard conclusion gate enforcement)
  → next_check.py       (allowlisted CHK-* selector)
  → report_agent.py     (report synthesis — Gemini Flash)
  → leakcheck.py        (output PII/secret leak scan)
  → audit.py            (SHA-256 hash-chain append)
  → SSE stream → UI
```

No step is skipped, even in deterministic fallback mode. Steps without LLM calls run as pure functions.

---

## Telemetry

Every investigation emits a `TelemetrySnapshot` with:

| Field | Description |
|---|---|
| `wall_ms` | End-to-end pipeline latency in milliseconds |
| `tokens` | Total tokens consumed across all LLM calls |
| `cost_usd` | Estimated cost at current model pricing |
| `escalation_prevented` | Boolean — would this have escalated without TriagePilot? |
| `time_saved_minutes` | Estimated L1→L2→L3 waterfall time minus TriagePilot time |
| `model_used` | Which tier of the failover chain was used |

Snapshots accumulate in `TelemetryStore` (in-memory + optional Firestore). The `/api/metrics/roi` endpoint aggregates them for the BUILD 2036 dashboard.

---

## Deployment

| Component | Technology |
|---|---|
| Backend | FastAPI on Google Cloud Run (containerized) |
| Frontend | Vite React + Tailwind, bundled into `api/static/` and served by FastAPI |
| Database | Firestore (prod audit chain) / JSON file (local/fixture mode) |
| Container | Single Docker image: Python 3.12 + Node build artifact |
| Scaling | Cloud Run min-instances=1 to eliminate cold-start for demo |
