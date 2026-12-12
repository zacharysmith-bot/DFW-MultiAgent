import unittest,tempfile,pathlib
from dfw_agents.core import Workflow,Store,evidence_audit

def submission():
 return {'spec.json':'{"title":"Budget","problem":"Help people budget","audience":"people","path":"index.html","version":"0.1"}', 'README.md':'## Purpose\nHelp people budget\n## How to open or run\nOpen the file.\n## Data\nExample data.\n## Claims\nNot tested.\n## AI use\nAI assisted.\n## Limits\nPrototype only.', 'ai_log.jsonl':'\n'.join('{"task":"task%d","decision":"Asked AI for help"}'%i for i in range(3))}
class Fake:
 def __init__(self,mode='good'):self.mode=mode;self.calls=[]
 def complete(self,role,payload,fields):
  self.calls.append(role)
  if role=='assessment_agent':return {'evidence_by_criterion':{} if self.mode=='empty' else {'problem':'Audience people is broad; no measurable constraint.','communication':'Open the file does not name a file or first action.','ai_use':'Three entries do not document human verification.'},'summary':'Evidence audit'}
  if role=='diagnostic_agent':return {'observed_gap':'Audience is too broad and has no numeric constraint.','hypothesis':'May need practice with specificity.','uncertainty':'Could be an omission rather than a misconception.'}
  if role=='instruction_agent':return {'strategy':'contrast examples','explanation':'Name a specific user and a measurable time or money limit.','worked_example':'Campus tutors have only four hours each week for planning sessions.','practice_prompt':'Identify a new audience and a concrete constraint for a library project.'}
  if role=='reassessment_author_agent':return {'question':'What is the primary goal of the task?' if self.mode=='generic' else 'A neighborhood food pantry serves families on Saturdays. Define a specific audience and a measurable operational constraint for a scheduling tool.','scoring_guide':'Require a specific audience and one measurable time, budget, or quantity constraint.','expected_evidence':'Audience and measurable constraint.'}
  if role=='reassessment_evaluator_agent':return {'score':2,'evidence':'partial','feedback':'Add a numeric limit','next_step':'practice again'}
  raise AssertionError(role)
class TestQuality(unittest.TestCase):
 def run_case(self,mode):
  with tempfile.TemporaryDirectory() as d:
   w=Workflow(Fake(mode),Store(pathlib.Path(d)/'state.db'))
   return w.start('S01',submission())
 def test_audit_identifies_multiple_gaps(self):
  gaps=evidence_audit(submission())['gaps'];self.assertTrue(all(gaps[k] for k in ('problem','communication','ai_use')))
 def test_empty_evidence_blocks_intervention(self):
  r=self.run_case('empty');self.assertEqual(r['status'],'instructor_review_assessment_quality_failure');self.assertNotIn('instruction',r)
 def test_generic_question_blocks_reassessment(self):
  r=self.run_case('generic');self.assertEqual(r['status'],'instructor_review_reassessment_quality_failure')
 def test_valid_handoff(self):
  r=self.run_case('good');self.assertEqual(r['status'],'awaiting_response');self.assertEqual(r['diagnosis']['priority_competency'],'problem')
if __name__=='__main__':unittest.main()
