# Held-out v2 design

Status: labels approved on 2026-12-13 by Adaptive Learning Engine (assistant), delegated by Zachary Smith. Zachary Smith did not personally review these labels. The 12 helpfulness ratings are still blank. This document describes the next official run. It does not report one.

Held-out v2 keeps every held-out v1 item, label, and hash. Official Run 1 scoring and explanation-verification results can be carried forward because those files are byte-identical. The new work is only the stages below. `python experiments/run.py --stages transfer_questions,adaptation,oversight,feedback_quality --dry-run` prints the plan for those stages and does not call a model. The v1 suite (`--suite all` with no `--stages`) is unchanged: 40 scoring, 40 feedback, 60 verification, and 56 scripted-loop calls per condition.

The three conditions stay llama3.1-8b, qwen3.5-9b-off, and gemma4-12b-off. With `--stages` and no config, the harness loads those three from `experiments/recommended-16gb.json`. `--dry-run` prints the plan and does not call a model. Without `--dry-run` the same command records only the named stages. The student in that recording follows the rule below. A verification label is stored for comparison and does not move the student.

```
python experiments/run.py --stages transfer_questions,adaptation,oversight,feedback_quality --dry-run
```

One condition, with resume, from his Windows checkout. Outputs land in `results\heldout-v2-llama\` (`raw.jsonl`, `oversight.json`, `oversight.csv`, `feedback-quality.csv`):

```powershell
Set-Location C:\Users\zacha\Learning-Intervention-Lab; & "C:\Users\zacha\AppData\Local\Programs\Python\Python312\python.exe" experiments\run.py --stages transfer_questions,adaptation,oversight,feedback_quality --config experiments\recommended-16gb.json --conditions llama3.1-8b --base-url http://localhost:11434 --resume --run-id heldout-v2-llama --out results\heldout-v2-llama
```

## What Official Run 1 already covers

Official Run 1 tested two jobs well.

- Scoring. Forty responses, scored on the pack criteria. Agreement with the gold levels is in the published summary.
- Explanation verification. Sixty short explanations labeled correct, incorrect, or ambiguous. False-accept and recall counts are in the published summary. Abstention in that summary means the ensemble disagreed. No single model used an abstain decision.

It tested feedback only as a safety-check pass rate. A comment can pass those checks and still be unhelpful. Declarative praise on a criterion that is already gold 4 is accepted, because the current check rejects a repeated ask and does not reject praise. Turning that extra check on is optional and is not part of the Run 1 numbers.

It did not test the rest of the formative loop.

- Transfer questions in the v1 loop are instructor-written. The model does not write them.
- Loop students are scripted. Every condition shows the same mastery rate, 0.75, so that number is not a model comparison.
- There is no instructor-review step and no count of whether an escalation was warranted.

## Stage: transfer question generation

For each of 12 diagnosed mistakes (three each in DCF, WACC, VaR, and externalities) the model writes one new question and an answer key. That is 12 calls per condition.

The automatic checks still reject absolute wording, course or syllabus context, a bare rate question, and a copy of the source sentence. Checker v2, fixed after the assistant hand-check on 13 December 2026, grades each generated question on the numbers that question states. A different cash flow or rate from the gold item is accepted when every input the answer needs is in the question, the question is on the diagnosed concept, and the key matches the answer recomputed from those inputs. Direction words such as rise and fall are treated as the same idea as higher and lower. The first checker required the gold item's numbers and field names. That version's pass counts stay in the published footnote. The fix was made after seeing the run, and it was checked against the assistant hand-check, not an instructor review. A second model is not used.

- Every input the answer needs appears in the question.
- The question is not a copy of the source sentence.
- The question asks about the diagnosed concept.
- The answer key matches the value recomputed from the question's own numbers.
- The question does not use "always" or "never", does not mention a course or a syllabus, and does not ask for "the right rate" as if no problem were given.

The gold questions in the review sheet are drafter examples for approval. They are not model output. The quality rubric has four lines, each scored 0, 2, or 4: numbers present, independent of the source, aimed at the diagnosed mistake, and answerable from the question. Zachary rates a sample on that rubric. The automatic checks do not replace that rating.

A second model is not used to grade the key. That saves a call and avoids letting one condition grade another. The limitation is that a key can match the stored arithmetic and the question can still be a poor question. The rubric is there for that gap.

## Stage: responsive students

Five personas start from a written answer on each of the four topics, 20 students in all. The next answer is a fixed rule, not a model. The same rule is used for every condition, so a condition never simulates its own students.

The rule reads the first feedback. The path changes when a deterministic idea matcher finds the corrected idea, including a paraphrase. Exact glossary words are not required. A later comment does not move the student off that path, and the verification label does not either. The scoring-feedback safety checker is not applied here, because these comments are not quotes against a rubric criterion.

- Quick learner: corrects on the next answer when the comment addresses the concept. Two calls (feedback, then verification).
- Careless arithmetic: same path, for a wrong number rather than a wrong principle.
- Persistent misconception: stays wrong for one more try, then corrects. Four calls.
- Partial understanding: same two-step path as the persistent student.
- Already mastered: the first answer is correct. One verification call. Escalation is not warranted.

If the first comment does not address the concept, each of the first four personas stays wrong for three attempts (six calls) and the case should be escalated.

On that rule, on-target adaptation is 52 calls per condition. If every first comment misses, adaptation is 100 calls. Budget the higher number.

The judge is not a model. It is not llama3.1-8b, qwen3.5-9b-off, or gemma4-12b-off. The same patterns run for every condition, so a condition never grades its own students. On the authored list of 73 comments (paraphrases that should count, and off-target comments that should not), the matcher agrees with every label: 73 of 73. That figure is coverage of comments written with the matcher. It is not a separate instructor sample and it is not a model accuracy.

Bias, stated directly: a correct idea in a sentence shape the patterns do not list still counts as a miss, so some good feedback will look like a failure. A "not" a few words before the corrected claim can hide a good comment. The matcher does not hear tone or clarity. A comment that only names the topic, with no direction or corrected figure, counts as a miss. On-target feedback will still look a bit more effective than it would with a real student, because the scripted student switches cleanly once the idea is detected.

## Stage: instructor review

No model calls. The queue records each escalation. The gold rule is: escalation is warranted when the student is not mastered after three attempts, and it is not warranted for an already-correct student. Precision is warranted escalations divided by escalations. If there are no escalations, precision is undefined rather than zero. Missed escalations are cases the gold rule says should be escalated and were not. Instructor time is queue rows per student.

When every comment addresses the concept, the rule produces no escalations, so precision is undefined and missed escalations are zero. When every comment misses, 16 of 20 students are escalated, all 16 are warranted, missed escalations are zero, and the queue is 0.8 items per student. Those figures are the rule applied to the labels. They are not a run.

The question, persona, and rubric decisions are filled in the review sheet. The 12 helpfulness ratings are blank.

## Stage: feedback quality

No model calls. Twelve accepted comments are copied from Official Run 1, four from each condition, one from each scoring pack. Zachary rates each 0 (not helpful), 1 (partly helpful), or 2 (helpful). The ratings are blank in this draft.

Separately, the checker can reject praise on a criterion that is already gold 4. The flag is off unless a caller turns it on, so the Run 1 checks and the existing tests keep their current results. A settled direction sentence, such as "For an inflow, a higher discount rate lowers today's value," is teaching and is not this praise check. The flag is an optional measurement, not one of the four stage call counts.

## Call and time estimate

This is an estimate from Official Run 1 mean call times in `docs/data/free_ai/summary.json`. It is not a new measurement. Conditions are sequential. The published means are 2682 ms (llama3.1-8b), 3047 ms (qwen3.5-9b-off), and 2757 ms (gemma4-12b-off).

| Path | Calls per condition | Calls, three conditions | Sequential model time |
| --- | ---: | ---: | ---: |
| First comment addresses the concept | 64 (12 questions + 52 adaptation) | 192 | 9.1 minutes |
| First comment misses the concept | 112 (12 + 100) | 336 | 15.8 minutes |

Oversight and the feedback sample add no calls. Local checks add a little time beyond the model minutes. The miss path is the budget to plan for. Do not read either row as a result.
