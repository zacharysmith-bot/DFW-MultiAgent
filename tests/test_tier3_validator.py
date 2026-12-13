import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tools.local_ollama_gateway import RateLimiter
from tools.tier3_validator import screened_content, validate_ai_feedback

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = json.loads((ROOT / "tests/fixtures/tier3_cases.json").read_text())


class Tier3ValidatorTest(unittest.TestCase):
    def test_shared_fixture_matches_the_browser_contract(self):
        for case in CASES:
            result = validate_ai_feedback(case["raw"], case["student_text"], case["criterion_ids"], case["exemplar_4"])
            self.assertEqual(result["ok"], case["ok"], case["name"] + " " + result["reason"])
            if not case["ok"]:
                self.assertEqual(result["reason"], case["reason"], case["name"])
            else:
                self.assertEqual(len(result["criteria"]), len(case["criterion_ids"]))

    def test_invalid_model_text_is_discarded(self):
        context = {
            "student_response": "The treasurer tracked $40.",
            "criterion_ids": ["specific_user"],
            "exemplar_4": "Strong anchor text for the leak check stays unused here.",
        }
        content, verdict = screened_content("not json at all", context)
        self.assertEqual(content, "")
        self.assertEqual(verdict["reason"], "json_parse")
        kept, open_verdict = screened_content("not json at all", None)
        self.assertEqual(kept, "not json at all")
        self.assertIsNone(open_verdict["ok"])

    def test_rate_limiter_closes_the_window(self):
        limiter = RateLimiter(2)
        self.assertTrue(limiter.allow("127.0.0.1", 60))
        self.assertTrue(limiter.allow("127.0.0.1", 61))
        self.assertFalse(limiter.allow("127.0.0.1", 62))
        self.assertTrue(limiter.allow("127.0.0.1", 120))
        self.assertTrue(limiter.allow("10.0.0.8", 62))


if __name__ == "__main__":
    unittest.main()
