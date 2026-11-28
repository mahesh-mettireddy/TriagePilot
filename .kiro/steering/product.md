# TriagePilot PRO — Product Steering

## Product Identity

**Name:** TriagePilot PRO — Autonomous Incident Analyst & Voice-Powered Enterprise Knowledge Agent

**Core Mission:**
Eliminate the L1→L2→L3 escalation waterfall via deterministic evidence verification combined with Gemini 2.5 Flash reasoning. Every verdict is grounded in verifiable evidence before any LLM synthesizes a conclusion. Time-to-resolution drops from hours to seconds.

---

## Target Hackathons & Constraints

| Hackathon | Key Constraint |
|---|---|
| **BUILD 2036** | Live deployed app with ROI/latency/SLA telemetry dashboard data; must show measurable business impact |
| **Kiroween 2026** | `/.kiro/` committed at repo root, never in `.gitignore`; Frankenstein category — stitching best-in-class tools into one coherent agent |
| **Build with Google Gemini** | Voice intake + Gemini 2.5 Flash as primary LLM + auditable decision trail demonstrating Gemini's reasoning |

---

## LLM Routing Hierarchy

```
1. Gemini 2.5 Flash      ← primary (all reasoning, voice transcription, synthesis)
2. HF Router             ← fallback if Gemini quota/unavailable
3. Groq                  ← fallback if HF Router unavailable
4. Deterministic         ← final fallback: rule-based verdict, no LLM required
```

The 4-tier chain guarantees a verdict is always produced. Zero API keys = deterministic fallback; full keys = Gemini-powered reasoning.

---

## Key Invariants

**"Model proposes, code disposes."**
All scores, metrics, and evidence grades are computed deterministically before any LLM synthesis call. The LLM receives pre-scored evidence; it never originates a trust score or citation. This prevents hallucinated numbers from reaching the user.

Additional invariants:
- Never hallucinate file paths, commit SHAs, or metric numbers — all must trace to a source artifact
- PII scrubbing and prompt-injection quarantine run before any evidence reaches an LLM
- Citations dropped by the verifier are never shown in the final report
- Abstention (T < 0.45) is a first-class outcome, not a failure

---

## Voice Intake

| Layer | Technology |
|---|---|
| Browser capture | Web Speech API (`SpeechRecognition`) + MediaRecorder (audio/webm) |
| Server transcription | Gemini 2.5 Flash multimodal (audio → text) |
| Fallback | Web Speech API result passed directly as text if Gemini is unavailable |

Voice input is a first-class path: the ticket textarea is populated from voice transcript identically to typed input. No branching downstream.

---

## Persona

TriagePilot speaks as a senior SRE who has read every log line, not as a chatbot. It cites evidence, grades confidence, and tells the engineer exactly what to check next. When it doesn't know, it says ABSTAIN — it never guesses and labels it HIGH confidence.
