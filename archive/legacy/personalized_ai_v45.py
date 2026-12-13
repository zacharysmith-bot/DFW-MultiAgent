"""V4.5 synthetic personalized AI pilot. Safe delivery remains approved content unless independently certified."""
import argparse,json,pathlib,re
from collections import Counter
from ai_autonomy_v44 import AutonomousAIController,LocalQwen,CONCEPTS,APPROVED,THIRD

class PersonalizedQwen(LocalQwen):
 def generate_personalized(self,competency,principle,context,attempt,issues=None):
  messages=[{'role':'system','content':'You are a formative learning coach. Write 3-5 sentences, no JSON. Preserve the verified principle exactly. Address the student\'s specific latest error, vary the teaching strategy, and give one concrete next practice action. No grades or claims of mastery. If asked to correct errors, remove them.'},{'role':'user','content':json.dumps({'competency':competency,'verified_principle':principle,'student_context':context,'strategy':['conceptual explanation','numerical or concrete worked example','transfer and misconception contrast'][min(attempt,2)],'previous_issues':issues or []})[:6000]}]
  raw=self.pipe(messages,max_new_tokens=260,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(raw[-1].get('content','') if isinstance(raw,list) else raw)

class PersonalizedController(AutonomousAIController):
 def __init__(self,model=None):super().__init__(model);self.context=None
 def instruction(self,competency,events):
  context=self.context or {}
  if self.model:
   issues=[]
   for retry in range(self.max_repairs+1):
    try:
     candidate=self.model.generate_personalized(competency,CONCEPTS[competency]['principle'],context,context['attempt']-1,issues)
     verdict=self.validate_instruction(competency,candidate)
     # The independent concept-certification gate is not implemented. Fail closed.
     events.append({'event':'personalized_ai_candidate','attempt':context['attempt'],'repair_attempt':retry,'strategy':context['strategy'],'context':context,'raw':candidate[:3000],'pattern_validation':verdict,'subject_matter_certified':False,'delivered':False})
     if verdict['passed']:break
     issues=[verdict['reason']]
    except Exception as exc:events.append({'event':'personalized_ai_error','error_type':type(exc).__name__,'attempt':context['attempt']})
  events.append({'event':'approved_instruction_delivered','source':'concept_bank','autonomous':True})
  return APPROVED[competency]['explanation']
 def run_student(self,student):
  key=student['competency'];questions=CONCEPTS[key]['question'];CONCEPTS[key]['question']=questions+[THIRD[key]]
  try:
   events=[{'event':'documented_gap','competency':key,'evidence':student['observed_gap']}];attempts=[];status='awaiting_student_response'
   answers=student.get('synthetic_responses',[])
   for i in range(self.max_attempts):
    self.context={'student_id':student['student_id'],'observed_gap':student['observed_gap'],'latest_answer':answers[i-1] if i else None,'previous_attempts':attempts.copy(),'attempt':i+1,'strategy':['conceptual explanation','worked example','transfer and misconception contrast'][i]}
    self.instruction(key,events)
    q=CONCEPTS[key]['question'][i];events.append({'event':'transfer_question','attempt':i+1,'question':q})
    if i>=len(answers):break
    passed=self.evaluate(key,answers[i]);attempts.append({'attempt':i+1,'question':q,'answer':answers[i],'provisional_evidence_detected':passed});events.append({'event':'provisional_reassessment','attempt':i+1,'passed':passed})
    if passed:status='provisional_competency_evidence';break
   else:status='exception_repeated_attempts';events.append({'event':'instructor_exception','reason':'maximum_attempts_reached'})
   return {'student_id':student['student_id'],'competency':key,'status':status,'attempts':attempts,'events':events,'synthetic':True,'official_grade':None,'instructor_oversight':True,'ai_delivery_policy':'approved_only_pending_independent_content_certification'}
  finally:self.context=None;CONCEPTS[key]['question']=questions

def run(students,model=None):
 c=PersonalizedController(model);records=[c.run_student(x) for x in students]
 return {'summary':{'synthetic':True,'students':len(records),'statuses':dict(Counter(r['status'] for r in records)),'ai_candidates':sum(e['event']=='personalized_ai_candidate' for r in records for e in r['events']),'ai_candidates_delivered':0,'routine_instructor_approvals':0,'warning':'Model candidates are not independently certified or delivered. Synthetic responses do not establish learning gains.'},'records':records}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',default='data/autonomous_students.json');p.add_argument('--out',default='v45_output');p.add_argument('--ai',action='store_true');a=p.parse_args()
 result=run(json.loads(pathlib.Path(a.input).read_text()),PersonalizedQwen() if a.ai else None);out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
 (out/'personalized_records.json').write_text(json.dumps(result,indent=2));(out/'summary.json').write_text(json.dumps(result['summary'],indent=2));print(json.dumps(result['summary'],indent=2))
