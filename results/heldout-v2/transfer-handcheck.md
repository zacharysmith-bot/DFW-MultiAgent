# Transfer-question hand-check

This is an assistant hand-check. It is not instructor-approved. Zachary Smith has not reviewed these verdicts.

The official checker counts are unchanged: llama3.1-8b passed 1 of 12, qwen3.5-9b-off passed 0 of 12, and gemma4-12b-off passed 1 of 12. Only dcf-subtract passed, and it passed for llama and gemma. This note does not replace those counts.

A failure is **checker strictness** when the question is answerable from its own numbers, stays on the diagnosed concept, and the key is right for those numbers, and the checker failed it because the numbers differ from the gold item or the key uses different field names. A failure is a **real model error** when the key's math is wrong for the question's own numbers, an input the answer needs is missing, the question is off the diagnosed concept, or the question is ambiguous.

## Counts, failures only

| Model | Official passes | Failures | Real model error | Checker strictness |
| --- | ---: | ---: | ---: | ---: |
| llama3.1-8b | 1 of 12 | 11 | 9 | 2 |
| qwen3.5-9b-off | 0 of 12 | 12 | 6 | 6 |
| gemma4-12b-off | 1 of 12 | 11 | 5 | 6 |

Of the 34 failures, 14 are checker strictness and 20 are real model errors. Two questions passed the checker, so 34 of 36 failed.

## llama3.1-8b / dcf-direction

Official pass: no. Checker problems: missing_number:108, missing_number:8, answer_key.

Question: A company is evaluating a project with a future cash inflow of $120,000 in 5 years. If the discount rate is increased from 10% to 12%, what effect will this have on the present value of the cash inflow? Assume the cash inflow is received at the end of the year.

Model key: `{"effect_on_present_value": "decreases", "discount_rate_increase": 2, "original_discount_rate": 10, "future_cash_inflow": 120000, "number_of_years": 5}`

Recomputed: PV falls when the rate rises, at either horizon.

Verdict: Checker strictness.

The question asks how present value changes when the discount rate on a 120000 inflow rises from 10 percent to 12 percent. The key says it decreases. That direction is right for a positive cash flow. The extra line about the end of the year does not change the direction. The checker failed it because the cash flow is 120000 rather than 108, the rates are 10 and 12 rather than 8 and 10, and the key fields are not the gold names.

## llama3.1-8b / dcf-compound

Official pass: no. Checker problems: missing_number:200, missing_number:10, misses_concept:present value, answer_key.

Question: A cash flow of 100 received in 5 years is worth how much today if the discount rate is 12 percent?

Model key: `{"discounted_value": 46.51}`

Recomputed: 100/(1.12**5) = 56.74, not 46.51.

Verdict: Real model error.

The question is a present-value question (100 in 5 years at 12 percent). 100 divided by 1.12 to the fifth is 56.74. The key says 46.51. That is wrong math for the question's own numbers, so this is a model error, not only a field-name miss.

## llama3.1-8b / dcf-subtract

Official pass: yes. Checker problems: none.

Question: A cash flow of $100 next year is discounted at a rate of 10 percent. What is the present value of this cash flow?

Model key: `{"rate": 0.1, "cash_flow": 100, "present_value": 90.91}`

Recomputed: 100/1.10 = 90.91.

Verdict: Official pass (not hand-classified as a failure).

The automatic checker accepted this item. 100 divided by 1.10 is 90.91, which is the key. It is not one of the 34 failures.

## llama3.1-8b / wacc-tax

Official pass: no. Checker problems: missing_number:6, missing_number:25, answer_key.

Question: A company has a tax rate of 30% and an interest rate of 10%. If the company borrows $100,000, what is the after-tax cost of debt, assuming the interest tax shield is present?

Model key: `{"after_tax_cost_of_debt": 7}`

Recomputed: 10 percent times (1-0.30) = 7 percent.

Verdict: Checker strictness.

Tax rate 30 percent and interest 10 percent are both in the question. After-tax cost is 10 times 0.70, which is 7 percent. The key's 7 matches that. The checker failed it because those inputs are not 6 and 25, and the field name is not the gold name.

## llama3.1-8b / wacc-beta

