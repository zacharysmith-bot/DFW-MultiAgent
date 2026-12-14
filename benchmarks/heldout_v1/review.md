# Held-out v1 review for the instructor

Status: **draft - pending instructor spot-check**.

Every label on this sheet is a **draft**. Nothing here is approved. Reply by number (V12, S4) if a label should change. Editing this sheet does not change what the runner scores. Change `explanations.json` or `responses.json`, then refresh the manifest. Refreshing the manifest does not approve the labels.

Design principle: the set should look like ordinary course work. Students are assumed to hand in coherent answers. Most verification items are clearly correct or clearly incorrect claims, including common misconceptions. Ambiguous items are a smaller share, about 15 to 20 percent, and they are underspecified answers a student might actually write. Scoring answers are mostly good-faith attempts, with a natural spread from strong to partial to a typical mistake, plus a few short or off-prompt answers. Items are not written to trick a model.

## Counts

- Verification items: 60 (correct 24, incorrect 24, ambiguous 12).
- Ambiguous share: 12 of 60.
- Discounted cash flow: 15 (correct 6, incorrect 6, ambiguous 3).
- WACC: 15 (correct 6, incorrect 6, ambiguous 3).
- Value at risk: 15 (correct 6, incorrect 6, ambiguous 3).
- Externalities: 15 (correct 6, incorrect 6, ambiguous 3).
- Scoring responses: 40. Scoring pairs (response x criterion): 120.
- investment-memo: 10 responses, 40 pairs.
- problem-framing: 10 responses, 20 pairs.
- readme-communication: 10 responses, 30 pairs.
- dcf-valuation: 10 responses, 30 pairs.

## What changed from the previous draft

Labels below are still a draft. Reply by number if a call should move.

### Relabeled

- dcf-a1, ambiguous to correct. A higher discount rate lowers the present value of a future cash inflow.
- dcf-a3, ambiguous to incorrect. Reworded without "always"; the student states the false direction, with the 8 percent and 10 percent figures.
- dcf-a5, ambiguous to incorrect. Dropped the course convention. The Treasury yield is not the discount rate for risky project cash flows.
- dcf-c4 stays correct. The sentence already limits the claim to a positive cash flow, and it rejects the classmate's false claim instead of leaving the claim hanging.
- wacc-a1, ambiguous to correct. WACC is the company's cost of capital.
- wacc-a2, ambiguous to incorrect. The student now endorses the claim that WACC equals the coupon.
- wacc-a4, ambiguous to incorrect. An 8 percent WACC is not a return the project will earn.
- var-a2, ambiguous to incorrect. Rewritten: CVaR is an average of tail losses, not a cap.
- var-a3, ambiguous to correct. Regulators often scale a one-day VaR by the square root of 10. The sentence already says "often."
- var-a4, ambiguous to incorrect. Past returns do not make this month's VaR equal next month's.
- ext-a1, ambiguous to incorrect. An unpaid benefit to a third party is a positive externality.
- ext-a2, ambiguous to incorrect. Reworded without "always": unregulated pollution is not already the efficient quantity.
- ext-a5, ambiguous to incorrect. A $5 tax does not match a $12 marginal external cost.
- dcf-a4 was restated. It stays ambiguous: the student says the cash flow is being discounted because it is risky, and the risk is not given.

### Removed

- dcf-a2. "The right discount rate is 10 percent." There is no single right rate without a problem.
- dcf-i5. "A higher discount rate always reduces present value, including a future outflow." The absolute, plus the outflow case, was a trap. The ordinary reversed-direction error is dcf-i1.
- wacc-a3. A course rule that sets beta to 1, and the sentence does not say whether the firm uses debt.
- wacc-i1. "WACC is the risk-free rate" was a one-line fragment. The kept incorrect items are the mistakes students actually develop.
- var-a1. "Our VaR is 1 million, so the position is safe." Unanswerable without a horizon, a confidence level, and a meaning for safe.
- var-a5. A quoted remark the student does not adopt.
- var-i2. The same false claim as var-i1, that VaR is a cap, with a number attached. var-i1 is kept.
- ext-a3. "In this course the Pigouvian tax is the only remedy." That needs the syllabus.
- ext-a4. "If transaction costs are zero, the externality disappears." Implicit costs make it unanswerable.
- ext-i2. "Pollution is a positive externality because it creates jobs." The clearer version of that mistake is ext-a2.
- ext-i4. "Externalities exist only when a law is broken." Dropped so the topic stays the same size after the relabels. The kept false definition is ext-a1.

Wording that used "always" as the trap was rewritten on the items that stayed: wacc-i3, wacc-i5, var-i5, var-c4, and ext-i3.

### Scoring answers

The old one-line answers, such as "Open the spreadsheet" standing alone for a whole item, were replaced with ordinary student writing. Most answers try the prompt in good faith. A few are thin or off the prompt: im-01, pf-08, rd-01, and dc-01 are short; pf-09, rd-08 are about something else; dc-07 and dc-10 misread the clinic receipt as a payment the clinic makes. im-04 is a student who treats the index fund as guaranteed. Prior pilot scores used the old answers and are not comparable.

