# Free-AI experiment

Stdlib only. Python 3.10 or newer. No pip packages.

The question is whether a free local model can score a rubric with verbatim evidence, choose an approved concept, and verify an explanation without accepting a wrong one. The primary metric is the false-accept rate on incorrect explanations, next to abstention. Temperature defaults to 0. Seed defaults to 7. Prompt version `v3` is stored on every row.

Labels in `benchmarks/heldout_v1/` are **approved** by Zachary Smith on 2026-12-13. A run against that set is an official run: the summary does not carry the draft warning. Do not edit those JSON files. `publish_docs.py` copies a finished `summary.json` only, and it refuses a summary that omits conditions, truncation, abstention, or the false-accept rate.

## What a condition is

A condition is one named way of calling one model. Thinking-off and thinking-on are different conditions, so a model that only works with reasoning disabled is not averaged with a run that spent the context window on a trace.

`experiments/recommended-16gb.json` is the matrix for a 16 GB RTX 5070 Ti and 32 GB of RAM. Every condition uses Ollama's native `POST /api/chat` (`--api ollama`). That is the route that honors `options.num_ctx` and `think`. The OpenAI-compatible `POST /v1/chat/completions` route ignores `num_ctx`. A smoke run on the default 4096-token context returned `finish_reason=length`, empty `content`, and a long `reasoning` field for gemma4:12b, qwen3.5:9b, and gemma4:26b-a4b-it-qat. `max_tokens` alone did not fix it. `reasoning_effort: "none"` on that same `/v1` route did return content, in about 3–4 seconds for qwen3.5:9b, where the thinking default took about 30 seconds and still came back empty. Those times are from that probe, not from a full benchmark.

| Condition | Model | Thinking | num_ctx | max_tokens | Why |
| --- | --- | --- | --- | --- | --- |
| `llama3.1-8b` | `llama3.1:8b` | unset | 8192 | 1024 | Non-thinking control. Fits easily. |
| `qwen3.5-9b-off` | `qwen3.5:9b` | off | 8192 | 1024 | Same model with `think: false`. |
| `gemma4-12b-off` | `gemma4:12b` | off | 8192 | 1024 | Fits at 16k–32k. |
| `gemma4-26b-off` | `gemma4:26b-a4b-it-qat` | off | 8192 | 1024 | MoE QAT. Spills about 15% to CPU. |
| `qwen3.5-9b-on` | `qwen3.5:9b` | on | 32768 | 8192 | Enough context to finish a trace and still emit JSON. |
| `gemma4-12b-on` | `gemma4:12b` | on | 32768 | 8192 | Same idea. |
| `gemma4-26b-on` | `gemma4:26b-a4b-it-qat` | on | 16384 | 8192 | 32k on top of the CPU spill is a poor default. |

Structured JSON schema is on for every row (`format` on the native route, `response_format.type=json_schema` on `/v1`). The repair call remains if the body is still not an object. A probe that turned reasoning off, or that sent a JSON schema alone, moved **0 of 18** feedback items to valid. Those switches stop format and truncation failures from looking like a grading failure. They did not fix feedback. The feedback failures were the checker. See below.

If a completion comes back empty, and the call did not already force thinking off, the runner retries that item once with thinking off and records `truncated` plus `truncation_recovered`. Thinking-off conditions do not retry, because that would be the same call. An unrecovered truncation is not counted as invalid JSON.

Other free models that fit this card, if you want a wider matrix. Add them as extra conditions. Do not treat this list as a ranking:

- `qwen2.5:14b-instruct` — non-thinking, strong at following a JSON shape. Q4 is about 9 GB. `num_ctx` 8192 is comfortable.
- `phi4:14b` — about 10 GB at Q4. Prefer `num_ctx` 8192.
- `gemma3:12b` — an alternate 12B if a gemma4 build misbehaves.

```bash
ollama pull qwen2.5:14b-instruct
ollama pull phi4:14b
```

## Commands

From the repository root. The first block is the recommended trial. It measures false accepts because the sample includes incorrect explanations. The first five rows of the file are all correct, which is why a prefix of five cannot.

Thinking-off only, 4 conditions × 18 calls = **72** calls:

```bash
python experiments/run.py --dry-run --config experiments/recommended-16gb.json --conditions llama3.1-8b,qwen3.5-9b-off,gemma4-12b-off,gemma4-26b-off --suite scoring,feedback,verification --limit 6
python experiments/run.py --base-url http://localhost:11434/v1 --config experiments/recommended-16gb.json --conditions llama3.1-8b,qwen3.5-9b-off,gemma4-12b-off,gemma4-26b-off --suite scoring,feedback,verification --limit 6
```

Thinking-on, same six-item sample, 3 × 18 = **54** calls. Timeouts in the config are 600–900 seconds. A truncated thinking-on call is retried once with thinking off, and that extra call is not in the 54.

```bash
python experiments/run.py --base-url http://localhost:11434/v1 --config experiments/recommended-16gb.json --conditions qwen3.5-9b-on,gemma4-12b-on,gemma4-26b-on --suite scoring,feedback,verification --limit 6
```

All seven conditions, no `--limit`, scoring, feedback, verification, and the simulated loop: **1,372** calls (7 × 196). Ensemble judges are the first three conditions (`llama3.1-8b`, `qwen3.5-9b-off`, `gemma4-12b-off`) and add 0 calls. "Correct" is accepted only when at least two say correct and none say incorrect.

```bash
python experiments/run.py --dry-run --config experiments/recommended-16gb.json --suite all
python experiments/run.py --base-url http://localhost:11434/v1 --config experiments/recommended-16gb.json --suite all
```

