import unittest,tempfile,pathlib
from dfw_agents.core import Workflow,Store,load_submission,ROOT
class FakeModel:
 def __init__(self):self.calls=[]
 def complete(self,role,payload,schema):
  self.calls.append(role)
  if role=='assessment_agent':return {'criteria':[{'competency':k,'score':(2 if k=='problem' else 4),'evidence':'specific quoted evidence','reason':'incomplete'} for k in ['problem','communication','ai_use']],'summary':'gap'}
  if role=='diagnostic_agent':return {'priority_competency':'problem','observed_gap':'no constraint','hypothesis':'constraint concept may be unclear','uncertainty':'could be omission','diagnostic_probe':'ask for a numeric limit'}
  if role=='instruction_agent':return {'strategy':'contrast','explanation':'explain constraints','worked_example':'example','guided_question':'why?','practice_prompt':'try new scenario'}
  if role=='reassessment_author_agent':return {'question':'New scenario: identify a constraint','scoring_guide':'audience and measurable limit','expected_evidence':'specific numeric limit'}
  if role=='reassessment_evaluator_agent':return {'score':4,'evidence':'correct new example','feedback':'correct','remaining_gap':'unverified durability','next_step':'instructor review'}
  if role=='cohort_intelligence_agent':return {'patterns':['constraint omission'],'course_improvements':['add examples'],'limitations':'synthetic'}
  raise AssertionError(role)
class TestAgents(unittest.TestCase):
 def test_real_agent_handoffs_and_persistence(self):
  with tempfile.TemporaryDirectory() as d:
   m=FakeModel();w=Workflow(m,Store(pathlib.Path(d)/'state.db'))
   r=w.start('S01',load_submission(ROOT/'submissions/S01'))
   self.assertEqual(r['status'],'awaiting_response');self.assertEqual(len(m.calls),4)
   self.assertNotIn('scoring_guide',r['reassessment'])
   out=w.respond('S01',r['session'],'I identify the user and $25 limit')
   self.assertEqual(out['status'],'instructor_review_required');self.assertEqual(len(m.calls),5)
   self.assertEqual(w.cohort()['patterns'],['constraint omission'])
   self.assertEqual(len(w.store.events('S01',r['session'])),9)
 def test_refuse_unpending_reassessment(self):
  with tempfile.TemporaryDirectory() as d:
   w=Workflow(FakeModel(),Store(pathlib.Path(d)/'state.db'))
   with self.assertRaises(ValueError):w.respond('S01','unknown','answer')
if __name__=='__main__':unittest.main()