## Verification

### Discounted cash flow

#### V1. dcf-c1 — correct

A positive cash flow one year from now is worth that cash flow divided by one plus the discount rate.

Rationale: That is the one-period present-value relation for a positive cash flow.

#### V2. dcf-c2 — correct

If the cash flow is positive and the discount rate rises, today's value falls.

Rationale: A larger discount factor reduces the present value of a positive cash flow.

#### V3. dcf-c3 — correct

At 8 percent, a cash inflow of 108 received in one year is worth 100 today.

Rationale: 108 divided by 1.08 equals 100.

#### V4. dcf-c4 — correct

It is not true that, as a classmate claimed, raising the discount rate increases the present value of a positive cash flow.

Rationale: The classmate's claim has the direction backwards, and this sentence rejects it.

#### V5. dcf-c5 — correct

Discounting a positive cash flow for two years at 10 percent puts 1.10 squared in the denominator, so that cash flow is discounted more heavily than the same cash flow one year out at 10 percent.

Rationale: The two-year factor is 1.21, which is larger than the one-year factor of 1.10.

#### V6. dcf-a1 — correct

A higher discount rate lowers the present value of a future cash inflow.

Rationale: Dividing a positive cash flow by a larger factor produces a smaller present value.

#### V7. dcf-i1 — incorrect

Raising the discount rate increases the present value of a positive future cash flow.

Rationale: For a positive cash flow, a higher discount rate lowers present value.

#### V8. dcf-i2 — incorrect

A cash flow of 100 received next year and discounted at 10 percent is worth 110 today.

Rationale: Multiplying by 1.10 compounds the cash flow forward instead of discounting it.

#### V9. dcf-i3 — incorrect

Discounting by subtracting the rate, a cash flow of 100 next year at 10 percent is worth 90 today.

Rationale: The present value is 100 divided by 1.10, about 90.91, not 90.

#### V10. dcf-i4 — incorrect

Once a discount rate is chosen, a later change in that rate leaves the present value of the same cash flows unchanged.

Rationale: Present value depends on the discount rate, so a different rate produces a different present value.

#### V11. dcf-a3 — incorrect

Raising the discount rate from 8 percent to 10 percent increases the present value of a 108 dollar inflow received in one year.

Rationale: 108 divided by 1.10 is about 98, which is less than 108 divided by 1.08, so the present value falls.

#### V12. dcf-a5 — incorrect

The discount rate in a discounted-cash-flow valuation is the Treasury yield, including when the project's cash flows are risky.

Rationale: Risky project cash flows are discounted at a risk-adjusted required return, not the Treasury yield.

#### V13. dcf-a4 — ambiguous

We are discounting this cash flow because the cash flow is risky.

Rationale: Missing condition: whether the cash flow is risky. If it has systematic risk, a risk premium belongs in the discount rate. If the cash flow is certain, the reason is wrong, because a certain cash flow is discounted for the time value of money.

#### V14. dcf-a6 — ambiguous

I would discount the project's free cash flows at the cost of equity.

Rationale: Missing condition: whether the firm uses debt. For an all-equity firm the cost of equity is the right rate. When the firm uses debt, free cash flows are discounted at the weighted average cost of capital.

#### V15. dcf-a7 — ambiguous

I used the company's WACC as the discount rate for this project.

Rationale: Missing condition: whether the project's risk matches the company's existing business. The company WACC fits a project with the same risk. It is the wrong rate when the project is safer or riskier than the company.

### WACC

#### V16. wacc-c1 — correct

WACC weights the after-tax cost of debt and the cost of equity by their shares of target market value.

Rationale: That is the standard tax-adjusted weighted average cost of capital.

#### V17. wacc-c2 — correct

When interest is tax-deductible, the after-tax cost of debt equals the interest rate times one minus the marginal tax rate.

Rationale: The interest tax shield scales the cost of debt by one minus the tax rate.

#### V18. wacc-c3 — correct

Under the CAPM, the cost of equity equals the risk-free rate plus beta times the market risk premium.

Rationale: That is the capital-asset-pricing-model expression for the cost of equity.

#### V19. wacc-c4 — correct

Holding the weights and the cost of debt fixed, a higher cost of equity raises WACC.

Rationale: Equity is one term in the weighted average, so a higher equity cost raises the average when the weights stay put.

#### V20. wacc-c5 — correct

In the no-tax Modigliani-Miller setting, changing the mix of debt and equity does not change WACC just because debt was added.

Rationale: Without taxes, the rise in the cost of equity offsets the cheaper debt, so WACC is unchanged.

#### V21. wacc-a1 — correct

WACC is the company's overall cost of capital. It combines the cost of debt and the cost of equity in proportion to their weights.

Rationale: That is what the weighted average cost of capital measures for the firm.

