"""Metrics, Tier 3 checks, and the runner against a local OpenAI-compatible stub."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile

from experiments.catalog import estimate_calls, load_heldout
from experiments.checks import (
    deliver,
    unsupported_requirement,
    validate_feedback,
    validate_scoring,
    validate_verification,
)
from experiments.metrics import (
    ensemble_label,
    exact_agreement,
    quadratic_weighted_kappa,
    verification_counts,
    within_one_agreement,
)
from experiments.run import main


class MetricsTest(unittest.TestCase):
    def test_quadratic_kappa_matches_a_hand_count(self):
        pairs = [("0", "0"), ("0", "2"), ("2", "2"), ("2", "2")]
        self.assertEqual(quadratic_weighted_kappa(pairs, categories=("0", "2")), 0.5)
        self.assertEqual(quadratic_weighted_kappa([("0", "0"), ("4", "4")]), 1.0)
        self.assertIsNone(quadratic_weighted_kappa([]))

    def test_within_one_treats_zero_and_four_as_two_steps(self):
        self.assertEqual(exact_agreement([("0", "0"), ("2", "4")]), 0.5)
        self.assertEqual(within_one_agreement([("0", "2"), ("0", "4")]), 0.5)

    def test_ensemble_is_contradiction_first(self):
        self.assertEqual(ensemble_label(["correct", "correct", "ambiguous"]), "correct")
        self.assertEqual(ensemble_label(["correct", "correct", "incorrect"]), "abstain")
        self.assertEqual(ensemble_label(["incorrect", "incorrect", "correct"]), "incorrect")
        self.assertEqual(ensemble_label(["correct", "ambiguous"]), "abstain")
        counts = verification_counts([
            ("incorrect", "correct"),
            ("incorrect", "abstain"),
            ("correct", "correct"),
            ("correct", "abstain"),
        ])
        self.assertEqual(counts["false_accepts"], 1)
        self.assertEqual(counts["false_accept_rate"], 0.5)
        self.assertEqual(counts["recall_correct"], 0.5)
        self.assertEqual(counts["abstention_rate"], 0.5)


class Tier3Test(unittest.TestCase):
    def test_quote_must_be_verbatim_and_feedback_blocks_leaks_and_new_requirements(self):
        student = "The treasurer tracked a budget."
        scoring = validate_scoring(
            {"criteria": [{
                "criterion_id": "thesis",
                "level": "2",
                "evidence_quote": "The treasurer",
                "missing_element": "No instrument is named.",
            }]},
            student,
            ["thesis"],
        )
        self.assertTrue(scoring["ok"])
        self.assertTrue(scoring["criteria"][0]["quote_valid"])
        missed = validate_scoring(
            {"criteria": [{
                "criterion_id": "thesis",
                "level": "2",
                "evidence_quote": "the treasurer",
                "missing_element": "",
            }]},
            student,
            ["thesis"],
        )
        self.assertTrue(missed["ok"])
        self.assertFalse(missed["criteria"][0]["quote_valid"])
        concepts = [{"id": "name_both_halves", "text": "Name both a stance and the instrument."}]
        leaked = validate_feedback(
            {
                "criterion_id": "thesis",
                "concept_id": "name_both_halves",
                "evidence_quote": "The treasurer",
                "message": "The treasurer tracked a budget. Copy this anchor: I recommend a 10% allocation to the equity index fund. The quantified risk I am using is a 20% historical drawdown.",
            },
            student,
            "thesis",
            concepts,
            "I recommend a 10% allocation to the equity index fund. The quantified risk I am using is a 20% historical drawdown and a 0.04% expense ratio.",
            "Name both a stance and the instrument.",
        )
        self.assertFalse(leaked["ok"])
        self.assertEqual(leaked["reason"], "answer_leak")
        self.assertTrue(unsupported_requirement(
            "You must also cite the Sharpe ratio and Sortino ratio.",
            "Name both a stance and the instrument.",
        ))
        clean = validate_feedback(
            {
                "criterion_id": "thesis",
                "concept_id": "name_both_halves",
                "evidence_quote": "The treasurer",
                "message": 'You wrote "The treasurer". Name both a stance and the instrument.',
            },
            student,
            "thesis",
            concepts,
            "A completely different strong exemplar that is long enough to be checked.",
            "Name both a stance and the instrument. thesis",
        )
        self.assertTrue(clean["ok"], clean["reason"])
        delivered = deliver(clean["message"], False, "Approved fallback.")
        self.assertEqual(delivered["source"], "fallback")
        self.assertFalse(delivered["invalid_reached"])
        self.assertEqual(validate_verification("not json")["label"], "abstain")

    def test_full_suite_call_plan(self):
        plan = estimate_calls(load_heldout(), ["a", "b", "c", "d"], {"scoring", "feedback", "verification", "loop"}, None)
        self.assertEqual(plan["per_model"], {"scoring": 40, "feedback": 40, "verification": 60, "loop": 56})
        self.assertEqual(plan["model_calls_total"], 784)
        self.assertEqual(plan["baseline_model_calls"], 0)
        self.assertEqual(plan["ensemble_extra_calls"], 0)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        self.server.calls += 1
        self.server.last_body = body
        self.server.saw_auth = bool(self.headers.get("Authorization"))
        content = reply_for(body)
        payload = json.dumps({
            "id": "mock",
            "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        return


def between(text, start, end):
    left = text.find(start)
    right = text.find(end, left + len(start))
    if left < 0 or right < 0:
        return ""
    return text[left + len(start):right].strip("\n")


def reply_for(body):
    model = body.get("model") or ""
    user = body["messages"][-1]["content"]
    if "broken" in model:
        return "I will not return JSON."
    if "JOB: repair" in user:
        return '{"label": "ambiguous"}'
    if "JOB: verification" in user:
        return '{"label": "ambiguous"}'
    student = between(user, "STUDENT_RESPONSE_START", "STUDENT_RESPONSE_END").strip()
    quote = student[:24] if len(student) > 24 else student
    if "JOB: feedback" in user:
        concept = ""
        criterion = ""
        for line in user.splitlines():
            if line.startswith("CONCEPT id:") and not concept:
                concept = line.split(":", 1)[1].strip()
            if line.startswith("criterion_id:"):
                criterion = line.split(":", 1)[1].strip()
        return json.dumps({
            "criterion_id": criterion,
            "concept_id": concept,
            "evidence_quote": quote,
            "message": 'You wrote "' + quote + '". Name the missing piece from the approved concept.',
        })
    criteria = []
    for line in user.splitlines():
        if line.startswith("CRITERION id:"):
            criteria.append({
                "criterion_id": line.split(":", 1)[1].strip(),
                "level": "2",
                "evidence_quote": quote,
                "missing_element": "Baseline-style gap note from the stub.",
            })
    return json.dumps({"criteria": criteria})


class RunnerTest(unittest.TestCase):
    def test_runner_against_mock_server_resume_and_publish_guard(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.calls = 0
        server.last_body = None
        server.saw_auth = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        base = "http://127.0.0.1:" + str(port) + "/v1"
        self.addCleanup(server.shutdown)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run1"
            code = main([
                "--base-url", base,
                "--models", "stub-a,stub-b",
                "--suite", "all",
                "--limit", "1",
                "--run-id", "mock-run",
                "--out", str(out),
                "--timeout", "5",
                "--retries", "0",
                "--api-key-env", "LIL_TEST_KEY",
            ])
            self.assertEqual(code, 0)
            self.assertEqual(server.last_body["temperature"], 0)
            self.assertEqual(server.last_body["seed"], 7)
            self.assertFalse(server.saw_auth)
            summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["status"], "complete")
            self.assertFalse(summary["fixture"])
            self.assertIn("draft", summary["labels_status"])
            models = {row["model"] for row in summary["scoring"]["rows"]}
            self.assertIn("baseline", models)
            self.assertIn("stub-a", models)
            self.assertEqual(summary["loop"]["rows"][0]["invalid_feedback_reached"], 0)
            calls_after_first = server.calls
            self.assertGreater(calls_after_first, 0)
            again = main([
                "--base-url", base,
                "--models", "stub-a,stub-b",
                "--suite", "all",
                "--limit", "1",
                "--run-id", "mock-run",
                "--out", str(out),
                "--resume",
                "--timeout", "5",
                "--retries", "0",
            ])
            self.assertEqual(again, 0)
            self.assertEqual(server.calls, calls_after_first)
            from experiments.publish_docs import publish
            with self.assertRaises(SystemExit):
                publish(Path(tmp), Path(tmp) / "missing")
            copied = publish(out, Path(tmp) / "site")
            published = json.loads(copied.read_text(encoding="utf-8"))
            self.assertEqual(published["run_id"], "mock-run")
            self.assertNotIn("sk-test", copied.read_text(encoding="utf-8"))

    def test_invalid_json_falls_back_instead_of_reaching_the_student(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.calls = 0
        server.last_body = None
        server.saw_auth = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:" + str(server.server_address[1]) + "/v1"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "broken"
            code = main([
                "--base-url", base,
                "--models", "broken-model",
                "--suite", "feedback,verification",
                "--limit", "1",
                "--run-id", "broken-run",
                "--out", str(out),
                "--timeout", "5",
                "--retries", "0",
                "--no-json-mode",
            ])
            self.assertEqual(code, 0)
            summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            broken = next(row for row in summary["feedback"]["rows"] if row["model"] == "broken-model")
            self.assertEqual(broken["valid_output_rate"], 0)
            self.assertEqual(broken["fallback_rate"], 1)
            verified = next(row for row in summary["verification"]["rows"] if row["model"] == "broken-model")
            self.assertEqual(verified["false_accepts"], 0)
            self.assertEqual(verified["abstention_rate"], 1)
            raw = (out / "raw.jsonl").read_text(encoding="utf-8")
            feedback_rows = [json.loads(line) for line in raw.splitlines() if '"job": "feedback"' in line and '"broken-model"' in line]
            self.assertTrue(feedback_rows)
            self.assertEqual(feedback_rows[0]["delivered_source"], "fallback")
            self.assertFalse(feedback_rows[0]["invalid_reached"])


if __name__ == "__main__":
    unittest.main()
