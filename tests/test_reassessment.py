import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from reassessment import evaluate,run_batch
class TestReassessment(unittest.TestCase):
 def test_problem_strong(self):self.assertEqual(evaluate('problem','Clinic receptionists need to schedule 20 patient appointments per day.')['score'],4)
 def test_problem_weak(self):self.assertEqual(evaluate('problem','Make a better app.')['score'],0)
 def test_communication_strong(self):self.assertEqual(evaluate('communication','Open shifts.xlsx in Excel. First select the Schedule sheet and enter a date.')['score'],4)
 def test_ai_use_strong(self):self.assertEqual(evaluate('ai_use','Asked AI to suggest a budget chart; checked its totals against spreadsheet data and corrected the labels.')['score'],4)
 def test_batch(self):self.assertEqual(len(run_batch(pathlib.Path(__file__).resolve().parents[1]/'archive/legacy/hypothetical_responses.csv')),20)
if __name__=='__main__':unittest.main()
