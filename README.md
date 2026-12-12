# DFW No-API Multi-Agent Pilot

This is a **drop-in repository replacement** for the existing DFW-MultiAgent GitHub project. It keeps the same `dfw_agents/core.py`, `cli.py`, `assignment/`, `submissions/`, and `tests/` layout, and adds `.github/workflows/run-local-model.yml`.

## What changes
- No Gemini, API keys, secrets, Azure, Ollama, or external inference endpoint.
- GitHub Actions installs Transformers and downloads the **public Qwen2.5-0.5B-Instruct model** directly into its runner, then executes real inference for four sequential agents.
- The model is downloaded each new run; first startup can be slow. CPU inference on a 0.5B model can be slow and quality may be limited.
- SQLite stores a full event trace during execution; GitHub runner storage is temporary. The workflow exports only the student-facing JSON for the initial assessment, intervention, and reassessment question.

## Install in the EXISTING GitHub repository
1. Extract this ZIP.
2. In your existing `DFW-MultiAgent` repository, **replace** `dfw_agents/core.py` and `cli.py`; upload `requirements.txt`, the new `.github/workflows/run-local-model.yml`, and the provided `tests/`, `assignment/`, and `submissions/` as needed. The package includes all 20 fictional student folders and can be uploaded as a complete repository if simpler.
3. Go to **Actions → DFW AI - No API Key → Run workflow** and select `S01`.
4. When the job completes, download the `dfw-feedback-S01` artifact and open `agent_results.json`.
5. Do not use the old `Run DFW AI Agents` Gemini workflow; it still expects an API key. You may remove that workflow to prevent confusion.

## Local usage
```bash
python -m pip install -r requirements.txt
python cli.py start --student S01 > result.json
```
Use the `session` from the JSON for a later local reassessment:
```bash
python cli.py respond --student S01 --session SESSION_ID --answer "My answer to the new question"
```

## Validation and limitations
- Automated unit tests use a **mock** model to verify orchestration. They do not test the downloaded model's grading quality.
- This package has **not been tested end-to-end with a live downloaded model** in this environment. The first GitHub Actions run is the integration test. If the model returns invalid JSON, the job fails visibly rather than inventing feedback.
- A small CPU model may be unreliable for rubric reasoning. Do not use its scores for actual grading without calibration and human review.
- The workflow tests a **single student** and generates a reassessment question. To evaluate an answer, run `respond` in a persistent environment; GitHub Actions does not retain SQLite state between runs.
- All data is synthetic. Never upload actual student records to a public repository.
