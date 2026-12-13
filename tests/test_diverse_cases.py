import json
import pathlib
import unittest

import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.diverse_case_benchmark import run_benchmark, SUMMARY_PATH


class TestDiverseCases(unittest.TestCase):
    def test_sources_match_and_benchmark_is_honest(self):
        summary = run_benchmark()
        published = json.loads(SUMMARY_PATH.read_text(encoding='utf-8'))
        self.assertEqual(published, summary)
        self.assertEqual(summary['case_count'], 20)
        self.assertEqual(summary['distinct_statements'], 20)
        self.assertFalse(summary['llm_invoked'])
        self.assertFalse(summary['model_outputs_fabricated'])
        self.assertEqual(summary['v9_mode'], 'approved_instruction_only')
        self.assertEqual(summary['v9_ai_status'], 'not_requested')
        self.assertEqual(summary['fallback_quality_passed'], 20)
        self.assertEqual(summary['fallback_quality_failed'], 0)
        self.assertEqual(summary['mismatch_ids'], ['S05', 'S10', 'S12', 'S14', 'S15', 'S16', 'S18'])
        self.assertEqual(summary['aligned_count'], 13)
        self.assertNotIn('model acceptance', summary['headline'].lower())
        self.assertIn('not a model-acceptance rate', summary['headline'])
        by_id = {row['student_id']: row for row in summary['cases']}
        self.assertEqual(len(by_id), 20)
        for row in summary['cases']:
            self.assertEqual(row['v9_ai_status'], 'not_requested')
            self.assertFalse(row['raw_model_feedback_present'])
            self.assertNotIn('raw_ai_feedback', row)
            self.assertTrue(row['fallback_quality_passed'])
        self.assertIn('volunteer', by_id['S14']['mismatch'].lower())
        self.assertIn('budget', by_id['S12']['mismatch'].lower())
        self.assertIn('adult learners', by_id['S05']['problem_statement'].lower())
        self.assertFalse(by_id['S15']['aligned'])
        self.assertTrue(by_id['S01']['aligned'])
        self.assertTrue(by_id['S03']['aligned'])
        self.assertNotIn('QwenFeedback(', (ROOT / 'tools' / 'diverse_case_benchmark.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
