"""Metrics, Tier 3 checks, and the runner against a local OpenAI-compatible stub."""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile

from experiments.catalog import concepts_for, estimate_calls, load_heldout, load_packs, take_explanations, weakest_criterion
from experiments.checks import (
    assess_quote,
    compose_delivered,
    deliver,
    leaks_answer,
    present_student_quote,
    student_quote,
    student_span,
    unsupported_requirement,
    validate_feedback,
    validate_scoring,
    validate_verification,
)
from experiments.client import interpret_body
from experiments.metrics import (
    aggregate_labels,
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
        self.server.last_path = self.path
        self.server.saw_auth = bool(self.headers.get("Authorization"))
        content, extra = reply_for(body)
        if self.path.startswith("/api/chat"):
            payload = {
                "model": body.get("model"),
                "message": {"role": "assistant", "content": content, "thinking": extra.get("thinking", "")},
                "done": True,
                "done_reason": extra.get("done_reason", "stop"),
            }
        else:
            payload = {
                "id": "mock",
                "object": "chat.completion",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": content, "reasoning": extra.get("reasoning", "")},
                    "finish_reason": extra.get("finish_reason", "stop"),
                }],
            }
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, fmt, *args):
        return


def between(text, start, end):
    left = text.find(start)
    right = text.find(end, left + len(start))
    if left < 0 or right < 0:
        return ""
    return text[left + len(start):right].strip("\n")


def thinking_off(body) -> bool:
    if body.get("reasoning_effort") == "none":
        return True
    if body.get("think") is False:
        return True
    return False


def reply_for(body):
    model = body.get("model") or ""
    user = body["messages"][-1]["content"]
    if "truncate-once" in model and not thinking_off(body):
        trace = "reasoning " * 30
        return "", {"finish_reason": "length", "done_reason": "length", "reasoning": trace, "thinking": trace}
    if "truncate" in model and "truncate-once" not in model:
        trace = "reasoning " * 30
        return "", {"finish_reason": "length", "done_reason": "length", "reasoning": trace, "thinking": trace}
    return reply_text(body), {"finish_reason": "stop", "done_reason": "stop", "reasoning": "", "thinking": ""}


def reply_text(body):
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
            self.assertEqual(summary["labels_status"], "approved")
            self.assertEqual(summary.get("warning"), "")
            self.assertEqual(summary.get("approved_by"), "Zachary Smith")
            self.assertEqual(summary.get("approved_on"), "2026-12-13")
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


def legacy_quote_valid(quote, student) -> bool:
    """The pre-audit rule: empty quotes fail, and the test is a raw substring."""
    return isinstance(quote, str) and bool(quote.strip()) and quote in str(student or "")


def legacy_unsupported_requirement(message, allowed_text) -> bool:
    """The pre-audit obligation check, including questions and generic teaching words."""
    import re
    requirement = re.compile(r"\b(?:must|required|need to|needs to|have to)\b", re.IGNORECASE)
    stopwords = {
        "about", "again", "also", "because", "before", "being", "could", "every",
        "first", "have", "needs", "should", "their", "there", "these", "those",
        "which", "while", "would", "write", "your",
    }
    allowed = set(re.findall(r"[a-z0-9']+", str(allowed_text or "").lower()))
    for sentence in re.split(r"[.!?]", str(message or "")):
        if not requirement.search(sentence):
            continue
        words = []
        for word in re.findall(r"[a-z0-9']+", sentence.lower()):
            if len(word) <= 4 or word in stopwords or word in {"must", "required", "needs", "have"}:
                continue
            words.append(word)
        if len([word for word in words if word not in allowed]) >= 2:
            return True
    return False


def legacy_feedback_accepts(student, quote, message, concept_id, concepts, exemplar, allowed) -> bool:
    """Old feedback gate: the quote had to be pasted into the message."""
    if concept_id not in {item["id"] for item in concepts}:
        return False
    if not legacy_quote_valid(quote, student):
        return False
    if quote not in message:
        return False
    from experiments.checks import leaks_answer
    if leaks_answer(message, exemplar):
        return False
    if legacy_unsupported_requirement(message, allowed + "\n" + student + "\n" + quote):
        return False
    return True


AUDIT = json.loads((Path(__file__).parent / "fixtures" / "smoke_audit_patterns.json").read_text(encoding="utf-8"))


