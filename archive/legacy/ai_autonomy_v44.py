"""V4.4 AI candidate generation, bounded repair, safe autonomous fallback.
No existing repository module is overwritten. Synthetic formative simulation only.
"""
import argparse,json,pathlib,re
from collections import Counter
from autonomous_controller_v44 import Controller,CONCEPTS,APPROVED
ROOT=pathlib.Path(__file__).resolve().parent

THIRD={
 'dcf':'A project receives a positive $500 cash flow next year. Explain what happens to present value when the discount rate changes from 8% to 15%.',
 'externality':'A chemical plant creates pollution costs for nearby residents. Compare the market quantity and socially efficient quantity, and explain why they differ.',
 'var':'A portfolio has 99% one-day VaR of $3 million. Explain whether a $5 million loss remains possible and why.'}

class LocalQwen:
 def __init__(self,model='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.pipe=pipeline('text-generation',model=model,device=-1,torch_dtype='auto')
  for key in ('temperature','top_p','top_k'):setattr(self.pipe.model.generation_config,key,None)
 def generate(self,competency,principle,attempt,previous_issues=None):
  instructions=('You are a learning coach. Write 3-5 sentences of plain-text formative instruction. '
   'Explain the supplied principle accurately and give one concrete practice step. '
   'Never claim mastery or invent student work. Do not assign grades. '
   'Avoid these known errors: '+ '; '.join(CONCEPTS[competency]['forbidden']))
  if previous_issues:instructions+=' Previous validation problems: '+', '.join(previous_issues)+'. Correct them.'
  messages=[{'role':'system','content':instructions},{'role':'user','content':f'Competency: {competency}. Verified principle: {principle}. Instructional attempt: {attempt+1}.'}]
  raw=self.pipe(messages,max_new_tokens=220,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(raw[-1].get('content','') if isinstance(raw,list) else raw)

class AutonomousAIController(Controller):
 def __init__(self,model=None,max_attempts=3,max_repairs=2):
  super().__init__(None,max_attempts,max_repairs);self.model=model
 def instruction(self,competency,events):
  if self.model:
   issues=[]
   for retry in range(self.max_repairs+1):
    try:
     candidate=self.model.generate(competency,CONCEPTS[competency]['principle'],retry,issues)
     verdict=self.validate_instruction(competency,candidate)
     # Additional conservative check: absence of contradiction does not prove correctness.
     events.append({'event':'ai_candidate','repair_attempt':retry,'raw':candidate[:2500],'validation':verdict})
     if verdict['passed']:
      events.append({'event':'ai_candidate_held_for_oversight','reason':'limited pattern checks cannot certify instructional correctness'})
      break
     issues=[verdict['reason']]
    except Exception as exc:
     events.append({'event':'ai_error','repair_attempt':retry,'error_type':type(exc).__name__})
  events.append({'event':'approved_instruction_delivered','source':'concept_bank','autonomous':True})
  return APPROVED[competency]['explanation']
 def run_student(self,student):
  # Preserve V4.3 control flow but ensure three different transfer questions.
  key=student['competency'];original=CONCEPTS[key]['question']
  CONCEPTS[key]['question']=original+[THIRD[key]]
  try:
   result=super().run_student(student)
  finally:CONCEPTS[key]['question']=original
  result['ai_instruction_mode']='generated_and_audited_with_approved_delivery' if self.model else 'approved_only'
  return result

def run(students,model=None):
 c=AutonomousAIController(model)
 records=[c.run_student(x) for x in students]
 return {'summary':{'synthetic':True,'students':len(records),'status_counts':dict(Counter(r['status'] for r in records)),'ai_candidates':sum(e['event']=='ai_candidate' for r in records for e in r['events']),'instructor_approval_steps':0,'note':'Autonomous synthetic formative controller. Generated AI candidates are audited, not automatically delivered.'},'records':records}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',default='data/autonomous_students.json');p.add_argument('--out',default='v44_output');p.add_argument('--ai',action='store_true');a=p.parse_args()
 data=json.loads(pathlib.Path(a.input).read_text());result=run(data,LocalQwen() if a.ai else None)
 out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
 (out/'autonomous_ai_records.json').write_text(json.dumps(result,indent=2))
 (out/'summary.json').write_text(json.dumps(result['summary'],indent=2))
 print(json.dumps(result['summary'],indent=2))
