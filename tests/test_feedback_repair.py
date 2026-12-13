import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from feedback_repair import propose
from v9_feedback import quality,load_cases
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def generate_repair(self,case,raw,issues):
  return 'Your statement already identifies student club treasurers as the intended audience, but does not specify a measurable constraint. Add a specific dollar budget such as $250 for the event before Friday. Revise the sentence to connect that budget limit to the treasurers who must organize the activities.'
class Bad:
 def generate_repair(self,case,raw,issues):return 'You have not identified the audience. Add a budget.'
class TestRepair(unittest.TestCase):
 def setUp(self):self.case=load_cases(ROOT/'archive/legacy/v8_cases.csv')[0];self.raw='Your project lacks a specific audience. Add a measurable budget constraint and specify who will use the tool.'
 def test_repair_proposal_is_never_auto_approved(self):
  r=propose(self.case,self.raw,quality(self.raw,self.case),Fake(),quality)
  self.assertEqual(r['status'],'proposed_for_instructor_review');self.assertTrue(r['instructor_review_required']);self.assertTrue(r['validation']['passed'])
 def test_bad_repair_rejected(self):
  r=propose(self.case,self.raw,quality(self.raw,self.case),Bad(),quality)
  self.assertEqual(r['status'],'repair_rejected')
 def test_original_preserved(self):
  r=propose(self.case,self.raw,quality(self.raw,self.case),Fake(),quality)
  self.assertTrue(r['original_issues']);self.assertEqual(r['original_status'],'evidence_rejected')
if __name__=='__main__':unittest.main()
