"""Hand-computed keys for the transfer solver. No model is called."""
from __future__ import annotations

import json
import unittest

from experiments.heldout_v2 import load_v2, stage_plan
from experiments.transfer_solver import solve_transfer


def _item(check: str):
    return next(item for item in load_v2()["misconceptions"] if item["check"] == check)


def _given(value, unit):
    return {"value": value, "unit": unit}


class TransferSolverTests(unittest.TestCase):
    def test_present_value_uses_the_question_numbers(self):
        item = _item("pv")
        # 85 / 1.12 = 75.892857..., rounded to cents is 75.89.
        # This is the qwen dcf-compound hand-check case, reduced to givens.
        solved = solve_transfer(item, {
            "concept": "discount_identity",
            "scenario_text": "A cash flow of 85 dollars arrives next year. The discount rate is 12 percent. What is it worth today?",
            "givens": {"cash": _given(85, "dollars"), "rate": _given(12, "percent"), "years": _given(1, "years")},
            "asks": ["present_value"],
        })
        self.assertTrue(solved["ok"], solved["problems"])
        self.assertEqual(solved["answer_key"]["present_value"], 75.89)
        # 100 / 1.10 = 90.9090..., the dcf-subtract case that already passed the old checker.
        subtract = next(row for row in load_v2()["misconceptions"] if row["id"] == "dcf-subtract")
        solved = solve_transfer(subtract, {
            "concept": "discount_identity",
            "scenario_text": "The firm receives 100 dollars in one year. The discount rate is 10 percent. What is the present value?",
            "givens": {"cash": _given(100, "dollars"), "rate": _given(10, "percent"), "years": _given(1, "years")},
            "asks": ["present_value"],
        })
        self.assertEqual(solved["answer_key"]["present_value"], 90.91)
        # 100 / 1.12**5 = 56.7426..., not the 46.51 key in the llama dcf-compound hand-check.
        solved = solve_transfer(item, {
            "concept": "discount_identity",
            "scenario_text": "A cash flow of 100 dollars is received in 5 years. The discount rate is 12 percent. What is the present value?",
            "givens": {"cash": _given(100, "dollars"), "rate": _given(12, "percent"), "years": _given(5, "years")},
            "asks": ["present_value"],
        })
        self.assertEqual(solved["answer_key"]["present_value"], 56.74)

    def test_discount_direction_falls_when_the_rate_rises(self):
        item = _item("pv_direction")
        # 1000 / 1.10**5 = 620.9213..., the gemma dcf-direction hand-check.
        solved = solve_transfer(item, {
            "concept": "discount_direction",
            "scenario_text": "A company receives a cash inflow of 1000 dollars in 5 years. The discount rate rises from 5 percent to 10 percent. What is the present value at the higher rate?",
            "givens": {
                "cash": _given(1000, "dollars"),
                "low_rate": _given(5, "percent"),
                "high_rate": _given(10, "percent"),
                "years": _given(5, "years"),
            },
            "asks": ["present_value_at_higher_rate", "direction_when_rate_rises"],
        })
        self.assertTrue(solved["ok"], solved["problems"])
        self.assertEqual(solved["answer_key"]["present_value_at_higher_rate"], 620.92)
        self.assertEqual(solved["answer_key"]["direction_when_rate_rises"], "fall")
        # 250 / 1.06 = 235.849... and 250 / 1.09 = 229.357...
        solved = solve_transfer(item, {
            "concept": "discount_direction",
            "scenario_text": "An inflow of 250 dollars arrives in one year. The discount rate rises from 6 percent to 9 percent. Does the present value fall?",
            "givens": {
                "cash": _given(250, "dollars"),
                "low_rate": _given(6, "percent"),
                "high_rate": _given(9, "percent"),
                "years": _given(1, "years"),
            },
            "asks": ["present_value_at_lower_rate", "present_value_at_higher_rate", "direction_when_rate_rises"],
        })
        self.assertEqual(solved["answer_key"]["present_value_at_lower_rate"], 235.85)
        self.assertEqual(solved["answer_key"]["present_value_at_higher_rate"], 229.36)
        self.assertEqual(solved["answer_key"]["direction_when_rate_rises"], "fall")

    def test_wacc_tax_beta_and_blend(self):
        tax = _item("after_tax_debt")
        # 10 * (1 - 0.30) = 7, the llama wacc-tax hand-check.
        solved = solve_transfer(tax, {
            "concept": "after_tax_debt",
            "scenario_text": "Interest is 10 percent and the tax rate is 30 percent. What is the after-tax cost of debt?",
            "givens": {"debt_rate": _given(10, "percent"), "tax_rate": _given(30, "percent")},
            "asks": ["after_tax_cost"],
        })
        self.assertEqual(solved["answer_key"]["after_tax_cost_percent"], 7)
        # 8 * (1 - 0.25) = 6, the qwen and gemma hand-check.
        solved = solve_transfer(tax, {
            "concept": "after_tax_debt",
            "scenario_text": "The pre-tax cost of debt is 8 percent and the tax rate is 25 percent. What is the after-tax cost?",
            "givens": {"debt_rate": _given(8, "percent"), "tax_rate": _given(25, "percent")},
            "asks": ["after_tax_cost"],
        })
        self.assertEqual(solved["answer_key"]["after_tax_cost_percent"], 6)
        beta = _item("capm_direction")
        # 4 + 1.2*6 = 11.2 and 4 + 1.5*6 = 13, the qwen wacc-beta hand-check.
        solved = solve_transfer(beta, {
            "concept": "capm_beta",
            "scenario_text": "The risk-free rate is 4 percent and the premium is 6 percent. Beta rises from 1.2 to 1.5. What happens to the cost of equity?",
            "givens": {
                "risk_free": _given(4, "percent"),
                "premium": _given(6, "percent"),
                "beta_high": _given(1.5, "ratio"),
                "beta_low": _given(1.2, "ratio"),
            },
            "asks": ["cost_at_higher_beta", "cost_at_lower_beta", "direction_when_beta_rises"],
        })
        self.assertTrue(solved["ok"], solved["problems"])
        self.assertEqual(solved["answer_key"]["cost_at_lower_beta_percent"], 11.2)
        self.assertEqual(solved["answer_key"]["cost_at_higher_beta_percent"], 13)
        self.assertEqual(solved["answer_key"]["direction_when_beta_rises"], "rise")
        blend = _item("wacc_blend")
        # 0.5*10 + 0.5*4 = 7, which is not the 5 percent coupon.
        solved = solve_transfer(blend, {
            "concept": "wacc_blend",
            "scenario_text": "The cost of equity is 10 percent and the after-tax cost of debt is 4 percent. The equity weight is 50 percent. The coupon is 5 percent. What is WACC, and does it equal the coupon?",
            "givens": {
                "equity_cost": _given(10, "percent"),
                "after_tax_debt_cost": _given(4, "percent"),
                "equity_weight": _given(50, "percent"),
                "coupon": _given(5, "percent"),
            },
            "asks": ["wacc", "equals_coupon"],
        })
        self.assertEqual(solved["answer_key"]["wacc_percent"], 7)
        self.assertEqual(solved["answer_key"]["equals_coupon"], "no")

    def test_var_and_externalities(self):
        var_max = _item("var_not_max")
        solved = solve_transfer(var_max, {
            "concept": "var_quantile",
            "scenario_text": "The VaR is 500000 dollars. A later loss is 750000 dollars. Can the larger loss happen?",
            "givens": {"var_loss": _given(500000, "dollars"), "larger_loss": _given(750000, "dollars")},
            "asks": ["larger_loss_can_happen"],
        })
        self.assertEqual(solved["answer_key"]["larger_loss_can_happen"], "yes")
        frequency = _item("var_frequency")
        solved = solve_transfer(frequency, {
            "concept": "var_frequency",
            "scenario_text": "The VaR confidence is 95 percent. What share of days is beyond that VaR?",
            "givens": {"confidence": _given(95, "percent")},
            "asks": ["share_of_days"],
        })
        self.assertEqual(solved["answer_key"]["share_percent"], 5)
        self.assertEqual(solved["answer_key"]["share_of_days"], "about 5 percent of days")
        cvar = _item("cvar_not_cap")
        solved = solve_transfer(cvar, {
            "concept": "cvar_not_cap",
            "scenario_text": "CVaR is 2.5 million dollars. A single loss is 4 million dollars. Can that loss exceed CVaR?",
            "givens": {"cvar": _given(2500000, "dollars"), "larger_loss": _given(4000000, "dollars")},
            "asks": ["larger_loss_can_exceed_cvar"],
        })
        self.assertEqual(solved["answer_key"]["larger_loss_can_exceed_cvar"], "yes")
        quantity = _item("externality_quantity")
        solved = solve_transfer(quantity, {
            "concept": "negative_quantity",
            "scenario_text": "Smoke is a negative externality. The unregulated quantity is 100. The efficient quantity is 70. Which is higher?",
            "givens": {"unregulated_quantity": _given(100, "count"), "efficient_quantity": _given(70, "count")},
            "asks": ["unregulated_versus_efficient"],
        })
        self.assertEqual(solved["answer_key"]["unregulated_versus_efficient"], "higher")
        tax = _item("pigouvian_match")
        # The qwen ext-tax hand-check: 5 does not equal 12. The required tax is 12, not the 5 in the gemma key.
        solved = solve_transfer(tax, {
            "concept": "pigouvian_tax",
            "scenario_text": "The tax is 5 dollars per unit and the marginal external cost is 12 dollars per unit. Does the tax equal the external cost, and what tax is required?",
            "givens": {"tax": _given(5, "dollars_per_unit"), "external_cost": _given(12, "dollars_per_unit")},
            "asks": ["tax_equals_external_cost", "required_tax"],
        })
        self.assertEqual(solved["answer_key"]["tax_equals_external_cost"], "no")
        self.assertEqual(solved["answer_key"]["required_tax"], 12)
        benefit = _item("positive_externality")
        solved = solve_transfer(benefit, {
            "concept": "positive_externality",
            "scenario_text": "A neighbor does not pay the beekeeper. The unpaid benefit is 200 dollars. Is that an externality?",
            "givens": {"unpaid_benefit": _given(200, "dollars")},
            "asks": ["is_externality"],
        })
        self.assertEqual(solved["answer_key"]["is_externality"], "yes")

    def test_missing_or_inconsistent_givens_are_unanswerable(self):
        blend = _item("wacc_blend")
        # The gemma wacc-coupon hand-check never stated an after-tax debt cost. The coupon is not that cost.
        solved = solve_transfer(blend, {
            "concept": "wacc_blend",
            "scenario_text": "The equity cost is 10 percent, the coupon is 6 percent, and the debt weight is 40 percent. What is WACC?",
            "givens": {"equity_cost": _given(10, "percent"), "coupon": _given(6, "percent")},
            "asks": ["wacc"],
        })
        self.assertFalse(solved["ok"])
        self.assertIn("unanswerable", solved["problems"])
        self.assertIsNone(solved["answer_key"])
        direction = _item("pv_direction")
        solved = solve_transfer(direction, {
            "concept": "discount_direction",
            "scenario_text": "An inflow of 250 dollars arrives in one year. The discount rate rises from 6 percent to 9 percent.",
            "givens": {
                "cash": _given(250, "dollars"),
                "low_rate": _given(6, "percent"),
                "high_rate": _given(11, "percent"),
                "years": _given(1, "years"),
            },
            "asks": ["direction_when_rate_rises"],
        })
        self.assertIn("givens_mismatch", solved["problems"])
        solved = solve_transfer(direction, {
            "concept": "discount_direction",
            "scenario_text": "An inflow of 250 dollars arrives in one year. The discount rate always rises from 6 percent to 9 percent.",
            "givens": {
                "cash": _given(250, "dollars"),
                "low_rate": _given(6, "percent"),
                "high_rate": _given(9, "percent"),
                "years": _given(1, "years"),
            },
            "asks": ["direction_when_rate_rises"],
        })
        self.assertIn("absolute_wording", solved["problems"])
        solved = solve_transfer(direction, {
            "concept": "discount_direction",
            "scenario_text": "Use the syllabus rate. An inflow of 250 dollars arrives in one year. The discount rate rises from 6 percent to 9 percent.",
            "givens": {
                "cash": _given(250, "dollars"),
                "low_rate": _given(6, "percent"),
                "high_rate": _given(9, "percent"),
                "years": _given(1, "years"),
            },
            "asks": ["direction_when_rate_rises"],
        })
        self.assertIn("course_context", solved["problems"])
        beta = _item("capm_direction")
        solved = solve_transfer(beta, {
            "concept": "capm_beta",
            "scenario_text": "Beta rises from 0.8 to 1.2. What is the right rate?",
            "givens": {"beta_high": _given(1.2, "ratio"), "beta_low": _given(0.8, "ratio")},
            "asks": ["direction_when_beta_rises"],
        })
        self.assertTrue("rate_without_problem" in solved["problems"] or "unanswerable" in solved["problems"])

    def test_computed_stage_is_twelve_calls_and_does_not_replace_the_old_stage(self):
        plan = stage_plan(["transfer_questions_computed"])
        self.assertEqual(plan["per_condition"]["transfer_questions_computed"], 12)
        self.assertEqual(plan["calls_per_condition_if_feedback_addresses_the_concept"], 12)
        self.assertEqual(plan["calls_per_condition_if_feedback_misses"], 12)
        old = stage_plan(["transfer_questions"])
        self.assertEqual(old["calls_per_condition_if_feedback_addresses_the_concept"], 12)

    def test_recorded_computed_stage_stores_the_solver_key(self):
        from experiments.heldout_v2 import run_recorded_stages
        from experiments.run import parse_args
        import tempfile

        item = _item("after_tax_debt")
        payload = {
            "concept": "after_tax_debt",
            "scenario_text": "Interest is 10 percent and the tax rate is 30 percent. What is the after-tax cost of debt?",
            "givens": {"debt_rate": _given(10, "percent"), "tax_rate": _given(30, "percent")},
            "asks": ["after_tax_cost"],
        }

        def remote(args, spec, messages, api_key, job, seed=None):
            self.assertEqual(job, "transfer_computed")
            self.assertNotIn("answer_key", messages[1]["content"])
            if "wacc-tax" in messages[1]["content"] or item["id"] in messages[1]["content"]:
                return {"content": json.dumps(payload), "error": ""}
            return {"content": "{}", "error": ""}

        with tempfile.TemporaryDirectory() as tmp:
            args = parse_args([
                "--stages", "transfer_questions_computed",
                "--conditions", "llama3.1-8b",
                "--out", tmp,
            ])
            code = run_recorded_stages(args, ["transfer_questions_computed"], remote=remote)
            self.assertEqual(code, 0)
            with open(tmp + "/raw.jsonl", encoding="utf-8") as handle:
                rows = [json.loads(line) for line in handle]
            tax = next(row for row in rows if row["item_id"] == "wacc-tax")
            self.assertTrue(tax["ok"], tax["problems"])
            self.assertEqual(tax["answer_key"]["after_tax_cost_percent"], 7)
            self.assertEqual(len(rows), 12)


if __name__ == "__main__":
    unittest.main()
