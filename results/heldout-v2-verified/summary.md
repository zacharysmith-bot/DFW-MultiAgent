# Verified transfer questions (heldout_v2)

Run on ZacharyPC, 14 December 2026, 6:48–6:57 AM ET, at commit `1356ecc`. Each condition exited 0. stderr was empty. No call recorded an error.

Stage: `transfer_questions_verified`. The model writes a question and an answer. A second call sees only the question and solves it. One repair is allowed. A question that still fails is escalated and is not shown to a student.

This hand-check is the assistant's, not an instructor review. Primary good counts are 3, 6, and 8 of 12.

| Model | First try | After repair | Escalated | Calls | Mean latency | Good | False accepts |
|---|---:|---:|---:|---:|---:|---:|---:|
| llama3.1-8b | 1 | 4 | 7 | 52 | 2412.6 ms (2.41 s) | 3 | 2 (wacc-beta, wacc-coupon) |
| qwen3.5-9b-off | 6 | 3 | 3 | 41 | 2635.1 ms (2.64 s) | 6 | 3 (dcf-compound, wacc-coupon, var-max) |
| gemma4-12b-off | 8 | 0 | 4 | 37 | 2638.6 ms (2.64 s) | 8 | 0 |

qwen `dcf-subtract` and `wacc-tax` are in the 6 good questions and each has a minor hint. A strict reading counts them as flawed: 4 good and 5 false accepts.

Good questions that were escalated: llama 2 of 7, qwen 3 of 3, gemma 4 of 4. The comparison misses yes/no and other word answers, it compares only the last number, and the blind solver is sometimes wrong when the writer was right. A bad question reaches a student only when the writer and the solver share an error. That happened 5 times, all on llama or qwen.

Question writing, good of 12: free-form with checker v2, 3 / 6 / 7. Computed-key usable questions, 2 / 0 / 1. Verified hand-check, 3 / 6 / 8.

The item-by-item notes are in `handcheck.md`. Each condition folder holds `raw.jsonl`, `review.csv`, `review.md`, and `summary.json`. The runner's extra `raw.jsonl` matched the condition file byte for byte and is not stored twice.
