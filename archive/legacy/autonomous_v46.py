"""Standalone V4.6 pilot: Qwen candidate -> independent concept gate -> bounded repair -> safe delivery.
Only approved templates can be delivered automatically. Novel model prose remains in audit records.
"""
import argparse,json,pathlib
from concept_verifier_v46 import PRINCIPLES,verify

class Qwen:
 def __init__(self,model='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.pipe=pipeline('text-generation',model=model,device=-1,torch_dtype='auto')
  for key in ('temperature','top_p','top_k'):setattr(self.pipe.model.generation_config,key,None)
 def generate(self,competency,student,attempt,issues):
  prompt={'principle':PRINCIPLES[competency]['correct'],'student_gap':student['observed_gap'],'previous_answer':student.get('previous_answer'),'attempt':attempt,'previous_issues':issues}
  raw=self.pipe([{'role':'system','content':'Write 3-5 sentences of accurate, student-facing instructional explanation. No JSON, no grading. Never reverse the supplied principle. Give one practice action.'},{'role':'user','content':json.dumps(prompt)}],max_new_tokens=220,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(raw[-1].get('content','') if isinstance(raw,list) else raw)

def run_case(student,model=None,max_repairs=2):
 key=student['competency'];events=[];issues=[]
 if model:
  for attempt in range(max_repairs+1):
   try:
    text=model.generate(key,student,attempt,issues)
    verdict=verify(key,text)
    events.append({'stage':'ai_candidate','attempt':attempt+1,'raw':text[:3000],'verification':verdict,'delivered':False})
    if verdict['status']=='limited_pattern_pass':break
    issues=[verdict['status']]+verdict['reasons']
   except Exception as exc:events.append({'stage':'model_error','error_type':type(exc).__name__});issues=['model_error']
 # Autonomous delivery is restricted to authored, bounded instruction. No per-step instructor approval.
 approved=PRINCIPLES[key]['correct']+' '+PRINCIPLES[key]['example']+' Practice: Explain the principle in a different scenario.'
 events.append({'stage':'instruction_delivered','source':'approved_concept_bank','text':approved})
 return {'student_id':student['student_id'],'competency':key,'events':events,'status':'instruction_delivered_awaiting_reassessment','synthetic':True,'instructor_approval_steps':0,'instructor_oversight':True}

def run(students,model=None):
 records=[run_case(s,model) for s in students]
 return {'summary':{'synthetic':True,'students':len(records),'ai_candidates':sum(e['stage']=='ai_candidate' for r in records for e in r['events']),'ai_prose_delivered':0,'approved_instructions_delivered':len(records),'instructor_approval_steps':0,'warning':'Limited pattern verification is not independent certification of all prose claims.'},'records':records}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',default='data/v46_cases.json');p.add_argument('--out',default='v46_output');p.add_argument('--ai',action='store_true');a=p.parse_args()
 result=run(json.loads(pathlib.Path(a.input).read_text()),Qwen() if a.ai else None);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
 (out/'records.json').write_text(json.dumps(result,indent=2));(out/'summary.json').write_text(json.dumps(result['summary'],indent=2));print(json.dumps(result['summary'],indent=2))