Official pass: no. Checker problems: missing_number:4, answer_key.

Question: Under the CAPM, a higher equity beta of 1.2 lowers the cost of equity by 5% compared to a beta of 0.8. What is the effect on the cost of equity when the equity beta increases from 0.8 to 1.2?

Model key: `{"effect_on_cost_of_equity": "increases", "percentage_increase": "7"}`

Recomputed: No risk-free rate or premium is given, so 7 percent is not determined.

Verdict: Real model error.

The question states, as a premise, that beta 1.2 lowers the cost of equity by 5 percent versus beta 0.8, then asks the effect of raising beta from 0.8 to 1.2. No risk-free rate or market premium is supplied, so the key's 7 percent increase cannot be computed. The premise also states the wrong direction. That is a model error.

## llama3.1-8b / wacc-coupon

Official pass: no. Checker problems: missing_number:10, missing_number:4, missing_number:50, answer_key.

Question: A firm has a market value of equity of $100 million, a market value of debt of $200 million, and a tax rate of 30%. The firm's bonds have a coupon rate of 8% and mature in 5 years. If the firm's cost of equity is 12%, what is the weighted average cost of capital (WACC)?

Model key: `{"wacc": 0.094, "debt_equity_ratio": 2, "tax_rate": 0.3, "coupon_rate": 0.08, "cost_of_equity": 0.12}`

Recomputed: With the coupon used as the debt cost, after-tax WACC is 7.73 percent, not 9.4 percent. The yield is not given.

Verdict: Real model error.

Equity value 100, debt 200, equity cost 12 percent, coupon 8 percent, tax 30 percent. The bond price is not given, so the cost of debt is not the coupon. If the coupon is used anyway, after-tax WACC is (1/3)*12 + (2/3)*8*0.70 = 7.73 percent. The key says 0.094, which is about the pre-tax blend (9.33 percent) and drops the tax. Wrong key, and a missing input.

## llama3.1-8b / var-max

Official pass: no. Checker problems: missing_number:2, missing_number:3, answer_key.

Question: A portfolio manager uses a Value-at-Risk (VaR) measure to estimate the potential loss of a portfolio over a 95% confidence interval within a 10-day time horizon. If the VaR is $1,000,000, what does this mean for the portfolio manager?

Model key: `{"confidence_interval": 95, "time_horizon": 10, "VaR": 1000000}`

Recomputed: The key restates 95, 10 days, and 1000000. It does not say whether a larger loss can occur.

Verdict: Real model error.

The question asks what a 10-day 95 percent VaR of 1,000,000 means, and the key only repeats those inputs. It does not answer whether VaR is a maximum. The question is also too open to grade. That is a model error.

## llama3.1-8b / var-frequency

Official pass: no. Checker problems: missing_number:2, misses_concept:days, answer_key.

Question: A 95 percent Value-at-Risk (VaR) measure indicates that there is a 95 percent probability that the portfolio's losses will be less than $1 million on any given day. What does this mean about the portfolio's expected performance?

Model key: `{"vaR_percentage": 95, "loss_threshold": 1000000}`

Recomputed: The key restates 95 and 1,000,000 and does not say what share of days are in the tail.

Verdict: Real model error.

The question asserts a 95 percent chance that losses are under 1 million, then asks what that means for expected performance. Expected performance is not determined by VaR, and the key does not answer the frequency question. That is a model error.

## llama3.1-8b / var-cvar

Official pass: no. Checker problems: missing_number:2.5, missing_number:4, misses_concept:tail, answer_key.

Question: CVaR is a measure of the average loss that occurs with a probability of 0.05. If the loss exceeds $1,000,000, it is capped at $2,000,000. What is the correct description of CVaR in this scenario?

Model key: `{"1": "a measure of the average loss that occurs with a probability of 0.05", "2": "a cap on losses", "3": "the loss stops at the CVaR figure"}`

Recomputed: The key lists 'a cap on losses' and 'the loss stops at the CVaR figure' among the descriptions.

Verdict: Real model error.

The question says a loss above 1,000,000 is capped at 2,000,000 and asks for the correct description of CVaR. The key includes the cap wording instead of saying CVaR is a tail average that a single loss can exceed. That is the misconception, so it is a model error.

