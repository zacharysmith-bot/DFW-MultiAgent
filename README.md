# Learning Intervention Lab 4.3: Autonomous Formative Controller

An **additive**, bounded autonomous instructional-cycle experiment. The instructor defines approved concepts, transfer questions, and escalation thresholds; the controller advances without per-step instructor approval. All five cases are fictional.

## Install
Add only:
- `autonomous_controller.py` at repository root
- `data/autonomous_students.json`
- `tests/test_autonomous.py`
- `.github/workflows/autonomous-pilot.yml`

No existing repository files, dashboards, Rubric Pack Builder, or Qwen workflows are replaced.

## Run
GitHub Actions → **Learning Lab - Autonomous Formative Pilot** → Run workflow. Download `autonomous-formative-pilot`, containing `autonomous_records.json` and `summary.json`.

## Operational behavior
- Up to three formative attempts per competency.
- Two approved transfer scenarios alternate across attempts.
- Optional AI instructional candidates may be generated, checked, and logged. The synthetic pilot delivers only the **instructor-authored approved explanation**, because regex gates cannot certify AI prose accuracy.
- Known contradictory AI text is rejected; fallback instruction is delivered automatically.
- Provisional evidence advances the fictional student; persistent failure creates an instructor exception.
- Every decision is logged; no routine instructor approval is required.

## Critical limitations
The default GitHub workflow is **deterministic** and does **not** invoke Qwen. It tests the autonomous state machine and safe fallback behavior. The simple keyword-based reassessment checks are not validated scoring instruments, and the synthetic responses are fabricated. This is not a production student-facing service, a secure persistent learner record, or a system for unsupervised official grading.

Next, integrate the controller with the existing V4.2 Qwen pipeline behind independently validated concept-specific gates and a secure, persistent student interface. Do not silently treat model output as verified instruction.