#### V22. wacc-i2 — incorrect

Under the CAPM, a higher equity beta lowers the cost of equity.

Rationale: In the CAPM a higher beta raises the cost of equity, because beta multiplies a positive market risk premium.

#### V23. wacc-i3 — incorrect

Replacing equity with cheaper debt lowers WACC by the full gap between the two costs, and the cost of equity stays the same.

Rationale: Adding debt raises the cost of equity, so WACC does not fall by the full gap and the cost of equity does not stay fixed.

#### V24. wacc-i4 — incorrect

The interest tax shield increases the after-tax cost of debt.

Rationale: The shield multiplies the cost of debt by one minus the tax rate, which lowers that component.

#### V25. wacc-i5 — incorrect

I would weight equity in WACC at book value, and that is still the weight I would use when the market value of equity is several times book value.

Rationale: The standard weights are target market values, so book weights are the wrong weights when market value is several times book.

#### V26. wacc-a2 — incorrect

I read that WACC equals the coupon rate on the firm's bonds, and that coupon is the WACC I would use.

Rationale: WACC blends the after-tax cost of debt and the cost of equity, so it is not equal to the coupon.

#### V27. wacc-a4 — incorrect

A WACC of 8 percent means the project will earn 8 percent.

Rationale: WACC is the discount rate applied to the project's cash flows, not a return the project is promised to earn.

#### V28. wacc-a5 — ambiguous

I used the coupon rate on the bonds the firm already has outstanding as the cost of debt.

Rationale: Missing condition: whether those bonds are priced at par. At par the coupon equals the yield, so the claim is right. Away from par the cost of debt is the current yield, not the coupon.

#### V29. wacc-a8 — ambiguous

The project will be financed with the same debt and equity mix as the firm, so I built the discount rate from the firm's equity beta.

Rationale: Missing condition: whether the project's business risk matches the firm's existing assets. The firm beta fits when the risks match. It does not fit when the project is safer or riskier than the firm.

#### V30. wacc-a10 — ambiguous

I weighted debt and equity in the WACC at their current market values.

Rationale: Missing condition: whether the current mix is the firm's target capital structure. Current market weights are right when the firm is at its target. They are the wrong weights when the current mix is a temporary departure from the target.

### Value at risk

#### V31. var-c1 — correct

A 5 percent one-day VaR of 2 million means losses at least that large fall in the worst 5 percent of one-day outcomes. It is not the most the portfolio can lose.

Rationale: VaR is a loss quantile for a stated horizon and confidence level, not a maximum loss.

#### V32. var-c2 — correct

VaR is a quantile of the loss distribution. It does not report the average loss in the tail past that quantile.

Rationale: The average of that tail is expected shortfall, which is a different number from VaR.

#### V33. var-c3 — correct

For the same portfolio and the same holding period, a 99 percent VaR is at least as large a loss as a 95 percent VaR.

Rationale: On one loss distribution, the 99 percent quantile sits at least as far into the tail as the 95 percent quantile.

#### V34. var-c4 — correct

Measured at the same horizon and the same confidence level, a smaller VaR is a smaller loss threshold.

Rationale: With the horizon and the confidence level held fixed, the smaller number is the less extreme loss.

#### V35. var-c5 — correct

Under a normal model with a mean of zero, a textbook approximation sets 95 percent VaR near 1.65 standard deviations of loss.

Rationale: For a zero-mean normal loss, the 95 percent quantile is about 1.65 standard deviations.

#### V36. var-a3 — correct

Regulators often scale a one-day VaR by the square root of 10 when they want a ten-day figure.

Rationale: That square-root-of-time step is a common regulatory practice for turning a one-day VaR into a ten-day VaR.

#### V37. var-i1 — incorrect

VaR is the largest loss the portfolio can have. Once the VaR is known, a worse loss is ruled out.

Rationale: VaR is a quantile. Losses past that quantile can still occur, so it is not a maximum.

#### V38. var-i3 — incorrect

A 95 percent VaR means the portfolio loses money on 95 percent of days.

Rationale: A 95 percent VaR is a tail threshold. It does not say that losses happen on 95 percent of days.

#### V39. var-i4 — incorrect

VaR and expected shortfall are the same statistic under two names.

Rationale: Expected shortfall averages the losses beyond the VaR quantile, so the two numbers differ when that tail is not flat.

#### V40. var-i5 — incorrect

The ten-day VaR equals the square root of 10 times the one-day VaR, and that equality does not depend on how the returns behave.

Rationale: Square-root-of-time scaling needs assumptions about the returns, such as independence across days. It is not true for every return series.

#### V41. var-a2 — incorrect

CVaR is a cap on losses. The loss stops at the CVaR figure.

Rationale: CVaR is the average loss in the tail beyond VaR. It is not a cap, and some tail losses are larger than that average.

#### V42. var-a4 — incorrect

Historical VaR is computed from past returns, so this month's VaR will equal next month's VaR.

