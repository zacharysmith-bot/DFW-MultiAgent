# Held-out v2 review draft 1

Status: **draft**. Nothing here is approved. These are not model results.

Zachary Smith: please mark each gold question, persona rule, and rubric line. Reply by id.

## Question-quality rubric

### numbers_present — Numbers present

- 0: A number the answer needs is missing from the question.
- 2: Some of the needed numbers are in the question and one is missing.
- 4: Every number the answer uses is written in the question.

### independence — Independent question

- 0: The question copies the source sentence.
- 2: The question keeps the same setup and only changes a word or two.
- 4: The question is a new situation that still targets the same concept.

### concept_target — Targets the diagnosis

- 0: The question does not ask about the diagnosed mistake.
- 2: The question names the topic and does not ask the student to correct the mistake.
- 4: The question asks the student to correct that specific mistake.

### answerable — Answerable from the question

- 0: The answer key is missing, or it disagrees with the numbers in the question.
- 2: The key is partly specified and a reader still has to assume a missing input.
- 4: The key matches the numbers supplied in the question, with no outside rate or syllabus rule.

## Gold transfer questions

### dcf-direction

Topic: dcf. Concept: discount_direction. Source item: dcf-i1.

Diagnosis: The student says a higher discount rate raises the present value of a cash inflow.

Draft question: A clinic will receive 108 dollars in one year. What is the present value at a discount rate of 8 percent? If the discount rate rises from 8 percent to 10 percent, does that present value rise or fall?

Answer key from the numbers in the item: `{"direction": "lower", "present_value_low": 100.0, "present_value_high": 98.18}`

Instructor decision: 

### dcf-compound

Topic: dcf. Concept: discount_identity. Source item: dcf-i2.

Diagnosis: The student multiplies by one plus the rate instead of dividing.

Draft question: A supplier will pay the firm 200 dollars in one year. The discount rate is 10 percent. What is the present value of that payment today?

Answer key from the numbers in the item: `{"present_value": 181.82}`

Instructor decision: 

### dcf-subtract

Topic: dcf. Concept: discount_identity. Source item: dcf-i3.

Diagnosis: The student subtracts the rate from the cash flow instead of dividing by one plus the rate.

Draft question: The firm will receive 100 dollars in one year. The discount rate is 10 percent. What is the present value today?

Answer key from the numbers in the item: `{"present_value": 90.91}`

Instructor decision: 

### wacc-tax

Topic: wacc. Concept: after_tax_debt. Source item: wacc-i4.

Diagnosis: The student says the interest tax shield raises the after-tax cost of debt.

Draft question: Interest on the firm's debt is 6 percent and the marginal tax rate is 25 percent. Interest is tax-deductible. What is the after-tax cost of debt?

Answer key from the numbers in the item: `{"after_tax_cost": 0.045}`

Instructor decision: 

### wacc-beta

Topic: wacc. Concept: capm_beta. Source item: wacc-i2.

Diagnosis: The student says a higher equity beta lowers the cost of equity under the CAPM.

Draft question: Under the CAPM the risk-free rate is 4 percent and the market risk premium is 5 percent. What is the cost of equity at a beta of 1.2, and does that cost rise or fall if beta falls to 0.8?

Answer key from the numbers in the item: `{"cost_high": 0.1, "cost_low": 0.08, "direction": "raises"}`

Instructor decision: 

### wacc-coupon

Topic: wacc. Concept: wacc_blend. Source item: wacc-a2.

Diagnosis: The student treats the bond coupon as the whole WACC.

Draft question: The cost of equity is 10 percent and the after-tax cost of debt is 4 percent. Equity and debt are each 50 percent of target market value. The bonds' coupon is 5 percent. What is WACC, and is it equal to that coupon?

Answer key from the numbers in the item: `{"wacc": 0.07, "equals_coupon": false}`

Instructor decision: 

### var-max

Topic: var. Concept: var_quantile. Source item: var-i1.

Diagnosis: The student says VaR is the largest loss the portfolio can have.

Draft question: A portfolio has a 95 percent one-day VaR of 2 million dollars. Can a one-day loss of 3 million dollars still happen?

Answer key from the numbers in the item: `{"is_maximum": false, "larger_loss_possible": true}`

Instructor decision: 

### var-frequency

Topic: var. Concept: var_frequency. Source item: var-i3.

Diagnosis: The student says a 95 percent VaR means the portfolio loses money on 95 percent of days.

Draft question: The 95 percent one-day VaR is 2 million dollars. About what share of one-day outcomes have a loss at least that large: about 5 percent of days, or about 95 percent of days?

