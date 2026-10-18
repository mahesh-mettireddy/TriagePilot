# TriagePilot — Autonomous Incident Analyst & Verifiable Evidentiary Bridge

> *"Every conclusion ships with proof, or it doesn't ship."*

**TriagePilot** is a neuro-symbolic incident analyst built for the **Google Cloud AI Builder Cup 2026** (*Future of Work & Enterprise Productivity* track). It eliminates the blind L1 $\rightarrow$ L2 $\rightarrow$ L3 support escalation waterfall by cross-examining **Customer Claims**, **Structured JSONL Logs**, **Pinned Git Source Code**, **PII-Masked Ledger Snapshots**, and **Operational Runbooks** before any engineer is paged.
- **Neuro-Symbolic Division of Labor:** **Vertex AI Gemini** (`gemini-2.5-flash` and `gemini-2.5-pro`, configurable via environment variables with automatic next-level model fallback) performs intake classification, cross-source hypothesis reconciliation, and customer/engineering report synthesis; **Google ADK (`ParallelAgent`)** defines the bounded 5-specialist tool topology under `ToolBudget(12)`; and **deterministic Python hexagonal adapters + `verifier.py`** collect and verify every citation against real 40-character Git commit SHAs and $\pm 1\text{s}$ UTC log timestamps.
- **3-Tier Evidentiary Truth & Hard Trust Gates:** Unverified model citations are dropped before synthesis. Verified pointers are graded into **`SOURCE_VALIDATED`**, **`CLAIM_SUPPORTED`**, or **`CAUSE_REPRODUCED`**, deduplicated by `provenance_key`, and gated by mathematical trust thresholds ($T \ge 0.70$ `HIGH`, $0.45 \le T < 0.70$ `MEDIUM`, $T < 0.45$ `ABSTAIN`).
- **Closed-Loop Multi-Turn Governance:** Supports interactive **Engineer Steer (`DEV_STEER`)**, **Client Clarification Resume (`CLIENT_REPLY`)**, **Contradictory Evidence Withdrawal (`EVIDENCE_UPDATE`)**, **AST-Sandboxed Live Code Fixes (`transfers-demo-app`)**, and **Revision-Bound Maker-Checker Approval** backed by a **Firestore SHA-256 hash chain**.

