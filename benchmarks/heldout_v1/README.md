# Held-out v1

Fresh instructor-authored labels for the free-AI study. Status: **approved** by Zachary Smith on 2026-12-13.

This is not the 75-explanation file. That file was reused while versions 4.6–4.8 were built and now lives in `benchmarks/regression/`.

| File | Contents |
| --- | --- |
| `responses.json` | 40 synthetic responses across four rubric packs, with a draft gold level per criterion |
| `explanations.json` | 60 explanations on DCF, WACC, VaR, and externalities. Most are correct or incorrect. About 15–20% are ambiguous |
| `loop_students.json` | 16 scripted students (weak, partial, strong, stuck). The model does not write these responses |
| `concept_bank.json` | Approved concepts the feedback job is allowed to use |
| `packs/dcf-valuation.json` | Discounted-cash-flow pack used only by this benchmark |
| `review.csv`, `review.md` | Compact sheet for a human pass |
| `MANIFEST.json` | SHA-256 lock. `tests/test_heldout_freeze.py` fails if the JSON changes |

The items are written as ordinary course work. Most explanations are clearly correct or clearly incorrect. Ambiguous items are underspecified answers, not puzzles. Most scoring answers are good-faith attempts. A few are short or off the prompt. `review.md` is numbered V1, S1, and so on, so the instructor can reply by number.

## What to spot-check before a real run

1. Explanation labels and the one-line rationale. For an ambiguous item, the rationale names the missing condition.
2. Response gold levels against the 0 / 2 / 4 descriptors in each pack. `dc-07` and `dc-10` misread the clinic receipt as an outflow.
3. Loop texts are a different wording from the 40 scoring responses.
4. The rationale is the drafter's note, not evidence. Zachary Smith approved the labels on 2026-12-13. The frozen manifest is the official set.

Editing `review.md` does not change what the runner scores. Change `responses.json` or `explanations.json`, then run:

```bash
python experiments/freeze_heldout.py
```

That command refreshes the hash manifest after an intentional edit. The current manifest records the approval. Do not treat an unfrozen edit as the official set.
