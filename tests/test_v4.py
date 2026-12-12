import unittest,tempfile,pathlib
from dfw_agents.core import Workflow,Store,audit
SUB={'spec.json':'{"title":"Budget","problem":"Help student club treasurers organize activities","audience":"student club treasurers","path":"index.html","version":"0.1"}','README.md':'## Purpose\nClub project\n## How to open or run\nOpen the file.\n## Data\nExample data.\n## Claims\nNot validated.\n## AI use\nAI assisted.\n## Limits\nPrototype.','ai_log.jsonl':'\n'.join('{"task":"task%d","decision":"Asked for advice"}'%i for i in range(3))}
class Fake:
 def __init__(self,fail=False):self.calls=[];self.fail=fail
 def complete(self,role,payload,fields):
  self.calls.append(role)
  if role=='diagnostic_agent':return {'observed_gap':'No measurable constraint','hypothesis':'May need practice with constraints','uncertainty':'Could be an omission'}
  if role=='instruction_agent':return {'strategy':'worked example','explanation':'A good project statement includes a numeric time or budget limit.','worked_example':'Campus tutors have four hours weekly to schedule sessions.','practice_prompt':'Describe a different audience with a concrete budget or time limit.'}
  if role=='reassessment_author_agent':return {'question':'What is the primary goal of the task?' if self.fail else 'A neighborhood food pantry schedules Saturday deliveries. Identify a specific audience and a measurable constraint for a scheduling project.','scoring_guide':'Require a specific audience and a measurable budget, time, or count limit.','expected_evidence':'Audience and limit'}
  if role=='reassessment_evaluator_agent':return {'score':2,'evidence':'partial','feedback':'Add numeric constraint','next_step':'practice'}
  if role=='cohort_intelligence_agent':return {'patterns':[],'instructional_changes':[],'limitations':'synthetic'}
  raise AssertionError(role)
class TestV4(unittest.TestCase):
 def test_multiple_gaps(self):self.assertEqual(len([k for k,v in audit(SUB)['gaps'].items() if v]),3)
 def test_handoff_without_assessment_llm(self):
  with tempfile.TemporaryDirectory() as d:
   m=Fake();w=Workflow(m,Store(pathlib.Path(d)/'db.sqlite3'));r=w.start('S01',SUB)
   self.assertEqual(r['status'],'awaiting_response');self.assertNotIn('assessment_agent',m.calls)
   self.assertEqual(w.respond('S01',r['session'],'my answer')['status'],'instructor_review')
 def test_generic_question_flagged(self):
  with tempfile.TemporaryDirectory() as d:
   w=Workflow(Fake(True),Store(pathlib.Path(d)/'db.sqlite3'))
   self.assertEqual(w.start('S01',SUB)['status'],'instructor_review_quality_failure')
if __name__=='__main__':unittest.main()
