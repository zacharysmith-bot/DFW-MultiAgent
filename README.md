# Feedback Repair v2: stricter evidence validation

**Non-destructive integration patch.** This release replaces only the root `feedback_repair.py` and adds `tests/test_repair_v2.py`. It does not overwrite `v9_feedback.py`, the Experiment Center, other dashboards, Rubric Pack Builder, datasets, or GitHub workflows.

## What changed
- **Problem framing:** Rejects a repair that still asks the student to identify or narrow an audience already identified as student club treasurers.
- **README communication:** Rejects softened unsupported praise such as “Your instruction was good, but...” when the original is only “Open the file.”
- **AI-use documentation:** Flags unfilled template placeholders and false claims that no AI task was documented.
- Every repair retains original text, issues, proposed text, validation flags, and `instructor_decision: pending`. A passing repair is **not** automatically approved or delivered; the existing approved fallback remains in place.

## Compatibility note
The existing `v9_feedback.py` may import `propose` from `feedback_repair.py`. The included module exposes `repair`, not `propose`. For backward compatibility, use the adapter included in `feedback_repair_compat.py`, or merge its `propose` function into your root `feedback_repair.py`. This package includes that compatibility adapter as a separate file to avoid overwriting unrelated code. **Do not deploy only the new feedback_repair.py without ensuring the `propose` import is preserved.**

## Test
`python -m unittest discover -s tests -p 'test_repair_v2.py' -v`

This validates the repair rules with synthetic examples. It does not establish that live Qwen repairs are instructionally correct.
