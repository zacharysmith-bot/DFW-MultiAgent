# Learning Intervention Lab 4.7: Structured Concept Verification

**Additive, isolated Qwen benchmark.** This release does not overwrite existing Learning Intervention Lab agents, the Rubric Pack Builder, dashboard, datasets, or workflows.

## Purpose
The V4.6 verifier classified 74/75 frozen explanations as ambiguous. V4.7 tests a different architecture: Qwen extracts a canonical conceptual relationship **and an exact supporting passage** from each explanation. Python verifies that the relationship is one of the approved values and that the cited passage occurs in the original text. Unsupported, malformed, or ungrounded outputs abstain.

## Install
Copy these four new files into your repository at their corresponding paths:

- `structured_verifier_v47.py` (root)
- `run_v47.py` (root)
- `tests/test_v47.py`
- `.github/workflows/structured-concept-v47.yml`

The package also contains `data/challenge_75.json`, a copy of the **unchanged frozen challenge dataset**. If the dataset already exists in your repository, keep the existing file rather than overwriting it. No existing file needs to be replaced.

## Run
In GitHub Actions, select **Learning Lab - Structured Concept Verification V4.7**, then **Run workflow**. The workflow downloads Qwen2.5-1.5B-Instruct and evaluates all 75 synthetic explanations on CPU. It can take substantial time.

Download `structured-concept-v47-results`:
- `case_results.json`: every input, raw extraction, passage, decision, and optional retry.
- `metrics.json`: three-class confusion matrix, error detection, false rejection, abstention, and development/holdout results.

## Safeguards
- Canonical relationships are constrained by domain contracts: inverse/direct for DCF, market-above/below-efficient for negative production externalities, and losses-can-exceed/var-caps-loss for VaR.
- The extracted quote must appear verbatim as a contiguous passage in the explanation. A fabricated passage is rejected.
- One retry is allowed after malformed or ungrounded extraction.
- Unknown, unsupported, or unspecified relationships become **ambiguous**, not automatically correct.
- Results are research records, not permission to deliver model-generated instructional content. The existing approved fallback policy remains unchanged.

## Limitations
An exact quote proves the passage exists, **not** that the extracted relationship accurately represents it. Qwen could cite a passage while assigning the wrong canonical relationship. The 75 labels are instructor-authored synthetic test labels and require independent subject-matter review before formal research use. The development/holdout flags are retained, but model prompts and contracts are not a validated unseen-data evaluation. No real student data, official grades, or learning gains are involved.

**Validation:** Five unit tests passed with a fake extractor; live Qwen inference is not yet tested for this release. The baseline V4.6 accuracy was 21.3%, with 1/30 incorrect explanations detected. Do not claim V4.7 improved performance until the actual GitHub artifact is reviewed.