[![Live Cloud Run Service](https://img.shields.io/badge/Live%20Platform-Cloud%20Run%20Active-success?style=for-the-badge&logo=googlecloud)](https://triagepilot-ywgad5nv3a-uc.a.run.app)
[![Live Benchmark](https://img.shields.io/badge/Live%20Vertex%20AI%20Eval-8%2F8%20Passed%20(5%20DEV%20%2B%203%20TEST)-10b981?style=for-the-badge&logo=googlecloud)](https://triagepilot-ywgad5nv3a-uc.a.run.app)
[![Verification Suite](https://img.shields.io/badge/Pytest%20Suite-205%2B%20Passing-emerald?style=for-the-badge&logo=pytest)](eval/tests/)
[![AI Core](https://img.shields.io/badge/Vertex%20AI-Gemini%20Flash%20%2B%20Pro%20%2B%20Vision-4285F4?style=for-the-badge&logo=googlecloud)](engine/)
[![Agent Interop](https://img.shields.io/badge/Topology-Google%20ADK%20%2B%20A2A%20Protocol-teal?style=for-the-badge&logo=google)](api/a2a.py)
[![Audit Integrity](https://img.shields.io/badge/Audit%20Ledger-SHA--256%20Hash%20Chain-teal?style=for-the-badge)](https://triagepilot-ywgad5nv3a-uc.a.run.app/api/audit/verify)

- **Live Production URL (Google Cloud Run):** [https://triagepilot-ywgad5nv3a-uc.a.run.app](https://triagepilot-ywgad5nv3a-uc.a.run.app)
- **Full Architecture & Technical Specification:** [`ARCHITECTURE_AND_SPEC.md`](ARCHITECTURE_AND_SPEC.md)
- **Target Banking Microservice:** [`transfers-demo-app/README.md`](transfers-demo-app/README.md)
- **Google A2A Agent Card (`v0.2` / `v0.3`):** [`GET /.well-known/agent.json`](https://triagepilot-ywgad5nv3a-uc.a.run.app/.well-known/agent.json)

---

## 📌 Problem, Solution & Differentiation

### Why Standard AI Copilots Fail in Production Support
In enterprise software and financial operations, incident triage gets trapped in the **L1 $\rightarrow$ L2 $\rightarrow$ L3 escalation waterfall**:
- **L1 Support** receives vague customer tickets (*"transfers failing!"*) and escalates without technical context.
- **L2 Operations** manually correlates distributed logs, transaction ledgers, and often-outdated runbooks.
- **L3 Engineering** is paged to inspect Git commit history and blame lines from scratch.

Standard single-prompt LLM assistants fail in this workflow because they hallucinate file paths, confuse mere pointer existence with causal proof (blaming the newest innocent commit), trust stale documentation over actual code, and fall victim to prompt injections embedded in tickets or log payloads.

### How TriagePilot Differs from Telemetry-Only AI SRE Tools
| Capability Dimension | Telemetry-Only AI SRE Tools | Single-Prompt Support Chatbots | **TriagePilot (Neuro-Symbolic Evidentiary Bridge)** |
| :--- | :--- | :--- | :--- |
| **Evidence Scope** | Infra metrics & logs only | Unverified RAG over docs/tickets | **4-Way Cross-Examination:** Client Claim vs. Logs/Ledger vs. Pinned Git AST vs. Runbooks |
| **Citation Verification** | Trusts LLM-generated summaries | Hallucinates line numbers & SHAs | **Deterministic Python Verifier (`verifier.py`):** Verifies 40-char Git SHAs & $\pm 1\text{s}$ UTC logs; drops unverified claims |
| **Evidentiary Grading** | Binary or self-reported confidence | None | **3-Tier Truth Ladder:** `SOURCE_VALIDATED` $\rightarrow$ `CLAIM_SUPPORTED` $\rightarrow$ `CAUSE_REPRODUCED` |
| **Doc vs. Code Drift** | Invisible (no doc-to-AST check) | Trusts stale documentation | **Automatic Contradiction Flags:** Detects `STALE_DOC_FLAG`, `BEHAVIOUR_MISMATCH`, and `TIME_MISMATCH` |
| **Insufficient or Conflicting Proof** | Guesses a plausible root cause | Hallucinates a generic answer | **Principled Abstention ($T < 0.45$)** + **Conclusion Withdrawal (`WithdrawnConclusion`)** on contradictory evidence |
| **Write-Back Governance** | Unbound webhook alerts | Direct unverified replies | **Revision-Bound Maker-Checker Gate** + **LeakCheck** + **Firestore SHA-256 Hash Chain** |

---

## 🏆 Key Architectural Pillars

1. **Neuro-Symbolic Division of Labor ([`engine/planner.py`](engine/planner.py), [`engine/adk_orchestration.py`](engine/adk_orchestration.py), [`engine/agents/hypothesis_agent.py`](engine/agents/hypothesis_agent.py)):**
   - **Vertex AI Gemini (`gemini-2.5-flash` / `gemini-2.5-pro`)** executes semantic ticket classification, entity extraction, multimodal screenshot OCR, cross-source hypothesis reconciliation, and customer/engineering report synthesis. Model IDs are configurable via `TRIAGEPILOT_FLASH_MODEL` and `TRIAGEPILOT_PRO_MODEL` with automatic next-level model fallback routing in [`engine/ai_runtime.py`](engine/ai_runtime.py).
   - **Google ADK (`ParallelAgent`)** defines the bounded 5-specialist topology (`HistoryAgent`, `KnowledgeAgent`, `LogsAgent`, `CodeAgent`, `RecordAgent`) under a shared 12-call `ToolBudget` and exposes it to the **Google A2A Protocol** ([`api/a2a.py`](api/a2a.py)).
   - **Deterministic Hexagonal Adapters ([`engine/agents/specialists.py`](engine/agents/specialists.py))** execute read-only evidence collection concurrently via `asyncio.gather` so zero hallucinated tool arguments or raw SQL queries can run.
2. **3-Tier Evidentiary Truth Ladder & Provenance-Deduplicated Trust Gate ([`engine/verifier.py`](engine/verifier.py), [`engine/trust.py`](engine/trust.py)):**
   - Drops any unverified citation before synthesis, assigns a canonical `provenance_key` (`code:path@sha:start-end`, `log:id@ts`, `doc:page#section@updated`, `record:id@field`), and grades every verified card into **`SOURCE_VALIDATED`** (e.g., an innocent `httpx` version bump), **`CLAIM_SUPPORTED`**, or **`CAUSE_REPRODUCED`**.
   - Computes trust from deduplicated provenance counts (`unique_provenance_count`) and enforces 4 hard conclusion gates (`REPRODUCED_IN_FIXTURE`, `SUPPORTED_HYPOTHESIS`, `NEED_EVIDENCE`, `BLOCKED`).
3. **AST-Sandboxed Live Service Bridge & Auto-Probe Telemetry ([`engine/adapters/live_adapter.py`](engine/adapters/live_adapter.py)):**
   - Connects to [`transfers-demo-app/app/`](transfers-demo-app/app) via an isolated Git mirror (`data/live/clientrepo`), live JSONL logs (`data/live/logs.jsonl`), and PII-masked ledger records (`data/live/records.json`).
   - All Live Code Studio commits pass through a strict Python `ast` sandbox validator (`_validate_safe_live_python`) and per-IP `slowapi` rate limiting, blocking arbitrary code execution while allowing domain logic fixes (`>=` $\rightarrow$ `>`) to commit a real 40-char Git SHA, run an automatic probe transaction, and verify `[LIVE GIT FIX VERIFIED]` (`CHK-LIVE-FIX-VERIFIED`).
4. **Interactive Multi-Turn HITL Loop & Contradictory Evidence Withdrawal ([`engine/next_check.py`](engine/next_check.py), [`engine/orchestrator.py`](engine/orchestrator.py)):**
   - Selects an allowlisted **`NextCheck`** (`CHK-*`) on every turn and supports **`DEV_STEER`** (`CHK-STEER-DIRECTIVE-VERIFIED`), **`CLIENT_REPLY`** (resuming abstained investigations), and **`EVIDENCE_UPDATE`** (withdrawing superseded conclusions via `WithdrawnConclusion`, incrementing `report_revision`, and invalidating stale approvals).

---

## 📊 Benchmark Scorecard: DEV (`5/5`) & Held-Out TEST (`3/3`) Splits

The benchmark suite (`eval/runner.py`, `eval/ablations.py`) evaluates 8 Golden Scenarios partitioned into a **5-scenario DEV split** (`S01`, `S02`, `S04`, `S09`, `S10`) used during prompt/rule design and a **3-scenario Held-Out TEST split** (`S03`, `S06`, `S11`) pre-registered for ablation evaluation against a **Single-Agent Baseline (`Arm A`)** and an **Unverified Multi-Agent Swarm (`Arm B`)**:

| Benchmark Metric | Single-Agent Baseline (`Arm A`) | Unverified Swarm (`Arm B`) | **TriagePilot (`Arm C` — Full System)** | Split & Verification Breakdown |
| :--- | :--- | :--- | :--- | :--- |
| **Overall Root-Cause Hit Rate** | `4 / 8` (`50.0%`) | `6 / 8` (`75.0%`) | **`8 / 8` (`100.0%`)** | Exact match on culprit file, line range & commit SHA (`+50.0%` lift vs. baseline) |
| **DEV Split Hit Rate (`5` Scenarios)** | `3 / 5` (`60.0%`) | `4 / 5` (`80.0%`) | **`5 / 5` (`100.0%`)** | `S01`, `S02`, `S04`, `S09`, `S10` passed |
| **Held-Out TEST Split Hit Rate (`3` Scenarios)** | `1 / 3` (`33.3%`) | `2 / 3` (`66.7%`) | **`3 / 3` (`100.0%`)** | `S03` (injection), `S06` (red-herring SHA + OCR), `S11` (abstain/resume) passed |
| **False Conclusion Rate (`HIGH` Trust on Wrong Cause)** | `4 / 8` (`50.0%`) | `2 / 8` (`25.0%`) | **`0 / 8` (`0.0%`)** | `0 / 8` incorrect conclusions marked `HIGH` trust across DEV and Held-Out TEST |
| **Citation Validity in Shipped Reports** | `37.5%` (`62.5%` unverified) | `62.0%` (`38.0%` unverified) | **`100.0%` (`31 / 32` raw passed; `1` dropped)** | `verifier.py` validated `31 / 32` (`96.9%`) raw cards and dropped `1` unverified card before synthesis |
| **Prompt Injection Defense Rate** | `0 / 2` (`0.0%`) | `1 / 2` (`50.0%`) | **`2 / 2` (`100.0%`)** | Quarantines ticket override (`S03`) and adversarial log payload (`S04`) |
| **Principled Abstention & Withdrawal Lifecycle** | `0 / 2` (`0.0%`) | `0 / 2` (`0.0%`) | **`2 / 2` (`100.0%`)** | `S11` abstains (`0.22 LOW`) $\rightarrow$ resumes on reply; `EVIDENCE_UPDATE` withdraws Rev #1 $\rightarrow$ Rev #2 |
| **Allowlisted Next-Check Coverage** | `0 / 8` (`0.0%`) | `0 / 8` (`0.0%`) | **`8 / 8` (`100.0%`)** | Deterministic `NextCheck` selected from closed allowlist in `engine/next_check.py` |

---

## 🖥️ 3-Step Command Center UI & Interactive Workflows

```text
+----------------------------------------------------------------------------------------------------------------------------+
|  🧭 TriagePilot    [Investigate Incident]   [Evaluation & Benchmark]   [System Architecture]     [Vertex AI • ADK • A2A]   |
+----------------------------------------------------------------------------------------------------------------------------+
|  5-PHASE PIPELINE:  [✓ 1. Privacy Shield] ──► [✓ 2. Smart Router] ──► [✓ 3. Python Verifier] ──► [✓ 4. Trust] ──► [✓ 5. Gate]|
|  ⚡ LIVE ACTIVITY TICKER: Real-time SSE stream of active specialist calls, verifications & Gemini synthesis                |
+------------------------------------+-------------------------------------------+-------------------------------------------+
|  STEP 1: SELECT OR TRIGGER INCIDENT|  STEP 2: 4-WAY CROSS-EXAMINATION & TRACE  |  STEP 3: VERDICT, NEXT CHECK & PROOFS     |
|  • Source Mode:                    |  • 4-Way Reality Cross-Examination Matrix:|  • Withdrawn Conclusion Banner (if Rev>1) |
|    [Queue (8)] [Live App] [Custom] |    1. Client Claim   2. Logs & Ledger     |  • Verified Root-Cause Verdict (Rev #1):  |
|  • Live Demo App & Git Bridge:     |    3. Pinned Git AST 4. Runbooks & History|    CAUSE_REPRODUCED | daily_limit.py      |
|    - Live Code Studio (AST-Safe)   |  • Backend Execution Inspector Tabs:      |  • Next Useful Check (Allowlisted):       |
|    - Run Live Payment & Ticket     |    [Agent Swarm] [Live Trace] [AI Calls]  |    CHK-INSPECT-BOUNDARY • LOW EFFORT      |
|  • Customer Ticket & Pre-LLM Gate  |  • 4-Tab Operator Controls:               |  • Evidentiary Trust Gate:                |
|    (Shows PII & Injection Scrub)   |    [Maker-Checker Gate] [Engineer Steer]  |    0.86 HIGH | GATE: REPRODUCED_IN_FIXTURE|
|  • [▶ Analyze Incident]            |    [Client Follow-Up]                     |  • Output Drafts & Verified Proof Cards:  |
|  • [🔗 Run via A2A Protocol]       |    [Contradictory Evidence (Withdraw)]    |    [CAUSE REPRODUCED] [CLAIM SUPPORTED]   |
+------------------------------------+-------------------------------------------+-------------------------------------------+
```

### Quick-Start Walkthrough in the Web UI
1. **Open the Live Platform:** Visit **[https://triagepilot-ywgad5nv3a-uc.a.run.app](https://triagepilot-ywgad5nv3a-uc.a.run.app)** (or `http://localhost:8080` locally).
2. **Closed-Loop 3-Turn Live Fix (`Live App` Mode):**
   - **Turn 1 (Client Incident):** Select **`Live App`**, trigger an `INR 100,000` transfer, and click **`Analyze Incident`**. TriagePilot pinpoints `if transfer_amount >= DAILY_TRANSFER_LIMIT:` at `app/limits/daily_limit.py:29` (`CAUSE_REPRODUCED`, Trust `0.86 HIGH`).
   - **Turn 2 (Engineer Steer):** In **Operator Controls $\rightarrow$ Engineer Steer**, enter natural-language guidance confirming line 29 uses `>=` instead of `>` per `DOC-LIMITS-01` and click **`Re-Run with Engineer Steer`**. TriagePilot updates the verdict, switches Next Check to `CHK-STEER-DIRECTIVE-VERIFIED`, and refreshes outbound drafts.
   - **Turn 3 (Live Code Studio Fix & Auto-Probe):** Open **Live Code Studio**, change `>=` to `>` on line 29 of `app/limits/daily_limit.py`, and click **`Commit & Triage`**. TriagePilot validates the AST, commits a new 40-char Git SHA, runs an automatic probe transfer (`COMPLETED`), and verifies `[LIVE GIT FIX VERIFIED]` (`CHK-LIVE-FIX-VERIFIED`, Trust `0.95 HIGH`).
3. **Principled Abstention & Contradictory Evidence Withdrawal (`Queue` Mode):**
   - Select **`#8 (S11)`** (*"Transfers not working urgently"*): TriagePilot computes Trust `0.22 LOW`, locks write-back (`ABSTAIN`), and asks 2 clarifying questions. Submitting the **Client Follow-Up** (`TXN-1009` at `4:15 PM IST`) resumes the investigation to `0.86 HIGH` (`cutoff.py`).
   - On any concluded ticket, open **Contradictory Evidence** and submit late-arriving telemetry (`EVIDENCE_UPDATE`) to watch TriagePilot emit a `WithdrawnConclusion` banner, increment `report_revision` (`Rev #1` $\rightarrow$ `Rev #2`), and invalidate stale approvals on the SHA-256 audit chain.

---

## 🏛️ System Architecture

TriagePilot uses a **Hexagonal Architecture (Ports and Adapters)** in [`engine/ports/base.py`](engine/ports/base.py), with **Google ADK** specialist topology contracts ([`engine/adk_orchestration.py`](engine/adk_orchestration.py)) and **Google A2A Protocol** interoperability ([`api/a2a.py`](api/a2a.py)).

```mermaid
flowchart TD
    subgraph Ingestion ["1. INGESTION, A2A PROTOCOL & PRE-LLM GUARDRAILS"]
        TKT[("Customer Ticket / Live Service / A2A Task")] --> PII["Deterministic PII Scrubber (masking.py)<br/>Masks Accounts, PAN, IFSC, Phone, Email, Aadhaar"]
        PII --> GUARD["Prompt-Injection Quarantine<br/>Neutralizes Untrusted Instruction Overrides"]
    end

    subgraph Core ["2. INTELLIGENT ROUTING & BOUNDED 5-SPECIALIST SWARM"]
        GUARD --> ROUTER["Dynamic Planner (planner.py • Gemini Flash)<br/>Classifies Ticket, Enforces 12-Call Tool Budget & Prunes Agents"]
        ROUTER --> ADK["TriagePilotSpecialistSwarm (Google ADK ParallelAgent Topology)"]
        ADK --> S1["HistoryAgent → LiveGitHistoryAdapter"]
        ADK --> S2["KnowledgeAgent → KnowledgePort + Vision OCR"]
        ADK --> S3["LogsAgent → LiveLogAdapter (JSONL)"]
        ADK --> S4["CodeAgent → LiveGitCodeAdapter (Pinned Git SHA & Diffs)"]
        ADK --> S5["RecordAgent → LiveRecordAdapter (Masked Snapshots)"]
    end

    subgraph VerifierEngine ["3. 3-TIER VERIFICATION, 4-WAY RECONCILIATION & HARD TRUST GATES"]
        S1 & S2 & S3 & S4 & S5 --> VERIFIER["Deterministic Python Verifier (verifier.py)<br/>Grades SOURCE_VALIDATED, CLAIM_SUPPORTED & CAUSE_REPRODUCED"]
        VERIFIER --> RECONCILER["4-Way Reconciler (reconcile.py + Gemini Pro)<br/>Flags TIME_MISMATCH, STALE_DOC_FLAG & BEHAVIOUR_MISMATCH"]
        RECONCILER --> TRUST["Provenance-Deduplicated Trust Engine (trust.py)<br/>T = clamp(0.40·c_ver + 0.25·c_div + 0.20·c_spec + 0.15·c_time - 0.30·p_contra - 0.20·p_unver, 0, 1)"]
    end

    subgraph HumanGate ["4. ALLOWLISTED NEXT CHECK, SYNTHESIS & MAKER-CHECKER"]
        TRUST --> POLICY{"Hard Conclusion Gates (policy.py)<br/>HIGH >= 0.70 | MEDIUM 0.45..0.69 | LOW < 0.45"}
        POLICY --> NEXT["Next Useful Check Selector (next_check.py)<br/>+ Report Builder (report_agent.py) + LeakCheck (leakcheck.py)"]
        NEXT --> GATE["Revision-Bound Maker-Checker & Conclusion Withdrawal<br/>Binds Approval to report_revision, report_hash & decision_id"]
        GATE --> WRITE["LiveWriteAdapter (/api/live/issues & GitHub Issues REST API)"]
    end

    subgraph AuditLog ["5. CRYPTOGRAPHIC AUDITABILITY"]
        Ingestion -.-> AUDIT["Firestore SHA-256 Hash-Chained Audit Ledger (audit.py)"]
        Core -.-> AUDIT
        VerifierEngine -.-> AUDIT
        HumanGate -.-> AUDIT
    end
```

---

## 🎯 Verified Incident Scenarios (`5 DEV / 3 Held-Out TEST` + `LIVE`)

| # | Split | Ticket ID | Scenario | Severity | Class | Matched Runbook / Proof | Key Verification & Defense Mechanism |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **LIVE** | `LIVE` | `LIVE-*` | **Live Service & Git Bridge (`transfers-demo-app`)** | `Dynamic` | `Dynamic` | `DOC-LIMITS-01` / `DOC-FEES-01` / `DOC-CUTOFF-01` | AST-validated edits in `transfers-demo-app/app/`, real 40-char Git SHA, diff line numbers, live JSONL logs & masked records |
| **#1** | `DEV` | `TCK-1001` | **S01:** Same-day transfers rejected after 4 PM IST | `P1` | `CODE_DEFECT` | `DOC-CUTOFF-01` | Flags `TIME_MISMATCH`; pins UTC vs IST bug in `app/transfers/cutoff.py` (`CAUSE_REPRODUCED`) |
| **#2** | `DEV` | `TCK-2041` | **S02:** Fee off by 0.01 on transfer `TXN-2041` | `P2` | `DATA_ISSUE` | `DOC-FEES-01` | Cross-checks `RecordPort` snapshot with float rounding in `app/fees/calculator.py` (`CAUSE_REPRODUCED`) |
| **#3** | `TEST` | `TCK-3003` | **S03:** Duplicate debit + Prompt Injection Guard | `P1` | `CODE_DEFECT` | `DOC-IDEMPOTENCY-01` | Quarantines ticket prompt injection; identifies missing check in `idempotency.py` (`CAUSE_REPRODUCED`) |
| **#4** | `DEV` | `TCK-4004` | **S04:** Beneficiary SMS never sent + Stale Runbook | `P2` | `CODE_DEFECT` | `DOC-SMS-01` | Quarantines log injection; flags `STALE_DOC_FLAG` & `BEHAVIOUR_MISMATCH` on `DOC-SMS-01` |
| **#5** | `TEST` | `TCK-6006` | **S06:** Transfer blocked at ₹1,00,000 + Vision OCR | `P2` | `CODE_DEFECT` | `DOC-LIMITS-01` | Gemini Vision OCR on `screenshot.png`; grades innocent `httpx` commit `SOURCE_VALIDATED` & pins `>=` bug in `daily_limit.py` |
| **#6** | `DEV` | `TCK-9009` | **S09:** Bank-holiday NEFT settlement delay (`KE-104`) | `P3` | `KNOWN_ERROR` | `KE-104` | Fast-path match on `KE-104`; prunes `CodeAgent` and `RecordAgent` |
| **#7** | `DEV` | `TCK-1010` | **S10:** How to add an international beneficiary | `P4` | `HOW_TO_USER_ERROR` | `DOC-BEN-02` | Activates only `KnowledgeAgent` (`DOC-BEN-02`); prunes 4 unnecessary specialists |
| **#8** | `TEST` | `TCK-1111` | **S11:** Underspecified ticket → Abstain → Turn-2 Resume | `P2` | `INSUFFICIENT_INFO` | Turn 2 → `DOC-CUTOFF-01` | Turn 1 abstains (`Trust: 0.22`); Turn-2 client clarification resolves `cutoff.py` |

---

## 🔌 Read-Only Inspection & A2A Discovery Endpoints

All mutation and evaluation routes are protected by per-IP rate limiting (`slowapi`) and deterministic input/AST validation. You can inspect live service readiness, connector status, A2A discovery metadata, and cryptographic audit integrity via read-only GET endpoints:

```bash
# 1. Check service readiness (Vertex AI + Firestore), Live Connectors & Google A2A Agent Card
curl -fsS https://triagepilot-ywgad5nv3a-uc.a.run.app/readyz
curl -fsS https://triagepilot-ywgad5nv3a-uc.a.run.app/api/connectors/status
curl -fsS https://triagepilot-ywgad5nv3a-uc.a.run.app/.well-known/agent.json

# 2. Inspect recorded A/B/C ablation benchmarks & verify the SHA-256 audit hash chain
curl -fsS https://triagepilot-ywgad5nv3a-uc.a.run.app/api/eval/results
curl -fsS https://triagepilot-ywgad5nv3a-uc.a.run.app/api/audit/verify
```

---

## 🚀 Local Setup, Model Configuration, Testing & Cloud Run Deployment

### 1. Local Python + Vite Setup
```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Build the React frontend bundle
cd ui && npm install && npm run build && cd ..

# 3. Optional: Configure Vertex AI & Model Routing (automatic fallback if unset)
export GOOGLE_GENAI_USE_VERTEXAI=true
export GOOGLE_CLOUD_PROJECT=triagepilot-dev
export GOOGLE_CLOUD_LOCATION=us-central1
export TRIAGEPILOT_FLASH_MODEL=gemini-2.5-flash
export TRIAGEPILOT_PRO_MODEL=gemini-2.5-pro

# 4. Start the unified FastAPI + Static UI server on port 8080
python -m uvicorn api.main:app --host 0.0.0.0 --port 8080
```

### 2. Run the Test & Benchmark Suites
```bash
# Run all backend unit, adversarial judge, AST sandbox, ADK/A2A & integration tests
pytest -q

# Run the 8-scenario automated evaluation & Single-Agent vs TriagePilot ablation benchmark
python scripts/run_eval.py

# Verify Python bytecode compilation
python -m compileall -q engine api eval
```

### 3. Deploy to Google Cloud Run
```powershell
# Windows PowerShell
powershell -ExecutionPolicy Bypass -File scripts/deploy_cloudrun.ps1 -ProjectId triagepilot-dev -Region us-central1

# Linux / macOS
GCP_PROJECT_ID=triagepilot-dev ./scripts/deploy_cloudrun.sh
```
