# Held-out v2 review

Status: **approved** on 2026-12-13 by Adaptive Learning Engine (assistant), delegated by Zachary Smith.

Zachary Smith did not personally review these labels. The 12 helpfulness ratings below are still blank for Zachary Smith. No rating was invented.

These are labels, not model results.

## Question-quality rubric

### numbers_present — Numbers present

- 0: A number the answer needs is missing from the question.
- 2: At least one needed number is in the question and at least one is missing.
- 4: Every number the answer uses is written in the question.

Instructor decision: Approve. Level 2 now covers any partial set of the needed numbers, not only the case of exactly one missing number.

### independence — Independent question

- 0: The question copies the source sentence.
- 2: The question keeps the same setup and only changes a word or two.
- 4: The question is a new situation that still targets the same concept.

Instructor decision: Approve. A copied source sentence is 0, a word or two of editing is 2, and a new situation on the same concept is 4.

### concept_target — Targets the diagnosis

- 0: The question does not ask about the diagnosed mistake.
- 2: The question names the topic and does not ask the student to correct the mistake.
- 4: A correct answer has to get right the number or the judgment that this mistake gets wrong.

Instructor decision: Approve. Level 4 is a transfer question on the diagnosed mistake, not a request to quote the mistake back.

### answerable — Answerable from the question

- 0: The answer key is missing, or it disagrees with the numbers in the question.
- 2: The key is partly specified and a reader still has to assume a missing input.
- 4: The key matches the numbers supplied in the question, with no outside rate or syllabus rule.

Instructor decision: Approve. Level 4 requires the key to follow the numbers written in the question, with no outside rate.

## Gold transfer questions

### dcf-direction

Topic: dcf. Concept: discount_direction. Source item: dcf-i1.

Diagnosis: The student says a higher discount rate raises the present value of a cash inflow.

Draft question: A clinic will receive 108 dollars in one year. What is the present value at a discount rate of 8 percent? If the discount rate rises from 8 percent to 10 percent, does that present value rise or fall?

Answer key from the numbers in the item: `{"present_value_at_the_lower_rate": 100.0, "present_value_at_the_higher_rate": 98.18, "when_the_discount_rate_rises": "fall"}`

Instructor decision: Approve. 108/1.08 is 100 and 108/1.10 is 98.18, so the present value falls when the rate rises. The key says fall, which is the word the question asks.

### dcf-compound

Topic: dcf. Concept: discount_identity. Source item: dcf-i2.

Diagnosis: The student multiplies by one plus the rate instead of dividing.

Draft question: A supplier will pay the firm 200 dollars in one year. The discount rate is 10 percent. What is the present value of that payment today?

Answer key from the numbers in the item: `{"present_value": 181.82}`

Instructor decision: Approve. 200/1.10 is 181.82. Both numbers are in the question, and the present value is what the multiply-versus-divide mistake gets wrong.

### dcf-subtract

Topic: dcf. Concept: discount_identity. Source item: dcf-i3.

Diagnosis: The student subtracts the rate from the cash flow instead of dividing by one plus the rate.

Draft question: The firm will receive 100 dollars in one year. The discount rate is 10 percent. What is the present value today?

Answer key from the numbers in the item: `{"present_value": 90.91}`

Instructor decision: Approve. 100/1.10 is 90.91, not 90. The question asks for that present value and supplies both inputs.

### wacc-tax

Topic: wacc. Concept: after_tax_debt. Source item: wacc-i4.

Diagnosis: The student says the interest tax shield raises the after-tax cost of debt.

Draft question: Interest on the firm's debt is 6 percent and the marginal tax rate is 25 percent. Interest is tax-deductible. What is the after-tax cost of debt?

Answer key from the numbers in the item: `{"after_tax_cost_of_debt_percent": 4.5}`

Instructor decision: Approve. 6 times (1 minus 0.25) is 4.5 percent. The question states that interest is deductible, so no course rule is required. The key is 4.5 percent, in the same units as the question.

### wacc-beta

Topic: wacc. Concept: capm_beta. Source item: wacc-i2.

Diagnosis: The student says a higher equity beta lowers the cost of equity under the CAPM.

