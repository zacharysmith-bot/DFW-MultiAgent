import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from build_dataset import build
from challenge import evaluate
class Tests(unittest.TestCase):
 def test_75_cases(self):
  rows=build();self.assertEqual(len(rows),75)
  self.assertEqual({x['domain'] for x in rows},{'dcf','externality','var'})
  self.assertEqual({x['label'] for x in rows},{'correct','incorrect','ambiguous'})
 def test_no_duplicate_ids(self):
  rows=build();self.assertEqual(len({r['id'] for r in rows}),75)
 def test_metrics_and_confusion(self):
  metrics,details=evaluate(build());self.assertEqual(sum(sum(v.values()) for v in metrics['confusion'].values()),75)
  self.assertEqual(len(details),75)
 def test_s04_contradiction_not_certified(self):
  metrics,details=evaluate(build());r=next(x for x in details if x['id']=='dcf-incorrect-01');self.assertNotEqual(r['prediction'],'correct')
if __name__=='__main__':unittest.main()