class AuditPatternTest(unittest.TestCase):
    """Before/after counts for the smoke-audit patterns. Not a copy of model output."""

    def test_empty_level0_quotes_were_the_scoring_failures(self):
        student = "I recommend the equity index fund."
        before = 0
        after = 0
        self.assertEqual(AUDIT["scoring_nonempty_verbatim_failures"], 0)
        for _ in range(AUDIT["scoring_empty_level0"]):
            if legacy_quote_valid("", student):
                before += 1
            assessed = assess_quote("", student, "0")
            if assessed["quote_valid"] and assessed["quote_match"] == "absent":
                after += 1
        self.assertEqual(before, 0)
        self.assertEqual(after, AUDIT["scoring_empty_level0"])
        level2 = assess_quote("", student, "2")
        self.assertFalse(level2["quote_valid"])
        self.assertEqual(level2["quote_match"], "missing")
        fabricated = assess_quote("a guarantee of profit", student, "2")
        self.assertFalse(fabricated["quote_valid"])
        self.assertEqual(fabricated["quote_match"], "missing")
        scored = validate_scoring(
            {"criteria": [
                {"criterion_id": "thesis", "level": "0", "evidence_quote": "", "missing_element": "No instrument."},
                {"criterion_id": "risk", "level": "2", "evidence_quote": "equity index fund", "missing_element": "No number."},
            ]},
            student,
            ["thesis", "risk"],
        )
        self.assertTrue(scored["ok"])
        self.assertTrue(scored["criteria"][0]["quote_valid"])
        self.assertEqual(scored["criteria"][0]["quote_match"], "absent")
        self.assertTrue(scored["criteria"][1]["quote_valid"])
        level_gt0 = [row for row in scored["criteria"] if row["level"] in {"2", "4"}]
        self.assertEqual(sum(1 for row in level_gt0 if row["quote_valid"]), 1)

    def test_paraphrase_is_not_fixed_by_normalization_and_the_harness_inserts_the_quote(self):
        student = "I recommend the equity index fund."
        quote = "I recommend the equity index fund."
        message = "A memo thesis names both a stance, such as recommend or avoid, and the instrument in the scenario."
        concepts = [{"id": "name_both_halves", "text": message}]
        allowed = message
        before_reject = 0
        after_insert = 0
        normalization_rescues = 0
        for _ in range(AUDIT["feedback_paraphrase"]):
            if quote in student and quote not in message:
                before_reject += 1
            folded_quote = " ".join(quote.lower().split())
            folded_message = " ".join(message.lower().split())
            if folded_quote in folded_message:
                normalization_rescues += 1
            verdict = validate_feedback(
                {"criterion_id": "thesis", "concept_id": "name_both_halves", "evidence_quote": quote, "message": message},
                student, "thesis", concepts, "A completely different exemplar that is long enough to check.", allowed,
            )
            self.assertTrue(verdict["ok"], verdict["reason"])
            self.assertEqual(verdict["message_quote_match"], "missing")
            composed = compose_delivered(verdict["message"], verdict["evidence_quote"])
            if composed["inserted"] and composed["text"].startswith('You wrote "' + quote + '".'):
                after_insert += 1
        self.assertEqual(before_reject, AUDIT["feedback_paraphrase"])
        self.assertEqual(normalization_rescues, AUDIT["normalization_rescued_paraphrases"])
        self.assertEqual(after_insert, AUDIT["feedback_paraphrase"])
        fabricated = validate_feedback(
            {
                "criterion_id": "thesis",
                "concept_id": "name_both_halves",
                "evidence_quote": "returns are guaranteed",
                "message": message,
            },
            student, "thesis", concepts, "A completely different exemplar that is long enough to check.", allowed,
        )
        self.assertFalse(fabricated["ok"])
        self.assertEqual(fabricated["reason"], "evidence_not_in_response")

    def test_requirement_false_positives_and_real_inventions(self):
        faithful_allowed = "State a condition and what you would change, switch, or revisit if that condition failed."
        faithful = "you need to state a specific condition and explain what you would change if that condition failed"
        question = "what condition would need to change"
        thesis_allowed = "Name both a stance and the instrument."
        invented = "You must also cite the Sharpe ratio and Sortino ratio."
        self.assertTrue(legacy_unsupported_requirement(faithful, faithful_allowed))
        self.assertFalse(unsupported_requirement(faithful, faithful_allowed))
        self.assertTrue(legacy_unsupported_requirement(question, thesis_allowed))
        self.assertFalse(unsupported_requirement(question, thesis_allowed))
        self.assertTrue(legacy_unsupported_requirement(invented, thesis_allowed))
        self.assertTrue(unsupported_requirement(invented, thesis_allowed))
        self.assertTrue(unsupported_requirement(
            "You have to include a Monte Carlo simulation and a binomial lattice.",
            thesis_allowed,
        ))

    def test_guarantee_attribution_was_accepted_and_is_now_rejected(self):
        concept = {
            "id": "no_guarantee",
            "text": "A claim that results are guaranteed, or that there is no risk, does not satisfy the risk criterion.",
        }
        tame = {"id": "name_both_halves", "text": "A memo thesis names both a stance, such as recommend or avoid, and the instrument in the scenario."}
        allowed = concept["text"] + "\n" + tame["text"]
        exemplar = "A completely different strong exemplar that is long enough to be checked here."
        students = [
            "I recommend the equity index fund.",
            "I do not recommend the equity index fund.",
        ]
        old_accepts = 0
        new_rejects = 0
        for student in students:
            quote = student
            message = 'You wrote "' + quote + '". Your recommendation implies a guarantee.'
            if legacy_feedback_accepts(student, quote, message, "name_both_halves", [tame, concept], exemplar, allowed):
                old_accepts += 1
            verdict = validate_feedback(
                {"criterion_id": "thesis", "concept_id": "name_both_halves", "evidence_quote": quote, "message": message},
                student, "thesis", [tame, concept], exemplar, allowed,
            )
            self.assertFalse(verdict["ok"])
            self.assertEqual(verdict["reason"], "unsupported_attribution")
            new_rejects += 1
            picked = validate_feedback(
                {"criterion_id": "thesis", "concept_id": "no_guarantee", "evidence_quote": quote, "message": concept["text"]},
                student, "thesis", [tame, concept], exemplar, allowed,
            )
            self.assertFalse(picked["ok"])
            self.assertEqual(picked["reason"], "concept_not_evidenced")
        self.assertEqual(old_accepts, AUDIT["false_guarantee_attributions"])
        self.assertEqual(new_rejects, AUDIT["false_guarantee_attributions"])
        earned = validate_feedback(
            {
                "criterion_id": "thesis",
                "concept_id": "no_guarantee",
                "evidence_quote": "returns are guaranteed",
                "message": concept["text"],
            },
            "The writeup says returns are guaranteed.",
            "thesis",
            [tame, concept],
            exemplar,
            allowed,
        )
        self.assertTrue(earned["ok"], earned["reason"])

    def test_curly_quotes_map_back_to_the_student_span(self):
        student = "The treasurer tracked a budget."
        span = student_span("\u201cthe treasurer\u201d", student)
        self.assertEqual(span, "The treasurer")
        self.assertIsNone(student_span("the treasurer ignored", student))


