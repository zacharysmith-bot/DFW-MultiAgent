# Learning Intervention Lab 4.8: Independent Semantic Entailment

**Isolated, additive experiment.** No existing Python modules, dashboard, workflows, or published results are overwritten.

## Purpose
The V4.7 Qwen concept extractor falsely accepted 13 of 30 incorrect explanations. V4.8 adds a *separate* NLI classifier (`cross-encoder/nli-deberta-v3-small`) that tests each original explanation against two opposing instructor-authored hypotheses. A confident decision requires entailment of one hypothesis and contradiction of its opposite. Otherwise it abstains.

This is **independent model inference**, not another prompt to the same Qwen model. The module also provides `decide()` to abstain when the NLI result and a separately grounded V4.7 extraction disagree. The benchmark runner evaluates NLI alone so we can isolate its value before integrating the two systems.

## Add files
- `semantic_entailment_v48.py` at repository root
- `run_v48.py` at repository root
- `tests/test_v48.py`
- `.github/workflows/semantic-entailment-v48.yml`

The workflow uses the **existing** `data/challenge_75.json` from the frozen benchmark. Do not overwrite or modify that dataset.

## Run
Actions → **Learning Lab - Independent Entailment V4.8** → Run workflow. Download `semantic-entailment-v48-results` (`metrics.json`, `case_results.json`). The first run downloads the public NLI model to the GitHub runner. No inference API key is needed.

## Boundaries
- This is a new independent *classifier*, not a proven semantic verifier. It can still be wrong, particularly with negation, causal qualifications, or finance terminology.
- The two opposing hypotheses are deliberately narrow and cover only DCF, negative production externalities, and VaR.
- The 75 examples are synthetic and previously examined; results are diagnostic, not an untouched generalization estimate.
- **No generated AI explanation is authorized for autonomous student delivery.** Approved instructional fallback remains the default.
- This release does not alter the existing autonomous learning controller. Instructor oversight remains available without routine approval steps.

## Validation
Six deterministic tests cover entailment, contradiction, ambiguity, disagreement abstention, no automatic delivery, and metrics. Actual model accuracy requires the GitHub benchmark run.
