"""Published held-out v2 loop files stay tied to the recorded logs."""
from __future__ import annotations

import csv
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "results" / "heldout-v2"
RAW_HASHES = {
    "heldout-v2-llama": "c22f11883fdd051b89125aabacf5c2669a9afd1e317b9c9a5a2c770e059d20f0",
    "heldout-v2-qwen": "f9ac205a12a98c35e2cc00665d3a8a6a66933a7367986679a43d41b0563a257b",
    "heldout-v2-gemma": "a79ae42d437ee048401499c2063f503bbeb087841a9a33e6848fb9637f8bbb28",
}


class HeldoutV2PublishTest(unittest.TestCase):
    def test_raw_logs_match_the_recorded_hashes(self):
        for folder, digest in RAW_HASHES.items():
            data = (RUN / folder / "raw.jsonl").read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            self.assertIn(b"\r\n", data)

    def test_summary_and_handcheck_and_page_use_the_same_counts(self):
        summary = json.loads((RUN / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["calls"], {"llama3.1-8b": 92, "qwen3.5-9b-off": 96, "gemma4-12b-off": 84})
        self.assertEqual(summary["transfer"]["pass"], {"llama3.1-8b": 3, "qwen3.5-9b-off": 6, "gemma4-12b-off": 7})
        self.assertEqual(summary["transfer"]["original_strict_pass"], {"llama3.1-8b": 1, "qwen3.5-9b-off": 0, "gemma4-12b-off": 1})
        self.assertEqual(summary["transfer"]["checker_label"], "checker v2 (fixed after an assistant hand-check, Dec 13)")
        self.assertEqual(summary["transfer"]["hand_check_confusion"]["false_accept"], 0)
        self.assertEqual(summary["transfer"]["hand_check_confusion"]["false_reject"], 0)
        self.assertEqual(summary["hand_check"]["real_error"], {"llama3.1-8b": 9, "qwen3.5-9b-off": 6, "gemma4-12b-off": 5})
        self.assertEqual(summary["hand_check"]["checker_strictness"], {"llama3.1-8b": 2, "qwen3.5-9b-off": 6, "gemma4-12b-off": 6})
        self.assertFalse(summary["hand_check"]["instructor_approved"])
        self.assertEqual(summary["adaptation"]["mastered"], {"llama3.1-8b": 11, "qwen3.5-9b-off": 9, "gemma4-12b-off": 13})
        self.assertEqual(summary["adaptation"]["precision"], 1.0)
        self.assertEqual(summary["adaptation"]["missed_escalations"], 0)
        with (RUN / "transfer-handcheck.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 36)
        self.assertEqual(sum(row["official_pass"] == "yes" for row in rows), 2)
        self.assertEqual(sum(row["verdict"] == "real_error" for row in rows), 20)
        self.assertEqual(sum(row["verdict"] == "checker_strictness" for row in rows), 14)
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="fullLoop"', page)
        self.assertIn("3 of 12", page)
        self.assertIn("6 of 12", page)
        self.assertIn("7 of 12", page)
        self.assertIn("1 of 12", page)
        self.assertIn("0 of 12", page)
        self.assertIn("checker v2", page.lower())
        self.assertIn("13 of 20", page)
        self.assertIn("not an instructor review", page)
        self.assertIn("not real learning", page)

    def test_verified_question_writing_matches_the_hand_check(self):
        folder = ROOT / "results" / "heldout-v2-verified"
        summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["stage_counts"]["llama3.1-8b"]["accepted_first_try"], 1)
        self.assertEqual(summary["stage_counts"]["qwen3.5-9b-off"]["total_calls"], 41)
        self.assertEqual(summary["stage_counts"]["gemma4-12b-off"]["escalated"], 4)
        self.assertEqual(summary["hand_check_good"], {"llama3.1-8b": 3, "qwen3.5-9b-off": 6, "gemma4-12b-off": 8})
        self.assertEqual(summary["false_accepts"]["gemma4-12b-off"], [])
        self.assertFalse(summary["hand_check"]["instructor_approved"])
        question = summary["example_good_question"]["question"]
        review = (folder / "heldout-v2-verified-gemma" / "gemma4-12b-off" / "review.md").read_text(encoding="utf-8")
        self.assertIn(question, review)
        page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="questionWriting"', page)
        self.assertIn('id="questionWritingResults"', page)
        self.assertIn("8 of 12", page)
        self.assertIn(question, page)
        self.assertIn("4 good and 5 false accepts", page)
        self.assertIn("2 of 7", page)
        self.assertEqual(page.count('id="startHereTitle"'), 1)
        self.assertEqual(page.count("Can free, local AI handle the formative assessment loop safely?"), 1)