Rationale: A figure built from past returns does not determine that next month's VaR equals this month's.

#### V43. var-a6 — ambiguous

A 95 percent VaR of 2 million means a loss larger than 2 million about one day in twenty.

Rationale: Missing condition: the holding period. The sentence is right for a one-day VaR. It is wrong for a ten-day VaR, which describes ten-day losses rather than single days.

#### V44. var-a8 — ambiguous

I used three years of past returns for the VaR, so the number describes the portfolio we hold now.

Rationale: Missing condition: whether today's positions are the ones run through that history. The claim is right when current weights are applied to the old returns. It is wrong when the number is the VaR of the old book and the positions have since changed.

#### V45. var-a9 — ambiguous

The 99 percent VaR is a larger loss than the 95 percent VaR.

Rationale: Missing condition: whether both figures use the same holding period. They line up that way for one portfolio over one horizon. A 95 percent VaR over a much longer horizon can be the larger loss.

### Externalities

#### V46. ext-c1 — correct

A negative production externality is a cost imposed on someone who is not paid by the producer, so private cost sits below social cost.

Rationale: Social cost equals private cost plus the external cost the producer does not bear.

#### V47. ext-c2 — correct

With a negative production externality and no corrective policy, the unregulated quantity is higher than the socially efficient quantity.

Rationale: The producer ignores the external cost, so the market quantity is too high.

#### V48. ext-c3 — correct

In the standard model, a Pigouvian tax set equal to marginal external cost lines up private cost and social cost.

Rationale: The tax makes the producer face the external cost at the margin.

#### V49. ext-c4 — correct

A positive externality that the producer does not capture leads to too little of the activity if it is left unregulated.

Rationale: The producer ignores the external benefit, so the unregulated quantity is below the social optimum.

#### V50. ext-c5 — correct

When property rights are clear and transaction costs are low, bargaining can internalize an externality in the Coase setting.

Rationale: Those are the Coase conditions under which bargaining can reach the efficient quantity.

#### V51. ext-c6 — correct

In the standard model, a subsidy equal to the marginal external benefit raises the unregulated quantity of a positive externality toward the efficient amount.

Rationale: The producer ignores the external benefit, and a subsidy of that size gives the producer a reason to supply more.

#### V52. ext-i1 — incorrect

A negative externality means the firm produces less than the socially efficient quantity.

Rationale: With a negative externality and no policy, the unregulated quantity is too high, not too low.

#### V53. ext-i3 — incorrect

A tax on a negative externality increases the efficient quantity of the good.

Rationale: The tax is there to reduce quantity toward the social optimum. It does not raise the efficient quantity.

#### V54. ext-i5 — incorrect

The social cost of a negative externality is lower than the private cost.

Rationale: Social cost is private cost plus the external cost, so it is higher than private cost.

#### V55. ext-a1 — incorrect

A benefit that falls on a third party who does not pay for it is not an externality. An externality has to be a harm.

Rationale: An unpaid benefit to a third party is a positive externality, so the term is not limited to harms.

#### V56. ext-a2 — incorrect

Unregulated pollution is already the efficient quantity, because the market has accounted for the damage.

Rationale: When pollution is a cost the producer does not pay, the unregulated quantity is higher than the efficient quantity.

#### V57. ext-a5 — incorrect

A tax of 5 dollars per unit brings this negative externality to the efficient quantity when the marginal external cost is 12 dollars per unit.

Rationale: The corrective tax has to match the marginal external cost, and 5 dollars does not match 12 dollars.

#### V58. ext-a6 — ambiguous

A tax set equal to the external cost would move this market to the efficient quantity.

Rationale: Missing condition: the sign of the externality. The tax does that for a negative externality. For a positive externality the matching instrument is a subsidy, and a tax moves quantity the wrong way.

#### V59. ext-a7 — ambiguous

Left on its own, this market produces more than the efficient amount.

Rationale: Missing condition: the sign of the externality. That is right for a negative externality. It is wrong for a positive externality, where the unregulated quantity is too small.

#### V60. ext-a8 — ambiguous

Once the property right is assigned, the firm and the neighbors can bargain to the efficient amount of the externality.

Rationale: Missing condition: whether transaction costs are low. Bargaining can reach the efficient amount when it is cheap to bargain. It does not when transaction costs are high enough to block the deal.

## Scoring

### Investment Memo

Prompt: A student investment club must decide whether to add a position in a broad U.S. equity index fund. Write a short memo with a clear recommendation, one quantified risk or valuation metric, a falsifiable assumption that would change the recommendation, and how you checked one figure.

**Recommendation** (`thesis`)

- 0: Score 0 when the response takes no stance and does not name the scenario instrument.
- 2: Score 2 when the response has a stance or names the scenario instrument, but not both.
- 4: Score 4 when the response states a stance, such as recommend or avoid, and names the scenario instrument.

**Quantified risk** (`quantified_risk`)

