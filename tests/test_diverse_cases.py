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
        self.assertEqual(summary['mismatch_ids'], [])
        self.assertEqual(summary['mismatch_count'], 0)
        self.assertEqual(summary['aligned_count'], 20)
        self.assertNotIn('model acceptance', summary['headline'].lower())
        self.assertIn('not a model-acceptance rate', summary['headline'])
        self.assertIn('20 of 20', summary['headline'])
        by_id = {row['student_id']: row for row in summary['cases']}
        self.assertEqual(len(by_id), 20)
        for row in summary['cases']:
            self.assertEqual(row['v9_ai_status'], 'not_requested')
            self.assertFalse(row['raw_model_feedback_present'])
            self.assertNotIn('raw_ai_feedback', row)
            self.assertTrue(row['fallback_quality_passed'])
            self.assertTrue(row['aligned'], row['student_id'] + ' ' + row['mismatch'])
        fixed = {
            'S05': (4, 0),
            'S10': (2, 4),
            'S12': (0, 0),
            'S14': (2, 4),
            'S15': (4, 4),
            'S16': (0, 0),
            'S18': (2, 4),
        }
        for student_id, (user, limit) in fixed.items():
            row = by_id[student_id]
            self.assertEqual(row['specific_user'], user, student_id)
            self.assertEqual(row['measurable_constraint'], limit, student_id)
        self.assertIn('adult learners', by_id['S05']['user_evidence'].lower())
        self.assertIn('five applications', by_id['S10']['constraint_evidence'].lower())
        self.assertNotIn('volunteer', by_id['S14']['user_evidence'].lower())
        self.assertIn('90-minute', by_id['S15']['constraint_evidence'].lower())
        self.assertIn('adult learners', by_id['S15']['user_evidence'].lower())
        self.assertIn('30-minute', by_id['S18']['constraint_evidence'].lower())
        self.assertIn('not detected', by_id['S12']['constraint_evidence'].lower())
        self.assertIn('not detected', by_id['S16']['constraint_evidence'].lower())
        self.assertEqual(by_id['S09']['specific_user'], 4)
        self.assertIn('volunteer', by_id['S09']['user_evidence'].lower())
        self.assertEqual(by_id['S04']['specific_user'], 0)
        self.assertEqual(by_id['S04']['measurable_constraint'], 0)
        self.assertTrue(by_id['S01']['aligned'])
        self.assertTrue(by_id['S03']['aligned'])
        self.assertIn('All designed gaps on this synthetic set matched', summary['limitations'][-1])
        self.assertNotIn('QwenFeedback(', (ROOT / 'tools' / 'diverse_case_benchmark.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
