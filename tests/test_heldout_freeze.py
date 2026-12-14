"""The held-out labels stay frozen until the manifest is regenerated on purpose."""
import json
import pathlib
import unittest

from experiments.freeze_heldout import content_digest, differences

ROOT = pathlib.Path(__file__).resolve().parents[1]
HELDOUT = ROOT / "benchmarks" / "heldout_v1"
STATUS = "approved"
APPROVED_BY = "Zachary Smith"
APPROVED_ON = "2026-12-13"


class HeldoutFreezeTest(unittest.TestCase):
    def test_manifest_matches_the_labeled_files(self):
        problems = differences()
        self.assertEqual(problems, [], "\n".join(problems))

    def test_crlf_hashes_like_lf(self):
        sample = b'{"labels_status": "draft"}\n'
        self.assertEqual(content_digest(sample), content_digest(sample.replace(b"\n", b"\r\n")))
        self.assertEqual(content_digest(sample), content_digest(sample.replace(b"\n", b"\r")))

    def test_draft_status_and_minimum_size(self):
        responses = json.loads((HELDOUT / "responses.json").read_text(encoding="utf-8"))
        explanations = json.loads((HELDOUT / "explanations.json").read_text(encoding="utf-8"))
        students = json.loads((HELDOUT / "loop_students.json").read_text(encoding="utf-8"))
        self.assertEqual(responses["labels_status"], STATUS)
        self.assertEqual(explanations["labels_status"], STATUS)
        self.assertEqual(responses["approved_by"], APPROVED_BY)
        self.assertEqual(explanations["approved_by"], APPROVED_BY)
        self.assertEqual(responses["approved_on"], APPROVED_ON)
        self.assertEqual(explanations["approved_on"], APPROVED_ON)
        manifest = json.loads((HELDOUT / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["labels_status"], STATUS)
        self.assertEqual(manifest["approved_by"], APPROVED_BY)
        self.assertEqual(manifest["approved_on"], APPROVED_ON)
        for name in ("loop_students.json", "concept_bank.json"):
            payload = json.loads((HELDOUT / name).read_text(encoding="utf-8"))
            self.assertEqual(payload["labels_status"], STATUS)
            self.assertEqual(payload["approved_by"], APPROVED_BY)
            self.assertEqual(payload["approved_on"], APPROVED_ON)
        self.assertGreaterEqual(len(responses["items"]), 40)
        self.assertGreaterEqual(len(explanations["items"]), 60)
        packs = {item["pack_id"] for item in responses["items"]}
        self.assertIn("investment-memo", packs)
        self.assertIn("dcf-valuation", packs)
        self.assertGreaterEqual(len(packs), 3)
        labels = [item["label"] for item in explanations["items"]]
        n = len(labels)
        ambiguous = labels.count("ambiguous")
        correct = labels.count("correct")
        incorrect = labels.count("incorrect")
        self.assertGreaterEqual(ambiguous / n, 0.15)
        self.assertLessEqual(ambiguous / n, 0.20 + 1e-9)
        self.assertGreater(correct, ambiguous)
        self.assertGreater(incorrect, ambiguous)
        for domain in ("dcf", "wacc", "var", "externalities"):
            subset = [item["label"] for item in explanations["items"] if item["domain"] == domain]
            self.assertTrue({"correct", "incorrect", "ambiguous"} <= set(subset))
        for item in explanations["items"]:
            self.assertNotRegex(item["explanation"].lower(), r"\balways\b")
            self.assertNotRegex(item["explanation"].lower(), r"\bnever\b")
            if item["label"] == "ambiguous":
                self.assertIn("Missing condition:", item["why"])
        for item in responses["items"]:
            self.assertEqual(set(item["why"]), set(item["gold"]))
        features = {feature for item in explanations["items"] for feature in item["features"]}
        self.assertTrue({"negation", "quoted_misconception", "numeric", "discipline_qualifier"} <= features)
        self.assertGreaterEqual(len(students["items"]), 12)
        sheet = (HELDOUT / "review.md").read_text(encoding="utf-8")
        self.assertIn(STATUS, sheet)
        self.assertIn("dcf-i1", sheet)
        self.assertIn("V1", sheet)
        self.assertIn("S1", sheet)
        self.assertIn("good-faith", sheet)

    def test_regression_benchmark_is_separate(self):
        regression = json.loads((ROOT / "benchmarks" / "regression" / "challenge_75.json").read_text(encoding="utf-8"))
        heldout = json.loads((HELDOUT / "explanations.json").read_text(encoding="utf-8"))
        self.assertEqual(len(regression), 75)
        old = {item["explanation"] for item in regression}
        fresh = {item["explanation"] for item in heldout["items"]}
        self.assertFalse(old & fresh)


if __name__ == "__main__":
    unittest.main()