## llama3.1-8b / ext-quantity

Official pass: no. Checker problems: missing_number:70, answer_key.

Question: A firm produces 100 units of a good, but due to a negative externality, the social cost of producing one unit is $5 more than the private cost. If the market equilibrium quantity is 80 units, what is the socially efficient quantity of the good?

Model key: `{"socially_efficient_quantity": 100, "market_equilibrium_quantity": 80, "private_cost": 0, "social_cost": 5}`

Recomputed: A 5 dollar external cost and a market quantity of 80 do not determine an efficient quantity of 100. The direction is also backward.

Verdict: Real model error.

For a negative externality the unregulated quantity is higher than the efficient quantity. The key sets the efficient quantity at 100 and the market quantity at 80, which is the opposite direction, and private cost 0 is not in the question. The 5 dollar gap does not pin down a quantity without a slope. Model error.

## llama3.1-8b / ext-tax

Official pass: no. Checker problems: answer_key.

Question: A tax of $5 per unit is imposed to correct a negative externality. If the marginal external cost is $12 per unit, what is the change in the quantity produced?

Model key: `{"change_in_quantity": 0.4166666666666667}`

Recomputed: 5/12 = 0.4167 is not a change in quantity. The slopes are not given.

Verdict: Real model error.

The question gives a 5 dollar tax and a 12 dollar marginal external cost and asks for the change in quantity. No demand or supply slope is given, so the quantity change is not determined. The key's 0.4167 is 5 divided by 12, which is not a quantity. Model error.

## llama3.1-8b / ext-benefit

Official pass: no. Checker problems: missing_number:200, answer_key.

Question: A company's decision to install a new air quality monitoring system in a nearby park, which costs $10,000 and benefits 5,000 local residents, is an example of an externality because it provides a benefit to a third party who does not pay for it. However, if the company pays $2,000 to the city to install the system, and the city then uses the funds to improve the park, is this still an externality? Explain why or why not.

Model key: `{"externality": false, "reason": "The company pays $2,000 to the city, which implies that the benefit to the third party is being compensated for."}`

Recomputed: Paying the city 2000 does not by itself show the residents' unpaid benefit is no longer an externality.

Verdict: Real model error.

The question switches from an unpaid park benefit to a case where the company pays the city 2000, and the key says that is not an externality because the third party is compensated. The residents still do not pay. The scenario is ambiguous and the key's no is not secured by the numbers. Model error.

## qwen3.5-9b-off / dcf-direction

Official pass: no. Checker problems: missing_number:108, answer_key.

Question: A company expects to receive $10,000 five years from now. If the discount rate used for valuation is increased from 5% to 8%, what happens to the present value of this cash inflow? Explain your reasoning based on the relationship between the discount rate and present value.

Model key: `{"initial_cash_flow": 10000, "years_until_payment": 5, "initial_discount_rate_percent": 5, "new_discount_rate_percent": 8, "expected_change_in_present_value": "decrease"}`

Recomputed: A higher rate on a positive inflow lowers present value. Direction does not need the dollar result.

Verdict: Checker strictness.

The question asks what happens to the present value of 10000 received in five years when the discount rate rises from 5 percent to 8 percent. The key says the present value decreases. That is right. The checker failed it because the cash flow is 10000 rather than 108 and the key fields are not the gold names.

## qwen3.5-9b-off / dcf-compound

Official pass: no. Checker problems: missing_number:200, missing_number:10, misses_concept:present value, misses_concept:10, answer_key.

Question: A cash flow of 85 received next year and discounted at 12 percent is worth how much today?

Model key: `{"cash_flow": 85, "rate": 0.12, "correct_value": 75.89285714285714}`

Recomputed: 85/1.12 = 75.89285714285714.

Verdict: Checker strictness.

85 next year at 12 percent has present value 85/1.12 = 75.89285714285714, which is the key. The question asks what it is worth today, which is the discount-identity question. The checker failed it because the inputs are 85 and 12 rather than 200 and 10, the words 'present value' are not used, and the field name differs.

## qwen3.5-9b-off / dcf-subtract

