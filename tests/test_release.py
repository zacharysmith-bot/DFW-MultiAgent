import json,pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class TestRelease(unittest.TestCase):
 def test_precomputed_records(self):
  records=json.loads((ROOT/'docs/data/demo_records.json').read_text())
  self.assertEqual(len(records),20)
  self.assertEqual(sum(r['validation']=='accepted' for r in records),8)
  self.assertEqual(sum(r['validation']=='evidence_rejected' for r in records),12)
  self.assertTrue(all(r['instructor_review'] for r in records))
 def test_diverse_cases_are_separate(self):
  cases=json.loads((ROOT/'data/diverse_synthetic_cases.json').read_text())
  self.assertEqual(len(cases),20)
  self.assertGreaterEqual(len({r['audience'] for r in cases}),10)
  self.assertTrue(all(r['synthetic'] for r in cases))
 def test_static_assets(self):
  self.assertTrue((ROOT/'docs/index.html').exists())
  self.assertTrue((ROOT/'docs/app.js').exists())
if __name__=='__main__':unittest.main()
