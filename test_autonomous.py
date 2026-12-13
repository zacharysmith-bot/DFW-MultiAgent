import unittest,pathlib,sys,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from autonomous_controller import Controller,run_cohort
ROOT=pathlib.Path(__file__).resolve().parents[1]
class TestAutonomy(unittest.TestCase):
 def test_rejects_wrong_dcf_instruction_and_falls_back(self):
  c=Controller(lambda k,p,a:'A higher discount rate increases present value for positive cash flows, so use a larger rate to get a larger PV.')
  r=c.run_student({'student_id':'S','competency':'dcf','observed_gap':'incorrect','synthetic_responses':['A higher rate lowers present value.']})
  self.assertTrue(any(x['event']=='ai_instruction_check' and not x['validation']['passed'] for x in r['events']))
  self.assertTrue(any(x['event']=='approved_instruction_delivered' for x in r['events']))
 def test_no_instructor_approval_in_loop(self):
  students=json.loads((ROOT/'data/autonomous_students.json').read_text());r=run_cohort(students)
  self.assertEqual(r['summary']['instructor_approval_steps'],0)
  self.assertEqual(len(r['records']),5)
  self.assertEqual(r['summary']['status_counts']['exception_repeated_attempts'],1)
  self.assertEqual(r['summary']['status_counts']['awaiting_student_response'],1)
 def test_attempts_bounded(self):
  c=Controller(max_attempts=3)
  r=c.run_student({'student_id':'S','competency':'var','observed_gap':'gap','synthetic_responses':['wrong']*9})
  self.assertEqual(len(r['attempts']),3)
 def test_no_official_grade(self):
  c=Controller();r=c.run_student({'student_id':'S','competency':'externality','observed_gap':'gap','synthetic_responses':['Market output is higher than efficient output.']})
  self.assertIsNone(r['official_grade'])
if __name__=='__main__':unittest.main()
