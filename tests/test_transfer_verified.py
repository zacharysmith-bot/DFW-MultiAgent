"""Solve-and-repair transfer questions, with fake model replies."""
from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path

from experiments.heldout_v2 import load_v2, stage_plan
from experiments.run import parse_args
from experiments.transfer_verified import (
    is_qualitative,
    numbers_agree,
    parse_numbers,
    parse_qa,
    planned_calls,
    run_verified_item,
    sanity_gates,
)


ROOT = Path(__file__).resolve().parents[1]
QUESTION = (
    "A harbor trust receives 640 dollars in one year. "
    "The discount rate is 8 percent. What is the value today?"
)
ANSWER = "592.59 dollars"


def _items():
    return {item["id"]: item for item in load_v2()["misconceptions"]}


def _script(pairs):
    pending = list(pairs)
    seen = []

    def ask(kind, messages):
        seen.append((kind, messages))
        content, latency = pending.pop(0)
        return {"content": content, "latency_ms": latency, "error": ""}

    return ask, seen


def _block(question, answer):
    return "QUESTION:\n" + question + "\nANSWER:\n" + answer + "\n"


class TransferVerifiedTests(unittest.TestCase):
    def test_percent_normalization_and_number_words(self):
        self.assertEqual(parse_numbers("$1,234.50")[0]["value"], 1234.5)
        self.assertEqual(parse_numbers("2.5 million dollars")[0]["value"], 2500000)
        self.assertTrue(parse_numbers("5 percent")[0]["percent"])
        self.assertTrue(numbers_agree("5 percent", "0.05"))
        self.assertTrue(numbers_agree("5%", "0.05"))
        self.assertTrue(numbers_agree("5", "0.05"))
        self.assertTrue(numbers_agree("5 percent", "5%"))
        self.assertTrue(numbers_agree("2.5 million", "2500000"))
        self.assertTrue(numbers_agree("100", "101"))
        self.assertFalse(numbers_agree("100", "102"))
        self.assertFalse(numbers_agree("200 dollars", "2"))
        self.assertFalse(numbers_agree("no number here", "5"))

    def test_parser_accepts_a_loose_question_block(self):
        question, answer = parse_qa("question:\nWhat is 2 + 2?\nanswer: 4 dollars")
        self.assertIn("What is 2 + 2?", question)
        self.assertEqual(answer, "4 dollars")
        question, answer = parse_qa('{"question": "What is the value?", "answer": "4"}')
        self.assertEqual(question, "What is the value?")
        self.assertEqual(answer, "4")

    def test_qualitative_items_have_no_numeric_gold_answer(self):
        names = sorted(item["id"] for item in load_v2()["misconceptions"] if is_qualitative(item))
        self.assertEqual(names, ["ext-benefit", "ext-quantity", "ext-tax", "var-cvar", "var-max"])
        self.assertEqual(planned_calls(load_v2()["misconceptions"]), 29)

    def test_accepts_when_the_blind_solve_matches(self):
        item = _items()["dcf-compound"]
        ask, seen = _script([
            (_block(QUESTION, ANSWER), 10),
            (ANSWER, 4),
        ])
        row = run_verified_item(item, ask)
        self.assertEqual(row["status"], "accepted_first_try")
        self.assertIsNone(row["repair"])
        self.assertFalse(row["model_judged"])
        self.assertEqual(row["question"], QUESTION)
        self.assertEqual(row["model_answer"], ANSWER)
        self.assertEqual(row["blind_answer"], ANSWER)
        self.assertEqual([kind for kind, _messages in seen], ["write", "solve"])
        solve_blob = "\n".join(message["content"] for message in seen[1][1])
        self.assertNotIn(item["diagnosis"], solve_blob)
        self.assertNotIn(item["concept_id"], solve_blob)
        self.assertNotIn(ANSWER, seen[1][1][1]["content"])
        self.assertEqual(seen[1][1][1]["content"], QUESTION)

    def test_disagreement_repairs_once_and_then_accepts(self):
        item = _items()["dcf-compound"]
        ask, seen = _script([
            (_block(QUESTION, "300 dollars"), 10),
            ("416.67 dollars", 4),
            (_block(QUESTION, ANSWER), 8),
            (ANSWER, 4),
        ])
        row = run_verified_item(item, ask)
        self.assertEqual(row["status"], "accepted_after_repair")
        self.assertFalse(row["first_attempt"]["answers_agreed"])
        self.assertEqual(row["gates"], [])
        self.assertIn("does not match", row["repair"]["reason"])
        self.assertEqual([kind for kind, _messages in seen], ["write", "solve", "repair", "solve"])
        self.assertIn("416.67", seen[2][1][1]["content"])

    def test_second_failure_is_escalated(self):
        item = _items()["dcf-compound"]
        ask, _seen = _script([
            (_block(QUESTION, "300 dollars"), 1),
            ("416.67 dollars", 1),
            (_block(QUESTION, "300 dollars"), 1),
            ("416.67 dollars", 1),
        ])
        row = run_verified_item(item, ask)
        self.assertEqual(row["status"], "ESCALATED_TO_INSTRUCTOR")
        self.assertIsNotNone(row["repair"])
        self.assertEqual(len(row["calls"]), 4)

    def test_missing_ask_and_a_leaked_answer_are_gate_failures(self):
        item = _items()["dcf-compound"]
        no_ask = "A harbor trust receives 640 dollars in one year at a discount rate of 8 percent."
        leaked = "The present value is 592.59 dollars. " + QUESTION
        self.assertIn("no_ask", sanity_gates(item, no_ask, ANSWER))
        self.assertIn("answer_leaked", sanity_gates(item, leaked, ANSWER))
        self.assertIn("missing_number", sanity_gates(item, "What is the present value?", ANSWER))
        copied = item["source_explanation"] + " What is the present value?"
        self.assertIn("copies_source", sanity_gates(item, copied, "50 dollars"))
        swapped = item["gold_question"].replace("200", "450").replace("10", "8")
        self.assertIn("near_copy", sanity_gates(item, swapped, "50 dollars"))

        ask, seen = _script([
            (_block(no_ask, ANSWER), 3),
            (ANSWER, 3),
            (_block(QUESTION, ANSWER), 3),
            (ANSWER, 3),
        ])
        repaired = run_verified_item(item, ask)
        self.assertEqual(repaired["status"], "accepted_after_repair")
        self.assertIn("no_ask", repaired["first_attempt"]["gates"])
        self.assertEqual([kind for kind, _messages in seen], ["write", "solve", "repair", "solve"])

        ask, seen = _script([
            (_block(leaked, ANSWER), 3),
            (ANSWER, 3),
            (_block(QUESTION, ANSWER), 3),
            (ANSWER, 3),
        ])
        repaired = run_verified_item(item, ask)
        self.assertEqual(repaired["status"], "accepted_after_repair")
        self.assertIn("answer_leaked", repaired["first_attempt"]["gates"])
        self.assertIn("gives away the answer", repaired["repair"]["reason"])

    def test_qualitative_item_is_model_judged(self):
        item = _items()["var-max"]
        question = (
            "A fund reports a 99 percent one-day VaR of 8 million dollars. "
            "Can a one-day loss of 11 million dollars still happen?"
        )
        ask, seen = _script([
            (_block(question, "yes"), 5),
            ("Yes, a larger loss can still happen.", 5),
            ("yes", 2),
        ])
        row = run_verified_item(item, ask)
        self.assertEqual(row["status"], "accepted_first_try")
        self.assertTrue(row["model_judged"])
        self.assertEqual([kind for kind, _messages in seen], ["write", "solve", "judge"])
        judge_blob = "\n".join(message["content"] for message in seen[2][1])
        self.assertNotIn(item["diagnosis"], judge_blob)
        self.assertNotIn(item["concept_id"], judge_blob)

    def test_plan_leaves_the_other_transfer_stages_at_one_call(self):
        self.assertEqual(stage_plan(["transfer_questions"])["per_condition"]["transfer_questions"], 12)
        self.assertEqual(stage_plan(["transfer_questions_computed"])["per_condition"]["transfer_questions_computed"], 12)
        verified = stage_plan(["transfer_questions_verified"])
        self.assertEqual(verified["per_condition"]["transfer_questions_verified"], 29)
        self.assertNotIn("transfer_questions", verified["per_condition"])

    def test_recorded_stage_writes_a_review_and_resume_skips_calls(self):
        from experiments.heldout_v2 import run_recorded_stages

        jobs = []

        def remote(args, spec, messages, api_key, job, seed=None):
            jobs.append(job)
            if job == "transfer_verified_judge":
                content = "yes"
                latency = 2
            elif job == "transfer_verified_solve":
                content = ANSWER
                latency = 4
            else:
                content = _block(QUESTION, ANSWER)
                latency = 10
            return {"content": content, "latency_ms": latency, "error": ""}

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = parse_args([
                "--stages", "transfer_questions_verified",
                "--conditions", "llama3.1-8b",
                "--run-id", "heldout-v2-verified-llama",
                "--out", tmp,
            ])
            self.assertEqual(run_recorded_stages(args, ["transfer_questions_verified"], remote=remote), 0)
            self.assertEqual(len(jobs), 29)
            self.assertEqual(set(jobs), {
                "transfer_verified_write",
                "transfer_verified_solve",
                "transfer_verified_judge",
            })
            model_dir = folder / "llama3.1-8b"
            summary = json.loads((model_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["accepted_first_try"], 12)
            self.assertEqual(summary["accepted_after_repair"], 0)
            self.assertEqual(summary["escalated"], 0)
            self.assertEqual(summary["total_calls"], 29)
            self.assertEqual(summary["mean_latency_ms"], 6.1)
            self.assertEqual(summary["model_judged_items"], 5)
            with (model_dir / "review.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 12)
            self.assertEqual(set(rows[0]), {
                "item_id", "concept", "question", "model_answer", "blind_answer", "status", "model_judged",
            })
            review = (model_dir / "review.md").read_text(encoding="utf-8")
            self.assertIn(QUESTION, review)
            self.assertIn("false accepts", review)
            raw = (model_dir / "raw.jsonl").read_text(encoding="utf-8").strip().splitlines()
            self.assertEqual(len(raw), 12)
            self.assertIn("latency_ms", raw[0])
            self.assertEqual(len((folder / "raw.jsonl").read_text(encoding="utf-8").strip().splitlines()), 12)

            again = []

            def remote_again(args, spec, messages, api_key, job, seed=None):
                again.append(job)
                return remote(args, spec, messages, api_key, job, seed)

            second = parse_args([
                "--stages", "transfer_questions_verified",
                "--conditions", "llama3.1-8b",
                "--resume",
                "--out", tmp,
            ])
            self.assertEqual(run_recorded_stages(second, ["transfer_questions_verified"], remote=remote_again), 0)
            self.assertEqual(again, [])
            self.assertEqual(len((folder / "raw.jsonl").read_text(encoding="utf-8").strip().splitlines()), 12)

    def test_plain_call_does_not_ask_for_json(self):
        import experiments.client as client
        from experiments.transfer_verified import plain_model_call

        seen = {}

        def fake_chat(*args, **kwargs):
            seen["kwargs"] = kwargs
            return {"content": "QUESTION:\nok?\nANSWER:\n1\n", "latency_ms": 1, "error": ""}

        original = client.chat
        client.chat = fake_chat
        try:
            args = parse_args(["--base-url", "http://localhost:11434", "--conditions", "llama3.1-8b"])
            spec = {"name": "llama3.1-8b", "model": "llama3.1:8b", "temperature": 0, "thinking": False, "api": "ollama"}
            plain_model_call(args, spec, [{"role": "user", "content": "hi"}], "", "transfer_verified_write")
        finally:
            client.chat = original
        self.assertFalse(seen["kwargs"]["json_mode"])
        self.assertIsNone(seen["kwargs"]["json_schema"])


if __name__ == "__main__":
    unittest.main()