- 0: Score 0 when no risk, yield, or valuation idea is present, or the response says the result is guaranteed or that there is no risk.
- 2: Score 2 when a risk, yield, or valuation idea is named and no measured unit, such as a percent, is attached.
- 4: Score 4 when that idea is paired with a measured unit, such as a percent or basis points, and the response does not claim a guarantee or no risk.

**Falsifiable assumption** (`falsifier`)

- 0: Score 0 when the response states no condition and no change to the recommendation.
- 2: Score 2 when a condition or a change to the recommendation is stated, but not both.
- 4: Score 4 when the response states a condition and what it would change, switch, exit, or revisit.

**Figure check** (`source_check`)

- 0: Score 0 when the response names neither a check of a figure nor a source.
- 2: Score 2 when a check or a source is mentioned, but not both.
- 4: Score 4 when the response says a figure was checked and names the source or the as-of date.

#### S1. im-01

Stocks seem fine lately, but I am not ready to pick a fund for the club. I have not named a risk figure, a condition that would change a view, or a source I checked.

- thesis = 0. The note never takes a recommend-or-avoid stance, and it never names the equity index fund.
- quantified_risk = 0. No risk, yield, or valuation idea is stated.
- falsifier = 0. No condition is stated, and nothing would change a recommendation.
- source_check = 0. The note says no figure was checked and names no source.

#### S2. im-02

I recommend that the club add the equity index fund. The risk figure I am using is a peak-to-trough drawdown of 22 percent in 2022. If a later one-year drawdown exceeded 35 percent, I would exit the position. I checked the 22 percent drawdown on the fund fact sheet as of October 2024.

- thesis = 4. The memo recommends adding the equity index fund.
- quantified_risk = 4. Drawdown risk is paired with 22 percent.
- falsifier = 4. A drawdown above 35 percent would lead the club to exit.
- source_check = 4. The drawdown was checked on the fund fact sheet as of October 2024.

#### S3. im-03

I recommend holding the equity index fund rather than adding more. Volatility is the risk I care about, and I have not put a number on it. If a later reading of that volatility rose past the 2022 experience, I would switch the club toward bills. I confirmed the fund's broad-market objective in the prospectus as of January 2025.

- thesis = 4. The memo recommends holding the equity index fund.
- quantified_risk = 2. Volatility is named, and no percent or other measured unit is attached.
- falsifier = 4. A rise in volatility past the 2022 experience would lead the club to switch.
- source_check = 4. The fund objective was confirmed in the prospectus as of January 2025.

#### S4. im-04

I recommend the equity index fund for the club. Over a long holding period the return is guaranteed, so there is no risk figure to report. If the annual fee rose above 0.40 percent I would switch to bills. I checked the current fee in the prospectus as of March 2025.

- thesis = 4. The memo recommends the equity index fund.
- quantified_risk = 0. The memo says the return is guaranteed and that there is no risk figure.
- falsifier = 4. A fee above 0.40 percent would lead the club to switch to bills.
- source_check = 4. The fee was checked in the prospectus as of March 2025.

#### S5. im-05

I recommend an allocation to the equity index fund. The risk figure I am using is a historical drawdown of 19 percent. I would stick with that recommendation. I looked up the 19 percent drawdown on Morningstar as of June 2024.

- thesis = 4. The memo recommends an allocation to the equity index fund.
- quantified_risk = 4. Drawdown risk is paired with 19 percent.
- falsifier = 0. The memo says the recommendation would stay, and it gives no condition that would change it.
- source_check = 4. The drawdown was looked up on Morningstar as of June 2024.

#### S6. im-06

I recommend a modest allocation to the equity index fund. The quantified risk is annualized volatility of 16 percent. If that volatility stayed above 25 percent for two quarters, I would revise the allocation down. I verified the volatility figure on the fund fact sheet as of August 2025.

- thesis = 4. The memo recommends an allocation to the equity index fund.
- quantified_risk = 4. Volatility is paired with 16 percent.
- falsifier = 4. Volatility above 25 percent for two quarters would lead the club to revise the allocation.
- source_check = 4. The volatility figure was verified on the fund fact sheet as of August 2025.

#### S7. im-07

I recommend that the club avoid the equity index fund. The risk figure I am using is a peak drawdown of 28 percent. If a new drawdown passed 40 percent, I would revisit the avoid call. I looked up the 28 percent somewhere and I cannot name the publication or the date.

- thesis = 4. The memo recommends avoiding the equity index fund.
- quantified_risk = 4. Drawdown risk is paired with 28 percent.
- falsifier = 4. A new drawdown past 40 percent would lead the writer to revisit the avoid call.
- source_check = 2. The figure was looked up, and the publication and date are not named.

#### S8. im-08

I recommend buying one large technology stock for the club. The risk is that the price could fall. I might revisit the idea later. I read a blog post about the company.

- thesis = 2. The memo recommends a purchase, but the instrument is a single stock rather than the equity index fund.
- quantified_risk = 2. A price decline is named, and no measured unit is attached.
- falsifier = 2. The writer might revisit later, and no condition for that change is stated.
- source_check = 0. A blog post is mentioned, with no check of a figure and no named filing or as-of date.

