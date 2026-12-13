import json,pathlib,collections
from evidence_contracts import make_contract,validate_claims
ROOT=pathlib.Path(__file__).resolve().parent

def evaluate(path):
 cases=json.loads(pathlib.Path(path).read_text());out=[]
 for case in cases:
  contract=make_contract(case)
  for i,claim in enumerate(case['candidate_claims']):
   rejected=not validate_claims(contract,[claim])['passed']
   expected=i in case['expected_contradiction_indices']
   out.append({'case_id':case['case_id'],'domain':case['domain'],'split':case['benchmark_split'],'expected_reject':expected,'rejected':rejected})
 tp=sum(x['expected_reject'] and x['rejected'] for x in out);fn=sum(x['expected_reject'] and not x['rejected'] for x in out)
 fp=sum(not x['expected_reject'] and x['rejected'] for x in out);tn=sum(not x['expected_reject'] and not x['rejected'] for x in out)
 return {'synthetic':True,'cases':len(cases),'claims':len(out),'true_positive':tp,'false_negative':fn,'false_positive':fp,'true_negative':tn,'recall':tp/(tp+fn) if tp+fn else None,'false_rejection_rate':fp/(fp+tn) if fp+tn else None,'scope':'Structured claim-reference consistency only, NOT free-text model generalization or real-world accuracy'}
if __name__=='__main__':
 result=evaluate(ROOT/'data/cross_domain_benchmark.json');(ROOT/'data/benchmark_report.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
