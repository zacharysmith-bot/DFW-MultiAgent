import unittest,sys,pathlib,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from contract_ai_v42 import normalize_claims,evaluate,run,summary
from evidence_contracts import make_contract
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def feedback(self,c):return 'You demonstrated the documented strength, but the target explanation is missing. Explain the target concept accurately and revise your response with a concrete example. Then check the revised explanation against the assignment requirements.'
 def claims(self,c,feedback,previous=None):
  if previous is None:return '{"claims":[{"fact_id":"strength","assertion":"Demonstrated","text":"Strength shown"},{"fact_id":"gap","assertion":"Missing","text":"Gap remains"}]}'
  return '{}'
class Tests(unittest.TestCase):
 def test_case_count(self):self.assertEqual(len(json.loads((ROOT/'data/nine_case_pilot.json').read_text())),9)
 def test_normalize_case_only(self):self.assertEqual(normalize_claims('{"claims":{"fact_id":"gap","assertion":" Missing ","text":"Not shown"}}')[0]['assertion'],'missing')
 def test_do_not_guess_descriptive_assertion(self):
  case=make_contract(json.loads((ROOT/'data/nine_case_pilot.json').read_text())[0]);self.assertFalse(evaluate(case,'{"claims":[{"fact_id":"strength","assertion":"WACC calculated at 9.2%","text":"Correct"}]}')['passed'])
 def test_two_stage(self):
  case=json.loads((ROOT/'data/nine_case_pilot.json').read_text())[0];r=run([case],Fake())[0]
  self.assertEqual(r['status'],'structured_claims_valid_pending_instructor_review');self.assertEqual(len(r['extraction_attempts']),1)
 def test_malformed_preserved(self):
  class Bad(Fake):
   def claims(self,*a,**kw):return 'not JSON'
  r=run([json.loads((ROOT/'data/nine_case_pilot.json').read_text())[0]],Bad())[0]
  self.assertEqual(len(r['extraction_attempts']),2);self.assertEqual(r['status'],'claim_extraction_failed_pending_instructor_review')
if __name__=='__main__':unittest.main()
