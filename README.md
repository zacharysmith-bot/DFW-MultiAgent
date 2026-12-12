# DFW V8: AI Instructional Feedback Validation

**Add-on to the existing `DFW-MultiAgent` GitHub repository.** This release shifts the local Qwen model from unreliable independent grading to its intended role: **explaining a verified learning gap and offering targeted corrective instruction**.

## Install (do not overwrite existing files)
Add these files to the same relative paths in your existing repository:
- `v8_feedback.py` at repository root
- `v8_cases.csv` at repository root
- `tests/test_v8.py`
- `.github/workflows/v8-feedback.yml`

Keep your existing `dfw_agents/core.py`, `requirements.txt`, `v7_adaptive.py`, `submissions/`, and earlier workflows. Commit directly to `main`.

## Run
1. Open GitHub **Actions → DFW V8 Instructional Feedback Validation → Run workflow**.
2. Set `ai_enabled=true`, `cases=3` for the first genuine Qwen run. The model runs directly on the GitHub CPU runner without keys or external inference APIs.
3. Download the `dfw-v8-feedback-results` artifact.
4. Review `feedback_records.json` and `summary.json`, especially `ai_status`, `raw_ai_feedback`, `ai_quality`, and `feedback`.
5. Increase to 5 or 10 cases only after reviewing the three initial results.

## Quality controls
- Student evidence and verified gap are supplied to the model; the model does not invent a diagnosis or assign grades.
- The feedback quality gate checks basic specificity, actionable language, obvious rubric-design drift, and unsupported mastery claims.
- If feedback fails, the record retains the raw model response, flags `quality_rejected`, and presents an **approved deterministic fallback**. Exceptions record a bounded error message and a fallback.
- Every output requires instructor review. Passing the automatic gate is not proof of pedagogical validity.

## Scope and limitations
- `v8_cases.csv` contains 20 fictional examples across problem framing, README communication, and responsible AI use. They are representative testing inputs, not real student records.
- The experiment evaluates the quality and reliability of **generated instructional feedback**, not student improvement or AI grading agreement.
- The first run uses 3 cases to control CPU time. Live Qwen inference has not been executed in this packaging environment; unit tests use fake models.
- The workflow is batch-based, not an authenticated student portal. Do not place identifiable student records in a public GitHub repository.
