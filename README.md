# Learning Intervention Lab 3.0: Integrated Experiment Center

A **non-destructive add-on** for your existing `DFW-MultiAgent` GitHub repository and Learning Intervention Lab 2.0 Pages site. The release connects the existing Qwen V9 instructional-feedback experiment to a new read-only Experiment Center through a **two-stage, human-reviewed publishing workflow**.

## What it does

1. **Run AI experiment:** GitHub Actions runs `v9_feedback.py` on 3, 10, or 20 fictional cases, with Qwen inference or approved fallback-only mode.
2. **Review:** Download the generated artifact, including raw AI feedback, validation reasons, and machine-readable experiment metadata.
3. **Publish:** A separate manual GitHub Actions workflow publishes the reviewed synthetic output into `docs/data/` and maintains a history of published runs.
4. **Explore:** The static `docs/experiments.html` page loads the most recently approved results and shows competency-level acceptance, rejection reasons, and individual records.

**This does not make GitHub Pages a live AI service.** It displays the most recently *published* batch results. No real student data is permitted.

## Installation into the existing repository

Keep your current `dfw_agents/`, `v9_feedback.py`, `v8_cases.csv`, `requirements.txt`, submissions, tests, and Lab 2.0 dashboard. Add these files **at the exact paths shown**:

| File | Repository destination |
| --- | --- |
| `experiment_runner.py` | Root |
| `publish_experiment.py` | Root |
| `tests/test_experiment.py` | `tests/` |
| `.github/workflows/lab-experiment.yml` | `.github/workflows/` |
| `.github/workflows/lab-publish.yml` | `.github/workflows/` |
| `docs/experiments.html` | `docs/` |
| `docs/experiments.js` | `docs/` |
| `docs/lab3-link.js` | `docs/` |

The Experiment Center is a link in the main sidebar of `docs/index.html`. `docs/lab3-link.js` adds that sidebar link only when it is missing. The Experiment Center can also be opened directly at `experiments.html` relative to your published site.

## First run: generate results

1. In GitHub, open **Actions → Learning Lab - Run AI Experiment → Run workflow**.
2. Choose `cases=3`, `ai_enabled=true`.
3. Wait for the job to finish, then download artifact **learning-lab-experiment**.
4. Review `experiment.json`, `feedback.csv`, and `manifest.json`. Confirm that all records are synthetic, the feedback is appropriate for demonstration, and the validator has not silently accepted misleading content.
5. Copy the numeric **run ID** from the successful workflow run's URL. Do not publish if the experiment failed.

## Second run: approve and publish

1. Open **Actions → Learning Lab - Publish Approved Experiment → Run workflow**.
2. Enter the reviewed experiment's numeric `run_id`.
3. Enter the exact confirmation: `APPROVE SYNTHETIC`.
4. Run the workflow. It downloads that run's artifact, validates the synthetic schema, and commits the approved dataset to `docs/data/current_experiment.json` and a history file.
5. Refresh `experiments.html` after GitHub Pages deploys the new commit.

**Important:** GitHub Actions repository settings must permit the workflow's `GITHUB_TOKEN` to write repository contents. Branch protection may require an approved pull request instead of an automatic commit. If the publish step fails with a permission error, use the downloaded, reviewed JSON to create the files through a normal approved repository change. Do not disable branch protections merely to make the demonstration work.

## Outputs and provenance

- `experiment.json`: raw records and manifest, not automatically published.
- `manifest.json`: model, mode, dataset name and SHA-256, case count, run ID, time, and validation breakdown.
- `feedback.csv`: human-readable review export.
- `docs/data/current_experiment.json`: latest **manually approved** synthetic experiment.
- `docs/data/experiment_history.json`: recent published run metadata.
- `docs/data/experiments/<run_id>.json`: archived published result.

`approved_for_publication` means a maintainer approved **public display of synthetic results**, not that every AI response was pedagogically validated. All outputs remain instructor-review candidates.

## What has been tested

- Three automated Python tests: packaging, publication, and rejection of invalid/non-synthetic data.
- JavaScript syntax validation of the Experiment Center.
- **Not yet tested** end-to-end on your GitHub account or with live Qwen inference in this release. The first 3-case Actions run is the integration test.

## Limits

This is a research demonstration. Current synthetic cases repeat similar gaps, and the pattern-based validator is not a reliable measure of general AI accuracy. No real student data, private education records, or identifiable submissions should be committed to a public repository. This release does not offer live student logins, real-time feedback, or persistent private student records.

## Rubric packs and optional free AI

The practice view in `docs/index.html` is driven by [Rubric Packs](docs/data/rubric_packs/SCHEMA.md), not by hard-coded competencies. Shipped packs cover problem framing, README communication, AI use and verification, and an investment-memo pack from finance. Any other rubric works the same way: put a valid JSON file in `docs/data/rubric_packs/`, add it to `index.json`, or load it in the browser with the Rubric Pack Builder. No engine change is required.

The page itself stays static and costs nothing to host. Tier 1 scoring, the one-gap coaching loop, mastery on transfer, and CSV or text receipts all run in the browser. Optional AI coaching is off until someone opens **AI Evaluator (Free / Local)** and points this tab at a base URL. The API key, if any, stays in `sessionStorage` and is sent only to that URL.

### Local Ollama gateway

`tools/local_ollama_gateway.py` is an optional OpenAI-compatible proxy for a model you already run, such as Qwen2.5 or Llama 3.1. It adds browser CORS, a per-IP rate limit, and the same Tier 3 check the browser uses. Invalid model JSON is discarded.

```bash
pip install -r requirements-gateway.txt
ollama serve
ollama pull qwen2.5:7b
python tools/local_ollama_gateway.py
```

In the lab, set the base URL to `http://127.0.0.1:8787/v1` and the model to `qwen2.5:7b`. Leave the API key empty. The process binds to `127.0.0.1` by default. Use an SSH or Tailscale tunnel if the browser is on another machine, and pass `--host` only when you intend that. Do not commit API keys or student writing.

`Copy Free-AI Prompt` in the builder wraps a Canvas rubric in instructions you can paste into any free chat tool, then paste the JSON it returns back into the form.

## Next research phase

`tools/diverse_case_benchmark.py` scores all 20 statements in `data/diverse_synthetic_cases.json` with the problem-framing Rubric Pack and runs V9 in approved-instruction mode. It does not call a model and does not invent model feedback. Research & Methods shows that summary. Instructor rating mode stores accuracy, relevance, and actionability in the browser and exports a CSV. Do not read the deterministic scores, or the repeated 20-run acceptance ratios, as a model-acceptance rate or as evidence of learning. A secure student-facing pilot is still future work.
