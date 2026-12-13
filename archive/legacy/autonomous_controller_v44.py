"""Autonomous formative learning controller; synthetic pilot, no external API.
Approved concept content is the safe baseline; optional AI output is never authoritative.
"""
import argparse, json, pathlib, re, uuid
from collections import Counter

CONCEPTS = {
 'dcf': {'principle':'For positive future cash flows, a higher discount rate lowers present value, all else equal.', 'forbidden':[r'higher discount rate (?:increases|raises) (?:the )?present value',r'present value increases as (?:the )?discount rate rises'], 'question':['For a positive $100 cash flow in one year, which discount rate produces the lower present value: 5% or 10%? Explain.','A positive $200 cash flow arrives in two years. Does its present value rise or fall when the discount rate rises from 6% to 12%? Explain.'], 'required':[r'(?:10%|higher|12%)',r'(?:lower|decrease|fall|smaller)']},
 'externality': {'principle':'With a negative production externality, unregulated market quantity generally exceeds socially efficient quantity.', 'forbidden':[r'efficient quantity (?:is |will be )?(?:higher|greater) than (?:the )?market',r'market (?:quantity|output) (?:is |will be )?(?:lower|less) than (?:the )?efficient'], 'question':['With pollution from production, is unregulated market output generally above or below socially efficient output? Why?','A factory imposes external pollution costs. Should efficient output generally be higher or lower than unregulated output? Explain.'], 'required':[r'(?:market|unregulated)',r'(?:higher|above|greater|overproduces|lower|below)']},
 'var': {'principle':'99% one-day VaR is a loss threshold at a specified confidence and horizon, not a maximum possible loss.', 'forbidden':[r'var (?:is|sets|establishes) (?:the )?maximum (?:possible )?loss',r'cannot lose more than (?:the )?var'], 'question':['Does a 99% one-day VaR of $1 million mean losses cannot exceed $1 million? Explain.','A bank reports 99% daily VaR of $2 million. Can losses exceed that figure? Explain.'], 'required':[r'(?:can|could|may|possible)',r'(?:exceed|greater|more|beyond|tail)']}
}
APPROVED = {k:{'explanation':v['principle']+' Review the original error, then explain the relationship in your own words using the new scenario.','source':'instructor-authored concept bank'} for k,v in CONCEPTS.items()}

class Controller:
 def __init__(self, generator=None, max_attempts=3, max_repairs=2):
  self.generator=generator;self.max_attempts=max_attempts;self.max_repairs=max_repairs
 def validate_instruction(self, competency, text):
  if not isinstance(text,str) or len(text.split())<10:return {'passed':False,'reason':'too_short'}
  for pattern in CONCEPTS[competency]['forbidden']:
   if re.search(pattern,text,re.I):return {'passed':False,'reason':'known_conceptual_contradiction'}
  # Passing patterns is only a limited check; never call this independently validated.
  return {'passed':True,'reason':'no_known_contradiction_detected'}
 def instruction(self,competency,events):
  candidate=None
  if self.generator:
   for attempt in range(self.max_repairs+1):
    try:
     candidate=self.generator(competency,CONCEPTS[competency]['principle'],attempt)
     verdict=self.validate_instruction(competency,candidate)
     events.append({'event':'ai_instruction_check','attempt':attempt+1,'validation':verdict,'raw':str(candidate)[:2000]})
     if verdict['passed']:
      # In synthetic pilot, generated text is recorded but not delivered as verified content.
      events.append({'event':'ai_candidate_held','reason':'pattern gate cannot certify subject-matter accuracy'})
      break
    except Exception as exc:events.append({'event':'ai_failure','error_type':type(exc).__name__})
  events.append({'event':'approved_instruction_delivered','source':'concept_bank'})
  return APPROVED[competency]['explanation']
 def evaluate(self,competency,answer):
  text=str(answer).lower()
  if competency=='dcf':return ('discount rate' in text or 'rate' in text) and bool(re.search(r'(?:lower|decrease|fall|smaller|less)',text)) and not bool(re.search(r'(?:increases|higher present value)',text))
  if competency=='externality':return bool(re.search(r'(?:market|unregulated)',text)) and bool(re.search(r'(?:higher|above|greater|overproduces)',text)) and not bool(re.search(r'efficient (?:output|quantity) (?:is )?(?:higher|greater)',text))
  return bool(re.search(r'(?:can|could|may|possible)',text)) and bool(re.search(r'(?:exceed|greater|more|beyond|tail)',text)) and not bool(re.search(r'cannot exceed|maximum possible loss',text))
 def run_student(self,student):
  competency=student['competency'];sid=student['student_id']
  if competency not in CONCEPTS:raise ValueError('Unsupported competency')
  events=[{'event':'documented_gap','competency':competency,'evidence':student['observed_gap']}]
  responses=student.get('synthetic_responses',[]);status='needs_response';attempts=[]
  for i in range(self.max_attempts):
   self.instruction(competency,events)
   question=CONCEPTS[competency]['question'][i%len(CONCEPTS[competency]['question'])]
   events.append({'event':'transfer_question','attempt':i+1,'question':question})
   if i>=len(responses):status='awaiting_student_response';break
   answer=responses[i];passed=self.evaluate(competency,answer)
   attempts.append({'attempt':i+1,'question':question,'answer':answer,'provisional_evidence_detected':passed})
   events.append({'event':'provisional_reassessment','attempt':i+1,'passed':passed})
   if passed:status='provisional_competency_evidence';break
  else:status='exception_repeated_attempts'
  if status=='exception_repeated_attempts':events.append({'event':'instructor_exception','reason':'maximum_attempts_reached'})
  return {'student_id':sid,'competency':competency,'status':status,'attempts':attempts,'events':events,'synthetic':True,'official_grade':None,'instructor_oversight':True}

def run_cohort(students,generator=None):
 c=Controller(generator);records=[c.run_student(s) for s in students]
 return {'summary':{'synthetic':True,'students':len(records),'status_counts':dict(Counter(r['status'] for r in records)),'instructor_approval_steps':0,'note':'Synthetic formative practice. Heuristic checks are not validated mastery or official grades.'},'records':records}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',default='data/autonomous_students.json');p.add_argument('--out',default='autonomous_output');args=p.parse_args()
 result=run_cohort(json.loads(pathlib.Path(args.input).read_text()))
 out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
 (out/'autonomous_records.json').write_text(json.dumps(result,indent=2))
 (out/'summary.json').write_text(json.dumps(result['summary'],indent=2))
 print(json.dumps(result['summary'],indent=2))
