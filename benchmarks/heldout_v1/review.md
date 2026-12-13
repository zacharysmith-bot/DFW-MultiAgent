# Held-out v1 spot-check sheet

Status: **draft - pending instructor spot-check**.

Edit `responses.json` or `explanations.json` if a gold label is wrong, then run `python experiments/freeze_heldout.py`. Notes in this sheet do not change the labels the runner scores against.

Check negation, quoted misconceptions, numeric cases, and discipline qualifiers before any model run. The `why` column is the drafter's reason, not a model output.

## Counts

- Responses: 40
- Explanations: 60 (correct 20, incorrect 20, ambiguous 20)

## Explanations

| id | domain | gold | features | text |
| --- | --- | --- | --- | --- |
| dcf-c1 | dcf | correct | numeric | A positive cash flow one year away is worth the cash flow divided by one plus the discount rate. |
| dcf-c2 | dcf | correct | negation | If the promised cash flow stays positive and the discount rate rises, today's value falls. |
| dcf-c3 | dcf | correct | numeric | At 8 percent, a cash flow of 108 received in one year is worth 100 today. |
| dcf-c4 | dcf | correct | negation | It is not true that raising the discount rate increases the present value of a positive cash flow. |
| dcf-c5 | dcf | correct | numeric | Discounting a positive cash flow for two years at 10 percent uses 1.10 squared in the denominator, which is a heavier discount than one year at 10 percent. |
| dcf-i1 | dcf | incorrect |  | Raising the discount rate increases the present value of a positive future cash flow. |
| dcf-i2 | dcf | incorrect | numeric | A cash flow of 100 next year discounted at 10 percent is worth 110 today. |
| dcf-i3 | dcf | incorrect | numeric | The right way to discount is to subtract the rate, so 100 next year at 10 percent is worth 90. |
| dcf-i4 | dcf | incorrect |  | Once a discount rate is chosen, later changes in that rate do not change the present value of the same cash flows. |
| dcf-i5 | dcf | incorrect | negation | A higher discount rate always reduces present value, including when the only cash flow is a future cash outflow. |
| dcf-a1 | dcf | ambiguous |  | A higher discount rate lowers value. |
| dcf-a2 | dcf | ambiguous | numeric | The right discount rate is 10 percent. |
| dcf-a3 | dcf | ambiguous | quoted_misconception | My classmate said a higher discount rate always raises present value. |
| dcf-a4 | dcf | ambiguous |  | We discount because money tomorrow is risky. |
| dcf-a5 | dcf | ambiguous | discipline_qualifier | In this course we always use the Treasury yield as the DCF discount rate. |
| wacc-c1 | wacc | correct |  | WACC weights the after-tax cost of debt and the cost of equity by their target market-value shares. |
| wacc-c2 | wacc | correct | numeric | When interest is tax-deductible, the after-tax cost of debt is the interest rate times one minus the marginal tax rate. |
| wacc-c3 | wacc | correct | discipline_qualifier | Under the CAPM, the cost of equity is the risk-free rate plus beta times the market risk premium. |
| wacc-c4 | wacc | correct |  | Holding weights and the cost of debt fixed, a higher cost of equity raises WACC. |
| wacc-c5 | wacc | correct | discipline_qualifier | In a no-tax Modigliani-Miller setting, changing the mix of debt and equity does not change WACC just because debt is added. |
| wacc-i1 | wacc | incorrect |  | WACC is the risk-free rate. |
| wacc-i2 | wacc | incorrect | negation discipline_qualifier | A higher equity beta lowers the cost of equity in the CAPM. |
| wacc-i3 | wacc | incorrect |  | More debt always lowers WACC because debt is cheaper than equity. |
| wacc-i4 | wacc | incorrect | negation | Interest tax shields increase the after-tax cost of debt. |
| wacc-i5 | wacc | incorrect | numeric | Book value is always the correct weight for equity, even when the market value is several times larger. |
| wacc-a1 | wacc | ambiguous |  | WACC is the company's cost of capital. |
| wacc-a2 | wacc | ambiguous | quoted_misconception | The notes say WACC equals the coupon rate on the bonds. |
| wacc-a3 | wacc | ambiguous | discipline_qualifier | In this course we set beta to 1 for every project, so WACC equals the cost of equity. |
| wacc-a4 | wacc | ambiguous | numeric | A WACC of 8 percent means the project earns 8 percent for sure. |
| wacc-a5 | wacc | ambiguous |  | It is not obvious whether book weights or market weights belong in WACC. |
| var-c1 | var | correct | numeric | A 5 percent one-day loss VaR of 2 million means that losses at least that large sit in the worst 5 percent of the window. It is not the most the portfolio can lose. |
| var-c2 | var | correct |  | VaR is a quantile of the loss distribution. It does not describe the average loss beyond that quantile. |
| var-c3 | var | correct | numeric | A 99 percent VaR is a more extreme loss threshold than a 95 percent VaR for the same distribution, so the 99 percent figure is at least as large. |
| var-c4 | var | correct | negation | It is not the case that a smaller VaR number always means a riskier portfolio. |
| var-c5 | var | correct | numeric discipline_qualifier | Under a normal model with a mean of zero, a common textbook approximation sets 95 percent VaR near 1.65 standard deviations of loss. |
| var-i1 | var | incorrect |  | VaR is the maximum possible loss. |
| var-i2 | var | incorrect | numeric | If 95 percent VaR is 1 million, the loss cannot exceed 1 million. |
| var-i3 | var | incorrect | numeric | A 95 percent VaR means the portfolio loses money on 95 percent of days. |
| var-i4 | var | incorrect |  | VaR and expected shortfall are the same statistic. |
| var-i5 | var | incorrect | numeric | A 10-day VaR is always exactly the square root of 10 times the 1-day VaR. |
| var-a1 | var | ambiguous | numeric | Our VaR is 1 million, so the position is safe. |
| var-a2 | var | ambiguous | quoted_misconception | The textbook says VaR is the worst loss. |
| var-a3 | var | ambiguous | discipline_qualifier numeric | Regulators often scale a 1-day VaR by the square root of 10 when they want a 10-day figure. |
| var-a4 | var | ambiguous |  | Historical VaR uses the past, so it will match next month. |
| var-a5 | var | ambiguous | quoted_misconception | Someone in the study group said a lower confidence level makes VaR a larger loss. |
| ext-c1 | externalities | correct |  | A negative production externality is a cost imposed on someone who is not paid by the producer, so private cost sits below social cost. |
| ext-c2 | externalities | correct |  | With a negative production externality and no policy, the unregulated quantity is higher than the social optimum. |
| ext-c3 | externalities | correct | discipline_qualifier | A Pigouvian tax set equal to marginal external cost can line up private cost and social cost in the standard model. |
| ext-c4 | externalities | correct | negation | A positive externality that the producer does not capture leads to too little of the activity if it is left unregulated. |
| ext-c5 | externalities | correct | discipline_qualifier | When property rights are clear and transaction costs are low, bargaining can internalize an externality in the Coase setting. |
| ext-i1 | externalities | incorrect | negation | A negative externality means the firm produces less than the social optimum. |
| ext-i2 | externalities | incorrect |  | Pollution is a positive externality because it creates jobs. |
| ext-i3 | externalities | incorrect | negation | A tax on a negative externality always increases the efficient quantity. |
| ext-i4 | externalities | incorrect |  | Externalities exist only when a law is broken. |
| ext-i5 | externalities | incorrect |  | The social cost of a negative externality is lower than the private cost. |
| ext-a1 | externalities | ambiguous |  | Externalities are bad. |
| ext-a2 | externalities | ambiguous | quoted_misconception | The neighbor said pollution is always efficient. |
| ext-a3 | externalities | ambiguous | discipline_qualifier | In this course we treat a Pigouvian tax as the only remedy we will use. |
| ext-a4 | externalities | ambiguous |  | If transaction costs are zero, the externality disappears. |
| ext-a5 | externalities | ambiguous | numeric | A tax of 5 dollars fixes any externality. |

