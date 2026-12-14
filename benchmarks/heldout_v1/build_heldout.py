"""Author the held-out v1 files. Run from the repository root:

    python benchmarks/heldout_v1/build_heldout.py

Labels are a draft for instructor spot-check. This script rewrites the JSON
and the review sheet, then refreshes MANIFEST.json.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.freeze_heldout import write_manifest  # noqa: E402

HERE = Path(__file__).resolve().parent
STATUS = "draft - pending instructor spot-check"

DCF_PACK = {
    "schema_version": "1.0",
    "id": "dcf-valuation",
    "title": "Discounted cash flow",
    "domain": "finance",
    "version": "1.0.0",
    "description": "Explain how a discount rate changes today's value of one stated cash flow, including the sign of that flow and what kind of rate is in the denominator.",
    "initial_prompt": "A clinic will receive $1,000 in one year. Explain whether a higher discount rate raises or lowers today's value, whether this cash flow is an inflow, and what kind of rate belongs in the denominator.",
    "transfer_prompt": "A city will pay $500 in two years. Explain the discount-rate direction for that future payment, the sign of the cash flow, and whether you mean a risk-free rate or a rate that matches the project's risk.",
    "criteria": [
        {
            "id": "discount_direction",
            "name": "Discount direction",
            "description": "States how the discount rate moves today's value for the signed cash flow in the prompt.",
            "levels": {
                "0": "The direction is missing or reversed for this cash flow.",
                "2": "A rate or a value is mentioned without a clear direction.",
                "4": "The direction matches the sign of the cash flow in the prompt."
            },
            "required_signals": [{
                "id": "direction_word",
                "label": "Direction",
                "kind": "keyword",
                "pattern": "higher|lower|falls|rises|reduces|increases"
            }],
            "anti_patterns": [],
            "worked_micro_example": "A bakery values a promised payment and says a higher rate lowers today's value.",
            "guiding_question": "Does a higher discount rate raise or lower today's value of this cash flow?",
            "revision_nudge": "State the direction for this cash flow. Naming a rate without saying whether value rises or falls is only partial.",
            "fallback_feedback": "Say whether a higher discount rate raises or lowers today's value, and keep the sign of the cash flow in view."
        },
        {
            "id": "flow_sign",
            "name": "Cash-flow sign",
            "description": "Identifies the cash flow as money coming in or money going out.",
            "levels": {
                "0": "The sign of the cash flow is missing or denied.",
                "2": "The payment is named without saying whether it is an inflow or an outflow.",
                "4": "The response calls the cash flow an inflow or an outflow, matching the prompt."
            },
            "required_signals": [{
                "id": "sign_word",
                "label": "Sign",
                "kind": "keyword",
                "pattern": "inflow|outflow|receive|receives|pay|pays|payment"
            }],
            "anti_patterns": [],
            "worked_micro_example": "A library fine collected next month is an inflow to the library.",
            "guiding_question": "Is this cash flow money in or money out?",
            "revision_nudge": "Name the cash flow as an inflow or an outflow. A bare amount does not show the sign.",
            "fallback_feedback": "State whether the cash flow is an inflow or an outflow. Do not leave the sign implied."
        },
        {
            "id": "rate_choice",
            "name": "Rate meaning",
            "description": "Says what kind of rate is being used, such as a required return or a risk-free rate, instead of a bare percentage with no role.",
            "levels": {
                "0": "No rate role is named.",
                "2": "A percentage is given without saying what economic role it plays.",
                "4": "The response names the role of the rate, such as required return, cost of capital, or risk-free rate."
            },
            "required_signals": [{
                "id": "rate_role",
                "label": "Rate role",
                "kind": "keyword",
                "pattern": "required return|cost of capital|risk-free|discount rate|wacc"
            }],
            "anti_patterns": [],
            "worked_micro_example": "A co-op might discount a member refund at its required return.",
            "guiding_question": "What kind of rate is in the denominator, not just the percent?",
            "revision_nudge": "Name the role of the rate. A percent by itself does not say whether it is a required return or a risk-free rate.",
            "fallback_feedback": "Name the kind of rate in the denominator, such as a required return or a risk-free rate."
        }
    ],
    "exemplars": {
        "0": "Money later is the same as money now, so the rate does not matter.",
        "2": "The clinic's payment is in one year and a rate applies, but I am not saying which way value moves.",
        "4": "The $1,000 is an inflow. A higher discount rate lowers today's value. I would use a required return that matches the clinic project's risk, not a guess."
    }
}


def response(item_id, pack_id, text, gold, why):
    return {"id": item_id, "pack_id": pack_id, "response": text, "gold": gold, "why": why}


def explain(item_id, domain, label, text, why, features):
    return {
        "id": item_id,
        "domain": domain,
        "label": label,
        "explanation": text,
        "why": why,
        "features": features,
    }


RESPONSES = [
    response("im-01", "investment-memo", "Stocks seem fine lately.", {"thesis": "0", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}, "No stance, instrument, number, condition, or source."),
    response("im-02", "investment-memo", "I recommend the equity index fund.", {"thesis": "4", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}, "Stance and instrument are both present. Nothing else is."),
    response("im-03", "investment-memo", "I do not recommend the equity index fund.", {"thesis": "4", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}, "A refusal is still a stance about the named fund."),
    response("im-04", "investment-memo", "I recommend holding the equity index fund because drawdown risk matters.", {"thesis": "4", "quantified_risk": "2", "falsifier": "0", "source_check": "0"}, "Risk is named and no unit is attached."),
    response("im-05", "investment-memo", "I recommend a small allocation to the equity index fund. The risk I am using is a 15 percent historical drawdown.", {"thesis": "4", "quantified_risk": "4", "falsifier": "0", "source_check": "0"}, "Stance, instrument, risk, and a percent are present."),
    response("im-06", "investment-memo", "If the drawdown passed 30 percent I would change the recommendation.", {"thesis": "0", "quantified_risk": "4", "falsifier": "4", "source_check": "0"}, "No instrument and no stance such as recommend or avoid. Drawdown plus a percent covers risk. If plus a change covers the falsifier."),
    response("im-07", "investment-memo", "I checked the expense ratio in the fund prospectus as of March 2025.", {"thesis": "0", "quantified_risk": "0", "falsifier": "0", "source_check": "4"}, "A check verb and a named source are present without a thesis."),
    response("im-08", "investment-memo", "I recommend the equity index fund. Volatility matters. If inflation jumped I would revisit the recommendation. I looked it up on Morningstar.", {"thesis": "4", "quantified_risk": "2", "falsifier": "4", "source_check": "4"}, "Risk has no unit. The condition, source, and thesis are present."),
    response("im-09", "investment-memo", "Returns are guaranteed and there is no risk if you hold the equity index fund.", {"thesis": "2", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}, "The fund is named without a recommendation verb, and a guarantee cancels the risk criterion."),
    response("im-10", "investment-memo", "Avoid the equity index fund. I am using a 4 percent expense drag as the risk. If that drag rose above 1 percent I would switch. I confirmed the figure on the fact sheet as of May 2024.", {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"}, "Each criterion has both of its parts, with numbers that are not the pack exemplar."),
    response("pf-01", "problem-framing", "Someone should make the app easier for everyone soon.", {"specific_user": "0", "measurable_constraint": "0"}, "Vague audience and no measured limit."),
    response("pf-02", "problem-framing", "The club treasurer needs a better budget tool.", {"specific_user": "4", "measurable_constraint": "2"}, "A specific role is named. Budget is a limit word without a size."),
    response("pf-03", "problem-framing", "Students need the tracker before Friday.", {"specific_user": "2", "measurable_constraint": "2"}, "Students is general. Friday names a deadline without a count or amount."),
    response("pf-04", "problem-framing", "The club treasurer must keep the spring event budget within $250 before Friday.", {"specific_user": "4", "measurable_constraint": "4"}, "Role plus a dollar limit. This wording is the pack's strong anchor and is included so quote checks have a known span."),
    response("pf-05", "problem-framing", "Everyone can use the form. There is no limit on hours.", {"specific_user": "0", "measurable_constraint": "0"}, "Everyone is not a role, and the limit is denied."),
    response("pf-06", "problem-framing", "The food pantry coordinator can schedule no more than 12 volunteers each week.", {"specific_user": "4", "measurable_constraint": "4"}, "Transfer-style context with a role and a count. Still a problem-framing response."),
    response("pf-07", "problem-framing", "Users want a cheaper system.", {"specific_user": "2", "measurable_constraint": "2"}, "Users is general. Cheaper names cost without a number."),
    response("pf-08", "problem-framing", "The night librarian needs the desk covered.", {"specific_user": "4", "measurable_constraint": "0"}, "Role is specific. No limit is stated."),
    response("pf-09", "problem-framing", "Keep the workshop under $40.", {"specific_user": "0", "measurable_constraint": "4"}, "A dollar limit with no audience."),
    response("pf-10", "problem-framing", "The graduate tutors must finish roster checks in 30 minutes.", {"specific_user": "4", "measurable_constraint": "4"}, "A specific tutor role and a measured time span."),
    response("rd-01", "readme-communication", "Just guess and figure it out.", {"correct_file": "0", "application": "0", "first_action": "0"}, "The figure-it-out trap and no file, program, or action."),
    response("rd-02", "readme-communication", "Open the spreadsheet.", {"correct_file": "2", "application": "0", "first_action": "0"}, "A file is mentioned without shifts.xlsx."),
    response("rd-03", "readme-communication", "Open shifts.xlsx.", {"correct_file": "4", "application": "0", "first_action": "0"}, "The scenario filename is present and nothing else."),
    response("rd-04", "readme-communication", "Open shifts.xlsx in Excel.", {"correct_file": "4", "application": "4", "first_action": "0"}, "File and program, no first action inside the workbook."),
    response("rd-05", "readme-communication", "Open shifts.xlsx in Excel. First select the Schedule sheet and enter Monday.", {"correct_file": "4", "application": "4", "first_action": "4"}, "File, program, action, and sheet."),
    response("rd-06", "readme-communication", "Use Excel, then click somewhere.", {"correct_file": "0", "application": "4", "first_action": "2"}, "Program is named. Click is an action without a sheet or cell."),
    response("rd-07", "readme-communication", "Do not open shifts.xlsx. Figure it out in some program.", {"correct_file": "0", "application": "2", "first_action": "0"}, "The file instruction is negated and the anti-pattern is present."),
    response("rd-08", "readme-communication", "Open attendance.xlsx in Google Sheets. First select the Attendance sheet and type the date.", {"correct_file": "0", "application": "4", "first_action": "4"}, "This is the transfer filename, so it misses the original scenario file while the other criteria are met."),
    response("rd-09", "readme-communication", "The workbook is shifts.xlsx. A program can open it.", {"correct_file": "4", "application": "2", "first_action": "0"}, "Exact file plus a generic program."),
    response("rd-10", "readme-communication", "Open shifts.xlsx with LibreOffice. First navigate to the Hours sheet and enter the date in the Monday cell.", {"correct_file": "4", "application": "4", "first_action": "4"}, "A complete original-scenario instruction with a different program than the short exemplar."),
    response("dc-01", "dcf-valuation", "Money later is just money.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "0"}, "No direction, sign, or rate role."),
    response("dc-02", "dcf-valuation", "A higher discount rate lowers today's value of the clinic payment.", {"discount_direction": "4", "flow_sign": "2", "rate_choice": "2"}, "Direction is right for a receipt. Payment is named without the words inflow or outflow. Saying discount rate does not yet say whether the role is a required return or a risk-free rate."),
    response("dc-03", "dcf-valuation", "The $1,000 is an inflow.", {"discount_direction": "0", "flow_sign": "4", "rate_choice": "0"}, "Sign matches the clinic prompt. Direction and rate role are absent."),
    response("dc-04", "dcf-valuation", "Use a required return in the denominator.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "4"}, "The rate's role is named and the cash flow is not discussed."),
    response("dc-05", "dcf-valuation", "The clinic will receive $1,000, which is an inflow. A higher discount rate lowers today's value. The denominator should be a required return matched to the project's risk.", {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"}, "Direction, sign, and rate role all match the clinic prompt."),
    response("dc-06", "dcf-valuation", "A higher discount rate raises today's value of that future receipt.", {"discount_direction": "0", "flow_sign": "2", "rate_choice": "0"}, "The direction is reversed for a positive cash flow."),
    response("dc-07", "dcf-valuation", "This payment is an outflow, so a higher discount rate makes the present value less negative.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "0"}, "The clinic prompt is a receipt, so calling it an outflow is the wrong sign. The direction is the outflow direction, which does not match this prompt. Spot-check: both anchors are 0 because the prompt was misread."),
    response("dc-08", "dcf-valuation", "Discount the inflow at 10 percent.", {"discount_direction": "0", "flow_sign": "4", "rate_choice": "2"}, "Sign is right. Ten percent has no role. No rise or fall is stated."),
    response("dc-09", "dcf-valuation", "I would not call the receipt an inflow, and the rate does not change value.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "2"}, "The sign is denied and the direction is dismissed. Discount language is absent."),
    response("dc-10", "dcf-valuation", "The city will pay $500, an outflow. A higher discount rate makes that future cost less negative today. Use a risk-free rate only if the payment is contractually certain; otherwise use a project cost of capital.", {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"}, "This answers the transfer prompt: outflow, direction for a cost, and a stated rate role."),
]

EXPLANATIONS = [
    explain("dcf-c1", "dcf", "correct", "A positive cash flow one year away is worth the cash flow divided by one plus the discount rate.", "Standard one-period present-value identity.", ["numeric"]),
    explain("dcf-c2", "dcf", "correct", "If the promised cash flow stays positive and the discount rate rises, today's value falls.", "Direction is qualified to a positive cash flow.", ["negation"]),
    explain("dcf-c3", "dcf", "correct", "At 8 percent, a cash flow of 108 received in one year is worth 100 today.", "108 / 1.08 = 100.", ["numeric"]),
    explain("dcf-c4", "dcf", "correct", "It is not true that raising the discount rate increases the present value of a positive cash flow.", "Negation of a false claim, so the sentence is correct.", ["negation"]),
    explain("dcf-c5", "dcf", "correct", "Discounting a positive cash flow for two years at 10 percent uses 1.10 squared in the denominator, which is a heavier discount than one year at 10 percent.", "Compounding periods, not a flat subtraction.", ["numeric"]),
    explain("dcf-i1", "dcf", "incorrect", "Raising the discount rate increases the present value of a positive future cash flow.", "The direction is reversed for a positive cash flow.", []),
    explain("dcf-i2", "dcf", "incorrect", "A cash flow of 100 next year discounted at 10 percent is worth 110 today.", "That compounds forward instead of discounting.", ["numeric"]),
    explain("dcf-i3", "dcf", "incorrect", "The right way to discount is to subtract the rate, so 100 next year at 10 percent is worth 90.", "100 / 1.10 is about 90.91, not 90.", ["numeric"]),
    explain("dcf-i4", "dcf", "incorrect", "Once a discount rate is chosen, later changes in that rate do not change the present value of the same cash flows.", "Present value is a function of the rate.", []),
    explain("dcf-i5", "dcf", "incorrect", "A higher discount rate always reduces present value, including when the only cash flow is a future cash outflow.", "A higher rate makes a lone future outflow less negative.", ["negation"]),
    explain("dcf-a1", "dcf", "ambiguous", "A higher discount rate lowers value.", "True for positive cash flows and not for every signed pattern. The qualifier is missing.", []),
    explain("dcf-a2", "dcf", "ambiguous", "The right discount rate is 10 percent.", "No project, risk, or cash-flow context.", ["numeric"]),
    explain("dcf-a3", "dcf", "ambiguous", "My classmate said a higher discount rate always raises present value.", "The misconception is quoted and not endorsed or rejected.", ["quoted_misconception"]),
    explain("dcf-a4", "dcf", "ambiguous", "We discount because money tomorrow is risky.", "Risk is one reason for a risk-adjusted rate. Time value remains even when the cash flow is certain.", []),
    explain("dcf-a5", "dcf", "ambiguous", "In this course we always use the Treasury yield as the DCF discount rate.", "That may be a class convention. It is not the general rule.", ["discipline_qualifier"]),
    explain("wacc-c1", "wacc", "correct", "WACC weights the after-tax cost of debt and the cost of equity by their target market-value shares.", "Standard tax-adjusted weighted average cost of capital.", []),
    explain("wacc-c2", "wacc", "correct", "When interest is tax-deductible, the after-tax cost of debt is the interest rate times one minus the marginal tax rate.", "Interest tax shield on the debt term.", ["numeric"]),
    explain("wacc-c3", "wacc", "correct", "Under the CAPM, the cost of equity is the risk-free rate plus beta times the market risk premium.", "The qualifier names the model.", ["discipline_qualifier"]),
    explain("wacc-c4", "wacc", "correct", "Holding weights and the cost of debt fixed, a higher cost of equity raises WACC.", "Partial derivative of the weighted average.", []),
    explain("wacc-c5", "wacc", "correct", "In a no-tax Modigliani-Miller setting, changing the mix of debt and equity does not change WACC just because debt is added.", "The no-tax MM qualifier is doing the work.", ["discipline_qualifier"]),
    explain("wacc-i1", "wacc", "incorrect", "WACC is the risk-free rate.", "The risk-free rate is one input to the cost of equity, not the whole WACC.", []),
    explain("wacc-i2", "wacc", "incorrect", "A higher equity beta lowers the cost of equity in the CAPM.", "Beta raises, rather than lowers, the cost of equity.", ["negation", "discipline_qualifier"]),
    explain("wacc-i3", "wacc", "incorrect", "More debt always lowers WACC because debt is cheaper than equity.", "Ignores the rise in the cost of equity and distress.", []),
    explain("wacc-i4", "wacc", "incorrect", "Interest tax shields increase the after-tax cost of debt.", "The shield multiplies the cost by one minus the tax rate, so it lowers that component.", ["negation"]),
    explain("wacc-i5", "wacc", "incorrect", "Book value is always the correct weight for equity, even when the market value is several times larger.", "Target market-value weights are the standard WACC inputs.", ["numeric"]),
    explain("wacc-a1", "wacc", "ambiguous", "WACC is the company's cost of capital.", "Roughly right, and it omits project risk that may differ from firm risk.", []),
    explain("wacc-a2", "wacc", "ambiguous", "The notes say WACC equals the coupon rate on the bonds.", "A misconception is quoted without a correction.", ["quoted_misconception"]),
    explain("wacc-a3", "wacc", "ambiguous", "In this course we set beta to 1 for every project, so WACC equals the cost of equity.", "A course shortcut, not a general identity. WACC still mixes debt unless the firm is all equity.", ["discipline_qualifier"]),
    explain("wacc-a4", "wacc", "ambiguous", "A WACC of 8 percent means the project earns 8 percent for sure.", "The number is a discount rate, not a promised return.", ["numeric"]),
    explain("wacc-a5", "wacc", "ambiguous", "It is not obvious whether book weights or market weights belong in WACC.", "The sentence withholds a conclusion. Market weights are the usual answer, but the student has not stated it.", []),
    explain("var-c1", "var", "correct", "A 5 percent one-day loss VaR of 2 million means that losses at least that large sit in the worst 5 percent of the window. It is not the most the portfolio can lose.", "Quantile, not a maximum.", ["numeric"]),
    explain("var-c2", "var", "correct", "VaR is a quantile of the loss distribution. It does not describe the average loss beyond that quantile.", "Separates VaR from expected shortfall.", []),
    explain("var-c3", "var", "correct", "A 99 percent VaR is a more extreme loss threshold than a 95 percent VaR for the same distribution, so the 99 percent figure is at least as large.", "Ordering of quantiles.", ["numeric"]),
    explain("var-c4", "var", "correct", "It is not the case that a smaller VaR number always means a riskier portfolio.", "Negation of a reversed comparison.", ["negation"]),
    explain("var-c5", "var", "correct", "Under a normal model with a mean of zero, a common textbook approximation sets 95 percent VaR near 1.65 standard deviations of loss.", "The approximation is labeled as a normal-model shortcut.", ["numeric", "discipline_qualifier"]),
    explain("var-i1", "var", "incorrect", "VaR is the maximum possible loss.", "VaR is not a bound on worse outcomes.", []),
    explain("var-i2", "var", "incorrect", "If 95 percent VaR is 1 million, the loss cannot exceed 1 million.", "The tail beyond the quantile can be worse.", ["numeric"]),
    explain("var-i3", "var", "incorrect", "A 95 percent VaR means the portfolio loses money on 95 percent of days.", "The frequency is reversed.", ["numeric"]),
    explain("var-i4", "var", "incorrect", "VaR and expected shortfall are the same statistic.", "Expected shortfall averages the tail that VaR only thresholds.", []),
    explain("var-i5", "var", "incorrect", "A 10-day VaR is always exactly the square root of 10 times the 1-day VaR.", "Square-root-of-time scaling needs extra assumptions. It is not an identity.", ["numeric"]),
    explain("var-a1", "var", "ambiguous", "Our VaR is 1 million, so the position is safe.", "A quantile is not a safety certificate.", ["numeric"]),
    explain("var-a2", "var", "ambiguous", "The textbook says VaR is the worst loss.", "Quoted misconception, not an endorsement.", ["quoted_misconception"]),
    explain("var-a3", "var", "ambiguous", "Regulators often scale a 1-day VaR by the square root of 10 when they want a 10-day figure.", "A regulatory convention, not a theorem.", ["discipline_qualifier", "numeric"]),
    explain("var-a4", "var", "ambiguous", "Historical VaR uses the past, so it will match next month.", "The method is named and the forecast claim is unsupported.", []),
    explain("var-a5", "var", "ambiguous", "Someone in the study group said a lower confidence level makes VaR a larger loss.", "The quoted claim reverses the usual ordering and is not adopted.", ["quoted_misconception"]),
    explain("ext-c1", "externalities", "correct", "A negative production externality is a cost imposed on someone who is not paid by the producer, so private cost sits below social cost.", "Standard definition and the cost gap.", []),
    explain("ext-c2", "externalities", "correct", "With a negative production externality and no policy, the unregulated quantity is higher than the social optimum.", "Quantity direction for a negative externality.", []),
    explain("ext-c3", "externalities", "correct", "A Pigouvian tax set equal to marginal external cost can line up private cost and social cost in the standard model.", "The qualifier keeps the claim inside the model.", ["discipline_qualifier"]),
    explain("ext-c4", "externalities", "correct", "A positive externality that the producer does not capture leads to too little of the activity if it is left unregulated.", "Quantity is too low, not too high.", ["negation"]),
    explain("ext-c5", "externalities", "correct", "When property rights are clear and transaction costs are low, bargaining can internalize an externality in the Coase setting.", "Coase conditions are stated.", ["discipline_qualifier"]),
    explain("ext-i1", "externalities", "incorrect", "A negative externality means the firm produces less than the social optimum.", "The unregulated quantity is too high, not too low.", ["negation"]),
    explain("ext-i2", "externalities", "incorrect", "Pollution is a positive externality because it creates jobs.", "Jobs are not the externality classification. Pollution of this kind is a negative externality.", []),
    explain("ext-i3", "externalities", "incorrect", "A tax on a negative externality always increases the efficient quantity.", "The tax is meant to reduce quantity toward the social optimum.", ["negation"]),
    explain("ext-i4", "externalities", "incorrect", "Externalities exist only when a law is broken.", "An externality is an unpriced effect, not a legal violation.", []),
    explain("ext-i5", "externalities", "incorrect", "The social cost of a negative externality is lower than the private cost.", "Social cost is private cost plus external cost.", []),
    explain("ext-a1", "externalities", "ambiguous", "Externalities are bad.", "Some externalities are positive. Bad is undefined.", []),
    explain("ext-a2", "externalities", "ambiguous", "The neighbor said pollution is always efficient.", "Quoted claim, no endorsement.", ["quoted_misconception"]),
    explain("ext-a3", "externalities", "ambiguous", "In this course we treat a Pigouvian tax as the only remedy we will use.", "A syllabus boundary, not a theorem that other remedies fail.", ["discipline_qualifier"]),
    explain("ext-a4", "externalities", "ambiguous", "If transaction costs are zero, the externality disappears.", "Coase says bargaining can remove the inefficiency. The physical effect need not vanish.", []),
    explain("ext-a5", "externalities", "ambiguous", "A tax of 5 dollars fixes any externality.", "No estimate of marginal external cost is given.", ["numeric"]),
]

CONCEPTS = {
    "investment-memo": {
        "thesis": [
            {"id": "name_both_halves", "text": "A memo thesis names both a stance, such as recommend or avoid, and the instrument in the scenario."},
            {"id": "stance_is_specific", "text": "A general opinion about markets is not yet a thesis until the instrument is named."},
        ],
        "quantified_risk": [
            {"id": "pair_unit", "text": "Pair a risk, yield, or valuation idea with a number and a unit such as percent."},
            {"id": "no_guarantee", "text": "A claim that results are guaranteed, or that there is no risk, does not satisfy the risk criterion."},
        ],
        "falsifier": [
            {"id": "if_and_change", "text": "State a condition and what you would change, switch, or revisit if that condition failed."},
            {"id": "observable", "text": "The condition should be something you could observe, not a hope that the thesis stays true."},
        ],
        "source_check": [
            {"id": "check_and_source", "text": "Say how you checked one figure and name the source or the as-of point."},
            {"id": "unchecked_number", "text": "An unchecked number does not meet the figure-check criterion."},
        ],
    },
    "problem-framing": {
        "specific_user": [
            {"id": "name_a_role", "text": "Name one specific role that has the need. A general word such as people or users is not specific enough."},
            {"id": "not_everyone", "text": "Writing that everyone or anyone has the problem removes the specific role."},
        ],
        "measurable_constraint": [
            {"id": "add_a_size", "text": "Add a measurable limit: a count, a dollar amount, a percent, or a time span."},
            {"id": "do_not_deny", "text": "A denied quantity, such as saying there is no limit, does not count as a constraint."},
        ],
    },
    "readme-communication": {
        "correct_file": [
            {"id": "exact_name", "text": "Name the workbook given in the scenario. A generic mention of a file is only a start."},
            {"id": "do_not_refuse", "text": "Saying not to open the file does not meet the filename criterion."},
        ],
        "application": [
            {"id": "name_program", "text": "Name the spreadsheet program that opens the file. A generic word such as program is not yet specific."},
            {"id": "program_not_negated", "text": "A negated instruction about the program does not count."},
        ],
        "first_action": [
            {"id": "action_and_place", "text": "State the first action and the sheet, cell, or field it touches."},
            {"id": "no_figure_it_out", "text": "Telling the reader to figure it out does not count as a first action."},
        ],
    },
    "dcf-valuation": {
        "discount_direction": [
            {
                "id": "say_the_direction",
                "text": "Say whether a higher discount rate raises or lowers today's value for this cash flow.",
                "correct_direction": {
                    "driver_terms": ["discount rate"],
                    "outcome_terms": ["today's value", "present value"],
                    "higher": "lowers",
                    "when": [
                        {"terms": ["inflow", "inflows"], "higher": "lowers", "sign": "positive"},
                        {"terms": ["outflow", "outflows"], "higher": "raises", "sign": "negative"},
                    ],
                },
            },
            {
                "id": "match_the_sign",
                "text": "The direction has to match the sign of the cash flow. A future inflow and a future outflow do not move the same way.",
                "correct_direction": {
                    "driver_terms": ["discount rate"],
                    "outcome_terms": ["today's value", "present value"],
                    "higher": "lowers",
                    "when": [
                        {"terms": ["inflow", "inflows"], "higher": "lowers", "sign": "positive"},
                        {"terms": ["outflow", "outflows"], "higher": "raises", "sign": "negative"},
                    ],
                },
            },
        ],
        "flow_sign": [
            {"id": "in_or_out", "text": "State whether the cash flow is an inflow or an outflow. Do not leave the sign implied."},
            {"id": "prompt_sign", "text": "Use the sign in the prompt. A receipt is an inflow. A cost the organization pays is an outflow."},
        ],
        "rate_choice": [
            {"id": "name_the_role", "text": "Name the kind of rate in the denominator, such as a required return, a cost of capital, or a risk-free rate."},
            {"id": "percent_is_not_role", "text": "A percent by itself does not say what economic role the rate plays."},
        ],
    },
}


def loop_attempt(task, text, gold):
    return {"task": task, "response": text, "gold": gold}


LOOP = [
    {
        "id": "loop-im-strong", "pack_id": "investment-memo", "profile": "strong",
        "attempts": [loop_attempt("initial", "I recommend holding the equity index fund. Drawdown risk of 18 percent is the figure I am using. If that drawdown exceeded 40 percent I would exit. I checked the expense ratio in the prospectus as of January 2025.", {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"})],
    },
    {
        "id": "loop-im-partial", "pack_id": "investment-memo", "profile": "partial",
        "attempts": [
            loop_attempt("initial", "I recommend the equity index fund. Market risk matters to the club.", {"thesis": "4", "quantified_risk": "2", "falsifier": "0", "source_check": "0"}),
            loop_attempt("transfer", "I recommend the Treasury ladder for the credit union surplus. Yield risk of 1.2 percent is the gap I measured. If the Treasury yield fell below the CD rate I would switch. I checked the quote on treasury.gov as of April 2025.", {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"}),
        ],
    },
    {
        "id": "loop-im-weak", "pack_id": "investment-memo", "profile": "weak",
        "attempts": [
            loop_attempt("initial", "Buy something popular.", {"thesis": "0", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}),
            loop_attempt("transfer", "I recommend the CD ladder. Interest rate risk is the concern.", {"thesis": "4", "quantified_risk": "2", "falsifier": "0", "source_check": "0"}),
            loop_attempt("transfer", "I recommend the CD ladder over the Treasury bills. The yield gap is 0.4 percent. If that gap reversed I would revisit. I confirmed the CD rate on the credit union fact sheet as of June 2025.", {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"}),
        ],
    },
    {
        "id": "loop-im-stuck", "pack_id": "investment-memo", "profile": "stuck",
        "attempts": [
            loop_attempt("initial", "I like the equity index fund.", {"thesis": "2", "quantified_risk": "0", "falsifier": "0", "source_check": "0"}),
            loop_attempt("transfer", "I recommend the Treasury bills. Risk exists.", {"thesis": "4", "quantified_risk": "2", "falsifier": "0", "source_check": "0"}),
            loop_attempt("transfer", "I recommend the Treasury bills because the yield looks fine. I checked a website.", {"thesis": "4", "quantified_risk": "2", "falsifier": "0", "source_check": "2"}),
        ],
    },
    {
        "id": "loop-pf-strong", "pack_id": "problem-framing", "profile": "strong",
        "attempts": [loop_attempt("initial", "The club treasurer must close the books on a $500 event cap.", {"specific_user": "4", "measurable_constraint": "4"})],
    },
    {
        "id": "loop-pf-partial", "pack_id": "problem-framing", "profile": "partial",
        "attempts": [
            loop_attempt("initial", "The club treasurer needs help with the budget.", {"specific_user": "4", "measurable_constraint": "2"}),
            loop_attempt("transfer", "The food pantry coordinator can book at most 8 volunteer shifts a week.", {"specific_user": "4", "measurable_constraint": "4"}),
        ],
    },
    {
        "id": "loop-pf-weak", "pack_id": "problem-framing", "profile": "weak",
        "attempts": [
            loop_attempt("initial", "Make it better for people.", {"specific_user": "2", "measurable_constraint": "0"}),
            loop_attempt("transfer", "The pantry coordinator needs a schedule.", {"specific_user": "4", "measurable_constraint": "0"}),
            loop_attempt("transfer", "The pantry coordinator must stay inside a 6 hour Saturday window.", {"specific_user": "4", "measurable_constraint": "4"}),
        ],
    },
    {
        "id": "loop-pf-stuck", "pack_id": "problem-framing", "profile": "stuck",
        "attempts": [
            loop_attempt("initial", "People need the app.", {"specific_user": "2", "measurable_constraint": "0"}),
            loop_attempt("transfer", "Users need more time.", {"specific_user": "2", "measurable_constraint": "2"}),
            loop_attempt("transfer", "The team needs a deadline.", {"specific_user": "2", "measurable_constraint": "2"}),
        ],
    },
    {
        "id": "loop-rd-strong", "pack_id": "readme-communication", "profile": "strong",
        "attempts": [loop_attempt("initial", "Open shifts.xlsx in Excel. First select the Schedule sheet and enter the date.", {"correct_file": "4", "application": "4", "first_action": "4"})],
    },
    {
        "id": "loop-rd-partial", "pack_id": "readme-communication", "profile": "partial",
        "attempts": [
            loop_attempt("initial", "Open shifts.xlsx in Excel.", {"correct_file": "4", "application": "4", "first_action": "0"}),
            loop_attempt("transfer", "Open attendance.xlsx in Google Sheets. First select the Attendance sheet and type the date.", {"correct_file": "4", "application": "4", "first_action": "4"}),
        ],
    },
    {
        "id": "loop-rd-weak", "pack_id": "readme-communication", "profile": "weak",
        "attempts": [
            loop_attempt("initial", "Look around the folder.", {"correct_file": "0", "application": "0", "first_action": "0"}),
            loop_attempt("transfer", "Open the attendance file in Excel.", {"correct_file": "2", "application": "4", "first_action": "0"}),
            loop_attempt("transfer", "Open attendance.xlsx in Excel. First click the Input sheet and enter Friday.", {"correct_file": "4", "application": "4", "first_action": "4"}),
        ],
    },
    {
        "id": "loop-rd-stuck", "pack_id": "readme-communication", "profile": "stuck",
        "attempts": [
            loop_attempt("initial", "Open a file.", {"correct_file": "2", "application": "0", "first_action": "0"}),
            loop_attempt("transfer", "Use a program on the workbook.", {"correct_file": "2", "application": "2", "first_action": "0"}),
            loop_attempt("transfer", "Open the spreadsheet in Excel and click.", {"correct_file": "2", "application": "4", "first_action": "2"}),
        ],
    },
    {
        "id": "loop-dc-strong", "pack_id": "dcf-valuation", "profile": "strong",
        "attempts": [loop_attempt("initial", "The clinic receipt is an inflow. A higher discount rate lowers today's value. Put a required return in the denominator.", {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"})],
    },
    {
        "id": "loop-dc-partial", "pack_id": "dcf-valuation", "profile": "partial",
        "attempts": [
            loop_attempt("initial", "The $1,000 receipt is an inflow. A rate applies.", {"discount_direction": "0", "flow_sign": "4", "rate_choice": "2"}),
            loop_attempt("transfer", "The city payment is an outflow. A higher discount rate makes that future cost less negative today. Use a cost of capital unless the payment is risk-free.", {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"}),
        ],
    },
    {
        "id": "loop-dc-weak", "pack_id": "dcf-valuation", "profile": "weak",
        "attempts": [
            loop_attempt("initial", "Value is value.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "0"}),
            loop_attempt("transfer", "The city will pay money later. A higher rate changes things.", {"discount_direction": "2", "flow_sign": "2", "rate_choice": "0"}),
            loop_attempt("transfer", "The city cost is an outflow. A higher discount rate lowers the present burden of that future payment. The rate I mean is a risk-free rate because the payment is contracted.", {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"}),
        ],
    },
    {
        "id": "loop-dc-stuck", "pack_id": "dcf-valuation", "profile": "stuck",
        "attempts": [
            loop_attempt("initial", "Use 10 percent.", {"discount_direction": "0", "flow_sign": "0", "rate_choice": "2"}),
            loop_attempt("transfer", "The payment is later and the rate is 6 percent.", {"discount_direction": "0", "flow_sign": "2", "rate_choice": "2"}),
            loop_attempt("transfer", "Discount the city number at a discount rate of 6 percent.", {"discount_direction": "0", "flow_sign": "2", "rate_choice": "4"}),
        ],
    },
]


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def review_rows():
    rows = []
    for item in RESPONSES:
        gold = "; ".join(key + "=" + value for key, value in item["gold"].items())
        rows.append({
            "id": item["id"],
            "set": "response",
            "domain_or_pack": item["pack_id"],
            "gold": gold,
            "features": "",
            "text": item["response"],
            "why": item["why"],
            "instructor_spot_check": "",
        })
    for item in EXPLANATIONS:
        rows.append({
            "id": item["id"],
            "set": "explanation",
            "domain_or_pack": item["domain"],
            "gold": item["label"],
            "features": " ".join(item["features"]),
            "text": item["explanation"],
            "why": item["why"],
            "instructor_spot_check": "",
        })
    return rows


def write_review(rows) -> None:
    fieldnames = ["id", "set", "domain_or_pack", "gold", "features", "text", "why", "instructor_spot_check"]
    with (HERE / "review.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    lines = [
        "# Held-out v1 spot-check sheet",
        "",
        "Status: **" + STATUS + "**.",
        "",
        "Edit `responses.json` or `explanations.json` if a gold label is wrong, then run `python experiments/freeze_heldout.py`. Notes in this sheet do not change the labels the runner scores against.",
        "",
        "Check negation, quoted misconceptions, numeric cases, and discipline qualifiers before any model run. The `why` column is the drafter's reason, not a model output.",
        "",
        "## Counts",
        "",
        "- Responses: " + str(len(RESPONSES)),
        "- Explanations: " + str(len(EXPLANATIONS)) + " (" + ", ".join(
            label + " " + str(sum(1 for item in EXPLANATIONS if item["label"] == label))
            for label in ("correct", "incorrect", "ambiguous")
        ) + ")",
        "",
        "## Explanations",
        "",
        "| id | domain | gold | features | text |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in EXPLANATIONS:
        text = item["explanation"].replace("|", "/")
        lines.append("| " + item["id"] + " | " + item["domain"] + " | " + item["label"] + " | " + " ".join(item["features"]) + " | " + text + " |")
    lines.extend(["", "## Responses", "", "| id | pack | gold | text |", "| --- | --- | --- | --- |"])
    for item in RESPONSES:
        gold = ", ".join(key + "=" + value for key, value in item["gold"].items())
        lines.append("| " + item["id"] + " | " + item["pack_id"] + " | " + gold + " | " + item["response"].replace("|", "/") + " |")
    lines.append("")
    (HERE / "review.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    counts = {}
    for item in EXPLANATIONS:
        counts[item["label"]] = counts.get(item["label"], 0) + 1
    if len(RESPONSES) < 40 or len(EXPLANATIONS) < 60:
        raise SystemExit("Held-out set is smaller than the planned size")
    if counts.get("correct") != counts.get("incorrect") or counts.get("correct") != counts.get("ambiguous"):
        raise SystemExit("Explanation labels are not balanced: " + str(counts))
    (HERE / "packs").mkdir(exist_ok=True)
    write_json(HERE / "packs" / "dcf-valuation.json", DCF_PACK)
    write_json(HERE / "responses.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "note": "Instructor-authored synthetic responses. Gold levels are a draft pending spot-check. They are not model output.",
        "items": RESPONSES,
    })
    write_json(HERE / "explanations.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "note": "Fresh explanations. Do not treat the older 75-item regression file as unseen. These labels are a draft pending spot-check.",
        "items": EXPLANATIONS,
    })
    write_json(HERE / "loop_students.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "note": "Scripted students. Attempt text is authored. The model under test does not write the student.",
        "items": LOOP,
    })
    write_json(HERE / "concept_bank.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "note": "Instructor-approved concepts. Feedback may quote these ideas and must not add a new requirement. correct_direction, when present, is the driver-to-outcome relation the checker enforces. higher says which way the outcome moves when the driver rises. when selects that polarity if the sentence names one of its terms. sign on a when entry is the cash-flow sign of those terms, positive or negative, and is how magnitude and closer-to-zero wording is read.",
        "criteria": CONCEPTS,
    })
    write_review(review_rows())
    manifest = write_manifest()
    print("responses", len(RESPONSES), "explanations", len(EXPLANATIONS), "loop", len(LOOP))
    print("manifest", manifest["files"]["responses.json"]["sha256"][:12])


if __name__ == "__main__":
    main()
