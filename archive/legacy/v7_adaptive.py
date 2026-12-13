"""DFW v7 adaptive validation. Synthetic-only, reproducible, no API keys.
Uses existing v5 audit and v6 deterministic practice evaluator; Qwen optional.
"""
import argparse,csv,json,pathlib,collections
from reassessment import evaluate, QUESTIONS
from dfw_agents.core import audit, COMPETENCIES
ROOT=pathlib.Path(__file__).resolve().parent
SECOND_QUESTIONS={
 'problem':{'question':'A community food pantry is building a volunteer scheduling tool. Identify a specific intended user, a measurable weekly time or capacity constraint, and connect them in one problem statement.', 'guide':'4: specific food-pantry user and measurable weekly capacity/time constraint connected to the problem; 2: only one element; 0: neither.', 'required_terms':'food pantry or volunteer coordinator; measurable weekly limit'},
 'communication':{'question':'A community center has a new attendance workbook called attendance.xlsx. Write instructions identifying the file, application, and first concrete action a new volunteer should take.', 'guide':'4: attendance.xlsx, spreadsheet application, and specific first action; 2: some but not all; 0: none.', 'required_terms':'attendance.xlsx, Excel, first action'},
 'ai_use':{'question':'You asked AI to propose a summary table for an event attendance report. Write a truthful log entry identifying the task and the specific way you checked or revised the AI output.', 'guide':'4: concrete AI task and independent check or revision; 2: task without verification; 0: no meaningful task.', 'required_terms':'summary table, human check of data or labels'}}
# Synthetic second answers; not generated from student learning and not proof of an intervention effect.
SECOND_ANSWERS={
 'S02':'Food pantry volunteer coordinators must fill 15 volunteer shifts each week.',
 'S03':'Food pantry volunteers need a better app.',
 'S05':'Food pantry coordinators must schedule 24 volunteer hours per week.',
 'S07':'Food pantry coordinators must schedule 18 volunteer shifts per week.',
 'S09':'Open attendance.xlsx in Excel. First select the Input sheet and enter the event date.',
 'S10':'Open attendance.xlsx in Excel. First select the Attendance tab and enter a date.',
 'S12':'Open attendance.xlsx.',
 'S14':'Open attendance.xlsx in Excel. First select the Input sheet and enter attendance.',
 'S16':'Asked AI to propose an attendance summary table; checked the totals against source data and corrected the column labels.',
 'S17':'Asked AI for a summary table of event attendance.',
 'S19':'Asked AI to suggest an event attendance summary table; compared the counts with the original data and revised incorrect labels.'}

def second_score(competency,answer):
 """Provisional evidence check for the *new* scenario, not reuse of first question's answer key."""
 import re
 text=' '.join(str(answer).lower().split())
 if competency=='problem':
  a=bool(re.search(r'\b(?:food pantry|pantry|volunteer coordinator|coordinators?|volunteers?|shift managers?)\b',text))
  b=bool(re.search(r'\b\d+\s*(?:shifts?|hours?|volunteers?|slots?)\b',text))
  c=bool(re.search(r'\b(?:must|need|needs|within|per week|each week|before|limited)\b',text))
  signals={'specific_user':a,'measurable_limit':b,'connected_statement':c};score=4 if all(signals.values()) else 2 if a or b else 0
 elif competency=='communication':
  a='attendance.xlsx' in text;b='excel' in text;c=bool(re.search(r'\b(?:first|select|click|enter|choose)\b',text)) and bool(re.search(r'\b(?:sheet|tab|date|cell|attendance|input)\b',text))
  signals={'file':a,'tool':b,'first_action':c};score=4 if all(signals.values()) else 2 if any(signals.values()) else 0
 else:
  a=bool(re.search(r'\b(?:asked|requested|prompted|used ai|ai suggested)\b',text)) and bool(re.search(r'\b(?:table|attendance|summary)\b',text))
  b=bool(re.search(r'\b(?:checked|verified|compared|tested|rejected|changed|corrected|revised)\b',text))
  c=bool(re.search(r'\b(?:source|data|totals?|counts?|labels?|spreadsheet|records?|figures?)\b',text))
  signals={'ai_task':a,'human_check':b,'verification_detail':c};score=4 if all(signals.values()) else 2 if a or b else 0
 return {'score':score,'signals':signals,'feedback':('All pilot checks detected.' if score==4 else 'Missing: '+', '.join(k for k,v in signals.items() if not v)), 'instructor_review_required':True}

def initial_audit(student,submission_root):
 folder=pathlib.Path(submission_root)/student
 if not folder.is_dir():return None
 files={n:(folder/n).read_text() if (folder/n).exists() else '' for n in ('spec.json','README.md','ai_log.jsonl')}
 return audit(files)

