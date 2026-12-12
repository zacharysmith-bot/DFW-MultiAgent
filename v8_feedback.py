"""DFW v8: evidence-grounded AI instructional feedback pilot, no API keys.
Uses synthetic cases. Optional local Qwen inference, with raw output diagnostics.
"""
import argparse,csv,json,pathlib,re,collections
ROOT=pathlib.Path(__file__).resolve().parent
CONTRACTS={
 'problem':{'target':'Specify a real user and a measurable constraint in one problem statement.','evidence':'A specific audience without a measurable time, budget, or capacity limit.','example':'A student club treasurer must track a $250 event budget before Friday.','practice':'A library wants a room-booking tool. Name the exact user, a numeric constraint, and connect them in one sentence.','terms':['audience','user','constraint','budget','time','limit','measurable']},
 'communication':{'target':'Give reproducible instructions naming the file or tool and the first action.','evidence':'The README says only "Open the file" and does not identify what to open or do first.','example':'Open shifts.xlsx in Excel. First select the Schedule sheet and enter a date.','practice':'Write two steps for opening a new volunteer scheduling workbook, naming the file, tool, and first action.','terms':['file','open','first','excel','tool','step','instruction']},
 'ai_use':{'target':'Describe a genuine AI task and what was checked, changed, rejected, or kept.','evidence':'The AI log identifies a task but does not document a human verification decision.','example':'Asked AI to suggest a chart; checked totals against the spreadsheet and corrected its labels.','practice':'Write an honest AI log entry for a chart recommendation, including the check you actually performed.','terms':['ai','checked','verified','changed','rejected','task','data']}}

def load_cases(path):
 with open(path,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 for row in rows:
  if row.get('competency') not in CONTRACTS:raise ValueError('Unsupported competency in dataset')
 return rows

def quality(feedback,competency):
 text=' '.join(str(feedback).split());low=text.lower();contract=CONTRACTS[competency]
 checks={'nonempty':len(text)>=80,'addresses_target':any(t in low for t in contract['terms']), 'actionable':bool(re.search(r'\b(?:try|write|identify|add|specify|check|compare|revise|name|include)\b',low)), 'not_rubric_commentary':not bool(re.search(r'\b(?:rubric design|grading criteria are|teacher should change the rubric)\b',low)), 'no_unfounded_mastery':not bool(re.search(r'\b(?:you have mastered|definitely understand|guaranteed to pass)\b',low))}
 return {'passed':all(checks.values()),'checks':checks,'reason':', '.join(k for k,v in checks.items() if not v)}

def approved_feedback(competency):
 c=CONTRACTS[competency]
 return f'The missing element is: {c["evidence"]} {c["target"]} For example: {c["example"]} Your next practice task: {c["practice"]}'

class QwenFeedback:
 def __init__(self,model_id='Qwen/Qwen2.5-1.5B-Instruct'):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.pipe=pipeline('text-generation',model=model_id,device=-1,torch_dtype='auto')
  self.pipe.model.generation_config.temperature=None
  self.pipe.model.generation_config.top_p=None
  self.pipe.model.generation_config.top_k=None
 def generate(self,case):
  c=CONTRACTS[case['competency']]
  messages=[{'role':'system','content':'You are a learning coach, not a grader. Write 3 to 5 sentences addressed directly to the student. Use the documented omission, explain the concept, and suggest one concrete revision or practice action. Do not discuss rubric design, assign a score, or claim mastery. Plain text only.'},{'role':'user','content':f'Competency: {case["competency"]}. Submitted excerpt: {case["submission_excerpt"]}. Verified missing element: {case["observed_gap"]}. Learning target: {c["target"]}. Example: {c["example"]}. Generate specific feedback for this student.'}]
  raw=self.pipe(messages,max_new_tokens=220,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
  return str(raw[-1].get('content','') if isinstance(raw,list) else raw)

def run(cases,model=None,limit=None):
 results=[]
 for case in cases[:limit] if limit else cases:
  key=case['competency'];fallback=approved_feedback(key)
  rec={'student_id':case['student_id'],'competency':key,'submitted_evidence':case['submission_excerpt'],'observed_gap':case['observed_gap'],'approved_instruction':fallback,'synthetic':True}
  if model is None:
   rec.update(mode='approved_instruction_only',ai_status='not_requested',feedback=fallback)
  else:
   try:
    raw=model.generate(case);check=quality(raw,key)
    rec.update(mode='ai_generated',ai_status='accepted' if check['passed'] else 'quality_rejected',raw_ai_feedback=raw[:4000],ai_quality=check,feedback=raw if check['passed'] else fallback)
   except Exception as exc:
    rec.update(mode='ai_generated',ai_status='error',error_type=type(exc).__name__,error_message=str(exc)[:300],feedback=fallback)
  rec['instructor_review_required']=True
  results.append(rec)
 return results

def summary(records):
 counts=collections.Counter(r['ai_status'] for r in records)
 return {'synthetic':True,'processed':len(records),'ai_status_counts':dict(counts),'competency_counts':dict(collections.Counter(r['competency'] for r in records)),'instructor_review_required':len(records),'interpretation':'Feedback-quality engineering test; no student learning effect measured.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',default='v8_cases.csv');p.add_argument('--out',default='v8_output');p.add_argument('--ai',action='store_true');p.add_argument('--limit',type=int,default=3);args=p.parse_args()
 cases=load_cases(args.input);model=QwenFeedback() if args.ai else None
 results=run(cases,model,args.limit if args.ai else None)
 out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
 (out/'feedback_records.json').write_text(json.dumps(results,indent=2))
 (out/'summary.json').write_text(json.dumps(summary(results),indent=2))
 with (out/'feedback_records.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['student_id','competency','ai_status','quality_passed','feedback'])
  for r in results:w.writerow([r['student_id'],r['competency'],r['ai_status'],r.get('ai_quality',{}).get('passed',''),r['feedback']])
 print(json.dumps(summary(results),indent=2))
if __name__=='__main__':main()
