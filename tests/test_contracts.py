import pathlib,sys,unittest,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from evidence_contracts import make_contract,validate_claims,prepare_repair
from evaluate_benchmark import evaluate
ROOT=pathlib.Path(__file__).resolve().parents[1]
class ContractTests(unittest.TestCase):
 def setUp(self):self.case=json.loads((ROOT/'data/cross_domain_benchmark.json').read_text())[0];self.contract=make_contract(self.case)
 def test_rejects_false_claim(self):self.assertFalse(validate_claims(self.contract,[self.case['candidate_claims'][0]])['passed'])
 def test_accepts_supported_claim(self):self.assertTrue(validate_claims(self.contract,[{'fact_id':'strength','assertion':'demonstrated','text':'Correct calculation shown'}])['passed'])
 def test_unknown_fact_rejected(self):self.assertFalse(validate_claims(self.contract,[{'fact_id':'fake','assertion':'missing','text':'claim'}])['passed'])
 def test_repair_never_auto_approves(self):self.assertEqual(prepare_repair(self.contract,'text',self.case['candidate_claims'])['instructor_decision'],'pending')
 def test_cross_domain_benchmark(self):
  r=evaluate(ROOT/'data/cross_domain_benchmark.json');self.assertEqual(r['cases'],50);self.assertEqual(r['claims'],100);self.assertEqual(r['false_negative'],0)
if __name__=='__main__':unittest.main()
