"""Learning Intervention Lab 4.2: two-pass, fail-closed cross-domain inference."""
import argparse,json,pathlib,re,collections
from evidence_contracts import make_contract,validate_claims

class Qwen:
 def __init__(self,model='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.model=model
  self.pipe=pipeline('text-generation',model=model,device=-1,torch_dtype='auto')
  for key in ('temperature','top_p','top_k'):setattr(self.pipe.model.generation_config,key,None)
 def ask(self,system,user,tokens=250):
  output=self.pipe([{'role':'system','content':system},{'role':'user','content':user}],max_new_tokens=tokens,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(output[-1].get('content','') if isinstance(output,list) else output)
 def feedback(self,contract):
  return self.ask('You are an instructional coach. Write only 3 to 5 student-facing sentences, plain text, no JSON. Preserve verified strengths, explain the target gap, and suggest one practice step. Do not invent facts.',json.dumps(contract,ensure_ascii=False)[:5500],260)
 def claims(self,contract,feedback,previous=None):
  facts=[{'id':f['id'],'status':f['status'],'claim':f['claim']} for f in contract['facts']]
  example={'claims':[{'fact_id':'strength','assertion':'demonstrated','text':'The calculation is shown.'},{'fact_id':'gap','assertion':'missing','text':'The explanation is not demonstrated.'}]}
  instructions='Extract only claims supported by the evidence contract. Return JSON with exactly one top-level key "claims" containing a list. Each claim has fact_id, assertion, text. assertion MUST be one of demonstrated, missing, uncertain (lowercase). Never use the fact description as the assertion. Example shape: '+json.dumps(example)+'. Facts: '+json.dumps(facts)+' Feedback: '+feedback[:2400]
  if previous:instructions+=' Previous extraction failed: '+json.dumps(previous)[:500]+' Correct only formatting and evidence links.'
  return self.ask('Return exactly one JSON object. No markdown or explanatory prose.',instructions,250)

def extract_object(raw):
 decoder=json.JSONDecoder()
 for pos,ch in enumerate(raw):
  if ch=='{':
   try:
    obj,_=decoder.raw_decode(raw[pos:])
    if isinstance(obj,dict):return obj
   except ValueError:pass
 raise ValueError('No JSON object found')

def normalize_claims(raw):
 obj=extract_object(raw)
 if isinstance(obj.get('claims'),dict):obj['claims']=[obj['claims']]
 if not isinstance(obj.get('claims'),list):raise ValueError('claims must be a list')
 cleaned=[]
 for c in obj['claims']:
  if not isinstance(c,dict):raise ValueError('claim must be an object')
  assertion=c.get('assertion')
  if isinstance(assertion,str):assertion=assertion.strip().lower()
  # No semantic guessing: descriptive assertion values remain invalid.
  cleaned.append({'fact_id':c.get('fact_id'),'assertion':assertion,'text':c.get('text')})
 return cleaned

def evaluate(contract,raw):
 try:
  claims=normalize_claims(raw)
  verdict=validate_claims(contract,claims)
  return {'passed':verdict['passed'],'issues':verdict['issues'],'claims':claims}
 except (ValueError,TypeError,KeyError) as exc:return {'passed':False,'issues':[str(exc)],'claims':None}

def run(cases,model):
 results=[]
 for case in cases:
  contract=make_contract(case)
  row={'case_id':case['case_id'],'domain':case['domain'],'contract':contract,'synthetic':True,'instructor_review_required':True,'instructor_decision':'pending','feedback':{},'extraction_attempts':[],'status':'review_required'}
  try:
   prose=model.feedback(contract)
   row['feedback']={'raw':prose,'valid_text':isinstance(prose,str) and len(prose.split())>=15}
   if not row['feedback']['valid_text']:
    row['status']='feedback_generation_failed';results.append(row);continue
   previous=None
   for attempt in range(2):
    raw=model.claims(contract,prose,previous)
    verdict=evaluate(contract,raw)
    row['extraction_attempts'].append({'attempt':attempt+1,'raw':raw[:5000],'validation':verdict})
    if verdict['passed']:
     row['status']='structured_claims_valid_pending_instructor_review';break
    previous=verdict['issues']
   else:row['status']='claim_extraction_failed_pending_instructor_review'
  except Exception as exc:
   row['status']='model_error_pending_instructor_review';row['error_type']=type(exc).__name__
  results.append(row)
 return results

def summary(rows):
 return {'synthetic':True,'cases':len(rows),'feedback_generated':sum(x['feedback'].get('valid_text',False) for x in rows),'structured_claims_valid':sum(x['status']=='structured_claims_valid_pending_instructor_review' for x in rows),'claim_extraction_failures':sum(x['status']=='claim_extraction_failed_pending_instructor_review' for x in rows),'instructor_approvals':0,'domains':dict(collections.Counter(x['domain'] for x in rows)),'warning':'Structured validation does not prove prose accuracy or student learning.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--cases',default='data/nine_case_pilot.json');p.add_argument('--out',default='v42_output');args=p.parse_args()
 rows=run(json.loads(pathlib.Path(args.cases).read_text()),Qwen());out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
 (out/'records.json').write_text(json.dumps(rows,indent=2));(out/'summary.json').write_text(json.dumps(summary(rows),indent=2));print(json.dumps(summary(rows),indent=2))
if __name__=='__main__':main()