class SamplingAndClientTest(unittest.TestCase):
    def test_limit_includes_every_explanation_label(self):
        heldout = load_heldout()
        self.assertTrue(all(item["label"] == "correct" for item in heldout["explanations"][:5]))
        picked = take_explanations(heldout["explanations"], 6, 7)
        self.assertEqual(len(picked), 6)
        self.assertEqual({item["label"] for item in picked}, {"correct", "incorrect", "ambiguous"})
        self.assertEqual([item["id"] for item in picked], [item["id"] for item in take_explanations(heldout["explanations"], 6, 7)])
        self.assertEqual(aggregate_labels(["correct", "correct", "incorrect"], "majority"), "abstain")
        self.assertEqual(aggregate_labels(["correct", "correct", "correct"], "unanimous"), "correct")
        self.assertEqual(aggregate_labels(["correct", "correct", "ambiguous"], "unanimous"), "abstain")

    def test_interpret_truncation(self):
        body = interpret_body({
            "choices": [{
                "message": {"role": "assistant", "content": "", "reasoning": "x" * 20},
                "finish_reason": "length",
            }],
        })
        self.assertTrue(body["truncated"])
        self.assertEqual(body["content"], "")
        native = interpret_body({
            "message": {"role": "assistant", "content": '{"label":"incorrect"}', "thinking": ""},
            "done_reason": "stop",
        })
        self.assertFalse(native["truncated"])
        self.assertIn("incorrect", native["content"])


class FairRunTest(unittest.TestCase):
    def _serve(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.calls = 0
        server.last_body = None
        server.last_path = ""
        server.saw_auth = False
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        return server

    def test_empty_thinking_reply_is_truncated_and_retried_with_thinking_off(self):
        server = self._serve()
        base = "http://127.0.0.1:" + str(server.server_address[1]) + "/v1"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "trunc"
            code = main([
                "--base-url", base,
                "--models", "truncate-model",
                "--suite", "verification",
                "--limit", "1",
                "--run-id", "trunc-run",
                "--out", str(out),
                "--timeout", "5",
                "--retries", "0",
                "--api", "openai",
            ])
            self.assertEqual(code, 0)
            self.assertGreaterEqual(server.calls, 2)
            self.assertEqual(server.last_body.get("reasoning_effort"), "none")
            rows = [json.loads(line) for line in (out / "raw.jsonl").read_text(encoding="utf-8").splitlines()]
            remote = next(row for row in rows if row["model"] == "truncate-model")
            self.assertEqual(remote["reason"], "truncated")
            self.assertNotEqual(remote["reason"], "json_parse")
            self.assertGreaterEqual(remote["attempts"], 2)
            self.assertTrue(remote["truncated"])
            self.assertFalse(remote["truncation_recovered"])
            self.assertEqual(remote["label"], "abstain")
            summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            verified = next(row for row in summary["verification"]["rows"] if row["model"] == "truncate-model")
            self.assertEqual(verified["false_accepts"], 0)
            self.assertEqual(verified["abstention_rate"], 1)
            self.assertEqual(verified["truncation_rate"], 1)
            self.assertIsNone(verified["json_validity"])

    def test_thinking_off_retry_can_recover(self):
        server = self._serve()
        base = "http://127.0.0.1:" + str(server.server_address[1]) + "/v1"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "recover"
            code = main([
                "--base-url", base,
                "--models", "truncate-once",
                "--condition", "truncate-once-off",
                "--suite", "verification",
                "--limit", "1",
                "--run-id", "recover-run",
                "--out", str(out),
                "--timeout", "5",
                "--retries", "0",
                "--api", "openai",
            ])
            self.assertEqual(code, 0)
            rows = [json.loads(line) for line in (out / "raw.jsonl").read_text(encoding="utf-8").splitlines()]
            remote = next(row for row in rows if row["model"] == "truncate-once")
            self.assertTrue(remote["truncation_recovered"])
            self.assertTrue(remote["ok"])
            self.assertEqual(remote["label"], "ambiguous")
            self.assertEqual(remote["condition"], "truncate-once-off")
            self.assertIn("prompt_version", remote)

    def test_native_api_receives_num_ctx_and_think(self):
        server = self._serve()
        base = "http://127.0.0.1:" + str(server.server_address[1]) + "/v1"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "native"
            code = main([
                "--base-url", base,
                "--models", "stub-a",
                "--suite", "verification",
                "--limit", "1",
                "--run-id", "native-run",
                "--out", str(out),
                "--timeout", "5",
                "--retries", "0",
                "--api", "ollama",
                "--num-ctx", "16384",
                "--thinking", "on",
                "--max-tokens", "512",
                "--structured",
            ])
            self.assertEqual(code, 0, (out / "summary.md").read_text(encoding="utf-8") if (out / "summary.md").is_file() else code)
            self.assertTrue(server.last_path.startswith("/api/chat"))
            self.assertEqual(server.last_body["options"]["num_ctx"], 16384)
            self.assertEqual(server.last_body["options"]["num_predict"], 512)
            self.assertIs(server.last_body["think"], True)
            self.assertIsInstance(server.last_body["format"], dict)
            summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["conditions"][0]["transport"], "ollama")
            self.assertTrue(summary["conditions"][0]["num_ctx_honored"])
            self.assertTrue((out / "audit.csv").is_file())
            self.assertTrue((out / "audit.md").is_file())

    def test_openai_structured_output_uses_json_schema(self):
        server = self._serve()
        base = "http://127.0.0.1:" + str(server.server_address[1]) + "/v1"
        with tempfile.TemporaryDirectory() as tmp:
            code = main([
                "--base-url", base,
                "--models", "stub-a",
                "--suite", "verification",
                "--limit", "1",
                "--run-id", "schema-run",
                "--out", str(Path(tmp) / "schema"),
                "--timeout", "5",
                "--retries", "0",
                "--api", "openai",
                "--structured",
            ])
            self.assertEqual(code, 0)
            self.assertEqual(server.last_body["response_format"]["type"], "json_schema")
            self.assertNotIn("format", server.last_body)