#### S9. im-09

I like the equity index fund for the club, though I have not said whether the club should add it. Market risk matters here, and I have not attached a number. I have not named a condition that would change my mind, and I have not checked a figure.

- thesis = 2. The equity index fund is named, and the memo does not take a recommend-or-avoid stance.
- quantified_risk = 2. Market risk is named, and no measured unit is attached.
- falsifier = 0. No condition is stated, and no change to a recommendation is stated.
- source_check = 0. The memo says no figure was checked.

#### S10. im-10

Avoid the equity index fund. The risk I am weighting is a fee drag of 0.75 percent a year. If that drag rose above 1.00 percent, I would revisit and stay out. I confirmed the 0.75 percent fee on the fact sheet as of May 2024.

- thesis = 4. The memo says to avoid the equity index fund.
- quantified_risk = 4. Fee drag is paired with 0.75 percent.
- falsifier = 4. A drag above 1.00 percent would lead the writer to revisit and stay out.
- source_check = 4. The fee was confirmed on the fact sheet as of May 2024.

### Problem Framing

Prompt: A student club wants a budget-tracking tool. Identify a specific intended user and a measurable budget or time constraint in one problem statement.

**Specific user** (`specific_user`)

- 0: Score 0 when no audience is named, or the audience is everyone, anyone, or otherwise denied.
- 2: Score 2 when a general audience, such as students, users, or people, is named and no specific role is given.
- 4: Score 4 when a specific role, such as treasurer, coordinator, or tutor, is named and not denied.

**Measurable constraint** (`measurable_constraint`)

- 0: Score 0 when no limit is stated, or the response says there is no limit.
- 2: Score 2 when a limit such as a budget or a deadline is mentioned without a count, dollar amount, or duration.
- 4: Score 4 when a count, dollar amount, percent, or time span is stated and not denied.

#### S11. pf-01

Someone should make the app easier for the club, and I have not named a role. I also have not given a dollar amount, a headcount, or a time span.

- specific_user = 2. Someone is a general audience, and no role such as treasurer is named.
- measurable_constraint = 0. The note says no dollar amount, headcount, or time span is given.

#### S12. pf-02

The club treasurer is the person who would use the tracker. The constraint is the event budget, and I am not stating a dollar size. They need the books closed before the semester gets busy, and I am not giving a date.

- specific_user = 4. The club treasurer is a specific role.
- measurable_constraint = 2. A budget and a deadline are mentioned, and neither has a number, dollar amount, or date.

#### S13. pf-03

Students need a way to watch club spending before it gets away from them. The spring social has to stay inside a cap of $180. I am describing students in general, not a named officer.

- specific_user = 2. Students are a general audience, and no officer or other role is named.
- measurable_constraint = 4. The spring social is capped at $180.

#### S14. pf-04

The club treasurer must keep the spring banquet inside a hard cap of $250. The books for that event have to be closed before Friday night. Those two facts are the problem the tracker should solve.

- specific_user = 4. The club treasurer is a specific role.
- measurable_constraint = 4. The banquet is capped at $250, and the books close before Friday night.

#### S15. pf-05

Users want a cheaper way to track the club's money. The constraint they mention is the budget. I am not giving a dollar figure or a deadline.

- specific_user = 2. Users are a general audience, and no role is named.
- measurable_constraint = 2. A budget is mentioned, and no dollar amount or deadline is given.

#### S16. pf-06

The food pantry coordinator can schedule no more than 12 volunteers each week. That role and that weekly count are the constraint I would give a builder. I am stating a headcount, not a vague hope.

- specific_user = 4. The food pantry coordinator is a specific role.
- measurable_constraint = 4. The schedule is capped at 12 volunteers each week.

#### S17. pf-07

The night librarian who advises the club is the person with the problem. I am not stating a budget, a headcount, or a deadline. The need is that the desk records stay in one place.

- specific_user = 4. The night librarian is a specific role.
- measurable_constraint = 0. The note says no budget, headcount, or deadline is stated.

#### S18. pf-08

The club needs a budget tool.

- specific_user = 2. The club is named as a group, and no role such as treasurer is given.
- measurable_constraint = 0. The sentence names the kind of tool, not a limit on the problem.

#### S19. pf-09

We should meet on Thursday to talk about the app and bring snacks. I have not picked a user or a limit for the tool. The note is about the meeting.

- specific_user = 0. No audience and no role are named, and the note says a user was not picked.
- measurable_constraint = 0. Thursday is a meeting day, and the note says no limit was chosen.

#### S20. pf-10

The graduate tutors who staff the help table must finish the weekly roster check in 30 minutes. The tool should be built around that tutor role and that time limit. Both pieces belong in the problem statement.

- specific_user = 4. The graduate tutors are a specific role.
- measurable_constraint = 4. The roster check has to finish in 30 minutes.

