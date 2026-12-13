# Learning Intervention Lab

Dr. Zachary Smith's study of a narrow question: can **free, local AI** run a formative loop without teaching something false?

The loop is assessment, evidence-based diagnosis, personalized instruction, content verification, a **different** transfer task, adaptation, and instructor oversight. Faculty set the competencies, the approved concepts, and the point where the system stops and escalates. The proposition is unproven. This repository is a research instrument and a public demonstration, not a grader and not a claim of learning gains.

## Honest status

Local inference is possible. Safe automatic teaching is not demonstrated.

Earlier experiments ran a small Qwen model on CPU inside GitHub Actions. On a 75-explanation set that was reused during development, version 4.7 falsely accepted 13 of 30 incorrect explanations. Version 4.8 (a separate NLI classifier) had zero false accepts and abstained on most items. That set is `benchmarks/regression/challenge_75.json`. It is a regression file, not an unseen test.

The next measurement is `benchmarks/heldout_v1/`. Its labels are **draft - pending instructor spot-check**. No scores from that run are published yet. The site says so instead of inventing numbers.

## Architecture

```
lil/                  small stdlib helpers (JSON Schema subset)
adapters/canvas/      Canvas-shaped contracts and a stub with no network code
experiments/          free-AI runner (stdlib only, OpenAI-compatible /v1)
benchmarks/heldout_v1 fresh labels and the hash lock
benchmarks/regression contaminated 75-explanation file
docs/                 GitHub Pages site, no build step
tests/                Python and Node checks
archive/              superseded V-numbered scripts and CPU-inference workflows
data/                 earlier synthetic sets the archived tests still read
docs/data/            evidence the site cites, plus the empty free-AI summary
```

Rubric Packs in `docs/data/rubric_packs/` drive the browser lab. A pack describes criteria, levels 0 / 2 / 4, observable signals, a transfer prompt, and approved fallback text. Adding a domain does not require an engine change. See `docs/data/rubric_packs/SCHEMA.md`.

Canvas is an adapter, not a live connection. `adapters/canvas/` converts a Canvas `rubric` plus `rubric_settings` into a Rubric Pack and back, and describes the draft `rubric_assessment` plus `submission_comments` a later poster would send. The stub raises `CanvasNotConnected`.

## Run the site

From the repository root:

```bash
python -m http.server 8765 --directory docs
```

Open `http://127.0.0.1:8765/`. GitHub Pages serves this same `docs/` folder. Optional AI coaching in the lab stays off until you point the browser at a base URL. The key, if you set one, stays in that tab's session storage.

The Results page reads `docs/data/free_ai/summary.json`. Until a real run is copied there, it shows **No results yet - run pending**. `#results?fixture=sample` loads a layout fixture that is labeled as a fixture and is not the public file.

## Run the experiment on a local machine

Python 3.10 or newer. No third-party packages. Ollama's OpenAI-compatible API is `http://localhost:11434/v1`.

Spot-check `benchmarks/heldout_v1/review.md` first. If you change a label, run `python experiments/freeze_heldout.py` and commit the manifest.

```bash
python experiments/run.py --dry-run --models gemma4:26b-a4b-it-qat,gemma4:12b,qwen3.5:9b,llama3.1:8b --suite all
python experiments/run.py --base-url http://localhost:11434/v1 --models gemma4:26b-a4b-it-qat,gemma4:12b,qwen3.5:9b,llama3.1:8b --suite all
python experiments/publish_docs.py results/<run_id>
```

A full run is **196 calls per model** and **784 calls** for those four models. The baseline and the ensemble add none. See `experiments/README.md` for suites, `--limit`, resume, and a rough runtime.

Any other OpenAI-compatible free endpoint works with `--base-url` and `--api-key-env`. The key is read from the environment and is not stored in the results.

## Tests

```bash
python -m unittest discover -s tests -t . -v
node tests/test_practice_check.js
node tests/test_rubric_engine.js
node tests/test_lab_ux.js
```

`-t .` matters: it loads `tests` as a package so archived modules stay importable. The active GitHub Actions workflow is `.github/workflows/tests.yml`. Workflows that downloaded a CPU model are in `archive/workflows/` and do not run.

## What this study will not claim

A valid JSON object is not a correct explanation. Scripted mastery in the simulated loop means the authored student was allowed to advance after safe instruction. It is not evidence that a person learned. Instructor oversight stays in the design.
