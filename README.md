# DFW Multi-Agent Learning Intervention System

**This is a real LLM-orchestrated Python workflow, not a scripted feedback dashboard.** It implements six distinct LLM roles with structured handoffs: assessment, diagnosis, instructional design, reassessment authoring, independent response evaluation, and cohort-level course improvement. A Python orchestrator validates outputs, controls transitions, persists events to SQLite, and requires instructor review. There is no fabricated model-output fallback.

## What is included
- Actual Checkpoint 1 assignment instructions and rubric (`assignment/`)
- 20 **synthetic** student submission folders, each containing `spec.json`, `README.md`, and `ai_log.jsonl`
- `dfw_agents/core.py`: model adapter, evidence-aware agents, orchestration, SQLite event log
- `cli.py`: run assessment/intervention, submit reassessment answers, inspect history, aggregate cohort
- Unit tests with a **clearly labeled fake model** to test orchestration without calling a provider
- GitHub Actions workflow that runs tests in the cloud without exposing student data

## Run genuine AI locally at no inference API cost
1. Install [Ollama](https://ollama.com/) on your machine and start it.
2. Download a suitable instruction model, e.g. `ollama pull llama3.1:8b`. Requires adequate local RAM and compute; model quality and JSON compliance vary.
3. From this project directory, run:

```bash
export DFW_LLM_ENDPOINT=http://localhost:11434/v1/chat/completions
export DFW_LLM_MODEL=llama3.1:8b
python cli.py start --student S01
```

4. Copy the `session` identifier from the output, then submit an independently written answer to the generated reassessment question:

```bash
python cli.py respond --student S01 --session YOUR_SESSION_ID --answer "My response to the new scenario..."
python cli.py history --student S01
python cli.py cohort
```

Windows PowerShell uses `$env:DFW_LLM_ENDPOINT="http://localhost:11434/v1/chat/completions"` and `$env:DFW_LLM_MODEL="llama3.1:8b"` instead of `export`.

## Use a cloud AI provider
Set `DFW_LLM_ENDPOINT` to an OpenAI-compatible `/chat/completions` endpoint, `DFW_LLM_MODEL` to its model ID, and `DFW_LLM_API_KEY` to its secret. **No particular cloud provider is assumed free**. The provider must support JSON-object response format; some endpoints may require an adapter change. Run the CLI in an authenticated private service or on a secured runner. Do not expose secrets or student data in GitHub Pages or public repositories.

## Why this is agentic
Each role receives the previous agent's structured output and generates new decisions: the diagnostic agent chooses a priority and probe; the instructional agent selects a strategy and develops new content; the author creates an unseen transfer item; the evaluator independently grades the student's actual response; and the cohort agent proposes course changes. The orchestrator enforces rubric score validity, stores every stage, and blocks reassessment until a question exists.

## Honest limits
- The unit tests use a **fake model**, not a live inference call. Live AI requires an accessible model endpoint. No claims of measured learning gains are made.
- The assessment agent's evidence and scores still need validation against human ratings. Prompted JSON is not guaranteed to be reliable, and the evaluator may make errors.
- One transfer item cannot establish durable mastery. The review queue is mandatory, and a production system should add multiple equivalent items and calibration.
- This is a **CLI prototype**, not a real-time student web app or a fully deployed cloud service. GitHub Actions can run tests, but cannot host an always-on model. A secure API and approved data store are necessary for real students.
- Do not commit real student data or SQLite state. Use only fictional data until privacy and institutional controls are approved.