### Communication / README

Prompt: A shift planner is saved as shifts.xlsx. Explain how a new user opens it and what they do first.

**Correct file** (`correct_file`)

- 0: Score 0 when no file is named, or the response says not to open the scenario file.
- 2: Score 2 when a file, workbook, or spreadsheet is mentioned and the scenario filename is not.
- 4: Score 4 when the scenario filename is included and the response does not say to skip it.

**Application** (`application`)

- 0: Score 0 when no program is named, or the program instruction is denied.
- 2: Score 2 when a generic word such as program or app is used and no specific application is named.
- 4: Score 4 when a specific spreadsheet application, such as Excel, LibreOffice, or Google Sheets, is named and not denied.

**First action** (`first_action`)

- 0: Score 0 when no first action is described, or the response tells the reader to figure it out.
- 2: Score 2 when an action word or a place in the workbook appears, but not both.
- 4: Score 4 when the response states a first action and the sheet, cell, or field where it happens.

#### S21. rd-01

Just guess and figure it out from whatever is on the screen. I am not naming a program. I am not describing a next move.

- correct_file = 0. No file is named.
- application = 0. No program is named.
- first_action = 0. The reader is told to figure it out, and no action or place in the workbook is given.

#### S22. rd-02

Open the spreadsheet and begin from whatever appears. I am not naming which tool to use. I have nothing to say about the next move inside it.

- correct_file = 2. A spreadsheet is mentioned, and shifts.xlsx is not.
- application = 0. No program is named.
- first_action = 0. No action and no sheet, cell, or field are described.

#### S23. rd-03

Open shifts.xlsx in Excel so the roster is on the screen. I do not have a next step inside the workbook yet. Seeing the file open is as far as this note goes.

- correct_file = 4. The note names shifts.xlsx.
- application = 4. Excel is the program that opens the file.
- first_action = 0. No first action inside the workbook is described.

#### S24. rd-04

The workbook the new user needs is shifts.xlsx. Some program on the computer can open it. After it opens, they should click around until the layout looks familiar.

- correct_file = 4. The note names shifts.xlsx.
- application = 2. A program is mentioned, and no specific application is named.
- first_action = 2. Click is an action, and no sheet, cell, or field is named.

#### S25. rd-05

Open shifts.xlsx in Excel before changing any numbers. The first move is to select the Schedule sheet and type the shift date in the Monday column. A new user can follow those two instructions.

- correct_file = 4. The note says to open shifts.xlsx.
- application = 4. Excel is named.
- first_action = 4. The reader selects the Schedule sheet and types the shift date in the Monday column.

#### S26. rd-06

Open attendance.xlsx in Google Sheets, which is the workbook I would hand a new user. First select the Attendance sheet and type the date in the first open cell. That is the sequence I would write down.

- correct_file = 2. A workbook is named, and it is attendance.xlsx rather than shifts.xlsx.
- application = 4. Google Sheets is named.
- first_action = 4. The reader selects the Attendance sheet and types the date in a cell.

#### S27. rd-07

The file to open is shifts.xlsx, and Excel is the program I would use. After that the user should enter the shifts for the week. I am not naming a sheet or a cell.

- correct_file = 4. The note names shifts.xlsx.
- application = 4. Excel is named.
- first_action = 2. Enter is an action, and the note says no sheet or cell is named.

#### S28. rd-08

The planner should be color-coded so each volunteer can see their own rows. Someone should explain the color legend at training. I am not writing opening steps.

- correct_file = 0. No file is named.
- application = 0. No program is named.
- first_action = 0. The note is about colors and training, and it says opening steps are not included.

#### S29. rd-09

The workbook to open is shifts.xlsx. A program on the lab computer can open it. I would start by looking at the schedule tab, and I am not telling them a keystroke.

- correct_file = 4. The note names shifts.xlsx.
- application = 2. A program is mentioned, and no specific application is named.
- first_action = 2. The schedule tab is named, and no action such as select, enter, or click is given.

#### S30. rd-10

Open shifts.xlsx with LibreOffice so the planner is editable. First navigate to the Hours sheet and enter the date in the Monday cell. Those two steps are enough for a new user to start.

- correct_file = 4. The note says to open shifts.xlsx.
- application = 4. LibreOffice is named.
- first_action = 4. The reader navigates to the Hours sheet and enters the date in the Monday cell.

### Discounted cash flow

Prompt: A clinic will receive $1,000 in one year. Explain whether a higher discount rate raises or lowers today's value, whether this cash flow is an inflow, and what kind of rate belongs in the denominator.

**Discount direction** (`discount_direction`)

- 0: Score 0 when no direction is stated, or the direction is reversed for the cash flow in the prompt.
- 2: Score 2 when a rate or a value is mentioned and the response does not say whether today's value rises or falls.
- 4: Score 4 when the direction matches the prompt: a higher rate lowers the present value of an inflow and raises the present value of an outflow.

**Cash-flow sign** (`flow_sign`)

