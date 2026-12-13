# Historical synthetic data

These JSON files are the inputs for the archived experiments in `archive/legacy/`. The site does not treat them as the new held-out test.

`diverse_synthetic_cases.json` is kept in step with `docs/data/diverse_synthetic_cases.json`. The deterministic check in `tools/diverse_case_benchmark.py` fails if the two copies diverge. That check does not call a model.

The 75-explanation concept file has moved to `benchmarks/regression/challenge_75.json`.
