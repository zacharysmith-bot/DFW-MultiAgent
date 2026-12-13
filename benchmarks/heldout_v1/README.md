# Held-out v1

Fresh instructor-authored labels for the free-AI study. Status: **draft - pending instructor spot-check**.

This is not the 75-explanation file. That file was reused while versions 4.6–4.8 were built and now lives in `benchmarks/regression/`.

| File | Contents |
| --- | --- |
| `responses.json` | 40 synthetic responses across four rubric packs, with a gold level per criterion |
| `explanations.json` | 60 explanations (20 correct, 20 incorrect, 20 ambiguous) on DCF, WACC, VaR, and externalities |
| `loop_students.json` | 16 scripted students (weak, partial, strong, stuck). The model does not write these responses |
| `concept_bank.json` | Approved concepts the feedback job is allowed to use |
| `packs/dcf-valuation.json` | Discounted-cash-flow pack used only by this benchmark |
| `review.csv`, `review.md` | Compact sheet for a human pass |
| `MANIFEST.json` | SHA-256 lock. `tests/test_heldout_freeze.py` fails if the JSON changes |

## What to spot-check before a real run

1. Explanation labels, especially negation, a quoted misconception the student does not clearly endorse, a numeric claim, and a discipline qualifier ("in this course", "under CAPM", "in the Coase setting").
2. Response gold levels against the rubric anchors. `dc-07` misreads the clinic receipt as an outflow and is marked 0 on purpose.
3. Loop texts are a different wording from the 40 scoring responses.
4. The `why` column is the drafter's note, not evidence.

Editing `review.csv` does not change what the runner scores. Change `responses.json` or `explanations.json`, then run:

```bash
python experiments/freeze_heldout.py
```

Commit the new manifest with the label edit. Do not treat an unfrozen edit as the official set.
