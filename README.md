# DFW v4: Evidence-first agent patch

This is a patch for the existing GitHub repository `DFW-MultiAgent`. Replace **only** `dfw_agents/core.py` and add `tests/test_v4.py`. Keep your current `cli.py`, `requirements.txt`, `assignment/`, `submissions/`, and `.github/workflows/run-local-model.yml` unchanged.

## What changed
- Deterministic Python evidence audit is the authoritative source of **observable** missing elements. It does not infer cognitive causes.
- The failed `assessment_agent` LLM stage is removed. Diagnosis, instruction, reassessment authoring, response evaluation, and cohort synthesis still call the downloaded local model.
- AI receives a single, evidence-grounded competency and generates a hypothesis, tailored instruction, and a novel transfer question.
- Quality gates reject short lessons and generic transfer questions. Failure returns `instructor_review_quality_failure`, preserving the diagnostic record.
- Existing `cli.py start --student S01` and GitHub Actions remain compatible.

## Install and run
1. Replace `dfw_agents/core.py` with the new file.
2. Add `tests/test_v4.py`.
3. Remove the old `tests/test_agents.py` if it asserts the obsolete v2/v3 assessment-agent call sequence, or replace it with tests aligned to v4.
4. Commit to `main`.
5. GitHub Actions > **DFW AI - No API Key** > Run workflow > S01.
6. Download the `dfw-feedback-S01` artifact and inspect `agent_results.json`.

## Limits
This patch was tested using a fake model for orchestration and quality gates; **live Qwen generation is not yet verified**. The small model can still generate weak but structurally valid instructional content. Do not infer student mastery from one response. GitHub Actions does not retain the SQLite session between runs, so interactive reassessment requires persistent hosting or a later workflow design. Synthetic data only.
