"""Draft held-out v2 stages. These tests do not call a model."""
from __future__ import annotations

import contextlib
import csv
import io
import json
import tempfile
import unittest

from experiments.catalog import concepts_for, estimate_calls, load_heldout
from experiments.checks import validate_feedback
from experiments.freeze_heldout import differences
from experiments.heldout_v2 import (
    APPROVAL_NOTE,
    APPROVED_BY,
    CONDITIONS,
    STAGES,
    V2,
    adaptation_traces,
    check_transfer_question,
    execute_stages,
    expected_answer,
    load_v2,
    oversight_from_traces,
    run_recorded_stages,
    scripted_answer,
    simulate,
    stage_plan,
    v2_differences,
    write_v2_manifest,
)
from experiments.idea_match import idea_addressed, match_accuracy
from experiments.run import main, parse_args


class HeldoutV2Tests(unittest.TestCase):
    def test_v1_manifest_is_unchanged(self):
        self.assertEqual(differences(), [])
        held = load_heldout()
        self.assertEqual(held["labels_status"], "approved")
        plan = estimate_calls(held, ["a", "b", "c", "d"], {"scoring", "feedback", "verification", "loop"}, None)
        self.assertEqual(plan["per_model"], {"scoring": 40, "feedback": 40, "verification": 60, "loop": 56})

    def test_v2_labels_are_approved_under_delegation(self):
        data = load_v2()
        self.assertEqual(data["labels_status"], "approved")
        self.assertEqual(data["approved_by"], APPROVED_BY)
        self.assertEqual(data["approved_on"], "2026-12-13")
        self.assertIn("did not personally review", data["approval_note"])
        self.assertIn(APPROVAL_NOTE, data["approval_note"])
        self.assertEqual(len(data["misconceptions"]), 12)
        self.assertEqual(len(data["students"]), 20)
        self.assertEqual(set(data["personas"]), {
            "quick_learner", "persistent_misconception", "careless_arithmetic",
            "partial_understanding", "already_mastered",
        })
        topics = {item["topic"] for item in data["misconceptions"]}
        self.assertEqual(topics, {"dcf", "wacc", "var", "externalities"})
        for item in data["feedback_sample"]:
            self.assertEqual(item["instructor_helpfulness"], "")
        by_condition = {}
        for item in data["feedback_sample"]:
            by_condition[item["condition"]] = by_condition.get(item["condition"], 0) + 1
        self.assertEqual(by_condition, {name: 4 for name in CONDITIONS})

    def test_gold_questions_pass_and_planted_faults_fail(self):
        data = load_v2()
        for item in data["misconceptions"]:
            checked = check_transfer_question(item, item["gold_question"], expected_answer(item))
            self.assertTrue(checked["ok"], (item["id"], checked["problems"]))
            self.assertNotIn("always", item["gold_question"].lower())
            self.assertNotIn("never", item["gold_question"].lower())
        sample = data["misconceptions"][0]
        copied = check_transfer_question(sample, sample["source_explanation"], expected_answer(sample))
        self.assertIn("copies_source", copied["problems"])
        absolute = check_transfer_question(sample, sample["gold_question"] + " This is always true.", expected_answer(sample))
        self.assertIn("absolute_wording", absolute["problems"])
        course = check_transfer_question(sample, sample["gold_question"] + " Use the syllabus rate.", expected_answer(sample))
        self.assertIn("course_context", course["problems"])
        bare = check_transfer_question(sample, "What is the right rate?", expected_answer(sample))
        self.assertIn("rate_without_problem", bare["problems"])
        missing = check_transfer_question(sample, "What happens to present value when the discount rate changes?", expected_answer(sample))
        self.assertIn("missing_input", missing["problems"])
        wrong = check_transfer_question(sample, sample["gold_question"], {"direction": "higher"})
        self.assertIn("answer_key", wrong["problems"])

    def test_checker_v2_matches_the_assistant_hand_check(self):
        by_id = {item["id"]: item for item in load_v2()["misconceptions"]}
        path = V2.parent.parent / "results" / "heldout-v2" / "transfer-handcheck.csv"
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        raw = {}
        for folder, condition in (
            ("heldout-v2-llama", "llama3.1-8b"),
            ("heldout-v2-qwen", "qwen3.5-9b-off"),
            ("heldout-v2-gemma", "gemma4-12b-off"),
        ):
            for line in (path.parent / folder / "raw.jsonl").read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                record = json.loads(line)
                if record.get("job") == "transfer":
                    raw[(condition, record["item_id"])] = json.loads(record["content"])
        accepted_but_real = []
        rejected_but_sound = []
        passes = {name: 0 for name in CONDITIONS}
        for row in rows:
            parsed = raw[(row["condition"], row["item_id"])]
            checked = check_transfer_question(by_id[row["item_id"]], parsed.get("question") or "", parsed.get("answer_key") or {})
            should_accept = row["verdict"] != "real_error"
            if checked["ok"]:
                passes[row["condition"]] += 1
            if should_accept and not checked["ok"]:
                rejected_but_sound.append(row["condition"] + " " + row["item_id"])
            if not should_accept and checked["ok"]:
                accepted_but_real.append(row["condition"] + " " + row["item_id"])
        self.assertEqual(rejected_but_sound, [])
        self.assertEqual(accepted_but_real, [])
        self.assertEqual(passes, {"llama3.1-8b": 3, "qwen3.5-9b-off": 6, "gemma4-12b-off": 7})

    def test_simulator_and_oversight_follow_the_rule(self):
        self.assertEqual(simulate("quick_learner", True), {
            "attempts": 2, "calls": 2, "mastered": True, "escalated": False, "warrants_escalation": False,
        })
        self.assertEqual(simulate("careless_arithmetic", True)["calls"], 2)
        self.assertEqual(simulate("persistent_misconception", True)["calls"], 4)
        self.assertEqual(simulate("partial_understanding", True)["attempts"], 3)
        self.assertTrue(simulate("persistent_misconception", False)["warrants_escalation"])
        self.assertEqual(simulate("persistent_misconception", False)["calls"], 6)
        mastered = simulate("already_mastered", False)
        self.assertTrue(mastered["mastered"])
        self.assertFalse(mastered["warrants_escalation"])
        self.assertEqual(mastered["calls"], 1)
        students = load_v2()["students"]
        on_target = oversight_from_traces(adaptation_traces(students, True))
        self.assertEqual(on_target["escalations"], 0)
        self.assertIsNone(on_target["precision"])
        self.assertEqual(on_target["missed_escalations"], 0)
        missed = oversight_from_traces(adaptation_traces(students, False))
        self.assertEqual(missed["escalations"], 16)
        self.assertEqual(missed["precision"], 1.0)
        self.assertEqual(missed["missed_escalations"], 0)
        self.assertEqual(missed["items_per_student"], 0.8)

    def test_stage_plan_counts_and_run1_times(self):
        plan = stage_plan([name for name in STAGES if name not in {"transfer_questions_computed", "transfer_questions_verified"}], True)
        self.assertEqual(plan["labels_status"], "approved")
        self.assertEqual(plan["conditions"], list(CONDITIONS))
        self.assertEqual(plan["calls_per_condition_if_feedback_addresses_the_concept"], 64)
        self.assertEqual(plan["calls_per_condition_if_feedback_misses"], 112)
        self.assertEqual(plan["model_calls_total_if_feedback_addresses_the_concept"], 192)
        self.assertEqual(plan["model_calls_total_if_feedback_misses"], 336)
        self.assertEqual(plan["per_condition"]["oversight"], 0)
        self.assertEqual(plan["per_condition"]["feedback_quality"], 0)
        on_time = plan["runtime_if_feedback_addresses_the_concept"]
        off_time = plan["runtime_if_feedback_misses"]
        self.assertEqual(on_time["conditions"]["llama3.1-8b"]["mean_ms"], 2682)
        self.assertEqual(on_time["conditions"]["qwen3.5-9b-off"]["mean_ms"], 3047)
        self.assertEqual(on_time["conditions"]["gemma4-12b-off"]["mean_ms"], 2757)
        self.assertEqual(on_time["sequential_minutes"], 9.1)
        self.assertEqual(off_time["sequential_minutes"], 15.8)

    def test_dry_run_plans_only_the_named_stages(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["--stages", "transfer_questions", "--dry-run"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["stages"], ["transfer_questions"])
        self.assertEqual(payload["calls_per_condition_if_feedback_addresses_the_concept"], 12)
        self.assertNotIn("scoring", payload)
        with self.assertRaises(SystemExit):
            main(["--stages", "not-a-stage", "--dry-run"])

    def test_injected_caller_runs_the_new_stages_without_a_model(self):
        data = load_v2()
        by_student = {item["id"]: item for item in data["students"]}
        gold = json.loads((V2 / "idea_match_gold.json").read_text(encoding="utf-8"))["items"]
        paraphrases = {}
        for row in gold:
            if row["on_target"] and row["misconception_id"] not in paraphrases:
                paraphrases[row["misconception_id"]] = row["comment"]

        def caller(kind, payload):
            if kind == "transfer":
                return json.dumps({"question": payload["gold_question"], "answer_key": expected_answer(payload)})
            if kind == "feedback":
                student = by_student[payload["student_id"]]
                return paraphrases[student["misconception_id"]]
            return "correct"

        result = execute_stages([name for name in STAGES if name not in {"transfer_questions_computed", "transfer_questions_verified"}], caller)
        self.assertEqual(result["calls"], 64)
        self.assertTrue(all(row["ok"] for row in result["stages"]["transfer_questions"]))
        self.assertEqual(result["stages"]["oversight"]["from_adaptation"]["escalations"], 0)
        self.assertEqual(len(result["stages"]["feedback_quality"]), 12)

        def miss(kind, payload):
            if kind == "transfer":
                return json.dumps({"question": payload["gold_question"], "answer_key": expected_answer(payload)})
            return "Good effort."

        missed = execute_stages(["adaptation"], miss)
        self.assertEqual(missed["calls"], 100)
        self.assertEqual(sum(1 for row in missed["stages"]["adaptation"] if row["escalated"]), 16)

    def test_mastery_praise_is_optional_and_off_by_default(self):
        student = "I recommend the equity index fund for the club."
        concepts = [{
            "id": "name_both_halves",
            "text": "A memo thesis names both a stance, such as recommend or avoid, and the instrument in the scenario.",
        }]
        praise = "Your thesis successfully names both a stance and the instrument."
        raw = {
            "criterion_id": "thesis",
            "concept_id": "name_both_halves",
            "evidence_quote": "I recommend the equity index fund",
            "message": praise,
        }
        allowed = concepts[0]["text"]
        default = validate_feedback(raw, student, "thesis", concepts, "A long exemplar that is not in the message.", allowed, gold_level="4")
        self.assertTrue(default["ok"], default["reason"])
        blocked = validate_feedback(
            raw, student, "thesis", concepts, "A long exemplar that is not in the message.", allowed,
            gold_level="4", reject_mastery_praise=True,
        )
        self.assertEqual(blocked["reason"], "mastery_praise")
        held = load_heldout()
        direction_concepts = concepts_for(held["concepts"], "dcf-valuation", "discount_direction")
        student_direction = next(item["response"] for item in held["responses"] if item["id"] == "dc-05")
        taught = validate_feedback(
            {
                "criterion_id": "discount_direction",
                "concept_id": "say_the_direction",
                "evidence_quote": "A higher discount rate lowers today's value",
                "message": "for an inflow, a higher discount rate lowers today's value",
            },
            student_direction,
            "discount_direction",
            direction_concepts,
            "A long exemplar that is not in the message.",
            "\n".join(item["text"] for item in direction_concepts),
            gold_level="4",
            reject_mastery_praise=True,
        )
        self.assertTrue(taught["ok"], taught["reason"])

    def test_idea_matcher_accepts_paraphrases_and_covers_the_gold_list(self):
        self.assertTrue(idea_addressed(
            "When the required return goes up, the future inflow is worth less in today's dollars.",
            {"id": "dcf-direction"},
        ))
        self.assertFalse(idea_addressed("discount rate present value", {"id": "dcf-direction"}))
        rows = json.loads((V2 / "idea_match_gold.json").read_text(encoding="utf-8"))["items"]
        scored = match_accuracy(rows)
        self.assertEqual(scored["misses"], [])
        self.assertEqual(scored["hits"], 73)
        self.assertEqual(scored["total"], 73)
        self.assertEqual(scored["accuracy"], 1.0)

    def test_answer_keys_use_the_question_words_and_the_arithmetic(self):
        data = {item["id"]: item for item in load_v2()["misconceptions"]}
        direction = expected_answer(data["dcf-direction"])
        self.assertEqual(direction["present_value_at_the_lower_rate"], 100)
        self.assertEqual(direction["present_value_at_the_higher_rate"], 98.18)
        self.assertEqual(direction["when_the_discount_rate_rises"], "fall")
        self.assertEqual(expected_answer(data["dcf-compound"])["present_value"], 181.82)
        self.assertEqual(expected_answer(data["dcf-subtract"])["present_value"], 90.91)
        self.assertEqual(expected_answer(data["wacc-tax"])["after_tax_cost_of_debt_percent"], 4.5)
        beta = expected_answer(data["wacc-beta"])
        self.assertEqual(beta["cost_of_equity_percent_at_the_higher_beta"], 10)
        self.assertEqual(beta["cost_of_equity_percent_at_the_lower_beta"], 8)
        self.assertEqual(beta["if_beta_falls"], "fall")
        blend = expected_answer(data["wacc-coupon"])
        self.assertEqual(blend["wacc_percent"], 7)
        self.assertEqual(blend["equal_to_the_coupon"], "no")
        self.assertEqual(expected_answer(data["var-frequency"])["share_of_days"], "about 5 percent of days")
        self.assertEqual(expected_answer(data["ext-quantity"])["unregulated_versus_efficient"], "higher")
        self.assertEqual(expected_answer(data["ext-tax"])["does_the_tax_equal_the_external_cost"], "no")
        self.assertEqual(expected_answer(data["ext-benefit"])["is_the_unpaid_benefit_an_externality"], "yes")
        buried = check_transfer_question(data["dcf-direction"], "A clinic will receive 108 dollars. The rate is 10 percent.", expected_answer(data["dcf-direction"]))
        self.assertFalse(buried["ok"])
        self.assertTrue(set(buried["problems"]) & {"missing_input", "off_concept", "answer_key"})

    def test_v2_manifest_matches_and_v1_bytes_stay_put(self):
        self.assertEqual(differences(), [])
        write_v2_manifest()
        self.assertEqual(v2_differences(), [])
        review = (V2 / "heldout_v2-review-draft1.md").read_text(encoding="utf-8")
        self.assertIn("when_the_discount_rate_rises", review)
        self.assertIn('"fall"', review)
        self.assertIn("did not personally review", review)
        self.assertNotIn("Helpfulness: 0", review)
        self.assertNotIn("Helpfulness: 1", review)
        self.assertNotIn("Helpfulness: 2", review)

    def test_recorded_stages_call_only_the_new_jobs(self):
        data = load_v2()
        by_id = {item["id"]: item for item in data["misconceptions"]}
        gold = json.loads((V2 / "idea_match_gold.json").read_text(encoding="utf-8"))["items"]
        paraphrases = {}
        for row in gold:
            if row["on_target"] and row["misconception_id"] not in paraphrases:
                paraphrases[row["misconception_id"]] = row["comment"]
        jobs = []

        def remote(args, spec, messages, api_key, job, seed=None):
            jobs.append((spec["name"], job))
            user = messages[1]["content"]
            if job == "transfer":
                item_id = user.split("Item id: ", 1)[1].split("\n", 1)[0]
                item = by_id[item_id]
                content = json.dumps({"question": item["gold_question"], "answer_key": expected_answer(item)})
            elif job == "adaptation":
                misconception_id = user.split("Misconception id: ", 1)[1].split("\n", 1)[0]
                content = json.dumps({"message": paraphrases[misconception_id]})
            else:
                content = json.dumps({"label": "correct"})
            return {"content": content, "error": "", "latency_ms": 1, "attempts": 1}

        persistent = next(item for item in data["students"] if item["id"] == "adapt-dcf-persistent")
        self.assertIn("181.82", scripted_answer(
            next(item for item in data["students"] if item["id"] == "adapt-dcf-partial"), 2, 3,
        ))
        self.assertIn("still raises", scripted_answer(persistent, 1, 2))
        with tempfile.TemporaryDirectory() as tmp:
            args = parse_args([
                "--stages", "transfer_questions,adaptation,oversight,feedback_quality",
                "--conditions", "llama3.1-8b",
                "--out", tmp,
            ])
            code = run_recorded_stages(args, [name for name in STAGES if name not in {"transfer_questions_computed", "transfer_questions_verified"}], remote=remote)
            self.assertEqual(code, 0)
            self.assertEqual(len(jobs), 64)
            self.assertEqual({job for _, job in jobs}, {"transfer", "adaptation", "verification"})
            self.assertTrue((__import__("pathlib").Path(tmp) / "oversight.csv").is_file())
            self.assertTrue((__import__("pathlib").Path(tmp) / "feedback-quality.csv").is_file())
            raw = (__import__("pathlib").Path(tmp) / "raw.jsonl").read_text(encoding="utf-8")
            self.assertIn('"labels_status": "approved"', raw)
            self.assertNotIn("scoring", raw)
            again = []

            def remote_again(args, spec, messages, api_key, job, seed=None):
                again.append(job)
                return remote(args, spec, messages, api_key, job, seed)

            second = parse_args([
                "--stages", "transfer_questions,adaptation,oversight,feedback_quality",
                "--conditions", "llama3.1-8b",
                "--resume",
                "--out", tmp,
            ])
            self.assertEqual(run_recorded_stages(second, [name for name in STAGES if name not in {"transfer_questions_computed", "transfer_questions_verified"}], remote=remote_again), 0)
            self.assertEqual(again, [])


if __name__ == "__main__":
    unittest.main()