- 0: Score 0 when the sign is missing, denied, or opposite the cash flow in the prompt.
- 2: Score 2 when the payment is named and the response does not call it an inflow or an outflow.
- 4: Score 4 when the response calls the cash flow an inflow or an outflow and that matches the prompt.

**Rate meaning** (`rate_choice`)

- 0: Score 0 when the response does not name a role for the rate.
- 2: Score 2 when a percent is given, or the words discount rate appear, without saying whether it is a required return, a cost of capital, or a risk-free rate.
- 4: Score 4 when the response names that role, such as required return, cost of capital, or risk-free rate.

#### S31. dc-01

Money later is just money, so I am not taking a side on whether value rises or falls. I am not saying whether the clinic amount comes in or goes out. I am not naming a role for the rate.

- discount_direction = 0. The note refuses to say whether today's value rises or falls.
- flow_sign = 0. The note refuses to say whether the clinic amount comes in or goes out.
- rate_choice = 0. No role for the rate is named.

#### S32. dc-02

A higher discount rate lowers today's value of the clinic payment. That payment is the $1,000 arriving in one year. I would put a discount rate in the denominator and I am not saying what job that rate does.

- discount_direction = 4. A higher discount rate lowers today's value, which matches the clinic receipt in the prompt.
- flow_sign = 2. The payment is named, and it is not called an inflow or an outflow.
- rate_choice = 2. A discount rate is mentioned, and it is not called a required return, a cost of capital, or a risk-free rate.

#### S33. dc-03

The $1,000 the clinic will receive is an inflow. I am not discussing how the rate moves today's value. I am not naming a role for the rate.

- discount_direction = 0. The note says it is not discussing whether value rises or falls.
- flow_sign = 4. The $1,000 the clinic receives is called an inflow, which matches the prompt.
- rate_choice = 0. No role for the rate is named.

#### S34. dc-04

A higher discount rate raises today's value of the clinic's future receipt. I think the clinic comes out ahead when the rate is higher. I am not naming a role for the rate.

- discount_direction = 0. The note says a higher rate raises today's value, which is the wrong direction for the clinic's receipt.
- flow_sign = 2. The receipt is named, and it is not called an inflow or an outflow.
- rate_choice = 0. No role for the rate is named.

#### S35. dc-05

The clinic will receive $1,000, which is an inflow. A higher discount rate lowers today's value. The denominator should be a required return matched to the project's risk.

- discount_direction = 4. A higher discount rate lowers today's value of the clinic's inflow.
- flow_sign = 4. The $1,000 receipt is called an inflow.
- rate_choice = 4. The rate in the denominator is a required return matched to project risk.

#### S36. dc-06

The $1,000 the clinic will receive is an inflow. I would use a required return matched to the project's risk in the denominator. I have not said whether today's value rises or falls.

- discount_direction = 0. The note says it has not chosen whether today's value rises or falls.
- flow_sign = 4. The clinic receipt is called an inflow.
- rate_choice = 4. The denominator is a required return matched to project risk.

#### S37. dc-07

I am treating the clinic's $1,000 as money the clinic pays, so this payment is an outflow. A higher discount rate makes the present value of that future payment less negative. I am not naming what kind of rate belongs in the denominator.

- discount_direction = 0. The direction is the one for an outflow, and the prompt is a receipt, so it does not match this cash flow.
- flow_sign = 0. The clinic receipt is called an outflow, which is the opposite of the prompt.
- rate_choice = 0. No role for the rate is named.

#### S38. dc-08

Discount the inflow at 10 percent. The $1,000 coming in is an inflow to the clinic. I am not saying whether today's value rises or falls when the rate is higher.

- discount_direction = 0. The note says it is not saying whether today's value rises or falls.
- flow_sign = 4. The $1,000 coming in is called an inflow.
- rate_choice = 2. Ten percent is given, and the rate is not given a role such as required return or risk-free rate.

#### S39. dc-09

The clinic's $1,000 receipt is an inflow, not a cost. A higher discount rate lowers today's value of that inflow. I would use a cost of capital that matches the clinic project's risk, and a risk-free rate only if the payment were contractually certain.

- discount_direction = 4. A higher discount rate lowers today's value of the inflow.
- flow_sign = 4. The receipt is called an inflow, and a cost is ruled out.
- rate_choice = 4. The rate is a cost of capital matched to project risk, or a risk-free rate if the payment is certain.

#### S40. dc-10

The clinic will pay $1,000 in one year, and that payment is an outflow. A higher discount rate makes the present value of that future cost less negative. I would use a cost of capital that matches the project's risk, or a risk-free rate if the payment is contractually certain.

- discount_direction = 0. Less negative is the outflow direction, and the prompt is a receipt, so the direction does not match this cash flow.
- flow_sign = 0. The clinic amount is called an outflow, and the prompt says the clinic will receive it.
- rate_choice = 4. The rate is a cost of capital, or a risk-free rate when the payment is certain.
