# Free-AI experiment

Stdlib only. Python 3.10 or newer. No pip packages.

The runner talks to any OpenAI-compatible `/v1/chat/completions` endpoint. On the lab machine that is Ollama:

```bash
python experiments/run.py --base-url http://localhost:11434/v1 --models gemma4:26b-a4b-it-qat,gemma4:12b,qwen3.5:9b,llama3.1:8b --suite all
```

Temperature is fixed at 0. The default seed is 7. Timeouts, retries, and `--resume` are built in. Raw replies land in `results/<run_id>/raw.jsonl` with latency. `summary.json` and `summary.md` are written beside them.

## Call count

A full four-model run, no `--limit`:

| Job | Calls per model |
| --- | ---: |
| Rubric scoring | 40 |
| Feedback selection | 40 |
| Explanation verification | 60 |
| Simulated loop | 56 |
| **Total** | **196** |

Four models: **784** model calls. The deterministic baseline makes **0** calls. The ensemble reuses the verification replies and adds **0** calls. Judges are the first three names in `--models`. "Correct" is accepted only when at least two of them say correct and none say incorrect.

`--suite scoring,verification` and `--limit 5` cut that down. `--dry-run` prints the plan for the flags you pass.

Rough wall time on a 16 GB GPU, one model at a time, short JSON replies: about 15–40 minutes for an 8B model, 30–70 minutes for a 9B–12B model, and about 1–2 hours for `gemma4:26b-a4b-it-qat`. A full sequential run of the four models is on the order of 2–4 hours. These are planning figures, not measurements.

## After the run

```bash
python experiments/publish_docs.py results/<run_id>
```

That copies `summary.json` and `summary.md` into `docs/data/free_ai/`. The site renders that file. It will not publish a fixture.

## Other flags

- `--api-key-env OPENAI_API_KEY` sends `Authorization: Bearer` from the environment. The key is not written into the results.
- `--no-json-mode` omits `response_format`.
- `--timeout` defaults to 120 seconds. `--retries` defaults to 2, plus one JSON repair call when the body is not an object.
