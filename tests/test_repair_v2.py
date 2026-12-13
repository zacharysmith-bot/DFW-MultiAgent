import unittest,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from feedback_repair import repair,contradictions
P={'competency':'problem','submission_excerpt':'This helps student club treasurers organize activities.'}
C={'competency':'communication','submission_excerpt':'Open the file.'}
A={'competency':'ai_use','submission_excerpt':'Asked AI to make a chart.'}
class TestRepairV2(unittest.TestCase):
 def test_audience_narrowing_rejected(self):self.assertIn('unnecessary_audience_refinement',contradictions('You should identify a narrower target audience for this tool.',P))
 def test_softened_praise_rejected(self):self.assertIn('unsupported_praise',contradictions('Your instruction was good, but it could be clearer.',C))
 def test_placeholder_rejected(self):self.assertIn('unfilled_placeholder',contradictions('You used AI. [Insert verification here]',A))
 def test_valid_repair_proposed_not_approved(self):
  def model(_):return 'Your statement already identifies student club treasurers as the intended audience. The missing element is a measurable budget constraint. Add a specific limit, such as a $250 event budget, and explain how it shapes the activities they can organize. Revise the statement to connect the treasurers with that limit.'
  r=repair(P,'Your audience is missing.',['false_missing_audience'],model)
  self.assertEqual(r['status'],'proposed_for_instructor_review');self.assertEqual(r['instructor_decision'],'pending')
 def test_bad_repair_rejected(self):
  r=repair(C,'Your instructions are clear.',['unsupported_praise'],lambda _:'Your instruction was good, but specify the file and application.')
  self.assertEqual(r['status'],'repair_rejected')
if __name__=='__main__':unittest.main()
