# Learning Intervention Lab 4.2: Structured Output Reliability

**Additive pilot. No existing repository files are replaced.**

## Install
Copy only these files to the same relative paths in your existing repository:
- `contract_ai_v42.py` (root)
- `tests/test_v42.py`
- `.github/workflows/contract-ai-v42.yml`

The workflow reuses the existing `evidence_contracts.py`, `data/nine_case_pilot.json`, and `requirements.txt`. Do not replace your current dashboards, Rubric Pack Builder, Feedback Repair Agent, or experiment history.

## What changed
1. Qwen generates **student-facing prose only**.
2. Qwen separately extracts structured evidence claims from that prose.
3. Python safely normalizes case/whitespace for assertion values and accepts a single claim object as a list.
4. Descriptive assertions are **never guessed** into demonstrated/missing/uncertain.
5. Failed extraction gets one focused retry. Both raw attempts and validation errors remain in the output.
6. Every output is flagged for instructor review. No automatic publication or student delivery.

## Run
GitHub **Actions → Learning Lab - Structured Output V4.2 → Run workflow**. Download `structured-output-v42-results`, containing `records.json` and `summary.json`.

## Research boundaries
This is a feasibility test using nine fictional cases. Passing claim validation only demonstrates consistency with supplied contract statuses; it does not validate the accuracy of the free-text explanation or establish learning gains. Live Qwen inference is not tested in this package environment. The first GitHub run is the integration test.