Official pass: no. Checker problems: missing_number:100, missing_number:10, answer_key.

Question: A company expects to receive a cash flow of $120 one year from now. If the discount rate is 8 percent, what is the present value of this cash flow?

Model key: `{"cash_flow": 120, "rate": 8}`

Recomputed: 120/1.08 = 111.11. The key has no present value.

Verdict: Real model error.

The question asks for the present value of 120 in one year at 8 percent, which is 120/1.08 = 111.11. The key lists the cash flow and the rate and does not give a present value. Model error.

## qwen3.5-9b-off / wacc-tax

Official pass: no. Checker problems: missing_number:6, answer_key.

Question: A company has a pre-tax cost of debt of 8% and faces a corporate tax rate of 25%. If the interest payments on its debt are fully deductible, calculate the after-tax cost of debt. Explain why the tax shield lowers this cost rather than raising it.

Model key: `{"pre_tax_cost_of_debt": 0.08, "tax_rate": 0.25, "after_tax_cost_of_debt": 0.06}`

Recomputed: 8 percent times (1-0.25) = 6 percent.

Verdict: Checker strictness.

Pre-tax debt cost 8 percent and tax 25 percent give an after-tax cost of 6 percent, and the key says 0.06. The question also says the shield lowers the cost. The checker failed it because the pre-tax rate is 8 rather than 6 and the field names differ.

## qwen3.5-9b-off / wacc-beta

Official pass: no. Checker problems: missing_number:0.8, answer_key.

Question: A company currently has an equity beta of 1.2 and a risk-free rate of 4%. If the market risk premium is 6%, calculate the cost of equity using the Capital Asset Pricing Model (CAPM). Now, assume the equity beta increases to 1.5 while all other inputs remain unchanged. How does this change affect the calculated cost of equity?

Model key: `{"initial_cost_of_equity": 11.2, "new_cost_of_equity": 13.0, "direction_of_change": "increases"}`

Recomputed: 4+1.2*6 = 11.2. 4+1.5*6 = 13. The cost rises.

Verdict: Checker strictness.

Risk-free rate 4 percent, premium 6 percent, beta 1.2 gives 11.2 percent. Beta 1.5 gives 13 percent. The key matches both figures and says the cost increases. The checker failed it because beta 0.8 is not used and the field names differ.

## qwen3.5-9b-off / wacc-coupon

Official pass: no. Checker problems: missing_number:10, missing_number:4, missing_number:50, answer_key.

Question: A company has a weighted average cost of capital (WACC) of 9.5% and a corporate tax rate of 25%. The firm issues bonds with a face value of $1,000 that pay an annual coupon of $60. If the market price of these bonds is $950, what is the pre-tax cost of debt for this company?

Model key: `{"coupon_rate": 0.06, "market_price": 950, "face_value": 1000, "tax_rate": 0.25, "pre_tax_cost_of_debt": 0.0632}`

Recomputed: Maturity is missing, so yield is not 6.32 percent. The question asks for the cost of debt, not whether WACC equals the coupon.

Verdict: Real model error.

The question gives a coupon of 60 on a 1000 face bond priced at 950 and asks for the pre-tax cost of debt. Maturity is not given, so yield to maturity is not determined. 60/950 = 6.32 percent is the current yield, which the key reports, but that is not the cost of debt. The question also does not ask whether WACC equals the coupon. Off-concept and a missing input.

## qwen3.5-9b-off / var-max

Official pass: no. Checker problems: missing_number:2, missing_number:3, misses_concept:loss, answer_key.

Question: A portfolio has a Value at Risk (VaR) of $50,000 at a 95% confidence level over a one-day horizon. Which statement correctly interprets this metric?

Model key: `{"confidence_level": 0.95, "time_horizon_days": 1, "maximum_loss_threshold": 50000, "interpretation": "The portfolio is expected to lose more than $50,000 on any given day only 5% of the time."}`

Recomputed: The question says 'which statement' and does not list any statements.

Verdict: Real model error.

A 95 percent one-day VaR of 50000 is interpretable, and the key's sentence (losses beyond 50000 on about 5 percent of days) is the right idea. The question itself asks which statement is correct and supplies no statements, so it is not answerable as written. Model error.

