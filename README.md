# Learning Intervention Lab 4.0: Generalizable Evidence Contracts

**An additive research prototype for your existing Learning Intervention Lab repository.** It does not replace `v9_feedback.py`, `feedback_repair.py`, the Rubric Pack Builder, dashboards, workflows, or published experiments.

## What it implements

- A shared **Evidence Contract** schema: assignment prompt, competency, student response, verified facts, evidence, uncertainty, and instructional target.
- A deterministic validator for **structured claims** that reference fact IDs and explicitly assert `demonstrated`, `missing`, or `uncertain`.
- A repair preparation record that preserves original feedback and makes instructor approval mandatory.
- A cross-disciplinary **synthetic smoke benchmark**: 10 records each for finance (WACC/DCF), economics (externalities), risk management (VaR), technical communication, and responsible AI use.
- A GitHub Actions workflow that runs the tests and exports a benchmark report without API keys.

## Important scientific limitation

The 50 cases are **not 50 independent or diverse student responses**. They are five domain templates repeated ten times, with some labels changed to `uncertain`. The 100 structured candidate claims were deliberately constructed from their known fact IDs. The observed 100% recall and 0% false-rejection rate are **sanity checks of deterministic consistency logic only**, not estimates of generalization, free-text contradiction detection, Qwen performance, or learning outcomes.

The validator does not independently determine whether the evidence facts are true. It trusts the supplied Evidence Contract. A real deployment requires instructor-reviewed evidence extraction, domain-specific numerical verification where possible, and an independent held-out benchmark of genuinely varied student submissions.

## Install without damaging existing additions

Add these files to the **same relative paths** in your current repository:

- `evidence_contracts.py`
- `build_benchmark.py`
- `evaluate_benchmark.py`
- `data/cross_domain_benchmark.json`
- `tests/test_contracts.py`
- `.github/workflows/evidence-contracts.yml`

Do not replace any existing files. Commit through a separate branch or pull request. The current V9 feedback-repair workflow is unchanged; **this package does not yet connect Evidence Contracts to live Qwen inference**.

## Run

GitHub **Actions → Learning Lab - Evidence Contract Benchmark → Run workflow**. Download the `evidence-contract-benchmark` artifact and inspect `benchmark_report.json`.

Locally:

```bash
python -m unittest discover -s tests -p 'test_contracts.py' -v
python evaluate_benchmark.py
```

## Next integration gate

1. Adapt the existing Rubric Pack Builder export to supply contract facts and stable criterion IDs.
2. Extract AI feedback into **structured claims with fact references**. Do not pretend the existing free-text validator already does this.
3. Compare structured claims with verified evidence; reject unknown or contradictory assertions.
4. Generate a proposed repair using the same contract and revalidate its structured claims.
5. Preserve original feedback, repaired proposal, approved fallback, and human review decision.
6. Test on at least 50 **genuinely distinct** synthetic submissions with separate development and held-out sets and independent instructor labels.

The goal is a reusable architecture across finance, economics, risk, communication, and AI literacy, **not** five new sets of hard-coded phrase rules.