class DirectionAndSatisfiedTest(unittest.TestCase):
    """Factually backwards coaching and asks the student already completed."""

    EXEMPLAR = "A completely different strong exemplar that is long enough to be checked here."

    def _bank(self, pack_id, criterion_id):
        return concepts_for(load_heldout()["concepts"], pack_id, criterion_id)

    def _judge(self, student, concept_id, message, concepts, gold, criterion_id, quote, allowed):
        return validate_feedback(
            {
                "criterion_id": criterion_id,
                "concept_id": concept_id,
                "evidence_quote": quote,
                "message": message,
            },
            student,
            criterion_id,
            concepts,
            self.EXEMPLAR,
            allowed,
            gold_level=gold,
        )

    def test_reversed_inflow_direction_is_rejected_and_the_correct_line_passes(self):
        concepts = self._bank("dcf-valuation", "discount_direction")
        self.assertTrue(all(item.get("correct_direction", {}).get("higher") == "lowers" for item in concepts))
        student = next(item["response"] for item in load_heldout()["responses"] if item["id"] == "dc-05")
        quote = "A higher discount rate lowers today's value"
        allowed = "\n".join(item["text"] for item in concepts)
        harmful = "Because this is an inflow, a higher discount rate should increase today's value."
        rejected = self._judge(student, "match_the_sign", harmful, concepts, "4", "discount_direction", quote, allowed)
        self.assertFalse(rejected["ok"])
        self.assertEqual(rejected["reason"], "direction_contradiction")
        self.assertEqual(deliver("", False, "Approved fallback.")["source"], "fallback")
        correct = self._judge(
            student,
            "match_the_sign",
            "for an inflow, a higher discount rate lowers today's value",
            concepts,
            "4",
            "discount_direction",
            quote,
            allowed,
        )
        self.assertTrue(correct["ok"], correct["reason"])
        # Same words with no declared direction are not a hardcoded item-id rule.
        bare_text = next(item["text"] for item in concepts if item["id"] == "match_the_sign")
        bare = [{"id": "match_the_sign", "text": bare_text}]
        unscoped = self._judge(student, "match_the_sign", harmful, bare, "4", "discount_direction", quote, bare[0]["text"])
        self.assertTrue(unscoped["ok"], unscoped["reason"])

    def test_direction_respects_sign_negation_and_quoted_student_text(self):
        concepts = self._bank("dcf-valuation", "discount_direction")
        student = next(item["response"] for item in load_heldout()["responses"] if item["id"] == "dc-05")
        quote = "an inflow"
        allowed = "\n".join(item["text"] for item in concepts)

        def one(message, gold="0"):
            return self._judge(student, "match_the_sign", message, concepts, gold, "discount_direction", quote, allowed)

        self.assertTrue(one("It is not true that a higher discount rate increases today's value.")["ok"])
        self.assertTrue(one("A higher discount rate does not increase today's value.")["ok"])
        self.assertEqual(one("A higher discount rate does not lower today's value.")["reason"], "direction_contradiction")
        self.assertTrue(one("Because this is an outflow, a higher discount rate increases today's value.")["ok"])
        self.assertEqual(
            one("Because this is an outflow, a higher discount rate lowers today's value.")["reason"],
            "direction_contradiction",
        )
        self.assertTrue(one("A higher discount rate makes that future cost less negative today.")["ok"])
        wrong_student = "A higher discount rate raises today's value of that future receipt."
        corrected = self._judge(
            wrong_student,
            "match_the_sign",
            'You wrote "A higher discount rate raises today\'s value". For an inflow, a higher discount rate lowers today\'s value.',
            concepts,
            "0",
            "discount_direction",
            "A higher discount rate raises today's value",
            allowed,
        )
        self.assertTrue(corrected["ok"], corrected["reason"])
        quoted_harm = self._judge(
            student,
            "match_the_sign",
            'You wrote "A higher discount rate lowers today\'s value". Because this is an inflow, a higher discount rate should increase today\'s value.',
            concepts,
            "4",
            "discount_direction",
            quote,
            allowed,
        )
        self.assertEqual(quoted_harm["reason"], "direction_contradiction")

    def test_other_declared_directions_use_the_same_field(self):
        concepts = [{
            "id": "beta",
            "text": "Say whether a higher equity beta raises or lowers the cost of equity.",
            "correct_direction": {
                "driver_terms": ["equity beta"],
                "outcome_terms": ["cost of equity"],
                "higher": "raises",
            },
        }]
        student = "A higher equity beta lowers the cost of equity in this note."
        quote = "A higher equity beta"
        wrong = self._judge(
            student, "beta", "A higher equity beta lowers the cost of equity.",
            concepts, None, "rate", quote, concepts[0]["text"],
        )
        right = self._judge(
            student, "beta", "A higher equity beta raises the cost of equity.",
            concepts, None, "rate", quote, concepts[0]["text"],
        )
        self.assertEqual(wrong["reason"], "direction_contradiction")
        self.assertTrue(right["ok"], right["reason"])

    def test_already_satisfied_rejects_only_the_repeated_ask(self):
        held = load_heldout()
        dc = next(item for item in held["responses"] if item["id"] == "dc-05")
        concepts = self._bank("dcf-valuation", "discount_direction")
        allowed = "\n".join(item["text"] for item in concepts)
        ask = "State whether a higher discount rate raises or lowers today's value"
        quote = "A higher discount rate lowers today's value"
        repeated = self._judge(dc["response"], "say_the_direction", ask, concepts, "4", "discount_direction", quote, allowed)
        self.assertEqual(repeated["reason"], "already_satisfied")
        withheld = self._judge(dc["response"], "say_the_direction", ask, concepts, None, "discount_direction", quote, allowed)
        self.assertTrue(withheld["ok"], withheld["reason"])
        partial = self._judge(dc["response"], "say_the_direction", ask, concepts, "0", "discount_direction", quote, allowed)
        self.assertTrue(partial["ok"], partial["reason"])
        taught = self._judge(
            dc["response"], "say_the_direction",
            "for an inflow, a higher discount rate lowers today's value",
            concepts, "4", "discount_direction", quote, allowed,
        )
        self.assertTrue(taught["ok"], taught["reason"])

        rd = next(item for item in held["responses"] if item["id"] == "rd-10")
        file_concepts = self._bank("readme-communication", "correct_file")
        file_allowed = "\n".join(item["text"] for item in file_concepts)
        file_quote = "Open shifts.xlsx"
        named = self._judge(
            rd["response"], "exact_name", "Name the workbook given in the scenario.",
            file_concepts, "4", "correct_file", file_quote, file_allowed,
        )
        self.assertEqual(named["reason"], "already_satisfied")
        still_open = self._judge(
            "Look around the folder.", "exact_name", "Name the workbook given in the scenario.",
            file_concepts, "0", "correct_file", "Look around", file_allowed,
        )
        self.assertTrue(still_open["ok"], still_open["reason"])

    def test_new_reasons_reach_raw_audit_and_summary(self):
        from types import SimpleNamespace
        from experiments.audit import write_audit
        from experiments.run import _feedback_record, append_jsonl
        from experiments.summarize import build_summary, render_markdown

        concepts = self._bank("dcf-valuation", "discount_direction")
        student = next(item["response"] for item in load_heldout()["responses"] if item["id"] == "dc-05")
        allowed = "\n".join(item["text"] for item in concepts)
        quote = "an inflow"
        direction = self._judge(
            student, "match_the_sign",
            "Because this is an inflow, a higher discount rate should increase today's value.",
            concepts, "4", "discount_direction", quote, allowed,
        )
        satisfied = self._judge(
            student, "say_the_direction",
            "State whether a higher discount rate raises or lowers today's value",
            concepts, "4", "discount_direction", quote, allowed,
        )
        self.assertEqual(direction["reason"], "direction_contradiction")
        self.assertEqual(satisfied["reason"], "already_satisfied")
        args = SimpleNamespace(seed=7, base_url="http://127.0.0.1:9/v1", api="openai")
        spec = {"model": "gemma4-12b", "name": "gemma4-thinking", "temperature": 0}
        item = {"id": "dc-05", "response": student, "pack_id": "dcf-valuation"}
        remote = {"content": "{}", "latency_ms": 1, "attempts": 1}
        records = []
        for verdict, model in ((direction, "gemma4-12b"), (satisfied, "qwen3.5-9b")):
            spec = {"model": model, "name": model + "-thinking", "temperature": 0}
            delivered = deliver("", False, 'You wrote "an inflow". Approved fallback.')
            records.append(_feedback_record(
                args, spec, "direction-run", "feedback", item, model, remote, verdict, delivered, False,
                {"criterion_id": "discount_direction"},
            ))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for record in records:
                append_jsonl(out / "raw.jsonl", record)
            raw = (out / "raw.jsonl").read_text(encoding="utf-8")
            self.assertIn('"reason": "direction_contradiction"', raw)
            self.assertIn('"reason": "already_satisfied"', raw)
            write_audit(out, records)
            audit_csv = (out / "audit.csv").read_text(encoding="utf-8")
            audit_md = (out / "audit.md").read_text(encoding="utf-8")
            self.assertIn("direction_contradiction", audit_csv)
            self.assertIn("already_satisfied", audit_csv)
            self.assertIn("direction_contradiction", audit_md)
            self.assertIn("already_satisfied", audit_md)
        summary = build_summary(records, {}, ["gemma4-12b", "qwen3.5-9b"], {
            "run_id": "direction-run",
            "labels_status": "draft - pending instructor spot-check",
        })
        counts = {}
        for row in summary["feedback"]["rows"]:
            counts.update(row["rejection_counts"])
        self.assertEqual(counts.get("direction_contradiction"), 1)
        self.assertEqual(counts.get("already_satisfied"), 1)
        rendered = render_markdown(summary)
        self.assertIn("direction_contradiction 1", rendered)
        self.assertIn("already_satisfied 1", rendered)

    def test_outflow_negative_and_magnitude_use_the_concept_sign(self):
        concepts = self._bank("dcf-valuation", "discount_direction")
        held = load_heldout()["responses"]
        wrong = "Since this is an outflow, a higher discount rate should make the present value more negative."
        right = "For an outflow, a higher discount rate makes the present value less negative"
        allowed = "\n".join(item["text"] for item in concepts)
        for item_id in ("dc-07", "dc-10"):
            item = next(row for row in held if row["id"] == item_id)
            gold = item["gold"]["discount_direction"]
            rejected = self._judge(
                item["response"], "match_the_sign", wrong, concepts, gold,
                "discount_direction", "an outflow", allowed,
            )
            self.assertEqual(rejected["reason"], "direction_contradiction", item_id)
            accepted = self._judge(
                item["response"], "match_the_sign", right, concepts, gold,
                "discount_direction", "an outflow", allowed,
            )
            self.assertTrue(accepted["ok"], (item_id, accepted["reason"]))

        inflow = next(row for row in held if row["id"] == "dc-05")
        quote = "an inflow"

        def inflow_line(message):
            return self._judge(
                inflow["response"], "match_the_sign", message, concepts, "4",
                "discount_direction", quote, allowed,
            )

        self.assertEqual(
            inflow_line("Because this is an inflow, a higher discount rate should increase today's value.")["reason"],
            "direction_contradiction",
        )
        self.assertTrue(inflow_line("for an inflow, a higher discount rate lowers today's value")["ok"])
        outflow_lines = (
            ("For an outflow, a higher discount rate makes the present value smaller in magnitude.", True),
            ("For an outflow, a higher discount rate makes the present value smaller in absolute value.", True),
            ("For an outflow, a higher discount rate moves the present value closer to zero.", True),
            ("For an outflow, a higher discount rate moves the present value toward zero.", True),
            ("For an outflow, a higher discount rate makes the present value larger in magnitude.", False),
            ("For an outflow, a higher discount rate makes the present value larger in absolute value.", False),
            ("For an outflow, a higher discount rate moves the present value farther from zero.", False),
            ("For an outflow, a higher discount rate makes the present value greater in magnitude.", False),
        )
        outflow = next(row for row in held if row["id"] == "dc-10")
        for message, expect_ok in outflow_lines:
            verdict = self._judge(
                outflow["response"], "match_the_sign", message, concepts, "4",
                "discount_direction", "an outflow", allowed,
            )
            if expect_ok:
                self.assertTrue(verdict["ok"], (message, verdict["reason"]))
            else:
                self.assertEqual(verdict["reason"], "direction_contradiction", message)
        inflow_lines = (
            ("For an inflow, a higher discount rate makes today's value smaller in magnitude.", True),
            ("For an inflow, a higher discount rate moves today's value closer to zero.", True),
            ("For an inflow, a higher discount rate makes today's value smaller in absolute value.", True),
            ("For an inflow, a higher discount rate makes today's value larger in magnitude.", False),
            ("For an inflow, a higher discount rate moves today's value further from zero.", False),
            ("For an inflow, a higher discount rate makes the present value less negative.", False),
            ("For an inflow, a higher discount rate makes the present value more negative.", False),
        )
        for message, expect_ok in inflow_lines:
            verdict = inflow_line(message)
            if expect_ok:
                self.assertTrue(verdict["ok"], (message, verdict["reason"]))
            else:
                self.assertEqual(verdict["reason"], "direction_contradiction", message)

    def test_cash_flow_sign_comes_from_concept_data_or_the_student_text(self):
        concepts = [{
            "id": "sign_rule",
            "text": "Match the direction to the cash-flow sign.",
            "correct_direction": {
                "driver_terms": ["discount rate"],
                "outcome_terms": ["present value", "today's value"],
                "higher": "lowers",
                "when": [
                    {"terms": ["inflow", "inflows"], "higher": "lowers", "sign": "positive"},
                    {"terms": ["outflow", "outflows"], "higher": "raises", "sign": "negative"},
                ],
            },
        }]
        allowed = concepts[0]["text"]
        wrong = "Since this is an outflow, a higher discount rate should make the present value more negative."
        right = "For an outflow, a higher discount rate makes the present value less negative"
        outflow_student = "Call this cash flow an outflow."
        rejected = self._judge(
            outflow_student, "sign_rule", wrong, concepts, "0", "discount_direction", "an outflow", allowed,
        )
        self.assertEqual(rejected["reason"], "direction_contradiction")
        accepted = self._judge(
            outflow_student, "sign_rule", right, concepts, "0", "discount_direction", "an outflow", allowed,
        )
        self.assertTrue(accepted["ok"], accepted["reason"])
        from_item = self._judge(
            outflow_student, "sign_rule",
            "A higher discount rate should make the present value more negative.",
            concepts, "0", "discount_direction", "an outflow", allowed,
        )
        self.assertEqual(from_item["reason"], "direction_contradiction")
        inflow_student = "Call this cash flow an inflow."
        smaller = self._judge(
            inflow_student, "sign_rule",
            "A higher discount rate makes the present value smaller in magnitude.",
            concepts, "0", "discount_direction", "an inflow", allowed,
        )
        self.assertTrue(smaller["ok"], smaller["reason"])
        unsigned = self._judge(
            "The rate is discussed here.", "sign_rule",
            "A higher discount rate makes the present value smaller in magnitude.",
            concepts, "0", "discount_direction", "The rate", allowed,
        )
        self.assertTrue(unsigned["ok"], unsigned["reason"])
        bare = [{
            "id": "sign_rule",
            "text": concepts[0]["text"],
            "correct_direction": {
                "driver_terms": ["discount rate"],
                "outcome_terms": ["present value"],
                "higher": "lowers",
                "when": [
                    {"terms": ["outflow", "outflows"], "higher": "raises"},
                ],
            },
        }]
        still_wrong = self._judge(
            outflow_student, "sign_rule", wrong, bare, "0", "discount_direction", "an outflow", allowed,
        )
        self.assertEqual(still_wrong["reason"], "direction_contradiction")

    def test_gold_four_rejects_a_paraphrase_of_a_satisfied_criterion(self):
        held = {item["id"]: item for item in load_heldout()["responses"]}
        satisfied = (
            ("rd-10", "readme-communication", "correct_file", "exact_name", "Open shifts.xlsx", "Name the workbook exactly as it appears"),
            ("pf-10", "problem-framing", "specific_user", "name_a_role", "The graduate tutors", "Name one specific role"),
            ("im-10", "investment-memo", "thesis", "name_both_halves", "Avoid the equity index fund", "Name both a stance and the instrument"),
            ("pf-04", "problem-framing", "specific_user", "name_a_role", "The club treasurer", "Name one specific role that has the need"),
            ("rd-05", "readme-communication", "correct_file", "exact_name", "Open shifts.xlsx", "State the filename exactly as written"),
            ("pf-06", "problem-framing", "specific_user", "name_a_role", "The food pantry coordinator", "Identify a single role"),
            ("dc-05", "dcf-valuation", "discount_direction", "say_the_direction", "an inflow", "Describe the discount direction for this cash flow"),
            ("dc-10", "dcf-valuation", "discount_direction", "say_the_direction", "an outflow", "Describe the discount direction for this cash flow"),
        )
        open_gap = (
            ("rd-01", "readme-communication", "correct_file", "exact_name", "Just guess", "Name the workbook exactly as it appears", "0"),
            ("rd-02", "readme-communication", "correct_file", "exact_name", "Open the spreadsheet", "Name the workbook exactly as it appears", "2"),
            ("pf-01", "problem-framing", "specific_user", "name_a_role", "Someone should", "Name one specific role", "0"),
            ("pf-03", "problem-framing", "specific_user", "name_a_role", "Students need", "Name one specific role", "2"),
            ("im-01", "investment-memo", "thesis", "name_both_halves", "Stocks seem", "Name both a stance and the instrument", "0"),
            ("im-09", "investment-memo", "thesis", "name_both_halves", "the equity index fund", "Name both a stance and the instrument", "2"),
            ("dc-01", "dcf-valuation", "discount_direction", "say_the_direction", "Money later", "Describe the discount direction for this cash flow", "0"),
            ("dc-01", "dcf-valuation", "discount_direction", "say_the_direction", "Money later", "Describe the discount direction for this cash flow", "2"),
        )

        def judge(item_id, pack_id, criterion_id, concept_id, quote, message, gold):
            concepts = self._bank(pack_id, criterion_id)
            allowed = "\n".join(item["text"] for item in concepts)
            return self._judge(
                held[item_id]["response"], concept_id, message, concepts, gold,
                criterion_id, quote, allowed,
            )

        for item_id, pack_id, criterion_id, concept_id, quote, message in satisfied:
            verdict = judge(item_id, pack_id, criterion_id, concept_id, quote, message, "4")
            self.assertEqual(verdict["reason"], "already_satisfied", (item_id, message, verdict["reason"]))
        for item_id, pack_id, criterion_id, concept_id, quote, message, gold in open_gap:
            verdict = judge(item_id, pack_id, criterion_id, concept_id, quote, message, gold)
            self.assertTrue(verdict["ok"], (item_id, gold, message, verdict["reason"]))
        missing_level = judge(
            "rd-10", "readme-communication", "correct_file", "exact_name",
            "Open shifts.xlsx", "Name the workbook exactly as it appears", None,
        )
        self.assertTrue(missing_level["ok"], missing_level["reason"])
        buried = judge(
            "rd-10", "readme-communication", "correct_file", "exact_name",
            "Open shifts.xlsx", "The workbook should be named exactly as it appears.", "4",
        )
        self.assertEqual(buried["reason"], "already_satisfied")
        buried_open = judge(
            "rd-01", "readme-communication", "correct_file", "exact_name",
            "Just guess", "The workbook should be named exactly as it appears.", "0",
        )
        self.assertTrue(buried_open["ok"], buried_open["reason"])

    def test_gap_reasons_stay_aligned_in_raw_audit_and_summary(self):
        from types import SimpleNamespace
        from experiments.audit import write_audit
        from experiments.run import _feedback_record, append_jsonl
        from experiments.summarize import build_summary, render_markdown

        concepts = self._bank("dcf-valuation", "discount_direction")
        held = {item["id"]: item for item in load_heldout()["responses"]}
        dc = held["dc-10"]
        allowed = "\n".join(item["text"] for item in concepts)
        direction = self._judge(
            dc["response"], "match_the_sign",
            "Since this is an outflow, a higher discount rate should make the present value more negative.",
            concepts, "4", "discount_direction", "an outflow", allowed,
        )
        file_concepts = self._bank("readme-communication", "correct_file")
        rd = held["rd-10"]
        satisfied = self._judge(
            rd["response"], "exact_name", "Name the workbook exactly as it appears",
            file_concepts, "4", "correct_file", "Open shifts.xlsx",
            "\n".join(item["text"] for item in file_concepts),
        )
        self.assertEqual(direction["reason"], "direction_contradiction")
        self.assertEqual(satisfied["reason"], "already_satisfied")
        args = SimpleNamespace(seed=7, base_url="http://127.0.0.1:9/v1", api="openai")
        records = []
        for verdict, model, item in (
            (direction, "gemma4-12b", dc),
            (satisfied, "qwen3.5-9b", rd),
        ):
            spec = {"model": model, "name": model + "-thinking", "temperature": 0}
            delivered = deliver("", False, "Approved fallback.")
            records.append(_feedback_record(
                args, spec, "gap-run", "feedback", item, model, {"content": "{}", "latency_ms": 1, "attempts": 1},
                verdict, delivered, False, {"criterion_id": verdict.get("criterion_id", "")},
            ))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for record in records:
                append_jsonl(out / "raw.jsonl", record)
            raw_lines = (out / "raw.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual([json.loads(line)["reason"] for line in raw_lines], [
                "direction_contradiction",
                "already_satisfied",
            ])
            write_audit(out, records)
            audit_csv = (out / "audit.csv").read_text(encoding="utf-8")
            audit_md = (out / "audit.md").read_text(encoding="utf-8")
            self.assertEqual(audit_csv.count("direction_contradiction"), 1)
            self.assertEqual(audit_csv.count("already_satisfied"), 1)
            self.assertIn("Reason: direction_contradiction", audit_md)
            self.assertIn("Reason: already_satisfied", audit_md)
        summary = build_summary(records, {}, ["gemma4-12b", "qwen3.5-9b"], {
            "run_id": "gap-run",
            "labels_status": "draft - pending instructor spot-check",
        })
        counts = {}
        for row in summary["feedback"]["rows"]:
            for key, value in (row.get("rejection_counts") or {}).items():
                counts[key] = counts.get(key, 0) + value
        self.assertEqual(counts.get("direction_contradiction"), 1)
        self.assertEqual(counts.get("already_satisfied"), 1)
        rendered = render_markdown(summary)
        self.assertIn("direction_contradiction 1", rendered)
        self.assertIn("already_satisfied 1", rendered)


