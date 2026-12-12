import tempfile,unittest,pathlib
from dfw_agents.core import Workflow,Store,audit,CONTRACTS
SUB={'spec.json':'{"title":"Budget","problem":"Help student club treasurers organize activities","audience":"student club treasurers","path":"index.html","version":"0.1"}','README.md':'## Purpose\nClub project\n## How to open or run\nOpen the file.\n## Data\nExample data.\n## Claims\nNot validated.\n## AI use\nAI assisted.\n## Limits\nPrototype.','ai_log.jsonl':'\n'.join('{"task":"task%d","decision":"Asked for advice"}'%i for i in range(3))}
class Fake:
 def __init__(self,bad=False):self.calls=[];self.bad=bad
 def complete(self,role,payload,fields):
  self.calls.append(role)
  if role=='diagnostic_agent':return {'observed_gap':'No measurable constraint','hypothesis':'May have overlooked numeric limits','uncertainty':0 if self.bad else 'Could be omission rather than misunderstanding'}
  if role=='instruction_agent':return {'explanation':'A project problem needs a specific user and measurable limit so its scope is testable and actionable.','guided_question':'What measurable limit would make this problem precise?'}
  if role=='reassessment_evaluator_agent':return {'score':4,'evidence':'specific audience and limit','feedback':'Good','next_step':'instructor review'}
  raise AssertionError(role)
class TestV5(unittest.TestCase):
 def test_audit(self):self.assertEqual(len([k for k,v in audit(SUB)['gaps'].items() if v]),3)
 def test_full_flow(self):
  with tempfile.TemporaryDirectory() as d:
   model=Fake();w=Workflow(model,Store(pathlib.Path(d)/'events.db'));r=w.start('S01',SUB)
   self.assertEqual(r['status'],'awaiting_response');self.assertEqual(r['diagnosis']['priority_competency'],'problem')
   self.assertIn('measurable',r['reassessment']['question']);self.assertNotIn('reassessment_author_agent',model.calls)
   self.assertEqual(w.respond('S01',r['session'],'A clinic assistant schedules 20 visits daily')['status'],'instructor_review')
 def test_bad_diagnosis_does_not_block_instruction(self):
  with tempfile.TemporaryDirectory() as d:
   r=Workflow(Fake(True),Store(pathlib.Path(d)/'events.db')).start('S01',SUB)
   self.assertTrue(r['diagnostic_review_required']);self.assertEqual(r['status'],'awaiting_response')
if __name__=='__main__':unittest.main()