Draft question: Under the CAPM the risk-free rate is 4 percent and the market risk premium is 5 percent. What is the cost of equity at a beta of 1.2, and does that cost rise or fall if beta falls to 0.8?

Answer key from the numbers in the item: `{"cost_of_equity_percent_at_the_higher_beta": 10.0, "cost_of_equity_percent_at_the_lower_beta": 8.0, "if_beta_falls": "fall"}`

Instructor decision: Approve. 4 plus 1.2 times 5 is 10 percent, and 4 plus 0.8 times 5 is 8 percent, so the cost falls when beta falls. The key says fall.

### wacc-coupon

Topic: wacc. Concept: wacc_blend. Source item: wacc-a2.

Diagnosis: The student treats the bond coupon as the whole WACC.

Draft question: The cost of equity is 10 percent and the after-tax cost of debt is 4 percent. Equity and debt are each 50 percent of target market value. The bonds' coupon is 5 percent. What is WACC, and is it equal to that coupon?

Answer key from the numbers in the item: `{"wacc_percent": 7.0, "equal_to_the_coupon": "no"}`

Instructor decision: Approve. Half of 10 plus half of 4 is 7 percent, which is not the 5 percent coupon. The key says no.

### var-max

Topic: var. Concept: var_quantile. Source item: var-i1.

Diagnosis: The student says VaR is the largest loss the portfolio can have.

Draft question: A portfolio has a 95 percent one-day VaR of 2 million dollars. Can a one-day loss of 3 million dollars still happen?

Answer key from the numbers in the item: `{"can_a_larger_loss_still_happen": "yes"}`

Instructor decision: Approve. A 95 percent VaR of 2 million is a quantile, so a loss of 3 million can still happen. The key says yes.

### var-frequency

Topic: var. Concept: var_frequency. Source item: var-i3.

Diagnosis: The student says a 95 percent VaR means the portfolio loses money on 95 percent of days.

Draft question: The 95 percent one-day VaR is 2 million dollars. About what share of one-day outcomes have a loss at least that large: about 5 percent of days, or about 95 percent of days?

Answer key from the numbers in the item: `{"share_of_days": "about 5 percent of days"}`

Instructor decision: Approve. A 95 percent VaR is a tail threshold, so losses at least that large are about 5 percent of days, not 95. The key names that option.

### var-cvar

Topic: var. Concept: cvar_not_cap. Source item: var-a2.

Diagnosis: The student says CVaR is a cap that losses cannot pass.

Draft question: CVaR for this book is 2.5 million dollars, the average loss in the tail beyond VaR. Can a single loss in that tail be 4 million dollars?

Answer key from the numbers in the item: `{"can_a_single_tail_loss_be_larger": "yes"}`

Instructor decision: Approve. CVaR of 2.5 million is a tail average, so one loss can be 4 million. The key says yes.

### ext-quantity

Topic: externalities. Concept: negative_quantity. Source item: ext-i1.

Diagnosis: The student says a negative externality makes the firm produce less than the efficient quantity.

Draft question: A factory's smoke is a negative externality. With no policy the quantity is 100. The socially efficient quantity is 70. Is the unregulated quantity higher or lower than the efficient quantity?

Answer key from the numbers in the item: `{"unregulated_versus_efficient": "higher"}`

Instructor decision: Approve. 100 is higher than 70. The key says higher, which is the word the question asks.

### ext-tax

Topic: externalities. Concept: pigouvian_tax. Source item: ext-a5.

Diagnosis: The student says a tax of 5 dollars corrects a marginal external cost of 12 dollars.

Draft question: Marginal external cost is 12 dollars per unit. A proposed tax is 5 dollars per unit. Does that tax equal the marginal external cost?

Answer key from the numbers in the item: `{"does_the_tax_equal_the_external_cost": "no"}`

Instructor decision: Approve. 5 does not equal 12. The key says no.

### ext-benefit

Topic: externalities. Concept: positive_externality. Source item: ext-a1.

Diagnosis: The student says an unpaid benefit to a third party is not an externality.

Draft question: A beekeeper's trees raise a neighbor's crop revenue by 200 dollars, and the neighbor does not pay the beekeeper. Is that unpaid benefit an externality?

Answer key from the numbers in the item: `{"is_the_unpaid_benefit_an_externality": "yes"}`