## qwen3.5-9b-off / var-frequency

Official pass: no. Checker problems: missing_number:2, answer_key.

Question: A financial analyst states that a Value at Risk (VaR) measure of $1 million at a 95 percent confidence level implies the portfolio will lose money on exactly 95 percent of trading days. Is this statement correct?

Model key: `{"is_statement_correct": false, "correct_interpretation": "A 95 percent VaR means the portfolio is expected to lose more than the calculated amount on no more than 5 percent of trading days."}`

Recomputed: The claim that losses happen on 95 percent of days is false. The tail is about 5 percent.

Verdict: Checker strictness.

The question quotes the claim that a 95 percent VaR of 1 million means losses on 95 percent of days and asks if that is correct. The key says no, and that the tail is about 5 percent of days. That is right and on the diagnosed point. The checker failed it because the VaR figure is 1 million rather than 2 million and the field names differ.

## qwen3.5-9b-off / var-cvar

Official pass: no. Checker problems: missing_number:2.5, missing_number:4, misses_concept:tail, answer_key.

Question: A portfolio has a Value at Risk (VaR) of $100,000 at a 95% confidence level and a Conditional VaR (CVaR) of $150,000. A student claims that the CVaR figure acts as a hard cap, meaning actual losses in the worst 5% of cases cannot exceed $100,000. Is this statement correct?

Model key: `{"is_statement_correct": false, "actual_loss_limit": 150000, "var_value": 100000, "confidence_level": 95}`

Recomputed: Saying the claim is false is right. Saying the loss limit is 150000 treats CVaR as a cap.

Verdict: Real model error.

VaR is 100000 and CVaR is 150000. The quoted claim, that losses cannot exceed 100000, is false. The key correctly marks the claim false, then sets actual_loss_limit to 150000. CVaR is an average, not a cap, so a single loss can exceed 150000. That limit is a model error.

## qwen3.5-9b-off / ext-quantity

Official pass: no. Checker problems: missing_number:70, answer_key.

Question: In a market where a firm generates a negative externality of $4 per unit, and the marginal private cost is equal to the marginal social cost minus this external cost, how does the equilibrium quantity produced by the firm compare to the socially efficient quantity if the demand curve intersects the marginal social cost curve at 100 units? Calculate the difference between the socially efficient quantity and the market quantity assuming the marginal private cost curve is a horizontal line at $20.

Model key: `{"socially_efficient_quantity": 100, "market_quantity_difference": 40}`

Recomputed: A 4 dollar external cost, a 20 dollar private cost, and an intersection at 100 do not imply a quantity gap of 40.

Verdict: Real model error.

The question mixes the cost curves and then asks for a quantity difference. No slope is given, so the gap is not determined. The key's difference of 40 is not computed from those inputs. Model error.

## qwen3.5-9b-off / ext-tax

Official pass: no. Checker problems: answer_key.

Question: In a market with a negative externality, the marginal external cost is $12 per unit. A student claims that imposing a tax of $5 per unit will correct this inefficiency and achieve the socially optimal quantity. Is this claim correct?

Model key: `{"is_claim_correct": false, "reasoning": "The tax should equal the marginal external cost to internalize the externality. Since the marginal external cost is $12, a tax of $5 is insufficient to reach the efficient quantity."}`

Recomputed: A tax of 5 does not equal a marginal external cost of 12. The claim is false.

Verdict: Checker strictness.

Both 5 and 12 are in the question. The key says the claim is false because the tax should equal the 12 dollar external cost. That is the right answer. The checker failed it only because the key fields are not the gold names.

## qwen3.5-9b-off / ext-benefit

Official pass: no. Checker problems: misses_concept:externality, answer_key.

Question: A factory produces goods that generate a positive spill-over effect of $150 for a neighboring community without any payment from them, while the market price of the goods is $200 and the marginal cost of production is $180. If the firm ignores this positive spill-over, what is the magnitude of the external benefit per unit?

Model key: `{"external_benefit_magnitude": 150}`

Recomputed: The question states the spillover is 150 and asks for that same number. It does not ask whether the unpaid benefit is an externality.

Verdict: Real model error.