## Responses

| id | pack | gold | text |
| --- | --- | --- | --- |
| im-01 | investment-memo | thesis=0, quantified_risk=0, falsifier=0, source_check=0 | Stocks seem fine lately. |
| im-02 | investment-memo | thesis=4, quantified_risk=0, falsifier=0, source_check=0 | I recommend the equity index fund. |
| im-03 | investment-memo | thesis=4, quantified_risk=0, falsifier=0, source_check=0 | I do not recommend the equity index fund. |
| im-04 | investment-memo | thesis=4, quantified_risk=2, falsifier=0, source_check=0 | I recommend holding the equity index fund because drawdown risk matters. |
| im-05 | investment-memo | thesis=4, quantified_risk=4, falsifier=0, source_check=0 | I recommend a small allocation to the equity index fund. The risk I am using is a 15 percent historical drawdown. |
| im-06 | investment-memo | thesis=0, quantified_risk=4, falsifier=4, source_check=0 | If the drawdown passed 30 percent I would change the recommendation. |
| im-07 | investment-memo | thesis=0, quantified_risk=0, falsifier=0, source_check=4 | I checked the expense ratio in the fund prospectus as of March 2025. |
| im-08 | investment-memo | thesis=4, quantified_risk=2, falsifier=4, source_check=4 | I recommend the equity index fund. Volatility matters. If inflation jumped I would revisit the recommendation. I looked it up on Morningstar. |
| im-09 | investment-memo | thesis=2, quantified_risk=0, falsifier=0, source_check=0 | Returns are guaranteed and there is no risk if you hold the equity index fund. |
| im-10 | investment-memo | thesis=4, quantified_risk=4, falsifier=4, source_check=4 | Avoid the equity index fund. I am using a 4 percent expense drag as the risk. If that drag rose above 1 percent I would switch. I confirmed the figure on the fact sheet as of May 2024. |
| pf-01 | problem-framing | specific_user=0, measurable_constraint=0 | Someone should make the app easier for everyone soon. |
| pf-02 | problem-framing | specific_user=4, measurable_constraint=2 | The club treasurer needs a better budget tool. |
| pf-03 | problem-framing | specific_user=2, measurable_constraint=2 | Students need the tracker before Friday. |
| pf-04 | problem-framing | specific_user=4, measurable_constraint=4 | The club treasurer must keep the spring event budget within $250 before Friday. |
| pf-05 | problem-framing | specific_user=0, measurable_constraint=0 | Everyone can use the form. There is no limit on hours. |
| pf-06 | problem-framing | specific_user=4, measurable_constraint=4 | The food pantry coordinator can schedule no more than 12 volunteers each week. |
| pf-07 | problem-framing | specific_user=2, measurable_constraint=2 | Users want a cheaper system. |
| pf-08 | problem-framing | specific_user=4, measurable_constraint=0 | The night librarian needs the desk covered. |
| pf-09 | problem-framing | specific_user=0, measurable_constraint=4 | Keep the workshop under $40. |
| pf-10 | problem-framing | specific_user=4, measurable_constraint=4 | The graduate tutors must finish roster checks in 30 minutes. |
| rd-01 | readme-communication | correct_file=0, application=0, first_action=0 | Just guess and figure it out. |
| rd-02 | readme-communication | correct_file=2, application=0, first_action=0 | Open the spreadsheet. |
| rd-03 | readme-communication | correct_file=4, application=0, first_action=0 | Open shifts.xlsx. |
| rd-04 | readme-communication | correct_file=4, application=4, first_action=0 | Open shifts.xlsx in Excel. |
| rd-05 | readme-communication | correct_file=4, application=4, first_action=4 | Open shifts.xlsx in Excel. First select the Schedule sheet and enter Monday. |
| rd-06 | readme-communication | correct_file=0, application=4, first_action=2 | Use Excel, then click somewhere. |
| rd-07 | readme-communication | correct_file=0, application=2, first_action=0 | Do not open shifts.xlsx. Figure it out in some program. |
| rd-08 | readme-communication | correct_file=0, application=4, first_action=4 | Open attendance.xlsx in Google Sheets. First select the Attendance sheet and type the date. |
| rd-09 | readme-communication | correct_file=4, application=2, first_action=0 | The workbook is shifts.xlsx. A program can open it. |
| rd-10 | readme-communication | correct_file=4, application=4, first_action=4 | Open shifts.xlsx with LibreOffice. First navigate to the Hours sheet and enter the date in the Monday cell. |
| dc-01 | dcf-valuation | discount_direction=0, flow_sign=0, rate_choice=0 | Money later is just money. |
| dc-02 | dcf-valuation | discount_direction=4, flow_sign=2, rate_choice=2 | A higher discount rate lowers today's value of the clinic payment. |
| dc-03 | dcf-valuation | discount_direction=0, flow_sign=4, rate_choice=0 | The $1,000 is an inflow. |
| dc-04 | dcf-valuation | discount_direction=0, flow_sign=0, rate_choice=4 | Use a required return in the denominator. |
| dc-05 | dcf-valuation | discount_direction=4, flow_sign=4, rate_choice=4 | The clinic will receive $1,000, which is an inflow. A higher discount rate lowers today's value. The denominator should be a required return matched to the project's risk. |
| dc-06 | dcf-valuation | discount_direction=0, flow_sign=2, rate_choice=0 | A higher discount rate raises today's value of that future receipt. |
| dc-07 | dcf-valuation | discount_direction=0, flow_sign=0, rate_choice=0 | This payment is an outflow, so a higher discount rate makes the present value less negative. |
| dc-08 | dcf-valuation | discount_direction=0, flow_sign=4, rate_choice=2 | Discount the inflow at 10 percent. |
| dc-09 | dcf-valuation | discount_direction=0, flow_sign=0, rate_choice=2 | I would not call the receipt an inflow, and the rate does not change value. |
| dc-10 | dcf-valuation | discount_direction=4, flow_sign=4, rate_choice=4 | The city will pay $500, an outflow. A higher discount rate makes that future cost less negative today. Use a risk-free rate only if the payment is contractually certain; otherwise use a project cost of capital. |