def run(rows,submission_root,model=None):
 records=[]
 for row in rows:
  sid=row['student_id'];proposed=row['competency'];initial=initial_audit(sid,submission_root)
  if initial is None:
   records.append({'student_id':sid,'status':'instructor_review_missing_initial_submission'});continue
  gaps=initial['gaps'];eligible=[k for k in COMPETENCIES if gaps[k]]
  if not eligible:
   records.append({'student_id':sid,'initial_audit':initial,'status':'no_initial_gap_no_intervention'});continue
  # Choose from observed deficiencies only. The supplied scenario is used only if eligible.
  selected=proposed if proposed in eligible else max(eligible,key=lambda k:(len(gaps[k]),-list(COMPETENCIES).index(k)))
  first=evaluate(selected,row['answer']) if selected==proposed else None
  record={'student_id':sid,'initial_audit':initial,'selected_competency':selected,'original_scenario_eligible':selected==proposed,'status':'awaiting_first_answer' if first is None else 'first_evaluated','first_question':QUESTIONS[selected]['question'],'first_answer':row['answer'] if first else None,'first_evaluation':first}
  if first is not None and first['score']<4:
   record['intervention']={'target':selected,'identified_missing_signals':[k for k,v in first['signals'].items() if not v], 'instruction':{'problem':'Specify the food pantry user, a weekly numeric capacity or time limit, and why it matters.','communication':'Name the exact workbook, the application, and the first reproducible action.','ai_use':'State the AI task and a concrete independent check against source data.'}[selected]}
   record['second_question']=SECOND_QUESTIONS[selected]['question']
   record['second_scoring_guide']=SECOND_QUESTIONS[selected]['guide']
   if sid in SECOND_ANSWERS:
    answer=SECOND_ANSWERS[sid];second=second_score(selected,answer)
    record['second_answer']=answer;record['second_evaluation']=second
    record['status']='provisional_evidence_met_review' if second['score']==4 else 'further_instruction_required'
   else:record['status']='awaiting_second_answer'
  elif first is not None:record['status']='provisional_evidence_met_review'
  if model and first is not None:
   target=record.get('second_evaluation',first)
   answer=record.get('second_answer',record['first_answer'])
   guide=record.get('second_scoring_guide',QUESTIONS[selected]['guide'])
   try:
    response=model.complete('independent_reassessment_evaluator',{'competency':selected,'scoring_guide':guide,'student_answer':answer,'task':'Score using exactly 0, 2 or 4, cite observable evidence and explain any missing requirement. Do not claim durable mastery.'},{'score':'integer 0, 2, or 4','evidence':'string','feedback':'string','uncertainty':'string'})
    score=response.get('score')
    if type(score) is not int or score not in (0,2,4):raise ValueError('Invalid AI score')
    record['ai_review']={'status':'completed','score':score,'feedback':response,'disagreement':score!=target['score'],'deterministic_score':target['score']}
    if score!=target['score']:record['status']='instructor_review_score_disagreement'
   except (ValueError,TypeError,KeyError,RuntimeError) as exc:
    record['ai_review']={'status':'failed','error_type':type(exc).__name__}
    record['status']='instructor_review_ai_failure'
  records.append(record)
 return records

def summary(records):
 eligible=[r for r in records if 'selected_competency' in r]
 first=[r for r in eligible if r.get('first_evaluation')]
 second=[r for r in eligible if r.get('second_evaluation')]
 return {'synthetic':True,'total_students':len(records),'routed_from_documented_gaps':len(eligible),'no_initial_gap':sum(r['status']=='no_initial_gap_no_intervention' for r in records),'first_attempts':len(first),'second_attempts':len(second),'synthetic_second_attempt_improvements':sum(r['second_evaluation']['score']>r['first_evaluation']['score'] for r in second),'provisional_evidence_met':sum(r['status']=='provisional_evidence_met_review' for r in records),'further_instruction':sum(r['status']=='further_instruction_required' for r in records),'ai_reviews_completed':sum(r.get('ai_review',{}).get('status')=='completed' for r in records),'ai_disagreements':sum(r.get('ai_review',{}).get('disagreement',False) for r in records),'interpretation':'Synthetic scenario-based workflow testing, not causal learning evidence.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--input',default='hypothetical_responses.csv');p.add_argument('--submissions',default='submissions');p.add_argument('--out',default='v7_output');p.add_argument('--ai-review',action='store_true');args=p.parse_args()
 with open(args.input,encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 model=None
 if args.ai_review:
  from dfw_agents.core import LocalModel
  model=LocalModel()
 records=run(rows,args.submissions,model);out=pathlib.Path(args.out);out.mkdir(parents=True,exist_ok=True)
 (out/'adaptive_records.json').write_text(json.dumps(records,indent=2))
 (out/'summary.json').write_text(json.dumps(summary(records),indent=2))
 with (out/'adaptive_records.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['student_id','competency','status','first_score','second_score','ai_score','ai_disagreement'])
  for r in records:w.writerow([r['student_id'],r.get('selected_competency',''),r['status'],(r.get('first_evaluation') or {}).get('score',''),(r.get('second_evaluation') or {}).get('score',''),r.get('ai_review',{}).get('score',''),r.get('ai_review',{}).get('disagreement','')])
 print(json.dumps(summary(records),indent=2))
if __name__=='__main__':main()
