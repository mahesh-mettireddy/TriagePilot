# Post-Investigation Hook

## Hook: on-investigation-complete

**Trigger:** After every investigation completes (verdict issued, audit entry appended)

**Type:** prompt

**Prompt:**
```
Review the completed TriagePilot investigation and check:
1. Does the verdict have trust_score >= 0.45 OR is it correctly marked ABSTAIN?
2. Are all cited evidence cards verified (no DROPPED cards in the final report)?
3. Is the NextCheck from the allowlisted CHK-* set?
4. Has the audit entry been appended to the hash chain?
5. If escalation_prevented=true, has time_saved_minutes been recorded in telemetry?

If any check fails, emit a WARNING log with the investigation_id and the failed check name.
```

**Purpose:** Quality gate ensuring every shipped verdict meets TriagePilot's evidentiary contract.

**Applies to:** All investigation completions (fixture queue, live mode, A2A protocol tasks)

---

## Check Reference

| # | Check | Pass Condition | Fail Action |
|---|---|---|---|
| 1 | Trust gate | `trust_score >= 0.45` OR `conclusion == "ABSTAIN"` | WARNING: `trust_gate_violated` |
| 2 | Evidence purity | No `EvidenceCard` with `grade == "DROPPED"` present in final report | WARNING: `dropped_card_in_report` |
| 3 | NextCheck validity | `next_check` matches `^CHK-(0[1-9]|1[0-2])$` | WARNING: `invalid_next_check` |
| 4 | Audit chain | Audit entry for this `investigation_id` exists and `entry_hash` is valid | WARNING: `audit_chain_broken` |
| 5 | Telemetry completeness | If `escalation_prevented == true` then `time_saved_minutes > 0` | WARNING: `telemetry_incomplete` |

---

## Implementation Note

This hook runs as a post-processing step in `engine/orchestrator.py` after `audit.py` appends its entry. It does not block the SSE stream — the report reaches the client first, then the hook validates the completed record. Any WARNING is written to the application log and to the audit chain as an event of type `quality_gate_warning`.