Self-consistency is a separate verification condition, because the primary metric is false accepts. At temperature 0 the samples can be identical, so this one uses 0.2. Unanimous means every sample must agree, otherwise the decision abstains. Full verification is 60 × 3 = **180** calls. `--limit 6` is 18.

```bash
python experiments/run.py --base-url http://localhost:11434/v1 --models qwen3.5:9b --condition qwen3.5-9b-off-k3 --api ollama --thinking off --num-ctx 8192 --max-tokens 1024 --structured --temperature 0.2 --samples 3 --consistency unanimous --suite verification --limit 6
```

Held-out v2 stages only, one of the three Run 1 conditions, resuming into `results/heldout-v2-llama`. This does not rerun scoring or explanation verification. On Windows, use the PowerShell line in `docs/heldout_v2-design.md`.

```bash
python experiments/run.py --stages transfer_questions,adaptation,oversight,feedback_quality --config experiments/recommended-16gb.json --conditions llama3.1-8b --base-url http://localhost:11434 --resume --run-id heldout-v2-llama --out results/heldout-v2-llama
```

`--resume` continues a run id. `--api-key-env` reads a bearer token for a non-Ollama endpoint and does not write it into the results. Use `--api openai` for that endpoint. If you also set `--num-ctx` there, the runner warns that the compatible route ignores it.

## Call count

One condition, samples = 1, no limit:

| Job | Calls |
| --- | ---: |
| Rubric scoring | 40 |
| Feedback selection | 40 |
| Explanation verification | 60 |
| Simulated loop | 56 |
| **Total** | **196** |

| Run | Calls |
| --- | ---: |
| Thinking-off trial (`--limit 6`, four conditions, no loop) | 72 |
| Thinking-on trial (`--limit 6`, three conditions, no loop) | 54 |
| Both trials | 126 |
| Full seven-condition run, all jobs | 1372 |
| Baseline | 0 |
| Ensemble | 0 |
| Verification, 3 samples, one model, no limit | 180 |

`--dry-run` prints the plan for the flags you pass, including the stratified item counts.

## Checks, and what the smoke audit showed

The smoke run (commit `43c04c4`, `--limit 5`, draft labels) made the models look worse than the checks justified. The counts below are from replaying those patterns. They are not a new model run. The fixture is `tests/fixtures/smoke_audit_patterns.json`.

**Scoring quotes.** All 55 invalid quotes were empty strings on criteria scored 0. No nonempty quote failed an exact substring check. The prompt never said what to put in `evidence_quote` when the element is absent, so the model left it blank and the metric counted that as a bad quote. Prompt `v2` says: level 0 uses `""`, and that is valid only at level 0. Levels 2 and 4 still require a nonempty verbatim span. On those 55 rows the old rule marked 0/55 valid and the new rule marks 55/55 as absent evidence. `quote_validity_level_gt0` does not include them. A fabricated nonempty quote is still invalid. Wrong levels against the draft gold are real model disagreements and still count in agreement and kappa.

**Feedback paraphrases.** 16 rows were `evidence_not_referenced`. In every case `evidence_quote` was an exact substring of the student text and the message paraphrased instead of pasting it. Folding case, whitespace, and quote characters rescued 0 of the 16. The old sentence "the message must include evidence_quote exactly" was ambiguous. The checker now validates the quote field against the student text and, when the message does not already contain that span, the delivered text is prefixed with `You wrote "…"`. All 16 of that pattern are accepted and the quote is inserted. A quote that is not in the student text, including after that folding, is still `evidence_not_in_response` and the fallback is what a student would see.

**Invented requirements.** The old rule flagged any non-question-unaware sentence with "must", "need to", or "have to" once two content words were missing from the criterion, the concept, the student, and the quote. That flagged a faithful restatement, "you need to state a specific condition and explain what you would change if that condition failed", because of words such as specific, explain, and identified. It also flagged the question "what condition would need to change". Questions are no longer obligations, and those generic teaching words are not treated as a new domain requirement. "You must also cite the Sharpe ratio and Sortino ratio" is still rejected. So is "You have to include a Monte Carlo simulation and a binomial lattice."

**False accusations.** llama3.1:8b twice chose concept `no_guarantee` and wrote that "I recommend the equity index fund" or "I do not recommend the equity index fund" implied a guarantee. The old checker accepted that when the quote was pasted into the message, because "guarantee" is in the approved concept text and the sentence is not a "must" sentence. Both of those rows are now rejected (`unsupported_attribution`). Selecting `no_guarantee` at all is rejected for those students (`concept_not_evidenced`) unless the student wrote a guarantee or "no risk". The same gate covers concepts about everyone, no limit, "figure it out", and refusing to open the file. Repeating only an approved sentence is still allowed when the student actually wrote the thing the concept is about. A merely suboptimal concept that does not accuse the student is not auto-detected. Wrong rubric levels are not auto-corrected.

Normalization of Unicode, quote characters, case, whitespace, and punctuation is used only to find a real span in the student text. The delivered quote is that span, not the model's spelling of it. The match kind is stored (`exact`, `normalized`, `absent`, `missing`).

Every raw reply, including reasoning text, is in `results/<run_id>/raw.jsonl`. `audit.csv` and `audit.md` list rejected feedback, quotes that were not an exact span, and rows where the harness inserted the quote. Those files are not copied to `docs/`.

## After the run

```bash
python experiments/publish_docs.py results/<run_id>
```

That copies `summary.json` and `summary.md` into `docs/data/free_ai/`. The site renders conditions, truncation, abstention, and the false-accept rate from that file. It will not publish a fixture, and it will not publish a summary that drops those fields.