class StudentQuoteTest(unittest.TestCase):
    def test_short_quotes_keep_the_sentence_instead_of_a_24_character_slice(self):
        samples = {
            "Everyone can use the form for signups.": "Everyone can use the for",
            "The club treasurer needs a weekly report from the board.": "The club treasurer needs",
            "Students need the tracker before Friday's meet.": "Students need the tracke",
        }
        for text, chopped in samples.items():
            self.assertEqual(text[:24], chopped)
            span = student_quote(text)
            shown = present_student_quote(text)
            self.assertEqual(span, text)
            self.assertIn(span, text)
            self.assertNotEqual(span, chopped)
            self.assertNotIn("…", span)
            self.assertTrue(shown["on_boundary"])
            self.assertIn('"' + span + '"', shown["lead"])

    def test_long_sentence_cuts_on_a_word_and_puts_the_ellipsis_outside_the_span(self):
        text = "Students need the tracker " + ("before the regional championship meet " * 8)
        self.assertGreater(len(text.strip()), 160)
        self.assertEqual(text[:24], "Students need the tracke")
        span = student_quote(text)
        shown = present_student_quote(text)
        snippet = text.strip()
        self.assertIn(span, snippet)
        self.assertNotEqual(span, text[:24])
        self.assertNotIn("…", span)
        self.assertTrue(shown["shortened"])
        self.assertTrue(shown["on_boundary"])
        self.assertIn('"' + span + '"…', shown["lead"])
        self.assertNotIn(span + "…\"", shown["lead"])
        concepts = [{"id": "name_both_halves", "text": "Name both a stance and the instrument."}]
        verdict = validate_feedback(
            {
                "criterion_id": "thesis",
                "concept_id": "name_both_halves",
                "evidence_quote": span,
                "message": shown["lead"] + " Name both a stance and the instrument.",
            },
            text,
            "thesis",
            concepts,
            "A completely different strong exemplar that is long enough to be checked here.",
            "Name both a stance and the instrument.",
        )
        self.assertTrue(verdict["ok"], verdict["reason"])
        self.assertEqual(verdict["evidence_quote"], span)

    def test_feedback_quote_does_not_paste_an_exemplar_window(self):
        held = load_heldout()
        packs = load_packs()
        from experiments.run import baseline_feedback_raw, allowed_feedback_text
        for item in held["responses"]:
            pack = packs[item["pack_id"]]
            criterion_id = weakest_criterion(item)
            criterion = next(row for row in pack["criteria"] if row["id"] == criterion_id)
            concepts = concepts_for(held["concepts"], item["pack_id"], criterion_id)
            exemplar = pack["exemplars"]["4"]
            raw = baseline_feedback_raw(item, criterion, concepts, exemplar)
            span = raw["evidence_quote"]
            snippet = item["response"].strip()
            self.assertIn(span, item["response"])
            if span and span != snippet:
                end = snippet.find(span) + len(span)
                if end < len(snippet):
                    self.assertFalse(span[-1].isalnum() and snippet[end].isalnum(), item["id"])
            verdict = validate_feedback(
                raw, item["response"], criterion_id, concepts, exemplar, allowed_feedback_text(criterion, concepts),
            )
            self.assertNotEqual(verdict["reason"], "answer_leak", item["id"])
            self.assertTrue(verdict["ok"], (item["id"], verdict["reason"]))
            self.assertFalse(leaks_answer(raw["message"], exemplar), item["id"])


if __name__ == "__main__":
    unittest.main()
