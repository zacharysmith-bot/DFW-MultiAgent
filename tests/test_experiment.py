import unittest,tempfile,pathlib,json,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from experiment_runner import package_results
from publish_experiment import publish
class TestExperiment(unittest.TestCase):
 def test_packaging_and_publication(self):
  with tempfile.TemporaryDirectory() as d:
   path=pathlib.Path(d);dataset=path/'cases.csv';dataset.write_text('synthetic')
   rows=[{'student_id':'S01','competency':'problem','ai_status':'accepted','feedback':'Add a measurable constraint','instructor_review_required':True}]
   bundle=package_results(rows,'Qwen',dataset,'123','ai')
   self.assertFalse(bundle['manifest']['approved_for_publication'])
   source=path/'experiment.json';source.write_text(json.dumps(bundle))
   manifest=publish(source,path/'site')
   self.assertTrue(manifest['approved_for_publication'])
   self.assertEqual(len(json.loads((path/'site/current_experiment.json').read_text())['records']),1)
 def test_refuse_non_synthetic(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'x.json';p.write_text(json.dumps({'manifest':{'synthetic':False},'records':[]}))
   with self.assertRaises(ValueError):publish(p,pathlib.Path(d)/'site')
 def test_reject_missing_review(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'x.csv';p.write_text('test')
   with self.assertRaises(ValueError):package_results([{'student_id':'S01','competency':'problem','ai_status':'accepted','feedback':'x','instructor_review_required':False}],'Qwen',p,'123','ai')
if __name__=='__main__':unittest.main()
