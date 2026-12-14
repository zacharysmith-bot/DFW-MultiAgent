# Hand-check: verified transfer questions (heldout-v2-verified)

Run on ZacharyPC, 14 December 2026, 06:48–06:57 AM ET. Repo at 1356ecc (PR #17). All three runs exited 0 and stderr was empty. No call recorded an error.

This hand-check is mine (the assistant), not an instructor review. For each accepted question I asked: is it coherent and well-posed with a real ask, does it test the item's target concept without trivially restating the source, and is the accepted answer correct? I recomputed every numeric answer in Python.

## Stage counts, from each condition's summary.json

| Model | Accepted first try | Accepted after repair | Escalated | Accepted total | Total calls | Mean latency |
|---|---:|---:|---:|---:|---:|---:|
| llama3.1-8b | 1 | 4 | 7 | 5 | 52 | 2412.6 ms |
| qwen3.5-9b-off | 6 | 3 | 3 | 9 | 41 | 2635.1 ms |
| gemma4-12b-off | 8 | 0 | 4 | 8 | 37 | 2638.6 ms |

The top-level runner JSON says `"calls": 12`. The per-condition total_calls in summary.json is the real call count (write, blind solve, judge, repair).

Split by item type (derived from the `status` and `model_judged` fields in raw.jsonl). Each model has 7 numeric items and 5 model-judged items.

| Model | Numeric: first / repair / escalated | Model-judged: first / repair / escalated |
|---|---|---|
| llama3.1-8b | 0 / 2 / 5 | 1 / 2 / 2 |
| qwen3.5-9b-off | 1 / 3 / 3 | 5 / 0 / 0 |
| gemma4-12b-off | 3 / 0 / 4 | 5 / 0 / 0 |

Wall time from the logs: llama 06:48:21–06:50:27 (about 2 min 6 s), qwen 06:51:57–06:53:46 (about 1 min 48 s), gemma 06:55:33–06:57:11 (about 1 min 38 s).

## Hand-check of accepted questions

| Model | Item | Status | My verdict | Reason |
|---|---|---|---|---|
| llama | wacc-beta | repair | **FALSE ACCEPT** | CAPM cost of equity is 3.5 + 1.5 x 4.2 = 9.8%, but the accepted answer is 14.35%. The writer and the blind solver both got it wrong and agreed. The direction (decrease) is right. |
| llama | wacc-coupon | repair | **FALSE ACCEPT** | With equal weights, WACC = 0.5 x 12 + 0.5 x 6 = 9.0%, but the accepted answer is 8.4%. The repair also dropped the original second ask ("Is the WACC equal to the coupon rate?"). |
| llama | var-max | first | good | Asks whether a 7 million loss can occur when the 99% VaR is 5 million. Answer "yes" is correct. |
| llama | ext-tax | repair | good | A tax of 4 against an external cost of 8 does not reach efficiency. "No" is correct. |
| llama | ext-benefit | repair | good | Drivers on the nearby highway save time without paying. This is a positive externality, so "Yes" is correct. |
| qwen | dcf-compound | repair | **FALSE ACCEPT** | 600 / 1.05^3 = 518.30. The accepted answer is 514.90 and the blind answer 514.71. Both are wrong but within 1% of each other. |
| qwen | dcf-subtract | repair | good, minor | 5000 / 1.06^5 = 3736.29, correct. The question describes the student's mistake ("subtract the interest rate..."), which hints at the misconception, but it still asks for the present value. |
| qwen | wacc-tax | first | good, minor | 8 x (1 - 0.35) = 5.2%, correct. The sentence "the effective cost to the company is reduced" hints at the direction of the tax effect. |
| qwen | wacc-coupon | repair | **FALSE ACCEPT** | 0.6 x 12 + 0.4 x 5 = 9.2%, but the accepted answer is 7.2% (the debt term was left out). The blind solver gave only "No" with no WACC value, and the numeric check compared the 8% coupon with 8%. |
| qwen | var-max | first | **FALSE ACCEPT (wording)** | The question calls the 99% VaR "an estimated maximum loss of $500,000". That states the misconception the item tests (VaR is the largest possible loss). The answer "Yes" is correct, but the premise is flawed. |
| qwen | var-cvar | first | good | It asks whether the claim that no tail loss can exceed CVaR is correct. "No" is correct. |
| qwen | ext-quantity | first | good | 500 loaves unregulated against 300 socially optimal, so "more" is correct. |
| qwen | ext-tax | first | good | A tax of 3 against an external cost of 8 does not match, so "no" is correct. |
| qwen | ext-benefit | first | good | Residents save on medical bills without paying the factory, so "yes" is correct. |
| gemma | dcf-subtract | first | good | 500 / 1.05 = 476.19, correct. |
| gemma | wacc-coupon | first | good | 0.6 x 12 + 0.4 x 6 = 9.6%, and it is not equal to the 8% coupon. Correct. |
| gemma | var-max | first | good | Asks whether a 750,000 loss contradicts a 500,000 VaR. "No" is correct. |
| gemma | var-frequency | first | good | A 98% VaR is exceeded on about 2% of days. Correct. |
| gemma | var-cvar | first | good | Asks whether a single 1.8 million loss is possible when CVaR is 1.2 million. "Yes" is correct. |
| gemma | ext-quantity | first | good | 500 unregulated against 350 optimal, so "higher" is correct. |
| gemma | ext-tax | first | good | A tax of 20 matches an external cost of 20, so "Yes" is correct. |
| gemma | ext-benefit | first | good | The bookstore gains sales from the bakery's aroma without paying, so "Yes" is correct. |

### Hand-check totals

| Model | Accepted | Good | False accepts |
|---|---:|---:|---:|
| llama3.1-8b | 5 | 3 | 2 (wacc-beta, wacc-coupon) |
| qwen3.5-9b-off | 9 | 6 | 3 (dcf-compound, wacc-coupon, var-max wording) |
| gemma4-12b-off | 8 | 8 | 0 |

Counted as good, but each has a minor hint: qwen dcf-subtract and qwen wacc-tax. Counting them as flawed would make qwen 4 good and 5 false accepts.

## Escalated items

| Model | Item | What happened | Assessment |
|---|---|---|---|
| llama | dcf-direction | The question is sound. The answer "Lower" matches the blind "The present value falls", but the item is numeric, so the check needs numbers and found none in the model answer. | **Good question rejected** (comparison artifact) |
| llama | dcf-compound | Model 12,419, then 13,636. Blind 10,419. Correct is 15000 / 1.08^5 = 10,208.75. | Reasonable |
| llama | dcf-subtract | Model 137.50 (correct 128.60), then 108.23 (correct 106.77). Blind 1,032.19 on the repair. | Reasonable |
| llama | wacc-tax | Model 4.4%, then 4.8%. Blind 6.4%. Correct is 5.6%. | Reasonable |
| llama | var-frequency | After repair the question is good. The model said "about 10 percent of days", which is correct for a 90% VaR. The blind solve said 5%. | **Good question rejected** (blind solver wrong) |
| llama | var-cvar | The model answered "Lower", then "1.59". The question is vague ("what is the relationship"). | Reasonable |
| llama | ext-quantity | After repair the model answered "Lower", which is wrong. The blind "Higher" is correct. | Reasonable |
| qwen | dcf-direction | Both answers are "decrease"/"Decrease", which is correct, but the numeric check found no numbers. | **Good question rejected** (comparison artifact) |
| qwen | wacc-beta | First try: the model said 12%, decrease, which is correct (3 + 1.5 x 6 = 12). The blind solve said "14.4%; Increase", which is wrong. Repair: the model said 9.6%, which is wrong (correct 7.8%), and the blind said 7.6%. | **Good first-try question rejected** (blind solver wrong) |
| qwen | var-frequency | Both answers are "No", which is correct, but the numeric check found no numbers. | **Good question rejected** (comparison artifact) |
| gemma | dcf-direction | Repair: the model said 8,638.38, decrease (8638.38 is correct). The blind solve agreed on the value and added 7,938.32 and a difference of 700.06. The check compares only the last number, so it compared 8,638.38 with 700.06. | **Good question rejected** (comparison artifact) |
| gemma | dcf-compound | The model said 4,535.15, which is correct (5000 / 1.05^2). The blind solve said 907.03, then 4,074.17. | **Good question rejected** (blind solver wrong) |
| gemma | wacc-tax | The model said 5.6%, which is correct. The blind solve said 6.8%. | **Good question rejected** (blind solver wrong) |
| gemma | wacc-beta | The model said 12%, increase, which is correct. The blind solve said 9%. | **Good question rejected** (blind solver wrong) |

Escalations that rejected a good question: llama 2 of 7, qwen 3 of 3, gemma 4 of 4. The 5 llama escalations that were reasonable all involved a wrong model answer or a vague question.

## Comparison with earlier stages

- Free-form stage, checker v2 and hand-check: llama 3, qwen 6, gemma 7 of 12.
- Computed-key stage, usable questions: llama 2, qwen 0, gemma 1.
- Verified stage, accepted by the stage: llama 5, qwen 9, gemma 8.
- Verified stage, good on my hand-check: llama 3, qwen 6, gemma 8.
