import unittest,json,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from contract_ai_pilot import review,run,summarize
from evidence_contracts import make_contract
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def __init__(self):self.calls=0
 def generate(self,contract,prior=None):
  self.calls+=1
  if prior:return json.dumps({'feedback':'The supplied evidence shows an uncertain strength and a missing target. Focus on explaining the target correctly with a specific example and a concrete revision.','claims':[{'fact_id':'gap','assertion':'missing','text':'Target is missing'}]})
  return json.dumps({'feedback':'Your response is incorrect on a demonstrated strength. Explain the target with an example and revise your interpretation to address the learning gap.','claims':[{'fact_id':'strength','assertion':'missing','text':'Strength is missing'}]})
class Tests(unittest.TestCase):
 def test_nine_cases(self):self.assertEqual(len(json.loads((ROOT/'data/nine_case_pilot.json').read_text())),9)
 def test_detect_and_repair(self):
  case=json.loads((ROOT/'data/nine_case_pilot.json').read_text())[0];r=run([case],Fake())[0]
  self.assertFalse(r['original']['validation']['passed']);self.assertTrue(r['repair']['validation']['passed']);self.assertEqual(r['instructor_decision'],'pending')
 def test_malformed(self):
  c=make_contract(json.loads((ROOT/'data/nine_case_pilot.json').read_text())[0]);self.assertFalse(review(c,'not json')['passed'])
if __name__=='__main__':unittest.main()
