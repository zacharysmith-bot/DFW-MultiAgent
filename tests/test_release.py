"""Learning Intervention Lab publication and static-release regression tests.

Complete, self-contained replacement for tests/test_release.py.
Tests the current published experiment dynamically rather than assuming a fixed run ID.
"""
import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'docs' / 'data'


class TestRelease(unittest.TestCase):
    def load_json(self, path):
        self.assertTrue(path.is_file(), f'Missing required file: {path}')
        with path.open('r', encoding='utf-8') as handle:
            return json.load(handle)

    def test_published_experiment_fallback_kept_raw_model_text(self):
        bundle = self.load_json(DATA / 'current_experiment.json')
        manifest = bundle['manifest']
        experiment_id = str(manifest['experiment_id'])
        archived = self.load_json(
            DATA / 'experiments' / f'{experiment_id}.json'
        )
        self.assertEqual(bundle, archived)
        self.assertTrue(manifest['synthetic'])
        self.assertTrue(manifest['approved_for_publication'])
        self.assertEqual(manifest['case_count'], len(bundle['records']))

        for record in bundle['records']:
            with self.subTest(student=record.get('student_id')):
                self.assertTrue(record['instructor_review_required'])
                self.assertIn('feedback', record)
                self.assertIn('ai_status', record)
                if record['ai_status'] == 'accepted':
                    self.assertEqual(
                        record['feedback'], record['raw_ai_feedback']
                    )
                elif record.get('raw_ai_feedback'):
                    self.assertTrue(record.get('approved_instruction'))
                    self.assertNotEqual(
                        record['feedback'], record['raw_ai_feedback']
                    )
                # A repair proposal must never silently replace final feedback.
                repair = record.get('feedback_repair')
                if repair and repair.get('proposed_feedback'):
                    self.assertTrue(repair['instructor_review_required'])
                    self.assertNotEqual(
                        record['feedback'], repair['proposed_feedback']
                    )

    def test_experiment_history_contains_current_run(self):
        current = self.load_json(DATA / 'current_experiment.json')
        history = self.load_json(DATA / 'experiment_history.json')
        current_id = str(current['manifest']['experiment_id'])
        self.assertTrue(
            any(str(item.get('experiment_id')) == current_id for item in history)
        )

    def test_real_v9_data(self):
        """Validate the legacy demonstration's schema, not a frozen acceptance count."""
        path = DATA / 'demo_records.json'
        if not path.exists():
            self.skipTest('Legacy V9 demonstration dataset not installed')
        records = self.load_json(path)
        self.assertIsInstance(records, list)
        self.assertGreater(len(records), 0)
        for record in records:
            with self.subTest(student=record.get('student_id')):
                self.assertIn('student_id', record)
                self.assertIn('competency', record)
                self.assertIn('validation', record)
                self.assertIn('final_feedback', record)
                self.assertTrue(record.get('instructor_review'))

    def test_static_assets(self):
        for name in ('index.html', 'app.js', 'experiments.html', 'experiments.js'):
            with self.subTest(asset=name):
                self.assertTrue((ROOT / 'docs' / name).is_file())


if __name__ == '__main__':
    unittest.main()