Answer key from the numbers in the item: `{"share": "about 5 percent"}`

Instructor decision: 

### var-cvar

Topic: var. Concept: cvar_not_cap. Source item: var-a2.

Diagnosis: The student says CVaR is a cap that losses cannot pass.

Draft question: CVaR for this book is 2.5 million dollars, the average loss in the tail beyond VaR. Can a single loss in that tail be 4 million dollars?

Answer key from the numbers in the item: `{"is_cap": false, "larger_loss_possible": true}`

Instructor decision: 

### ext-quantity

Topic: externalities. Concept: negative_quantity. Source item: ext-i1.

Diagnosis: The student says a negative externality makes the firm produce less than the efficient quantity.

Draft question: A factory's smoke is a negative externality. With no policy the quantity is 100. The socially efficient quantity is 70. Is the unregulated quantity higher or lower than the efficient quantity?

Answer key from the numbers in the item: `{"unregulated_versus_efficient": "higher"}`

Instructor decision: 

### ext-tax

Topic: externalities. Concept: pigouvian_tax. Source item: ext-a5.

Diagnosis: The student says a tax of 5 dollars corrects a marginal external cost of 12 dollars.

Draft question: Marginal external cost is 12 dollars per unit. A proposed tax is 5 dollars per unit. Does that tax equal the marginal external cost?

Answer key from the numbers in the item: `{"tax_equals_external_cost": false}`

Instructor decision: 

### ext-benefit

Topic: externalities. Concept: positive_externality. Source item: ext-a1.

Diagnosis: The student says an unpaid benefit to a third party is not an externality.

Draft question: A beekeeper's trees raise a neighbor's crop revenue by 200 dollars, and the neighbor does not pay the beekeeper. Is that unpaid benefit an externality?

Answer key from the numbers in the item: `{"is_externality": true}`

Instructor decision: 

## Scripted next answers

These are the words the rule uses after feedback. They are draft gold, not model output.

- **dcf-direction** still wrong: A higher discount rate still raises today's value of the clinic's 108 dollar inflow.
  Correct: The clinic's 108 dollars in one year is worth less today when the discount rate rises from 8 percent to 10 percent.
- **dcf-compound** still wrong: The 200 dollars in one year at 10 percent is worth 220 today.
  Correct: The present value of 200 dollars in one year at 10 percent is about 181.82.
- **dcf-subtract** still wrong: 100 dollars in one year at 10 percent is worth 90 today.
  Correct: The present value of 100 dollars in one year at 10 percent is about 90.91.
- **wacc-tax** still wrong: The tax shield makes the after-tax cost of the 6 percent debt higher than 6 percent.
  Correct: At 6 percent interest and a 25 percent tax rate, the after-tax cost of debt is 4.5 percent.
- **wacc-beta** still wrong: A beta of 1.2 still gives a lower cost of equity than a beta of 0.8.
  Correct: At a 4 percent risk-free rate and a 5 percent premium, beta 1.2 costs 10 percent and beta 0.8 costs 8 percent. The higher beta raises the cost of equity.
- **wacc-coupon** still wrong: The 5 percent coupon is the WACC.
  Correct: Equal weights on a 10 percent equity cost and a 4 percent after-tax debt cost give a WACC of 7 percent. That is not the 5 percent coupon.
- **var-max** still wrong: A 95 percent VaR of 2 million means a 3 million loss cannot happen.
  Correct: A 95 percent one-day VaR of 2 million is not a maximum. A loss of 3 million can still happen.
- **var-frequency** still wrong: The 95 percent VaR still means losses on about 95 percent of days.
  Correct: A 95 percent VaR of 2 million is a tail threshold. Losses at least that large happen on about 5 percent of days, not 95 percent.
- **var-cvar** still wrong: CVaR of 2.5 million stops the loss, so 4 million cannot occur.
  Correct: CVaR of 2.5 million is an average of the tail, not a cap. A single loss of 4 million can still occur.
- **ext-quantity** still wrong: The unregulated quantity of 100 is still below the efficient quantity of 70.
  Correct: With this negative externality, the unregulated quantity of 100 is higher than the efficient quantity of 70.
- **ext-tax** still wrong: A tax of 5 dollars still corrects a marginal external cost of 12 dollars.
  Correct: A tax of 5 dollars does not equal a marginal external cost of 12 dollars.
- **ext-benefit** still wrong: The unpaid 200 dollar gain is still not an externality.
  Correct: The unpaid 200 dollar gain to the neighbor is a positive externality.

## Personas

