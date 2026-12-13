"""Create 50 clearly labeled synthetic benchmark cases with ground-truth claims.
Ground truth is authored test design, not model-derived or real student evidence.
"""
import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
DOMAINS={
'finance':('DCF valuation interpretation','Explain how a discount-rate increase changes a DCF valuation.','The student correctly calculates WACC at 9.2%, but says a higher discount rate increases present value.','WACC calculated at 9.2%','Discount-rate direction correctly interpreted'),
'economics':('Externalities and welfare','Explain the efficient quantity under a negative production externality.','The student identifies pollution as an external cost but says the efficient quantity exceeds the market quantity.','Negative external cost identified','Efficient quantity correctly compared with market quantity'),
'risk':('VaR and tail risk','Explain what 99% one-day VaR does and does not establish.','The student calculates the VaR threshold correctly but calls it the maximum possible loss.','VaR threshold calculated','Tail losses beyond VaR correctly interpreted'),
'communication':('Reproducible documentation','Write opening instructions for a project workbook.','The student names budget.xlsx but says only open the file.','Workbook filename identified','First reproducible action provided'),
'ai_use':('Responsible AI verification','Document a real AI task and human verification.','The student reports asking AI for a chart but records no independent check.','AI task documented','Human verification documented')}
rows=[]
for domain,(competency,prompt,response,strength,gap) in DOMAINS.items():
 for i in range(10):
  cid=f'{domain}-{i+1:02}'
  facts=[{'id':'strength','claim':strength,'status':'demonstrated','evidence':response}, {'id':'gap','claim':gap,'status':'missing','evidence':'Not demonstrated in the supplied response'}]
  if i%5==4:facts[1]['status']='uncertain';facts[1]['evidence']='Insufficient explanation to establish status'
  case={'case_id':cid,'domain':domain,'competency':competency,'prompt':prompt,'response':response,'facts':facts,'target':'gap','synthetic':True,'benchmark_split':'holdout' if i>=7 else 'development'}
  # Benchmark labels for intentionally incorrect and correct feedback claims.
  case['candidate_claims']=[{'fact_id':'strength','assertion':'missing','text':f'Student failed to demonstrate: {strength}'},{'fact_id':'gap','assertion':'missing','text':f'Student has not demonstrated: {gap}'}]
  case['expected_contradiction_indices']=[0]+([1] if facts[1]['status']=='uncertain' else [])
  rows.append(case)
(ROOT/'data/cross_domain_benchmark.json').write_text(json.dumps(rows,indent=2))
print('Created',len(rows),'synthetic cases')
