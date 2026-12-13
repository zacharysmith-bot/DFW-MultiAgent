import unittest,sys,pathlib,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from ai_autonomy_v44 import run,AutonomousAIController
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def generate(self,competency,principle,attempt,previous_issues=None):
  return 'A higher discount rate increases present value for positive cash flows. This is a misleading explanation that should never be delivered as instruction.' if competency=='dcf' else principle+' Explain the concept in your own words and practice with a new example.'
class Tests(unittest.TestCase):
 def test_five_students(self):
  rows=json.loads((ROOT/'data/autonomous_students.json').read_text());result=run(rows)
  self.assertEqual(result['summary']['students'],5)
  self.assertEqual(result['summary']['instructor_approval_steps'],0)
 def test_bad_ai_falls_back(self):
  c=AutonomousAIController(Fake());r=c.run_student({'student_id':'S01','competency':'dcf','observed_gap':'gap','synthetic_responses':['A higher rate lowers present value.']})
  self.assertTrue(any(e['event']=='ai_candidate' and not e['validation']['passed'] for e in r['events']))
  self.assertTrue(any(e['event']=='approved_instruction_delivered' for e in r['events']))
 def test_third_question_is_unique(self):
  c=AutonomousAIController();r=c.run_student({'student_id':'S04','competency':'dcf','observed_gap':'gap','synthetic_responses':['wrong']*3})
  qs=[e['question'] for e in r['events'] if e['event']=='transfer_question'];self.assertEqual(len(set(qs)),3)
 def test_no_grade(self):
  r=AutonomousAIController().run_student({'student_id':'S','competency':'var','observed_gap':'gap','synthetic_responses':[]});self.assertIsNone(r['official_grade'])
if __name__=='__main__':unittest.main()