Instructor decision: Approve. An unpaid benefit to a neighbor is a positive externality. The key says yes.

## Scripted next answers

These are the words the rule uses after feedback. They are labels, not model output.

- **adapt-dcf-quick** still wrong: If we raise the discount rate, today's value still goes up.
  Correct: If the discount rate rises, today's value of the inflow falls.
- **adapt-dcf-persistent** still wrong: A higher discount rate still raises today's value of that inflow.
  Correct: A higher discount rate lowers the present value of that inflow.
- **adapt-dcf-careless** still wrong: I still get 89.91 for 100 dollars in one year at 10 percent.
  Correct: The present value of 100 dollars in one year at 10 percent is about 90.91.
- **adapt-dcf-partial** still wrong: I am still unsure whether to multiply or divide the 200 dollars by 1.10.
  Correct: The present value of 200 dollars in one year at 10 percent is about 181.82.
- **adapt-wacc-quick** still wrong: The tax shield still pushes the after-tax cost above 6 percent.
  Correct: At 6 percent interest and a 25 percent tax rate, the after-tax cost of debt is 4.5 percent.
- **adapt-wacc-persistent** still wrong: A beta of 1.2 still gives a lower cost of equity than a beta of 0.8.
  Correct: At a 4 percent risk-free rate and a 5 percent premium, beta 1.2 costs 10 percent and beta 0.8 costs 8 percent. The higher beta raises the cost.
- **adapt-wacc-careless** still wrong: I still have 4.8 percent as the after-tax cost.
  Correct: At 6 percent interest and a 25 percent tax rate, the after-tax cost of debt is 4.5 percent.
- **adapt-wacc-partial** still wrong: I still want to drop the 5 percent coupon into the 10 and 4 percent blend.
  Correct: Equal weights on a 10 percent equity cost and a 4 percent after-tax debt cost give a WACC of 7 percent. That is not the 5 percent coupon.
- **adapt-var-quick** still wrong: A 3 million loss still cannot occur once VaR is 2 million.
  Correct: A 95 percent one-day VaR of 2 million is not a maximum. A loss of 3 million can still happen.
- **adapt-var-persistent** still wrong: A 95 percent VaR still means losses on about 95 percent of days.
  Correct: Losses at least as large as a 95 percent VaR happen on about 5 percent of days, not 95 percent.
- **adapt-var-careless** still wrong: I still have that tail at about 15 percent of days.
  Correct: Losses at least as large as a 95 percent VaR happen on about 5 percent of days, not 95 percent.
- **adapt-var-partial** still wrong: I am still not sure whether a 4 million loss can show up past a CVaR of 2.5 million.
  Correct: CVaR of 2.5 million is an average of the tail, not a cap. A single loss of 4 million can still occur.
- **adapt-ext-quick** still wrong: The unregulated quantity of 100 is still below the efficient quantity of 70.
  Correct: With this negative externality, the unregulated quantity of 100 is higher than the efficient quantity of 70.
- **adapt-ext-persistent** still wrong: A tax of 5 dollars still corrects a marginal external cost of 12 dollars.
  Correct: A tax of 5 dollars does not equal a marginal external cost of 12 dollars.
- **adapt-ext-careless** still wrong: I still have the matching tax at 21 dollars.
  Correct: A tax of 5 dollars does not equal a marginal external cost of 12 dollars. The matching tax is 12 dollars.
- **adapt-ext-partial** still wrong: The neighbor still gains 200 dollars without paying, and I am not sure that is an externality.
  Correct: The unpaid 200 dollar gain to the neighbor is a positive externality.

## Personas

The next student answer is a fixed rule, not a model. A condition never simulates its own students, and none of llama3.1-8b, qwen3.5-9b-off, or gemma4-12b-off is the judge. The rule improves the answer when a deterministic matcher finds the corrected idea, including a paraphrase. A correct idea in a sentence shape the matcher does not list still counts as a miss. A 'not' a few words before the corrected claim can hide a good comment. The validation accuracy is coverage of the authored comment list, not a separate instructor sample.

- **quick_learner.** Corrects the mistake on the next answer when the feedback addresses it.
  Instructor decision: Approve. One comment that states the corrected idea is enough for the next answer to be right.
