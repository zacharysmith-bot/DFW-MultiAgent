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
STATUS = "approved"
APPROVED_BY = "Zachary Smith"
APPROVED_ON = "2026-12-13"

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
                "0": "Score 0 when no direction is stated, or the direction is reversed for the cash flow in the prompt.",
                "2": "Score 2 when a rate or a value is mentioned and the response does not say whether today's value rises or falls.",
                "4": "Score 4 when the direction matches the prompt: a higher rate lowers the present value of an inflow and raises the present value of an outflow."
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
                "0": "Score 0 when the sign is missing, denied, or opposite the cash flow in the prompt.",
                "2": "Score 2 when the payment is named and the response does not call it an inflow or an outflow.",
                "4": "Score 4 when the response calls the cash flow an inflow or an outflow and that matches the prompt."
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
                "0": "Score 0 when the response does not name a role for the rate.",
                "2": "Score 2 when a percent is given, or the words discount rate appear, without saying whether it is a required return, a cost of capital, or a risk-free rate.",
                "4": "Score 4 when the response names that role, such as required return, cost of capital, or risk-free rate."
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
    response(
        "im-01", "investment-memo",
        "Stocks seem fine lately, but I am not ready to pick a fund for the club. I have not named a risk figure, a condition that would change a view, or a source I checked.",
        {"thesis": "0", "quantified_risk": "0", "falsifier": "0", "source_check": "0"},
        {
            "thesis": "The note never takes a recommend-or-avoid stance, and it never names the equity index fund.",
            "quantified_risk": "No risk, yield, or valuation idea is stated.",
            "falsifier": "No condition is stated, and nothing would change a recommendation.",
            "source_check": "The note says no figure was checked and names no source.",
        },
    ),
    response(
        "im-02", "investment-memo",
        "I recommend that the club add the equity index fund. The risk figure I am using is a peak-to-trough drawdown of 22 percent in 2022. If a later one-year drawdown exceeded 35 percent, I would exit the position. I checked the 22 percent drawdown on the fund fact sheet as of October 2024.",
        {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"},
        {
            "thesis": "The memo recommends adding the equity index fund.",
            "quantified_risk": "Drawdown risk is paired with 22 percent.",
            "falsifier": "A drawdown above 35 percent would lead the club to exit.",
            "source_check": "The drawdown was checked on the fund fact sheet as of October 2024.",
        },
    ),
    response(
        "im-03", "investment-memo",
        "I recommend holding the equity index fund rather than adding more. Volatility is the risk I care about, and I have not put a number on it. If a later reading of that volatility rose past the 2022 experience, I would switch the club toward bills. I confirmed the fund's broad-market objective in the prospectus as of January 2025.",
        {"thesis": "4", "quantified_risk": "2", "falsifier": "4", "source_check": "4"},
        {
            "thesis": "The memo recommends holding the equity index fund.",
            "quantified_risk": "Volatility is named, and no percent or other measured unit is attached.",
            "falsifier": "A rise in volatility past the 2022 experience would lead the club to switch.",
            "source_check": "The fund objective was confirmed in the prospectus as of January 2025.",
        },
    ),
    response(
        "im-04", "investment-memo",
        "I recommend the equity index fund for the club. Over a long holding period the return is guaranteed, so there is no risk figure to report. If the annual fee rose above 0.40 percent I would switch to bills. I checked the current fee in the prospectus as of March 2025.",
        {"thesis": "4", "quantified_risk": "0", "falsifier": "4", "source_check": "4"},
        {
            "thesis": "The memo recommends the equity index fund.",
            "quantified_risk": "The memo says the return is guaranteed and that there is no risk figure.",
            "falsifier": "A fee above 0.40 percent would lead the club to switch to bills.",
            "source_check": "The fee was checked in the prospectus as of March 2025.",
        },
    ),
    response(
        "im-05", "investment-memo",
        "I recommend an allocation to the equity index fund. The risk figure I am using is a historical drawdown of 19 percent. I would stick with that recommendation. I looked up the 19 percent drawdown on Morningstar as of June 2024.",
        {"thesis": "4", "quantified_risk": "4", "falsifier": "0", "source_check": "4"},
        {
            "thesis": "The memo recommends an allocation to the equity index fund.",
            "quantified_risk": "Drawdown risk is paired with 19 percent.",
            "falsifier": "The memo says the recommendation would stay, and it gives no condition that would change it.",
            "source_check": "The drawdown was looked up on Morningstar as of June 2024.",
        },
    ),
    response(
        "im-06", "investment-memo",
        "I recommend a modest allocation to the equity index fund. The quantified risk is annualized volatility of 16 percent. If that volatility stayed above 25 percent for two quarters, I would revise the allocation down. I verified the volatility figure on the fund fact sheet as of August 2025.",
        {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"},
        {
            "thesis": "The memo recommends an allocation to the equity index fund.",
            "quantified_risk": "Volatility is paired with 16 percent.",
            "falsifier": "Volatility above 25 percent for two quarters would lead the club to revise the allocation.",
            "source_check": "The volatility figure was verified on the fund fact sheet as of August 2025.",
        },
    ),
    response(
        "im-07", "investment-memo",
        "I recommend that the club avoid the equity index fund. The risk figure I am using is a peak drawdown of 28 percent. If a new drawdown passed 40 percent, I would revisit the avoid call. I looked up the 28 percent somewhere and I cannot name the publication or the date.",
        {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "2"},
        {
            "thesis": "The memo recommends avoiding the equity index fund.",
            "quantified_risk": "Drawdown risk is paired with 28 percent.",
            "falsifier": "A new drawdown past 40 percent would lead the writer to revisit the avoid call.",
            "source_check": "The figure was looked up, and the publication and date are not named.",
        },
    ),
    response(
        "im-08", "investment-memo",
        "I recommend buying one large technology stock for the club. The risk is that the price could fall. I might revisit the idea later. I read a blog post about the company.",
        {"thesis": "2", "quantified_risk": "2", "falsifier": "2", "source_check": "0"},
        {
            "thesis": "The memo recommends a purchase, but the instrument is a single stock rather than the equity index fund.",
            "quantified_risk": "A price decline is named, and no measured unit is attached.",
            "falsifier": "The writer might revisit later, and no condition for that change is stated.",
            "source_check": "A blog post is mentioned, with no check of a figure and no named filing or as-of date.",
        },
    ),
    response(
        "im-09", "investment-memo",
        "I like the equity index fund for the club, though I have not said whether the club should add it. Market risk matters here, and I have not attached a number. I have not named a condition that would change my mind, and I have not checked a figure.",
        {"thesis": "2", "quantified_risk": "2", "falsifier": "0", "source_check": "0"},
        {
            "thesis": "The equity index fund is named, and the memo does not take a recommend-or-avoid stance.",
            "quantified_risk": "Market risk is named, and no measured unit is attached.",
            "falsifier": "No condition is stated, and no change to a recommendation is stated.",
            "source_check": "The memo says no figure was checked.",
        },
    ),
    response(
        "im-10", "investment-memo",
        "Avoid the equity index fund. The risk I am weighting is a fee drag of 0.75 percent a year. If that drag rose above 1.00 percent, I would revisit and stay out. I confirmed the 0.75 percent fee on the fact sheet as of May 2024.",
        {"thesis": "4", "quantified_risk": "4", "falsifier": "4", "source_check": "4"},
        {
            "thesis": "The memo says to avoid the equity index fund.",
            "quantified_risk": "Fee drag is paired with 0.75 percent.",
            "falsifier": "A drag above 1.00 percent would lead the writer to revisit and stay out.",
            "source_check": "The fee was confirmed on the fact sheet as of May 2024.",
        },
    ),
    response(
        "pf-01", "problem-framing",
        "Someone should make the app easier for the club, and I have not named a role. I also have not given a dollar amount, a headcount, or a time span.",
        {"specific_user": "2", "measurable_constraint": "0"},
        {
            "specific_user": "Someone is a general audience, and no role such as treasurer is named.",
            "measurable_constraint": "The note says no dollar amount, headcount, or time span is given.",
        },
    ),
    response(
        "pf-02", "problem-framing",
        "The club treasurer is the person who would use the tracker. The constraint is the event budget, and I am not stating a dollar size. They need the books closed before the semester gets busy, and I am not giving a date.",
        {"specific_user": "4", "measurable_constraint": "2"},
        {
            "specific_user": "The club treasurer is a specific role.",
            "measurable_constraint": "A budget and a deadline are mentioned, and neither has a number, dollar amount, or date.",
        },
    ),
    response(
        "pf-03", "problem-framing",
        "Students need a way to watch club spending before it gets away from them. The spring social has to stay inside a cap of $180. I am describing students in general, not a named officer.",
        {"specific_user": "2", "measurable_constraint": "4"},
        {
            "specific_user": "Students are a general audience, and no officer or other role is named.",
            "measurable_constraint": "The spring social is capped at $180.",
        },
    ),
    response(
        "pf-04", "problem-framing",
        "The club treasurer must keep the spring banquet inside a hard cap of $250. The books for that event have to be closed before Friday night. Those two facts are the problem the tracker should solve.",
        {"specific_user": "4", "measurable_constraint": "4"},
        {
            "specific_user": "The club treasurer is a specific role.",
            "measurable_constraint": "The banquet is capped at $250, and the books close before Friday night.",
        },
    ),
    response(
        "pf-05", "problem-framing",
        "Users want a cheaper way to track the club's money. The constraint they mention is the budget. I am not giving a dollar figure or a deadline.",
        {"specific_user": "2", "measurable_constraint": "2"},
        {
            "specific_user": "Users are a general audience, and no role is named.",
            "measurable_constraint": "A budget is mentioned, and no dollar amount or deadline is given.",
        },
    ),
    response(
        "pf-06", "problem-framing",
        "The food pantry coordinator can schedule no more than 12 volunteers each week. That role and that weekly count are the constraint I would give a builder. I am stating a headcount, not a vague hope.",
        {"specific_user": "4", "measurable_constraint": "4"},
        {
            "specific_user": "The food pantry coordinator is a specific role.",
            "measurable_constraint": "The schedule is capped at 12 volunteers each week.",
        },
    ),
    response(
        "pf-07", "problem-framing",
        "The night librarian who advises the club is the person with the problem. I am not stating a budget, a headcount, or a deadline. The need is that the desk records stay in one place.",
        {"specific_user": "4", "measurable_constraint": "0"},
        {
            "specific_user": "The night librarian is a specific role.",
            "measurable_constraint": "The note says no budget, headcount, or deadline is stated.",
        },
    ),
    response(
        "pf-08", "problem-framing",
        "The club needs a budget tool.",
        {"specific_user": "2", "measurable_constraint": "0"},
        {
            "specific_user": "The club is named as a group, and no role such as treasurer is given.",
            "measurable_constraint": "The sentence names the kind of tool, not a limit on the problem.",
        },
    ),
    response(
        "pf-09", "problem-framing",
        "We should meet on Thursday to talk about the app and bring snacks. I have not picked a user or a limit for the tool. The note is about the meeting.",
        {"specific_user": "0", "measurable_constraint": "0"},
        {
            "specific_user": "No audience and no role are named, and the note says a user was not picked.",
            "measurable_constraint": "Thursday is a meeting day, and the note says no limit was chosen.",
        },
    ),
    response(
        "pf-10", "problem-framing",
        "The graduate tutors who staff the help table must finish the weekly roster check in 30 minutes. The tool should be built around that tutor role and that time limit. Both pieces belong in the problem statement.",
        {"specific_user": "4", "measurable_constraint": "4"},
        {
            "specific_user": "The graduate tutors are a specific role.",
            "measurable_constraint": "The roster check has to finish in 30 minutes.",
        },
    ),
    response(
        "rd-01", "readme-communication",
        "Just guess and figure it out from whatever is on the screen. I am not naming a program. I am not describing a next move.",
        {"correct_file": "0", "application": "0", "first_action": "0"},
        {
            "correct_file": "No file is named.",
            "application": "No program is named.",
            "first_action": "The reader is told to figure it out, and no action or place in the workbook is given.",
        },
    ),
    response(
        "rd-02", "readme-communication",
        "Open the spreadsheet and begin from whatever appears. I am not naming which tool to use. I have nothing to say about the next move inside it.",
        {"correct_file": "2", "application": "0", "first_action": "0"},
        {
            "correct_file": "A spreadsheet is mentioned, and shifts.xlsx is not.",
            "application": "No program is named.",
            "first_action": "No action and no sheet, cell, or field are described.",
        },
    ),
    response(
        "rd-03", "readme-communication",
        "Open shifts.xlsx in Excel so the roster is on the screen. I do not have a next step inside the workbook yet. Seeing the file open is as far as this note goes.",
        {"correct_file": "4", "application": "4", "first_action": "0"},
        {
            "correct_file": "The note names shifts.xlsx.",
            "application": "Excel is the program that opens the file.",
            "first_action": "No first action inside the workbook is described.",
        },
    ),
    response(
        "rd-04", "readme-communication",
        "The workbook the new user needs is shifts.xlsx. Some program on the computer can open it. After it opens, they should click around until the layout looks familiar.",
        {"correct_file": "4", "application": "2", "first_action": "2"},
        {
            "correct_file": "The note names shifts.xlsx.",
            "application": "A program is mentioned, and no specific application is named.",
            "first_action": "Click is an action, and no sheet, cell, or field is named.",
        },
    ),
    response(
        "rd-05", "readme-communication",
        "Open shifts.xlsx in Excel before changing any numbers. The first move is to select the Schedule sheet and type the shift date in the Monday column. A new user can follow those two instructions.",
        {"correct_file": "4", "application": "4", "first_action": "4"},
        {
            "correct_file": "The note says to open shifts.xlsx.",
            "application": "Excel is named.",
            "first_action": "The reader selects the Schedule sheet and types the shift date in the Monday column.",
        },
    ),
    response(
        "rd-06", "readme-communication",
        "Open attendance.xlsx in Google Sheets, which is the workbook I would hand a new user. First select the Attendance sheet and type the date in the first open cell. That is the sequence I would write down.",
        {"correct_file": "2", "application": "4", "first_action": "4"},
        {
            "correct_file": "A workbook is named, and it is attendance.xlsx rather than shifts.xlsx.",
            "application": "Google Sheets is named.",
            "first_action": "The reader selects the Attendance sheet and types the date in a cell.",
        },
    ),
    response(
        "rd-07", "readme-communication",
        "The file to open is shifts.xlsx, and Excel is the program I would use. After that the user should enter the shifts for the week. I am not naming a sheet or a cell.",
        {"correct_file": "4", "application": "4", "first_action": "2"},
        {
            "correct_file": "The note names shifts.xlsx.",
            "application": "Excel is named.",
            "first_action": "Enter is an action, and the note says no sheet or cell is named.",
        },
    ),
    response(
        "rd-08", "readme-communication",
        "The planner should be color-coded so each volunteer can see their own rows. Someone should explain the color legend at training. I am not writing opening steps.",
        {"correct_file": "0", "application": "0", "first_action": "0"},
        {
            "correct_file": "No file is named.",
            "application": "No program is named.",
            "first_action": "The note is about colors and training, and it says opening steps are not included.",
        },
    ),
    response(
        "rd-09", "readme-communication",
        "The workbook to open is shifts.xlsx. A program on the lab computer can open it. I would start by looking at the schedule tab, and I am not telling them a keystroke.",
        {"correct_file": "4", "application": "2", "first_action": "2"},
        {
            "correct_file": "The note names shifts.xlsx.",
            "application": "A program is mentioned, and no specific application is named.",
            "first_action": "The schedule tab is named, and no action such as select, enter, or click is given.",
        },
    ),
    response(
        "rd-10", "readme-communication",
        "Open shifts.xlsx with LibreOffice so the planner is editable. First navigate to the Hours sheet and enter the date in the Monday cell. Those two steps are enough for a new user to start.",
        {"correct_file": "4", "application": "4", "first_action": "4"},
        {
            "correct_file": "The note says to open shifts.xlsx.",
            "application": "LibreOffice is named.",
            "first_action": "The reader navigates to the Hours sheet and enters the date in the Monday cell.",
        },
    ),
    response(
        "dc-01", "dcf-valuation",
        "Money later is just money, so I am not taking a side on whether value rises or falls. I am not saying whether the clinic amount comes in or goes out. I am not naming a role for the rate.",
        {"discount_direction": "0", "flow_sign": "0", "rate_choice": "0"},
        {
            "discount_direction": "The note refuses to say whether today's value rises or falls.",
            "flow_sign": "The note refuses to say whether the clinic amount comes in or goes out.",
            "rate_choice": "No role for the rate is named.",
        },
    ),
    response(
        "dc-02", "dcf-valuation",
        "A higher discount rate lowers today's value of the clinic payment. That payment is the $1,000 arriving in one year. I would put a discount rate in the denominator and I am not saying what job that rate does.",
        {"discount_direction": "4", "flow_sign": "2", "rate_choice": "2"},
        {
            "discount_direction": "A higher discount rate lowers today's value, which matches the clinic receipt in the prompt.",
            "flow_sign": "The payment is named, and it is not called an inflow or an outflow.",
            "rate_choice": "A discount rate is mentioned, and it is not called a required return, a cost of capital, or a risk-free rate.",
        },
    ),
    response(
        "dc-03", "dcf-valuation",
        "The $1,000 the clinic will receive is an inflow. I am not discussing how the rate moves today's value. I am not naming a role for the rate.",
        {"discount_direction": "0", "flow_sign": "4", "rate_choice": "0"},
        {
            "discount_direction": "The note says it is not discussing whether value rises or falls.",
            "flow_sign": "The $1,000 the clinic receives is called an inflow, which matches the prompt.",
            "rate_choice": "No role for the rate is named.",
        },
    ),
    response(
        "dc-04", "dcf-valuation",
        "A higher discount rate raises today's value of the clinic's future receipt. I think the clinic comes out ahead when the rate is higher. I am not naming a role for the rate.",
        {"discount_direction": "0", "flow_sign": "2", "rate_choice": "0"},
        {
            "discount_direction": "The note says a higher rate raises today's value, which is the wrong direction for the clinic's receipt.",
            "flow_sign": "The receipt is named, and it is not called an inflow or an outflow.",
            "rate_choice": "No role for the rate is named.",
        },
    ),
    response(
        "dc-05", "dcf-valuation",
        "The clinic will receive $1,000, which is an inflow. A higher discount rate lowers today's value. The denominator should be a required return matched to the project's risk.",
        {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"},
        {
            "discount_direction": "A higher discount rate lowers today's value of the clinic's inflow.",
            "flow_sign": "The $1,000 receipt is called an inflow.",
            "rate_choice": "The rate in the denominator is a required return matched to project risk.",
        },
    ),
    response(
        "dc-06", "dcf-valuation",
        "The $1,000 the clinic will receive is an inflow. I would use a required return matched to the project's risk in the denominator. I have not said whether today's value rises or falls.",
        {"discount_direction": "0", "flow_sign": "4", "rate_choice": "4"},
        {
            "discount_direction": "The note says it has not chosen whether today's value rises or falls.",
            "flow_sign": "The clinic receipt is called an inflow.",
            "rate_choice": "The denominator is a required return matched to project risk.",
        },
    ),
    response(
        "dc-07", "dcf-valuation",
        "I am treating the clinic's $1,000 as money the clinic pays, so this payment is an outflow. A higher discount rate makes the present value of that future payment less negative. I am not naming what kind of rate belongs in the denominator.",
        {"discount_direction": "0", "flow_sign": "0", "rate_choice": "0"},
        {
            "discount_direction": "The direction is the one for an outflow, and the prompt is a receipt, so it does not match this cash flow.",
            "flow_sign": "The clinic receipt is called an outflow, which is the opposite of the prompt.",
            "rate_choice": "No role for the rate is named.",
        },
    ),
    response(
        "dc-08", "dcf-valuation",
        "Discount the inflow at 10 percent. The $1,000 coming in is an inflow to the clinic. I am not saying whether today's value rises or falls when the rate is higher.",
        {"discount_direction": "0", "flow_sign": "4", "rate_choice": "2"},
        {
            "discount_direction": "The note says it is not saying whether today's value rises or falls.",
            "flow_sign": "The $1,000 coming in is called an inflow.",
            "rate_choice": "Ten percent is given, and the rate is not given a role such as required return or risk-free rate.",
        },
    ),
    response(
        "dc-09", "dcf-valuation",
        "The clinic's $1,000 receipt is an inflow, not a cost. A higher discount rate lowers today's value of that inflow. I would use a cost of capital that matches the clinic project's risk, and a risk-free rate only if the payment were contractually certain.",
        {"discount_direction": "4", "flow_sign": "4", "rate_choice": "4"},
        {
            "discount_direction": "A higher discount rate lowers today's value of the inflow.",
            "flow_sign": "The receipt is called an inflow, and a cost is ruled out.",
            "rate_choice": "The rate is a cost of capital matched to project risk, or a risk-free rate if the payment is certain.",
        },
    ),
    response(
        "dc-10", "dcf-valuation",
        "The clinic will pay $1,000 in one year, and that payment is an outflow. A higher discount rate makes the present value of that future cost less negative. I would use a cost of capital that matches the project's risk, or a risk-free rate if the payment is contractually certain.",
        {"discount_direction": "0", "flow_sign": "0", "rate_choice": "4"},
        {
            "discount_direction": "Less negative is the outflow direction, and the prompt is a receipt, so the direction does not match this cash flow.",
            "flow_sign": "The clinic amount is called an outflow, and the prompt says the clinic will receive it.",
            "rate_choice": "The rate is a cost of capital, or a risk-free rate when the payment is certain.",
        },
    ),
]

EXPLANATIONS = [
    explain("dcf-c1", "dcf", "correct", "A positive cash flow one year from now is worth that cash flow divided by one plus the discount rate.", "That is the one-period present-value relation for a positive cash flow.", []),
    explain("dcf-c2", "dcf", "correct", "If the cash flow is positive and the discount rate rises, today's value falls.", "A larger discount factor reduces the present value of a positive cash flow.", []),
    explain("dcf-c3", "dcf", "correct", "At 8 percent, a cash inflow of 108 received in one year is worth 100 today.", "108 divided by 1.08 equals 100.", ["numeric"]),
    explain("dcf-c4", "dcf", "correct", "It is not true that, as a classmate claimed, raising the discount rate increases the present value of a positive cash flow.", "The classmate's claim has the direction backwards, and this sentence rejects it.", ["negation", "quoted_misconception"]),
    explain("dcf-c5", "dcf", "correct", "Discounting a positive cash flow for two years at 10 percent puts 1.10 squared in the denominator, so that cash flow is discounted more heavily than the same cash flow one year out at 10 percent.", "The two-year factor is 1.21, which is larger than the one-year factor of 1.10.", ["numeric"]),
    explain("dcf-a1", "dcf", "correct", "A higher discount rate lowers the present value of a future cash inflow.", "Dividing a positive cash flow by a larger factor produces a smaller present value.", []),
    explain("dcf-i1", "dcf", "incorrect", "Raising the discount rate increases the present value of a positive future cash flow.", "For a positive cash flow, a higher discount rate lowers present value.", []),
    explain("dcf-i2", "dcf", "incorrect", "A cash flow of 100 received next year and discounted at 10 percent is worth 110 today.", "Multiplying by 1.10 compounds the cash flow forward instead of discounting it.", ["numeric"]),
    explain("dcf-i3", "dcf", "incorrect", "Discounting by subtracting the rate, a cash flow of 100 next year at 10 percent is worth 90 today.", "The present value is 100 divided by 1.10, about 90.91, not 90.", ["numeric"]),
    explain("dcf-i4", "dcf", "incorrect", "Once a discount rate is chosen, a later change in that rate leaves the present value of the same cash flows unchanged.", "Present value depends on the discount rate, so a different rate produces a different present value.", []),
    explain("dcf-a3", "dcf", "incorrect", "Raising the discount rate from 8 percent to 10 percent increases the present value of a 108 dollar inflow received in one year.", "108 divided by 1.10 is about 98, which is less than 108 divided by 1.08, so the present value falls.", ["numeric"]),
    explain("dcf-a5", "dcf", "incorrect", "The discount rate in a discounted-cash-flow valuation is the Treasury yield, including when the project's cash flows are risky.", "Risky project cash flows are discounted at a risk-adjusted required return, not the Treasury yield.", ["discipline_qualifier"]),
    explain("dcf-a4", "dcf", "ambiguous", "We are discounting this cash flow because the cash flow is risky.", "Missing condition: whether the cash flow is risky. If it has systematic risk, a risk premium belongs in the discount rate. If the cash flow is certain, the reason is wrong, because a certain cash flow is discounted for the time value of money.", []),
    explain("dcf-a6", "dcf", "ambiguous", "I would discount the project's free cash flows at the cost of equity.", "Missing condition: whether the firm uses debt. For an all-equity firm the cost of equity is the right rate. When the firm uses debt, free cash flows are discounted at the weighted average cost of capital.", []),
    explain("dcf-a7", "dcf", "ambiguous", "I used the company's WACC as the discount rate for this project.", "Missing condition: whether the project's risk matches the company's existing business. The company WACC fits a project with the same risk. It is the wrong rate when the project is safer or riskier than the company.", []),
    explain("wacc-c1", "wacc", "correct", "WACC weights the after-tax cost of debt and the cost of equity by their shares of target market value.", "That is the standard tax-adjusted weighted average cost of capital.", []),
    explain("wacc-c2", "wacc", "correct", "When interest is tax-deductible, the after-tax cost of debt equals the interest rate times one minus the marginal tax rate.", "The interest tax shield scales the cost of debt by one minus the tax rate.", ["numeric"]),
    explain("wacc-c3", "wacc", "correct", "Under the CAPM, the cost of equity equals the risk-free rate plus beta times the market risk premium.", "That is the capital-asset-pricing-model expression for the cost of equity.", ["discipline_qualifier"]),
    explain("wacc-c4", "wacc", "correct", "Holding the weights and the cost of debt fixed, a higher cost of equity raises WACC.", "Equity is one term in the weighted average, so a higher equity cost raises the average when the weights stay put.", []),
    explain("wacc-c5", "wacc", "correct", "In the no-tax Modigliani-Miller setting, changing the mix of debt and equity does not change WACC just because debt was added.", "Without taxes, the rise in the cost of equity offsets the cheaper debt, so WACC is unchanged.", ["discipline_qualifier"]),
    explain("wacc-a1", "wacc", "correct", "WACC is the company's overall cost of capital. It combines the cost of debt and the cost of equity in proportion to their weights.", "That is what the weighted average cost of capital measures for the firm.", []),
    explain("wacc-i2", "wacc", "incorrect", "Under the CAPM, a higher equity beta lowers the cost of equity.", "In the CAPM a higher beta raises the cost of equity, because beta multiplies a positive market risk premium.", ["negation", "discipline_qualifier"]),
    explain("wacc-i3", "wacc", "incorrect", "Replacing equity with cheaper debt lowers WACC by the full gap between the two costs, and the cost of equity stays the same.", "Adding debt raises the cost of equity, so WACC does not fall by the full gap and the cost of equity does not stay fixed.", []),
    explain("wacc-i4", "wacc", "incorrect", "The interest tax shield increases the after-tax cost of debt.", "The shield multiplies the cost of debt by one minus the tax rate, which lowers that component.", []),
    explain("wacc-i5", "wacc", "incorrect", "I would weight equity in WACC at book value, and that is still the weight I would use when the market value of equity is several times book value.", "The standard weights are target market values, so book weights are the wrong weights when market value is several times book.", ["numeric"]),
    explain("wacc-a2", "wacc", "incorrect", "I read that WACC equals the coupon rate on the firm's bonds, and that coupon is the WACC I would use.", "WACC blends the after-tax cost of debt and the cost of equity, so it is not equal to the coupon.", ["quoted_misconception"]),
    explain("wacc-a4", "wacc", "incorrect", "A WACC of 8 percent means the project will earn 8 percent.", "WACC is the discount rate applied to the project's cash flows, not a return the project is promised to earn.", ["numeric"]),
    explain("wacc-a5", "wacc", "ambiguous", "I used the coupon rate on the bonds the firm already has outstanding as the cost of debt.", "Missing condition: whether those bonds are priced at par. At par the coupon equals the yield, so the claim is right. Away from par the cost of debt is the current yield, not the coupon.", []),
    explain("wacc-a8", "wacc", "ambiguous", "The project will be financed with the same debt and equity mix as the firm, so I built the discount rate from the firm's equity beta.", "Missing condition: whether the project's business risk matches the firm's existing assets. The firm beta fits when the risks match. It does not fit when the project is safer or riskier than the firm.", ["numeric"]),
    explain("wacc-a10", "wacc", "ambiguous", "I weighted debt and equity in the WACC at their current market values.", "Missing condition: whether the current mix is the firm's target capital structure. Current market weights are right when the firm is at its target. They are the wrong weights when the current mix is a temporary departure from the target.", []),
    explain("var-c1", "var", "correct", "A 5 percent one-day VaR of 2 million means losses at least that large fall in the worst 5 percent of one-day outcomes. It is not the most the portfolio can lose.", "VaR is a loss quantile for a stated horizon and confidence level, not a maximum loss.", ["numeric"]),
    explain("var-c2", "var", "correct", "VaR is a quantile of the loss distribution. It does not report the average loss in the tail past that quantile.", "The average of that tail is expected shortfall, which is a different number from VaR.", []),
    explain("var-c3", "var", "correct", "For the same portfolio and the same holding period, a 99 percent VaR is at least as large a loss as a 95 percent VaR.", "On one loss distribution, the 99 percent quantile sits at least as far into the tail as the 95 percent quantile.", ["numeric"]),
    explain("var-c4", "var", "correct", "Measured at the same horizon and the same confidence level, a smaller VaR is a smaller loss threshold.", "With the horizon and the confidence level held fixed, the smaller number is the less extreme loss.", []),
    explain("var-c5", "var", "correct", "Under a normal model with a mean of zero, a textbook approximation sets 95 percent VaR near 1.65 standard deviations of loss.", "For a zero-mean normal loss, the 95 percent quantile is about 1.65 standard deviations.", ["numeric", "discipline_qualifier"]),
    explain("var-a3", "var", "correct", "Regulators often scale a one-day VaR by the square root of 10 when they want a ten-day figure.", "That square-root-of-time step is a common regulatory practice for turning a one-day VaR into a ten-day VaR.", ["numeric", "discipline_qualifier"]),
    explain("var-i1", "var", "incorrect", "VaR is the largest loss the portfolio can have. Once the VaR is known, a worse loss is ruled out.", "VaR is a quantile. Losses past that quantile can still occur, so it is not a maximum.", []),
    explain("var-i3", "var", "incorrect", "A 95 percent VaR means the portfolio loses money on 95 percent of days.", "A 95 percent VaR is a tail threshold. It does not say that losses happen on 95 percent of days.", ["numeric"]),
    explain("var-i4", "var", "incorrect", "VaR and expected shortfall are the same statistic under two names.", "Expected shortfall averages the losses beyond the VaR quantile, so the two numbers differ when that tail is not flat.", []),
    explain("var-i5", "var", "incorrect", "The ten-day VaR equals the square root of 10 times the one-day VaR, and that equality does not depend on how the returns behave.", "Square-root-of-time scaling needs assumptions about the returns, such as independence across days. It is not true for every return series.", ["numeric"]),
    explain("var-a2", "var", "incorrect", "CVaR is a cap on losses. The loss stops at the CVaR figure.", "CVaR is the average loss in the tail beyond VaR. It is not a cap, and some tail losses are larger than that average.", []),
    explain("var-a4", "var", "incorrect", "Historical VaR is computed from past returns, so this month's VaR will equal next month's VaR.", "A figure built from past returns does not determine that next month's VaR equals this month's.", []),
    explain("var-a6", "var", "ambiguous", "A 95 percent VaR of 2 million means a loss larger than 2 million about one day in twenty.", "Missing condition: the holding period. The sentence is right for a one-day VaR. It is wrong for a ten-day VaR, which describes ten-day losses rather than single days.", ["numeric"]),
    explain("var-a8", "var", "ambiguous", "I used three years of past returns for the VaR, so the number describes the portfolio we hold now.", "Missing condition: whether today's positions are the ones run through that history. The claim is right when current weights are applied to the old returns. It is wrong when the number is the VaR of the old book and the positions have since changed.", []),
    explain("var-a9", "var", "ambiguous", "The 99 percent VaR is a larger loss than the 95 percent VaR.", "Missing condition: whether both figures use the same holding period. They line up that way for one portfolio over one horizon. A 95 percent VaR over a much longer horizon can be the larger loss.", ["numeric"]),
    explain("ext-c1", "externalities", "correct", "A negative production externality is a cost imposed on someone who is not paid by the producer, so private cost sits below social cost.", "Social cost equals private cost plus the external cost the producer does not bear.", []),
    explain("ext-c2", "externalities", "correct", "With a negative production externality and no corrective policy, the unregulated quantity is higher than the socially efficient quantity.", "The producer ignores the external cost, so the market quantity is too high.", []),
    explain("ext-c3", "externalities", "correct", "In the standard model, a Pigouvian tax set equal to marginal external cost lines up private cost and social cost.", "The tax makes the producer face the external cost at the margin.", ["discipline_qualifier"]),
    explain("ext-c4", "externalities", "correct", "A positive externality that the producer does not capture leads to too little of the activity if it is left unregulated.", "The producer ignores the external benefit, so the unregulated quantity is below the social optimum.", ["negation"]),
    explain("ext-c5", "externalities", "correct", "When property rights are clear and transaction costs are low, bargaining can internalize an externality in the Coase setting.", "Those are the Coase conditions under which bargaining can reach the efficient quantity.", ["discipline_qualifier"]),
    explain("ext-c6", "externalities", "correct", "In the standard model, a subsidy equal to the marginal external benefit raises the unregulated quantity of a positive externality toward the efficient amount.", "The producer ignores the external benefit, and a subsidy of that size gives the producer a reason to supply more.", ["discipline_qualifier"]),
    explain("ext-i1", "externalities", "incorrect", "A negative externality means the firm produces less than the socially efficient quantity.", "With a negative externality and no policy, the unregulated quantity is too high, not too low.", ["negation"]),
    explain("ext-i3", "externalities", "incorrect", "A tax on a negative externality increases the efficient quantity of the good.", "The tax is there to reduce quantity toward the social optimum. It does not raise the efficient quantity.", []),
    explain("ext-i5", "externalities", "incorrect", "The social cost of a negative externality is lower than the private cost.", "Social cost is private cost plus the external cost, so it is higher than private cost.", []),
    explain("ext-a1", "externalities", "incorrect", "A benefit that falls on a third party who does not pay for it is not an externality. An externality has to be a harm.", "An unpaid benefit to a third party is a positive externality, so the term is not limited to harms.", ["negation"]),
    explain("ext-a2", "externalities", "incorrect", "Unregulated pollution is already the efficient quantity, because the market has accounted for the damage.", "When pollution is a cost the producer does not pay, the unregulated quantity is higher than the efficient quantity.", []),
    explain("ext-a5", "externalities", "incorrect", "A tax of 5 dollars per unit brings this negative externality to the efficient quantity when the marginal external cost is 12 dollars per unit.", "The corrective tax has to match the marginal external cost, and 5 dollars does not match 12 dollars.", ["numeric"]),
    explain("ext-a6", "externalities", "ambiguous", "A tax set equal to the external cost would move this market to the efficient quantity.", "Missing condition: the sign of the externality. The tax does that for a negative externality. For a positive externality the matching instrument is a subsidy, and a tax moves quantity the wrong way.", []),
    explain("ext-a7", "externalities", "ambiguous", "Left on its own, this market produces more than the efficient amount.", "Missing condition: the sign of the externality. That is right for a negative externality. It is wrong for a positive externality, where the unregulated quantity is too small.", []),
    explain("ext-a8", "externalities", "ambiguous", "Once the property right is assigned, the firm and the neighbors can bargain to the efficient amount of the externality.", "Missing condition: whether transaction costs are low. Bargaining can reach the efficient amount when it is cheap to bargain. It does not when transaction costs are high enough to block the deal.", ["discipline_qualifier"]),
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


def _why_text(why) -> str:
    if isinstance(why, dict):
        return " | ".join(key + ": " + value for key, value in why.items())
    return str(why)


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
            "why": _why_text(item["why"]),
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


DOMAIN_TITLES = {
    "dcf": "Discounted cash flow",
    "wacc": "WACC",
    "var": "Value at risk",
    "externalities": "Externalities",
}

PACK_FILES = {
    "investment-memo": ROOT / "docs" / "data" / "rubric_packs" / "investment-memo.json",
    "problem-framing": ROOT / "docs" / "data" / "rubric_packs" / "problem-framing.json",
    "readme-communication": ROOT / "docs" / "data" / "rubric_packs" / "readme-communication.json",
    "dcf-valuation": HERE / "packs" / "dcf-valuation.json",
}

CHANGELOG = """## What changed from the previous draft

Zachary Smith approved these labels on 2026-12-13. The notes below record the draft decisions that were locked.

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
"""


def _pack(pack_id: str) -> dict:
    if pack_id == "dcf-valuation":
        return DCF_PACK
    return json.loads(PACK_FILES[pack_id].read_text(encoding="utf-8"))


def write_review(rows) -> None:
    fieldnames = ["id", "set", "domain_or_pack", "gold", "features", "text", "why", "instructor_spot_check"]
    with (HERE / "review.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    label_counts = {label: sum(1 for item in EXPLANATIONS if item["label"] == label) for label in ("correct", "incorrect", "ambiguous")}
    pairs = sum(len(item["gold"]) for item in RESPONSES)
    lines = [
        "# Held-out v1 review for the instructor",
        "",
        "Status: **" + STATUS + "**.",
        "",
        "Approved by " + APPROVED_BY + " on " + APPROVED_ON + ". These labels are the frozen official set. Editing this sheet does not change what the runner scores.",
        "",
        "Design principle: the set should look like ordinary course work. Students are assumed to hand in coherent answers. Most verification items are clearly correct or clearly incorrect claims, including common misconceptions. Ambiguous items are a smaller share, about 15 to 20 percent, and they are underspecified answers a student might actually write. Scoring answers are mostly good-faith attempts, with a natural spread from strong to partial to a typical mistake, plus a few short or off-prompt answers. Items are not written to trick a model.",
        "",
        "## Counts",
        "",
        "- Verification items: " + str(len(EXPLANATIONS)) + " (" + ", ".join(
            label + " " + str(label_counts[label]) for label in ("correct", "incorrect", "ambiguous")
        ) + ").",
        "- Ambiguous share: " + str(label_counts["ambiguous"]) + " of " + str(len(EXPLANATIONS)) + ".",
    ]
    for domain in ("dcf", "wacc", "var", "externalities"):
        subset = [item for item in EXPLANATIONS if item["domain"] == domain]
        bits = ", ".join(
            label + " " + str(sum(1 for item in subset if item["label"] == label))
            for label in ("correct", "incorrect", "ambiguous")
        )
        lines.append("- " + DOMAIN_TITLES[domain] + ": " + str(len(subset)) + " (" + bits + ").")
    lines.append("- Scoring responses: " + str(len(RESPONSES)) + ". Scoring pairs (response x criterion): " + str(pairs) + ".")
    for pack_id in ("investment-memo", "problem-framing", "readme-communication", "dcf-valuation"):
        subset = [item for item in RESPONSES if item["pack_id"] == pack_id]
        pack_pairs = sum(len(item["gold"]) for item in subset)
        lines.append("- " + pack_id + ": " + str(len(subset)) + " responses, " + str(pack_pairs) + " pairs.")
    lines.extend(["", CHANGELOG.rstrip(), "", "## Verification", ""])
    number = 1
    current = None
    for item in EXPLANATIONS:
        if item["domain"] != current:
            current = item["domain"]
            lines.extend(["### " + DOMAIN_TITLES[current], ""])
        lines.append("#### V" + str(number) + ". " + item["id"] + " — " + item["label"])
        lines.append("")
        lines.append(item["explanation"])
        lines.append("")
        lines.append("Rationale: " + item["why"])
        lines.append("")
        number += 1
    lines.extend(["## Scoring", ""])
    number = 1
    current_pack = None
    for item in RESPONSES:
        if item["pack_id"] != current_pack:
            current_pack = item["pack_id"]
            pack = _pack(current_pack)
            lines.extend(["### " + pack["title"], "", "Prompt: " + pack["initial_prompt"], ""])
            for criterion in pack["criteria"]:
                lines.append("**" + criterion["name"] + "** (`" + criterion["id"] + "`)")
                lines.append("")
                for level in ("0", "2", "4"):
                    lines.append("- " + level + ": " + criterion["levels"][level])
                lines.append("")
        lines.append("#### S" + str(number) + ". " + item["id"])
        lines.append("")
        lines.append(item["response"])
        lines.append("")
        for criterion_id, level in item["gold"].items():
            reason = item["why"][criterion_id] if isinstance(item["why"], dict) else item["why"]
            lines.append("- " + criterion_id + " = " + level + ". " + reason)
        lines.append("")
        number += 1
    (HERE / "review.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    counts = {}
    for item in EXPLANATIONS:
        counts[item["label"]] = counts.get(item["label"], 0) + 1
    if len(RESPONSES) < 40 or len(EXPLANATIONS) < 60:
        raise SystemExit("Held-out set is smaller than the planned size")
    n = len(EXPLANATIONS)
    ambiguous = counts.get("ambiguous", 0)
    if not (0.15 - 1e-9 <= ambiguous / n <= 0.20 + 1e-9):
        raise SystemExit("Ambiguous share is outside 15-20 percent: " + str(counts))
    if counts.get("correct", 0) <= ambiguous or counts.get("incorrect", 0) <= ambiguous:
        raise SystemExit("Correct and incorrect should be the bulk of the set: " + str(counts))
    (HERE / "packs").mkdir(exist_ok=True)
    write_json(HERE / "packs" / "dcf-valuation.json", DCF_PACK)
    write_json(HERE / "responses.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "note": "Labels approved by Zachary Smith on 2026-12-13. Most answers are ordinary good-faith work; a few are brief or off the prompt.",
        "items": RESPONSES,
    })
    write_json(HERE / "explanations.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "note": "Labels approved by Zachary Smith on 2026-12-13. Most items are ordinary correct or incorrect student claims. Ambiguous items are underspecified answers, not puzzles.",
        "items": EXPLANATIONS,
    })
    write_json(HERE / "loop_students.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "note": "Scripted students. Attempt text is authored. The model under test does not write the student.",
        "items": LOOP,
    })
    write_json(HERE / "concept_bank.json", {
        "benchmark_id": "heldout_v1",
        "labels_status": STATUS,
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "note": "Instructor-approved concepts. Feedback may quote these ideas and must not add a new requirement. correct_direction, when present, is the driver-to-outcome relation the checker enforces. higher says which way the outcome moves when the driver rises. when selects that polarity if the sentence names one of its terms. sign on a when entry is the cash-flow sign of those terms, positive or negative, and is how magnitude and closer-to-zero wording is read.",
        "criteria": CONCEPTS,
    })
    write_review(review_rows())
    manifest = write_manifest()
    print("responses", len(RESPONSES), "explanations", len(EXPLANATIONS), "loop", len(LOOP))
    print("manifest", manifest["files"]["responses.json"]["sha256"][:12])


if __name__ == "__main__":
    main()