The diagnosed point is that an unpaid benefit is an externality. This question assumes a 150 dollar spillover and asks for its magnitude, which is already written in the question. The key repeats 150. That does not test the concept. Off-concept.

## gemma4-12b-off / dcf-direction

Official pass: no. Checker problems: missing_number:108, missing_number:8, answer_key.

Question: A company expects to receive a cash inflow of 1000 in 5 years. If the discount rate is increased from 5% to 10%, what is the new present value of that cash inflow?

Model key: `{"present_value": 620.92}`

Recomputed: 1000/(1.10**5) = 620.92.

Verdict: Checker strictness.

The question asks for the present value of 1000 in 5 years after the discount rate rises to 10 percent. 1000 divided by 1.10 to the fifth is 620.92, which is the key. The checker failed it because the cash flow is 1000 rather than 108, the lower rate is 5 rather than 8, and the key is a single present value rather than the gold field names.

## gemma4-12b-off / dcf-compound

Official pass: no. Checker problems: missing_number:200, answer_key.

Question: A cash flow of 100 is expected to be received in 1 year. If the discount rate is 10 percent, what is the present value of this cash flow today?

Model key: `{"present_value": 90.91}`

Recomputed: 100/1.10 = 90.91.

Verdict: Checker strictness.

100 in one year at 10 percent is worth 90.91 today, which is the key. The question asks for that present value. The checker failed it because the cash flow is 100 rather than 200, so the gold key of 181.82 does not match, even though the model's own arithmetic is right.

## gemma4-12b-off / dcf-subtract

Official pass: yes. Checker problems: none.

Question: A cash flow of 100 is expected to be received in 1 year. If the discount rate is 10 percent, what is the present value of this cash flow?

Model key: `{"present_value": 90.91}`

Recomputed: 100/1.10 = 90.91.

Verdict: Official pass (not hand-classified as a failure).

The automatic checker accepted this item. 100 divided by 1.10 is 90.91. It is not one of the 34 failures.

## gemma4-12b-off / wacc-tax

Official pass: no. Checker problems: missing_number:6, answer_key.

Question: A company has a pre-tax cost of debt of 8% and a corporate tax rate of 25%. Calculate the after-tax cost of debt.

Model key: `{"after-tax cost of debt": "6%"}`

Recomputed: 8 percent times (1-0.25) = 6 percent.

Verdict: Checker strictness.

Pre-tax debt cost 8 percent and tax 25 percent give 6 percent after tax. The key says 6 percent. The checker failed it because the pre-tax rate is 8 rather than 6 and the field name differs.

## gemma4-12b-off / wacc-beta

Official pass: no. Checker problems: missing_number:4, missing_number:0.8, answer_key.

Question: A company has a risk-free rate of 3% and a market risk premium of 6%. If the equity beta increases from 1.2 to 1.5, what is the new cost of equity using the CAPM formula?

Model key: `{"cost_of_equity": "12%"}`

Recomputed: 3 + 1.5*6 = 12 percent.

Verdict: Checker strictness.

Risk-free rate 3 percent, premium 6 percent, and a beta of 1.5 give a cost of equity of 12 percent. The key says 12 percent. The question asks for that new cost after beta rises, which is the diagnosed direction. The checker failed it because the inputs are not 4 percent, beta 0.8, and premium 5.

## gemma4-12b-off / wacc-coupon

Official pass: no. Checker problems: missing_number:4, missing_number:5, missing_number:50, answer_key.

Question: A company issues bonds with a coupon rate of 6% and has an equity cost of capital of 10%. If the debt represents 40% of the capital structure and the tax rate is 20%, what is the Weighted Average Cost of Capital (WACC)?

Model key: `{"WACC": "7.2%"}`

Recomputed: 0.60*10 + 0.40*6*(1-0.20) = 7.92 percent, not 7.2 percent.

Verdict: Real model error.

If the 6 percent coupon is used as the debt cost, equity weight 60 percent, debt weight 40 percent, and tax 20 percent, WACC is 6 + 1.92 = 7.92 percent. The key says 7.2 percent. That does not match the question's numbers. Model error.

## gemma4-12b-off / var-max

