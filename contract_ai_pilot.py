"""Nine-case cross-domain Qwen pilot, isolated from production workflows."""
import argparse,json,pathlib,re,datetime,collections
from evidence_contracts import make_contract,validate_claims
ROOT=pathlib.Path(__file__).resolve().parent

class Qwen:
 def __init__(self,model='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.model=model
  self.pipe=pipeline('text-generation',model=model,device=-1,torch_dtype='auto')
  self.pipe.model.generation_config.temperature=None
  self.pipe.model.generation_config.top_p=None
  self.pipe.model.generation_config.top_k=None
 def generate(self,contract,prior=None):
  facts=[{'id':f['id'],'status':f['status'],'claim':f['claim'],'evidence':f['evidence']} for f in contract['facts']]
  instructions='Write short student-facing instructional feedback and cite every factual claim with a fact_id. Do not invent facts. Use exactly the JSON keys feedback and claims. claims must be a list of objects with fact_id, assertion (demonstrated/missing/uncertain), and text. Each claim must cite a supplied fact_id.'
  if prior:instructions+=' REPAIR: Previous output was rejected. Correct the specific violations without adding requirements: '+json.dumps(prior)[:1800]
  messages=[{'role':'system','content':'You are a careful instructional feedback assistant. Return one valid JSON object only. No markdown.'},{'role':'user','content':instructions+'\nEvidence contract: '+json.dumps(contract,ensure_ascii=False)[:6500]}]
  raw=self.pipe(messages,max_new_tokens=360,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  if isinstance(raw,list):raw=raw[-1].get('content','')
  return str(raw)

def parse(raw):
 decoder=json.JSONDecoder()
 for pos,char in enumerate(raw):
  if char=='{':
   try:
    obj,_=decoder.raw_decode(raw[pos:])
    if isinstance(obj,dict):return obj
   except ValueError:pass
 raise ValueError('No valid JSON object')

def review(contract,raw):
 try:
  obj=parse(raw)
  if not isinstance(obj.get('feedback'),str) or len(obj['feedback'].split())<15:raise ValueError('Missing substantive feedback')
  if not isinstance(obj.get('claims'),list) or not obj['claims']:raise ValueError('Missing structured claims')
  check=validate_claims(contract,obj['claims'])
  return {'passed':check['passed'],'issues':check['issues'],'parsed':obj}
 except (ValueError,TypeError,KeyError) as exc:
  return {'passed':False,'issues':[str(exc)],'parsed':None}

def run(cases,model):
 results=[]
 for case in cases:
  contract=make_contract(case)
  record={'case_id':case['case_id'],'domain':case['domain'],'contract':contract,'synthetic':True,'instructor_review_required':True,'instructor_decision':'pending'}
  try:
   raw=model.generate(contract);initial=review(contract,raw)
   record['original']={'raw':raw[:5000],'validation':initial}
   if not initial['passed']:
    try:
     repaired=model.generate(contract,{'issues':initial['issues'],'previous_feedback':initial['parsed']['feedback'] if initial['parsed'] else raw[:800]})
     check=review(contract,repaired)
     record['repair']={'raw':repaired[:5000],'validation':check,'status':'proposed_for_instructor_review' if check['passed'] else 'rejected'}
    except Exception as exc:record['repair']={'status':'error','error_type':type(exc).__name__}
  except Exception as exc:record['original']={'raw':'','validation':{'passed':False,'issues':[type(exc).__name__]}}
  results.append(record)
 return results

def summarize(records):
 return {'synthetic':True,'cases':len(records),'initial_valid':sum(r['original']['validation']['passed'] for r in records),'repairs_attempted':sum('repair' in r for r in records),'repairs_passing_structured_checks':sum(r.get('repair',{}).get('validation',{}).get('passed',False) for r in records),'instructor_approvals':0,'domains':dict(collections.Counter(r['domain'] for r in records)),'warning':'Structured checks do not validate evidence extraction or instructional correctness.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--cases',default='data/nine_case_pilot.json');p.add_argument('--out',default='contract_ai_output');p.add_argument('--model',default='Qwen/Qwen2.5-1.5B-Instruct');args=p.parse_args()
 cases=json.loads(pathlib.Path(args.cases).read_text());results=run(cases,Qwen(args.model));out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
 (out/'ai_contract_records.json').write_text(json.dumps(results,indent=2));(out/'summary.json').write_text(json.dumps(summarize(results),indent=2));print(json.dumps(summarize(results),indent=2))
if __name__=='__main__':main()
