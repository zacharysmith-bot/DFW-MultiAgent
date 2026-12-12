# DFW Version 9: Evidence-Consistency Validation

**Add-on to the existing `DFW-MultiAgent` GitHub repository.** This release addresses the three observed V8 outputs: S01's invented missing audience, S02's unwarranted praise of vague instructions, and S03's useful feedback being rejected by an overly narrow action-verb rule.

## Install
Copy into the same relative paths in your existing repository:
- `v9_feedback.py` (repository root)
- `v8_cases.csv` only if not already present (repository root)
- `tests/test_v9.py`
- `.github/workflows/v9-consistency.yml`

Do **not** delete or overwrite existing v8, v7, v5, or assignment files. The V9 workflow is independent and uses the existing `requirements.txt` for optional Qwen inference.

## Run
1. Commit files to `main`.
2. Open **Actions → DFW V9 Evidence Consistency → Run workflow**.
3. Set `ai_enabled=true`, `cases=3`.
4. Download `dfw-v9-feedback-results` and inspect `feedback_records.json` and `summary.json`.

## How it works
- Python supplies verified student evidence and the missing competency.
- Local Qwen generates targeted instructional feedback, not grades.
- A new evidence-consistency gate flags known contradictions: falsely claiming the audience is missing, falsely praising "Open the file", or denying documented AI use.
- The actionability check accepts reasonable suggestions such as "consider" and "checking", reducing unnecessary rejection.
- Rejected responses retain raw model text and a reason; an approved fallback is used instead. Every case requires instructor review.

## Limits
These checks are **conservative pattern-based safeguards**, not a general semantic entailment engine. They cannot detect every contradiction or guarantee that accepted feedback is instructionally sound. The tests use a fake model. Live Qwen execution must be verified in GitHub. All cases are fictional, and no learning gains are claimed.