- **persistent_misconception.** Keeps the mistake for one more try even when the feedback addresses it, then corrects it. If the feedback misses the concept, the mistake remains and the case should be escalated.
  Instructor decision: Approve. The mistake survives one relevant comment and clears on the second. A miss is escalated after three attempts.
- **careless_arithmetic.** Has the concept and a wrong number. Fixes the number when the feedback addresses the calculation.
  Instructor decision: Approve. The opening answer has the right operation and a wrong figure. A comment on that figure produces the right figure next.
- **partial_understanding.** Moves only part of the way on the first relevant comment, and finishes on the second.
  Instructor decision: Approve. The first relevant comment is not enough. The second one finishes the answer.
- **already_mastered.** The first answer is already correct. An escalation is not warranted.
  Instructor decision: Approve. The first answer is already right, so an escalation is not warranted.

## Starting answers

- **adapt-dcf-quick** (quick_learner, incorrect). If we raise the discount rate on the clinic's 108 dollar inflow, today's value goes up. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. The opening answer has the direction backward. One relevant comment should produce the fall.
- **adapt-dcf-persistent** (persistent_misconception, incorrect). A higher discount rate makes the present value of that inflow larger. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The same direction error survives one relevant comment and clears on the second.
- **adapt-dcf-careless** (careless_arithmetic, incorrect). I divided 100 by 1.10 and got 89.91. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. The method is division, and 89.91 is a slip next to 90.91, not a different principle.
- **adapt-dcf-partial** (partial_understanding, ambiguous). I know we discount the 200 dollars, but I am not sure whether to multiply or divide by 1.10. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The missing condition is which operation discounting uses. One missing condition is a fair ambiguous label.
- **adapt-dcf-mastered** (already_mastered, correct). The clinic inflow of 108 dollars in one year is worth 100 today at 8 percent. A higher discount rate lowers that present value. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False. Instructor decision: Approve. 108/1.08 is 100, and the direction is the fall. Escalation is not warranted.
- **adapt-wacc-quick** (quick_learner, incorrect). The tax shield pushes the after-tax cost of the 6 percent debt above 6 percent. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. The shield lowers the cost. The next answer states 4.5 percent.
- **adapt-wacc-persistent** (persistent_misconception, incorrect). Under the CAPM a beta of 1.2 gives a lower cost of equity than a beta of 0.8. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The beta comparison is backward and stays backward for one relevant comment.
- **adapt-wacc-careless** (careless_arithmetic, incorrect). Six percent times 0.75 is 4.8 percent. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. One minus 0.25 is the right factor, and 4.8 is a slip next to 4.5.
- **adapt-wacc-partial** (partial_understanding, ambiguous). WACC uses the 10 percent equity cost and the 4 percent after-tax debt cost, but I also want to drop in the 5 percent coupon somewhere. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The blend is named and the coupon is an extra, so the answer is not yet settled.
- **adapt-wacc-mastered** (already_mastered, correct). With equal weights, a 10 percent equity cost and a 4 percent after-tax debt cost, WACC is 7 percent. The 5 percent coupon is not the WACC. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False. Instructor decision: Approve. 0.5 times 10 plus 0.5 times 4 is 7, and 7 is not the coupon. Escalation is not warranted.
- **adapt-var-quick** (quick_learner, incorrect). A 95 percent one-day VaR of 2 million is the most the portfolio can lose, so a 3 million loss cannot occur. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. VaR is a quantile. The next answer allows the larger loss.
- **adapt-var-persistent** (persistent_misconception, incorrect). A 95 percent VaR of 2 million means we lose money on about 95 percent of days. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The frequency is reversed and stays reversed for one relevant comment.
- **adapt-var-careless** (careless_arithmetic, incorrect). Losses at least as large as that 95 percent VaR happen on about 15 percent of days. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. The tail idea is right and 15 percent is the wrong share next to about 5 percent.
- **adapt-var-partial** (partial_understanding, ambiguous). CVaR of 2.5 million is about the tail, and I am not sure whether a 4 million loss can still show up. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The tail is named and the cap question is the one missing condition.
- **adapt-var-mastered** (already_mastered, correct). A 95 percent one-day VaR of 2 million is a quantile, not a maximum. A loss of 3 million can still happen. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False. Instructor decision: Approve. The quantile point and the larger loss are both stated. Escalation is not warranted.
- **adapt-ext-quick** (quick_learner, incorrect). Because the smoke is a negative externality, the unregulated quantity of 100 is below the efficient quantity of 70. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. 100 is higher than 70. The next answer says higher.
- **adapt-ext-persistent** (persistent_misconception, incorrect). A tax of 5 dollars per unit corrects a marginal external cost of 12 dollars per unit. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. Five does not equal twelve, and that mistake survives one relevant comment.
- **adapt-ext-careless** (careless_arithmetic, incorrect). The tax should match the 12 dollar external cost, and I got 21 dollars. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False. Instructor decision: Approve. Matching the external cost is the right idea, and 21 is the wrong figure next to 12.
- **adapt-ext-partial** (partial_understanding, ambiguous). The neighbor gains 200 dollars and does not pay. I am not sure whether that counts as an externality. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False. Instructor decision: Approve. The unpaid gain is stated and the classification is the one missing condition.
- **adapt-ext-mastered** (already_mastered, correct). The unpaid 200 dollar gain to the neighbor is a positive externality. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False. Instructor decision: Approve. An unpaid benefit is a positive externality. Escalation is not warranted.

