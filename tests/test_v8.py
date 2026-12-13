import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from v8_feedback import quality,approved_feedback,run,load_cases,summary
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def __init__(self,text):self.text=text
 def generate(self,case):return self.text
class TestV8(unittest.TestCase):
 def test_all_cases(self):
  cases=load_cases(ROOT/'archive/legacy/v8_cases.csv');self.assertEqual(len(cases),20)
  self.assertEqual(summary(run(cases))['processed'],20)
 def test_reject_rubric_commentary(self):
  text='The rubric design is flawed. You should write more content and revise the assignment.'
  r=run(load_cases(ROOT/'archive/legacy/v8_cases.csv'),Fake(text),1)[0]
  self.assertEqual(r['ai_status'],'quality_rejected');self.assertIn('missing element',r['feedback'])
 def test_accept_targeted_instruction(self):
  text='Your problem statement identifies an audience, but it lacks a measurable budget constraint. Add a dollar amount and explain why the club treasurer needs to stay within that limit. Try writing one sentence with both the user and the budget.'
  r=run(load_cases(ROOT/'archive/legacy/v8_cases.csv'),Fake(text),1)[0]
  self.assertEqual(r['ai_status'],'accepted')
 def test_exception_preserves_fallback(self):
  class Broken:
   def generate(self,case):raise ValueError('model failed')
  r=run(load_cases(ROOT/'archive/legacy/v8_cases.csv'),Broken(),1)[0]
  self.assertEqual(r['ai_status'],'error');self.assertTrue(r['instructor_review_required'])
if __name__=='__main__':unittest.main()
