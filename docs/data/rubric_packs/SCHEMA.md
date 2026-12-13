# Rubric Pack schema 1.0

A Rubric Pack is a JSON document that describes one rubric-based task. The browser engine in `docs/rubric_engine.js` scores any pack that validates. Adding a domain does not require a code change.

`schema.json` is the structural JSON Schema. The lab also runs `RubricEngine.validatePack`, which checks pattern compilation, distinct prompts and exemplars, and revision nudges that repeat the strong exemplar.

## Pack

| Field | Required | Meaning |
| --- | --- | --- |
| `schema_version` | yes | Always `"1.0"`. |
| `id` | yes | Lowercase slug, 2–64 characters, letters, digits, and hyphens. |
| `title`, `domain`, `version`, `description` | yes | Catalog text. `domain` is a free label such as `finance`. |
| `initial_prompt` | yes | The original scenario. |
| `transfer_prompt` | yes | A new scenario that uses the same criteria. It must not be a copy of the original prompt. |
| `criteria` | yes | 1–12 criteria, in priority order. Ties go to the earlier criterion. |
| `exemplars` | yes | Full anchor responses at `"0"` (weak), `"2"` (partial), and `"4"` (strong). Used for optional model calibration and as the revealable strong answer after a cleared submission. |
| `legacy` | no | Optional map used only to keep the original three practice checks comparable. New packs omit it. |

## Criterion

| Field | Meaning |
| --- | --- |
| `id`, `name`, `description` | Stable id (`specific_user`) and student-facing text. |
| `levels` | Descriptors for scores `"0"`, `"2"`, and `"4"` only. |
| `required_signals` | Observable evidence. All of them must match for a score of 4. Some, but not all, produce a score of 2. None produce a score of 0. |
| `anti_patterns` | Traps. `invalidates` is a signal id, or `*` to force the criterion to 0. |
| `worked_micro_example` | Short example from a **different** situation, shown at score 0. |
| `guiding_question` | One narrow question, shown with the micro-example at score 0. Must end with `?`. |
| `revision_nudge` | Score 2 coaching. It must not repeat the strong exemplar. |
| `fallback_feedback` | Deterministic coaching used when optional AI is off-policy: the model was unreachable or its JSON failed Tier 3. |

## Signals

`kind` is one of:

- `keyword` — case-insensitive literal alternatives separated by `|`. Word boundaries are applied when a token starts and ends with a letter, digit, or underscore. `shifts.xlsx` stays a literal filename.
- `regex` — a JavaScript regular expression. Negation is applied by the engine, so write the positive pattern only.
- `unit` — unit names separated by `|` (`%`, `percent`, `basis points`). A match requires a number beside the unit.

`transfer_pattern` replaces `pattern` only on the transfer scenario. Omit it when the same words count in both scenarios.

The engine ignores a match that the same clause negates (`not`, `never`, `does not`, and similar), including across `but` / `however`. Phrases such as `no more than` are limits, not negations.

## Scores and mastery

- **0** — no usable signal, or a `*` anti-pattern fired.
- **2** — at least one required signal matched, but not every signal.
- **4** — every required signal matched and no anti-pattern fired.

The practice page shows evidence for every criterion and coaches only the highest-leverage gap: lowest score, then fewest matches, then earlier in `criteria`. Score 0 reveals the micro-example and narrow question. Score 2 reveals the revision nudge and not the exemplar. Score 4 on every criterion opens the transfer prompt and allows the strong exemplar to be revealed. A criterion is marked mastered only after a transfer score of 4. That flag stays until Reset.

Shipped packs live in this folder. `index.json` is the manifest the page fetches.
