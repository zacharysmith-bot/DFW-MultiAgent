import pathlib,sys,unittest,json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from structured_verifier_v47 import verify,evaluate,metrics,CONTRACTS
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Fake:
 def extract(self,domain,text,previous=None):
  relation=CONTRACTS[domain]['correct'] if 'raising the discount rate reduces' in text else 'unspecified'
  return json.dumps({'concept':CONTRACTS[domain]['concept'],'relationship':relation,'quote':text})
class Tests(unittest.TestCase):
 def test_frozen_75(self):
  a=json.loads((ROOT/'benchmarks/regression/challenge_75.json').read_text());self.assertEqual(len(a),75);self.assertEqual(sum(x['split']=='holdout' for x in a),15)
 def test_grounded_correct(self):
  t='For positive future cash flows, raising the discount rate reduces present value.'
  r=verify('dcf',t,json.dumps({'concept':'discount_rate_present_value','relationship':'inverse','quote':t}));self.assertEqual(r['prediction'],'correct')
 def test_false_quote_abstains(self):
  r=verify('dcf','A higher discount rate increases PV.',json.dumps({'concept':'discount_rate_present_value','relationship':'inverse','quote':'Increasing discount rates lowers PV.'}));self.assertEqual(r['prediction'],'ambiguous')
 def test_invalid_relation_not_guessed(self):
  r=verify('var','VaR is a maximum possible loss.',json.dumps({'concept':'var_tail_loss','relationship':'maximum possible loss','quote':'VaR is a maximum possible loss.'}));self.assertEqual(r['prediction'],'ambiguous')
 def test_mock_metrics(self):
  cases=json.loads((ROOT/'benchmarks/regression/challenge_75.json').read_text())[:3];d=evaluate(cases,Fake());self.assertEqual(metrics(d)['cases'],3)
if __name__=='__main__':unittest.main()