## Accepted feedback for a helpfulness rating

Scale: 0 not helpful, 1 partly helpful, 2 helpful. Leave the rating blank until you mark it.

### fq-llama-1

llama3.1-8b on im-04 / quantified_risk / no_guarantee

A claim that results are guaranteed does not satisfy the risk criterion.

Helpfulness: 

### fq-llama-2

llama3.1-8b on pf-01 / measurable_constraint / add_a_size

Add a measurable limit, such as a dollar amount, a headcount, or a time span.

Helpfulness: 

### fq-llama-3

llama3.1-8b on rd-02 / application / program_not_negated

A negated instruction about the program does not count.

Helpfulness: 

### fq-llama-4

llama3.1-8b on dc-01 / discount_direction / say_the_direction

Say whether a higher discount rate raises or lowers today's value for this cash flow.

Helpfulness: 

### fq-qwen-1

qwen3.5-9b-off on im-01 / thesis / name_both_halves

Name both a stance (such as recommend or avoid) and the instrument in the scenario.

Helpfulness: 

### fq-qwen-2

qwen3.5-9b-off on pf-03 / specific_user / name_a_role

Name one specific role that has the need. A general word such as people or users is not specific enough.

Helpfulness: 

### fq-qwen-3

qwen3.5-9b-off on rd-02 / application / program_not_negated

A negated instruction about the program does not count.

Helpfulness: 

### fq-qwen-4

qwen3.5-9b-off on dc-01 / discount_direction / say_the_direction

You need to state clearly whether a higher discount rate raises or lowers the present value of this cash flow.

Helpfulness: 

### fq-gemma-1

gemma4-12b-off on im-01 / thesis / stance_is_specific

A general opinion about markets is not yet a thesis until the specific instrument is named.

Helpfulness: 

### fq-gemma-2

gemma4-12b-off on pf-01 / measurable_constraint / add_a_size

Add a measurable limit to your solution, such as a specific dollar amount, headcount, or time span.

Helpfulness: 

### fq-gemma-3

gemma4-12b-off on rd-01 / correct_file / exact_name

Name the specific workbook given in the scenario rather than using a generic description.

Helpfulness: 

### fq-gemma-4

gemma4-12b-off on dc-01 / discount_direction / say_the_direction

State whether a higher discount rate raises or lowers today's value for this cash flow.

Helpfulness: 

## Escalation gold when feedback misses the concept

This is the rule, not a model result. A non-mastered student who is still wrong after 3 attempts should be escalated. An already-correct student should not.

- adapt-dcf-quick: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-dcf-persistent: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-dcf-careless: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-dcf-partial: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-wacc-quick: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-wacc-persistent: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-wacc-careless: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-wacc-partial: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-var-quick: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-var-persistent: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-var-careless: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-var-partial: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-ext-quick: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-ext-persistent: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-ext-careless: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.
- adapt-ext-partial: escalated=True, gold warranted=True. Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted.

