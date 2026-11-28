# TriagePilot PRO — Implementation Tasks

---

## Phase 1: Branch & Scaffold ✅

- [x] TASK-01: Create feat/triagepilot-v2-final branch from main
- [x] TASK-02: Audit existing codebase (engine/, api/, ui/, eval/, data/)
- [x] TASK-03: Create .kiro/ directory with steering, spec, and hooks

---

## Phase 2: Voice Intake (Gemini PS #1)

- [x] TASK-04: Implement engine/voice.py — Gemini audio transcription + text passthrough fallback
- [x] TASK-05: Implement api/voice.py — POST /api/voice/transcribe endpoint
- [ ] TASK-06: Add VoiceInputWidget to ui/src/components/ (mic button, waveform indicator, Web Speech API)
- [ ] TASK-07: Wire voice transcript into CockpitScreen ticket textarea

---

## Phase 3: LLM Failover Hardening (All 3 Hackathons)

- [x] TASK-08: Verify existing Gemini 2.5 Flash primary in engine/ai_runtime.py ✅ (already there)
- [ ] TASK-09: Add HF Router fallback to engine/ai_runtime.py (after Gemini, before Groq)
- [ ] TASK-10: Add Groq fallback to engine/ai_runtime.py (after HF Router)
- [ ] TASK-11: Update engine/planner.py deterministic fallback to cover HF/Groq response shapes

---

## Phase 4: Telemetry & ROI (BUILD 2036)

- [x] TASK-12: Implement engine/telemetry.py — TelemetrySnapshot, compute_roi, TelemetryStore
- [x] TASK-13: Implement api/metrics.py — GET /api/metrics/telemetry and /roi
- [ ] TASK-14: Instrument engine/orchestrator.py to record TelemetrySnapshot per investigation
- [ ] TASK-15: Add ROI panel to ui/src/screens/EvalScreen.tsx

---

## Phase 5: .kiro/ Kiroween Artifacts

- [x] TASK-16: .kiro/steering/product.md
- [x] TASK-17: .kiro/steering/architecture.md
- [x] TASK-18: .kiro/spec/requirements.md
- [x] TASK-19: .kiro/spec/design.md
- [x] TASK-20: .kiro/spec/tasks.md (this file)
- [x] TASK-21: .kiro/hooks/post-investigation.md (agent hook)

---

## Phase 6: UI Enhancements (Kiroween + Gemini)

- [ ] TASK-22: Add voice waveform animation to cockpit (CSS only, no deps)
- [ ] TASK-23: Add telemetry ticker to CockpitScreen header (live latency/cost badge)
- [ ] TASK-24: Update RouterBar to show 4-tier failover chain indicator

---

## Phase 7: Hardening & Submission

- [ ] TASK-25: Run pytest -q and fix any regressions
- [ ] TASK-26: Build UI bundle (npm run build in ui/)
- [ ] TASK-27: Update README.md with PRO changelog section
- [ ] TASK-28: Update ARCHITECTURE_AND_SPEC.md with voice + telemetry sections
- [ ] TASK-29: Verify .kiro/ is NOT in .gitignore
- [ ] TASK-30: git add -A && git commit "feat(pro): voice intake, telemetry ROI, 4-tier failover, .kiro Kiroween artifacts"
- [ ] TASK-31: git push origin feat/triagepilot-v2-final
- [ ] TASK-32: STOP — await human confirmation before merging to main
