import json,pathlib,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
class TestRelease(unittest.TestCase):
 def test_real_v9_data(self):
  x=json.loads((ROOT/'docs/data/demo_records.json').read_text());self.assertEqual(len(x),20);self.assertEqual(sum(r['validation']=='accepted' for r in x),8)
 def test_illustrations_labeled_and_distinct(self):
  x=json.loads((ROOT/'docs/data/illustrative_journeys.json').read_text());self.assertEqual(len(x),20)
  self.assertTrue(all('manually constructed' in r['source'] for r in x))
  self.assertTrue(all(r['first_question']!=r['transfer_question'] for r in x))
 def test_static_assets(self):
  for name in ['index.html','style.css','app.js']:
   self.assertTrue((ROOT/'docs'/name).exists())
if __name__=='__main__':unittest.main()