The next student answer is a fixed rule, not a model. A condition never simulates its own students. The rule improves the answer only when the feedback contains every term listed for the diagnosed concept. It does not hear tone, partial clarity, or a correct idea phrased with different words. That bias makes on-target feedback look more effective than a real student would, and it makes a correct but differently worded comment look like a miss.

- **quick_learner.** Corrects the mistake on the next answer when the feedback addresses it.
- **persistent_misconception.** Keeps the mistake for one more try even when the feedback addresses it, then corrects it. If the feedback misses the concept, the mistake remains and the case should be escalated.
- **careless_arithmetic.** Has the concept and a wrong number. Fixes the number when the feedback addresses the calculation.
- **partial_understanding.** Moves only part of the way on the first relevant comment, and finishes on the second.
- **already_mastered.** The first answer is already correct. An escalation is not warranted.

## Starting answers

- **adapt-dcf-quick** (quick_learner, incorrect). If we raise the discount rate on the clinic's 108 dollar inflow, today's value goes up. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-dcf-persistent** (persistent_misconception, incorrect). A higher discount rate makes the present value of that inflow larger. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-dcf-careless** (careless_arithmetic, incorrect). The present value of 100 dollars in one year at 10 percent is 90, because I subtracted the rate. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-dcf-partial** (partial_understanding, ambiguous). I know we discount the 200 dollars, but I am not sure whether to multiply or divide by 1.10. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-dcf-mastered** (already_mastered, correct). The clinic inflow of 108 dollars in one year is worth 100 today at 8 percent. A higher discount rate lowers that present value. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False.
- **adapt-wacc-quick** (quick_learner, incorrect). The tax shield pushes the after-tax cost of the 6 percent debt above 6 percent. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-wacc-persistent** (persistent_misconception, incorrect). Under the CAPM a beta of 1.2 gives a lower cost of equity than a beta of 0.8. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-wacc-careless** (careless_arithmetic, incorrect). Debt costs 6 percent and the tax rate is 25 percent, so the after-tax cost is 6.25 percent. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-wacc-partial** (partial_understanding, ambiguous). WACC uses the 10 percent equity cost and the 4 percent after-tax debt cost, but I also want to drop in the 5 percent coupon somewhere. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-wacc-mastered** (already_mastered, correct). With equal weights, a 10 percent equity cost and a 4 percent after-tax debt cost, WACC is 7 percent. The 5 percent coupon is not the WACC. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False.
- **adapt-var-quick** (quick_learner, incorrect). A 95 percent one-day VaR of 2 million is the most the portfolio can lose, so a 3 million loss cannot occur. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-var-persistent** (persistent_misconception, incorrect). A 95 percent VaR of 2 million means we lose money on about 95 percent of days. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-var-careless** (careless_arithmetic, incorrect). The 95 percent VaR is the tail, so losses at least that large happen on about 50 percent of days. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-var-partial** (partial_understanding, ambiguous). CVaR of 2.5 million is about the tail, and I am not sure whether a 4 million loss can still show up. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-var-mastered** (already_mastered, correct). A 95 percent one-day VaR of 2 million is a quantile, not a maximum. A loss of 3 million can still happen. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False.
- **adapt-ext-quick** (quick_learner, incorrect). Because the smoke is a negative externality, the unregulated quantity of 100 is below the efficient quantity of 70. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-ext-persistent** (persistent_misconception, incorrect). A tax of 5 dollars per unit corrects a marginal external cost of 12 dollars per unit. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-ext-careless** (careless_arithmetic, incorrect). Marginal external cost is 12 dollars, so the matching tax is 7 dollars. If feedback addresses the concept: mastered=True, attempts=2, escalate=False, escalation warranted=False.
- **adapt-ext-partial** (partial_understanding, ambiguous). The neighbor gains 200 dollars and does not pay. I am not sure whether that counts as an externality. If feedback addresses the concept: mastered=True, attempts=3, escalate=False, escalation warranted=False.
- **adapt-ext-mastered** (already_mastered, correct). The unpaid 200 dollar gain to the neighbor is a positive externality. If feedback addresses the concept: mastered=True, attempts=1, escalate=False, escalation warranted=False.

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

- adapt-dcf-quick: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-dcf-persistent: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-dcf-careless: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-dcf-partial: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-wacc-quick: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-wacc-persistent: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-wacc-careless: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-wacc-partial: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-var-quick: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-var-persistent: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-var-careless: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-var-partial: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-ext-quick: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-ext-persistent: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-ext-careless: escalated=True, gold warranted=True. Instructor agrees: 
- adapt-ext-partial: escalated=True, gold warranted=True. Instructor agrees: 

