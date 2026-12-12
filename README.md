# DFW V7: Adaptive Intervention Validation

**Add-on to the existing `DFW-MultiAgent` GitHub repository.** This release tests three previously missing capabilities: routing only from actual initial assignment gaps, a genuinely different second transfer scenario, and optional independent Qwen evaluation compared with deterministic checks.

## Install
Copy only:
- `v7_adaptive.py` into the repository root
- `tests/test_v7.py` into `tests/`
- `.github/workflows/v7-adaptive.yml` into `.github/workflows/`

Keep the existing `dfw_agents/core.py` (v5), `reassessment.py`, `hypothetical_responses.csv`, `submissions/`, and `requirements.txt`. Do not replace existing working files. Commit to `main`.

## Run
1. GitHub **Actions → DFW V7 Adaptive Validation → Run workflow**.
2. First leave `ai_review = false`. This validates all 20 fictional records quickly, with no model download.
3. Download `dfw-v7-results`: `adaptive_records.json`, `adaptive_records.csv`, and `summary.json`.
4. If successful, rerun with `ai_review = true` to ask local Qwen to independently evaluate eligible responses. This is CPU-heavy and may take a long time. Model failures are recorded for instructor review, not silently converted into agreement.

## Educational controls
- If the original assignment shows **no deficiency** in the proposed competency, the system routes to another documented deficiency or skips intervention. It does not manufacture a learning gap.
- The second transfer question uses a different context and different answer criteria from the first.
- The first and second deterministic evaluations use scenario-specific checks. Optional Qwen evaluation uses the approved scoring guide and student answer.
- AI/deterministic disagreements become `instructor_review_score_disagreement`.
- No score is an official grade, and no single response proves durable mastery.

## Synthetic data limitation
The responses are fabricated, including the second attempts. Improvements are **simulation outputs, not observed learning effects**. The pilot uses public fictional data and GitHub Actions artifacts, not an authenticated student service. Optional Qwen review is implemented but has not been validated live in this package.
