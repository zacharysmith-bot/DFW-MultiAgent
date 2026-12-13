# Learning Intervention Lab 4.4: Autonomous AI Integration

**Non-destructive add-on.** Retains existing Learning Intervention Lab 4.3 and 4.2 files, dashboards, workflows, and data. Adds a parallel experimental controller rather than overwriting `autonomous_controller.py`.

## Install
Copy only:
- `autonomous_controller_v44.py` (root; frozen V4.3 controller copy)
- `ai_autonomy_v44.py` (root)
- `data/autonomous_students.json` (only if absent; do not overwrite your existing synthetic dataset)
- `tests/test_v44.py`
- `.github/workflows/autonomous-ai-v44.yml`

## Run
GitHub **Actions → Learning Lab - Autonomous AI V4.4 → Run workflow**. Start with `ai_enabled=false` to verify the three-question controller, then run with `ai_enabled=true` to download Qwen and generate candidate instruction. Download artifact `autonomous-ai-v44-results` and inspect `autonomous_ai_records.json` and `summary.json`.

## Autonomous decisions
- Up to three formative attempts, each with a **distinct transfer question**.
- Qwen can generate instructional candidates and attempt bounded corrections when a known conceptual contradiction is detected.
- Candidate text, validation decisions, and errors are logged. **Approved concept-bank instruction is delivered automatically** because the current pattern checks cannot establish that novel AI prose is correct.
- Provisional reassessment evidence advances the fictional student; persistent failure creates an instructor exception.
- Zero routine instructor approval steps. Instructor oversight remains available through the audit trail.

## Important boundaries
This is a synthetic formative experiment, not a real-time authenticated student application. Qwen generation is genuine only when AI is enabled. Its candidate text is **not** delivered as validated instruction; this release tests AI integration and autonomous fallback safely. Keyword-based response checks do not prove mastery, and synthetic improvements do not establish learning effects. No official grades are assigned.

## Next integration gate
Validate subject-matter explanations with stronger domain-specific tests and independently labeled examples before allowing automatically generated text to replace approved instruction. Do not treat a passing regex gate as pedagogical certification.