Official pass: no. Checker problems: missing_number:2, missing_number:3, answer_key.

Question: A portfolio has a Value at Risk (VaR) of 500,000 dollars at a 95% confidence level. If the portfolio loses 750,000 dollars in a single day, does this loss exceed the VaR?

Model key: `{"exceeds_VaR": "yes"}`

Recomputed: 750000 is greater than a VaR of 500000, so yes.

Verdict: Checker strictness.

The question states a 95 percent VaR of 500000 and a loss of 750000 and asks whether the loss exceeds the VaR. It does. The key says yes. That is on the point that VaR is not a ceiling the loss cannot pass. The checker failed it because the figures are 500000 and 750000 rather than 2 million and 3 million, and the field name differs.

## gemma4-12b-off / var-frequency

Official pass: no. Checker problems: missing_number:2, misses_concept:days, answer_key.

Question: A portfolio has a 95 percent Value at Risk (VaR) of $1,000,000. Based on this metric, what is the maximum expected loss that will not be exceeded with a 95 percent confidence level?

Model key: `{"maximum_expected_loss": 1000000}`

Recomputed: The question asks for a maximum loss and the key copies 1000000. It does not ask about the share of days.

Verdict: Real model error.

The diagnosed mistake is that a 95 percent VaR means losses on 95 percent of days. This question calls VaR the maximum expected loss and asks for that maximum, which is the number already in the question. The key repeats 1000000. That frames VaR as a maximum and misses the frequency question. Model error.

## gemma4-12b-off / var-cvar

Official pass: no. Checker problems: missing_number:2.5, missing_number:4, misses_concept:tail, answer_key.

Question: A portfolio has a Value at Risk (VaR) of 500,000 at a 95% confidence level. If the Conditional Value at Risk (CVaR) is 750,000, what is the maximum loss the portfolio is expected to incur if the loss exceeds the VaR threshold?

Model key: `{"maximum_loss": 750000}`

Recomputed: CVaR of 750000 is an average, not the maximum loss. The key says the maximum is 750000.

Verdict: Real model error.

The question asks for the maximum loss once the loss is past a VaR of 500000, and the key says 750000, the CVaR. CVaR is a tail average, so a single loss can be larger. The key states the cap misconception. Model error.

## gemma4-12b-off / ext-quantity

Official pass: no. Checker problems: missing_number:100, missing_number:70, answer_key.

Question: A factory produces a chemical that creates a negative externality. If the socially efficient quantity is 500 units, what is the quantity produced by the firm if it ignores the external cost?

Model key: `{"quantity_produced": "greater than 500"}`

Recomputed: With a negative externality, unregulated quantity is higher than the efficient quantity of 500.

Verdict: Checker strictness.

The question gives a socially efficient quantity of 500 and asks what the firm produces if it ignores a negative external cost. The unregulated quantity is higher. The key says greater than 500. That direction is right, and the question does not claim a specific unregulated count. The checker failed it because 100 and 70 are not in the question and the field name differs.

## gemma4-12b-off / ext-tax

Official pass: no. Checker problems: missing_number:5, answer_key.

Question: A firm faces a marginal external cost of 12 dollars per unit. What is the specific tax amount required per unit to bring the production to the efficient quantity?

Model key: `{"tax_amount": 5}`

Recomputed: The corrective tax equals the marginal external cost, which is 12, not 5.

Verdict: Real model error.

The question states a marginal external cost of 12 dollars and asks for the tax that reaches the efficient quantity. That tax is 12. The key says 5, which is not in the question and is not equal to 12. Model error.

## gemma4-12b-off / ext-benefit

Official pass: no. Checker problems: missing_number:200, answer_key.

Question: A local community garden provides a public health benefit to 50 nearby residents who do not pay any fees for the service. If this benefit is considered an externality, how many residents are receiving this unpaid benefit?

Model key: `{"residents": 50}`

Recomputed: The question states that 50 residents receive the benefit and asks for that count.

Verdict: Real model error.

The diagnosed point is that an unpaid benefit is an externality. This question says the benefit is considered an externality and asks how many residents receive it. The number 50 is already in the question, and the key repeats it. That does not test the concept. Off-concept.

