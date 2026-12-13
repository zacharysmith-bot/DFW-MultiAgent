import pathlib,sys,unittest,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from concept_verifier_v46 import verify,pv
from autonomous_v46 import run
class Fake:
 def generate(self,k,student,attempt,issues):
  if k=='dcf':return 'A higher discount rate raises present value for positive future cash flows. This is a misleading explanation and the student should not be taught that relationship.'
  return 'Losses can exceed the VaR threshold. This means the loss threshold is not a guaranteed maximum. Practice explaining a tail event in another example.'
class Tests(unittest.TestCase):
 def test_rejects_s04_error(self):
  text='For a positive future cash flow, a higher discount rate actually raises its present value, not lowers it as they thought.'
  self.assertNotEqual(verify('dcf',text)['status'],'limited_pattern_pass')
 def test_dcf_math(self):self.assertGreater(pv(100,.05,1),pv(100,.10,1))
 def test_unknown_not_certified(self):self.assertEqual(verify('var','Value at Risk is useful for risk management because institutions use it to monitor positions.')['status'],'uncertain')
 def test_fail_closed(self):
  rows=json.loads((pathlib.Path(__file__).resolve().parents[1]/'data/v46_cases.json').read_text());r=run(rows,Fake())
  self.assertEqual(r['summary']['ai_prose_delivered'],0);self.assertEqual(r['summary']['approved_instructions_delivered'],5)
 def test_no_instructor_approval(self):
  rows=json.loads((pathlib.Path(__file__).resolve().parents[1]/'data/v46_cases.json').read_text());self.assertEqual(run(rows)['summary']['instructor_approval_steps'],0)
if __name__=='__main__':unittest.main()
