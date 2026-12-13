# Learning Intervention Lab: Concept Verification Challenge

A **non-destructive 75-explanation benchmark** for the existing Version 4.6 verifier. It tests whether the current concept-checking mechanism recognizes correct, incorrect, and ambiguous explanations of DCF discount-rate sensitivity, negative production externalities, and Value at Risk.

## Install into your existing repository
Add these files without replacing existing application files:

- `build_dataset.py` at repository root
- `challenge.py` at repository root
- `data/challenge_75.json`
- `tests/test_challenge.py`
- `.github/workflows/concept-challenge.yml`

The experiment imports your **existing** `concept_verifier_v46.py`; the ZIP also includes a frozen copy for standalone testing. If your repository already contains that file, **do not overwrite it**. This benchmark does not change Qwen, the autonomous controller, the dashboard, or published experiments.

## Run
In GitHub Actions, select **Learning Lab - Concept Verification Challenge**, then **Run workflow**. Download the `concept-verification-challenge` artifact:

- `metrics.json`: recall, false rejection rate, recognition of correct and ambiguous explanations, and confusion matrix.
- `case_results.json`: every explanation, expected label, predicted label, and reason.
- `case_results.csv`: spreadsheet-friendly audit.

## Dataset
75 synthetic, manually labeled test statements: **30 correct, 30 incorrect, and 15 ambiguous**, evenly distributed across DCF, externalities, and VaR. The labels are proposed test labels and should be independently reviewed by a qualified instructor before using the benchmark as a formal research instrument. The dataset contains a development/holdout flag, but this initial evaluation reports combined results; it does not claim genuine out-of-distribution performance.

## Baseline findings
On the included V4.6 verifier, the local run produced:

- **21.3% exact three-class accuracy** (16/75).
- **3.3% detection of incorrect explanations** (1/30).
- **0% false rejection of correct explanations** (0/30), largely because the verifier abstained.
- **0% recognition of correct explanations** (0/30).
- **100% ambiguous recognition** (15/15).

These results show that the present phrase-based verifier is highly conservative and cannot support automatic delivery of novel AI instruction. Do not interpret low false rejection as good performance when nearly all cases are classified as uncertain.

## Next research step
Freeze this challenge as a baseline, independently review labels, then implement a **separate structured concept-claim extractor and verifier**. Compare the new approach on the same frozen cases and report performance separately on the held-out subset. The system should continue delivering approved concept-bank instruction autonomously until evidence supports a reliable content-verification gate.

No API keys or model downloads are required for this benchmark. No real student data or learning gains are represented.
