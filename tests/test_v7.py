import csv,pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from v7_adaptive import run,summary,second_score
ROOT=pathlib.Path(__file__).resolve().parents[1]
# Stub submission audit using actual v5 core with a controlled fixture directory.
class TestV7(unittest.TestCase):
 def test_second_scenarios(self):
  self.assertEqual(second_score('problem','Food pantry coordinators must schedule 20 shifts per week.')['score'],4)
  self.assertEqual(second_score('communication','Open attendance.xlsx in Excel. First select the Input sheet.')['score'],4)
  self.assertEqual(second_score('ai_use','Asked AI for a summary table; checked totals against source data.')['score'],4)
 def test_routing_and_different_question(self):
  import tempfile,json
  with tempfile.TemporaryDirectory() as tmp:
   d=pathlib.Path(tmp)/'S02';d.mkdir()
   (d/'spec.json').write_text(json.dumps({'title':'Demo','problem':'Help people','audience':'people','path':'index.html','version':'1'}))
   (d/'README.md').write_text('## Purpose\nDemo\n## How to open or run\nOpen the file.\n## Data\nDemo\n## Claims\nNone\n## AI use\nDemo\n## Limits\nDemo')
   (d/'ai_log.jsonl').write_text('')
   rows=[{'student_id':'S02','competency':'problem','answer':'Help patients get appointments.'}]
   r=run(rows,tmp)[0]
   self.assertEqual(r['selected_competency'],'problem')
   self.assertNotEqual(r['first_question'],r['second_question'])
   self.assertEqual(r['second_evaluation']['score'],4)
 def test_no_gap_skips(self):
  import tempfile,json
  with tempfile.TemporaryDirectory() as tmp:
   d=pathlib.Path(tmp)/'S01';d.mkdir()
   (d/'spec.json').write_text(json.dumps({'title':'Demo','problem':'Club treasurers must manage $75 weekly','audience':'club treasurers','path':'index.html','version':'1'}))
   (d/'README.md').write_text('## Purpose\nDemo\n## How to open or run\nOpen index.html in a browser. First choose a project.\n## Data\nExample\n## Claims\nPrototype\n## AI use\nAI assisted\n## Limits\nUnvalidated')
   (d/'ai_log.jsonl').write_text('\n'.join(json.dumps({'task':f'task{i}','decision':'Checked and revised against source data'}) for i in range(3)))
   r=run([{'student_id':'S01','competency':'problem','answer':'something'}],tmp)[0]
   self.assertEqual(r['status'],'no_initial_gap_no_intervention')
class FakeAI:
 def complete(self,*args,**kwargs):return {'score':0,'evidence':'No evidence','feedback':'Revise','uncertainty':'One response'}
class TestDisagreement(unittest.TestCase):
 def test_flags_disagreement(self):
  import tempfile,json
  with tempfile.TemporaryDirectory() as tmp:
   d=pathlib.Path(tmp)/'S02';d.mkdir()
   (d/'spec.json').write_text(json.dumps({'title':'Demo','problem':'Help people','audience':'people','path':'index.html','version':'1'}))
   (d/'README.md').write_text('')
   (d/'ai_log.jsonl').write_text('')
   r=run([{'student_id':'S02','competency':'problem','answer':'Help patients get appointments.'}],tmp,FakeAI())[0]
   self.assertTrue(r['ai_review']['disagreement']);self.assertEqual(r['status'],'instructor_review_score_disagreement')
if __name__=='__main__':unittest.main()
