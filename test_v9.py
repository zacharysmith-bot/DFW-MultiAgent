import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from v9_feedback import load_cases,run,quality
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def __init__(self,text):self.text=text
 def generate(self,case):return self.text
class TestV9(unittest.TestCase):
 def setUp(self):self.cases=load_cases(ROOT/'v8_cases.csv')
 def test_reject_false_missing_audience(self):
  text='Your project has not identified a specific audience or user. Add a measurable budget constraint and specify who will use the tool. Try a clear statement with a dollar limit.'
  r=run(self.cases,Fake(text),1)[0]
  self.assertEqual(r['ai_status'],'evidence_rejected')
 def test_reject_overpraise_of_open_file(self):
  text='Your submission is on track with clear actionable instructions. Consider opening shifts.xlsx in Excel and selecting the Schedule sheet as your first action to improve specificity.'
  r=run(self.cases[1:],Fake(text),1)[0]
  self.assertEqual(r['ai_status'],'evidence_rejected')
 def test_accept_useful_ai_log_feedback(self):
  text='You identified an AI task, but the log does not document what you independently checked. Consider checking the chart totals against spreadsheet data and describing whether you corrected labels or rejected a suggestion. Write one truthful entry describing the task and your verification.'
  r=run(self.cases[2:],Fake(text),1)[0]
  self.assertEqual(r['ai_status'],'accepted')
 def test_fallback_preserves_raw(self):
  text='You have not identified an audience. Add a budget constraint and write a revised statement for the user.'
  r=run(self.cases,Fake(text),1)[0]
  self.assertIn('raw_ai_feedback',r)
  self.assertNotEqual(r['feedback'],r['raw_ai_feedback'])
 def test_no_model(self):self.assertEqual(len(run(self.cases)),20)
if __name__=='__main__':unittest.main()
