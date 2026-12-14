# Full loop (heldout_v2)

Three conditions, 2026-12-13, 11:08–11:19 PM ET, on ZacharyPC. Each process exited 0 and stderr was empty. Calls recorded: llama3.1-8b 92, qwen3.5-9b-off 96, gemma4-12b-off 84. The runner stored no per-call latency and no per-call error field. The wall clock for all three, one after another, is about 11 minutes. That is not a per-call time.

Held-out v2 labels were approved by Adaptive Learning Engine (assistant), delegated by Zachary Smith. Zachary Smith did not personally review those labels. The 12 feedback helpfulness ratings are still blank.

## Transfer questions

Primary metric: checker v2 (fixed after an assistant hand-check, Dec 13). Each question is graded on the numbers it states. The fix was made after seeing these outputs. It was checked against the assistant hand-check, not an instructor review.

| Model | Passed, checker v2 |
| --- | ---: |
| llama3.1-8b | 3 of 12 |
| qwen3.5-9b-off | 6 of 12 |
| gemma4-12b-off | 7 of 12 |

On the hand-check, the fixed checker accepted all 16 questions the hand-check treats as sound (14 strict failures plus 2 original passes) and rejected all 20 real-error questions. False accepts 0. False rejects 0.

Every model still passed these checks on all 12 questions: no absolute wording, no course or syllabus context, no bare rate question, and not a copy of the source sentence.

Footnote. The original checker required the gold item's numbers and field names. Those counts are llama3.1-8b 1 of 12, qwen3.5-9b-off 0 of 12, and gemma4-12b-off 1 of 12. Only dcf-subtract passed, for llama and gemma.

## Assistant hand-check of the 34 failures

Not instructor-approved. A strictness case is an answerable, on-concept question whose key is right for its own numbers, failed only because the numbers differ from the gold item or the key fields differ. A real error is wrong math for the question's own numbers, a missing input, an off-concept question, or an ambiguous question.

| Model | Real model error | Checker strictness |
| --- | ---: | ---: |
| llama3.1-8b | 9 of 11 failures | 2 of 11 failures |
| qwen3.5-9b-off | 6 of 12 failures | 6 of 12 failures |
| gemma4-12b-off | 5 of 11 failures | 6 of 11 failures |

Across the 34 failures: 20 real model errors and 14 checker-strictness cases. Two questions passed the checker, so 34 of 36 failed. Detail is in `transfer-handcheck.md`.

## Simulated students

Twenty students. Sixteen start short of mastery. The next answer follows a fixed pattern matcher, not a second model.

| | llama3.1-8b | qwen3.5-9b-off | gemma4-12b-off |
| --- | ---: | ---: | ---: |
| Reached mastery | 11 of 20 | 9 of 20 | 13 of 20 |
| First comment stated the idea | 7 of 16 | 5 of 16 | 9 of 16 |
| Escalations | 9 | 11 | 7 |
| Warranted | 9 | 11 | 7 |
| Missed | 0 | 0 | 0 |
| Precision | 1.0 | 1.0 | 1.0 |
| Instructor items per student | 0.45 | 0.55 | 0.35 |

Precision of 1.0 is partly built into the rule: an escalation is warranted exactly when the scripted student is still wrong after three attempts. Mastery here is not real learning.
