# Learning Intervention Lab 4.1: Cross-Domain Qwen Pilot

**Additive, isolated live-AI experiment.** No changes to the current feedback repair workflow, dashboard, Rubric Pack Builder, or published results.

## Install
Add these files at the same paths in the existing repository:
- `contract_ai_pilot.py` (root)
- `data/nine_case_pilot.json`
- `tests/test_contract_ai_pilot.py`
- `.github/workflows/contract-ai-pilot.yml`

Keep `evidence_contracts.py`, `requirements.txt`, and all existing files. Use a new branch or PR when practical.

## Run
In GitHub Actions, select **Learning Lab - Cross-Domain Qwen Pilot**, then **Run workflow**. Download artifact `cross-domain-qwen-pilot` and inspect `ai_contract_records.json` and `summary.json`.

## What it tests
Nine synthetic cases across finance, economics, risk management, technical communication, and responsible AI use. Qwen must produce student-facing feedback and explicit claims linked to verified fact IDs. Python checks those claims; on failure Qwen gets one repair attempt. Original text, rejected claims, repaired text, and all validation decisions are retained. **No repair is automatically instructor-approved.**

## Boundaries
The case facts are instructor-authored synthetic labels. Some cases share templates, so this is a feasibility test, not a generalization benchmark. The deterministic validator checks structured fact references but cannot guarantee that the AI's free-text feedback is accurate. Live Qwen inference is not tested in this packaging environment; automated tests use a fake model. No API keys or secrets required.
