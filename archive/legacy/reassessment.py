"""DFW v5 compatible independent reassessment evaluation for synthetic students.
No persistent SQLite session required. Runs locally or in GitHub Actions.
"""
import argparse,csv,json,pathlib,re
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parent
QUESTIONS={
 'problem':{'question':'A community clinic needs a new appointment scheduling tool. Identify a specific intended user, a measurable time, budget, or capacity constraint, and write one problem statement connecting them.', 'guide':'4: specific intended user plus measurable constraint linked in a coherent problem statement. 2: only one element or incomplete connection. 0: neither.','expected':'specific clinic user, numeric time, budget, or capacity constraint'},
 'communication':{'question':'You are documenting a library shift planner stored in shifts.xlsx. Write opening instructions that tell a new reader exactly which tool/file to open and what to do first.','guide':'4: file/tool and actionable first step. 2: only one. 0: neither.','expected':'shifts.xlsx, Excel, and first step'},
 'ai_use':{'question':'Suppose you used AI to suggest a chart for a club budget report. Write an honest AI-use log entry describing the specific request and how you checked, changed, kept, or rejected the suggestion.','guide':'4: specific task and concrete human check/decision. 2: task without verification. 0: neither.','expected':'task, prompt and concrete human check or decision'}}

def evaluate(competency,answer):
 """Transparent provisional 0/2/4 competency checks; instructor review required."""
 if competency not in QUESTIONS:raise ValueError('Unsupported competency')
 text=' '.join(str(answer).split());low=text.lower()
 if competency=='problem':
  audience=bool(re.search(r'\b(?:clinic|patient|receptionist|scheduler|nurse|doctor|caregiver|front.desk|staff|visitor)\b',low)) and bool(re.search(r'\b(?:patients?|staff|receptionists?|nurses?|caregivers?|visitors?|clinic assistants?|front.desk staff|schedulers?)\b',low))
  limit=bool(re.search(r'\$\s*\d+|\b\d+\s*(?:minutes?|hours?|days?|weeks?|appointments?|patients?|visits?|slots?|dollars?|per day|per week)\b',low))
  connected=bool(re.search(r'\b(?:must|need|needs|within|limited|before|per|only|so that|because|while)\b',low))
  signals={'specific_audience':audience,'measurable_constraint':limit,'connected_problem_statement':connected}
  score=4 if all(signals.values()) else 2 if audience or limit else 0
  missing=[k.replace('_',' ') for k,v in signals.items() if not v]
 elif competency=='communication':
  file=bool(re.search(r'\bshifts\.xlsx\b',low));tool=bool(re.search(r'\bexcel\b',low));first=bool(re.search(r'\b(?:first|select|click|enter|choose|navigate|open the|go to)\b',low)) and bool(re.search(r'\b(?:sheet|tab|date|cell|schedule|input|enter|select)\b',low))
  signals={'named_file':file,'named_tool':tool,'actionable_first_step':first};score=4 if all(signals.values()) else 2 if any(signals.values()) else 0
  missing=[k.replace('_',' ') for k,v in signals.items() if not v]
 else:
  task=bool(re.search(r'\b(?:asked|prompted|requested|used ai|ai suggested|ai proposed)\b',low)) and bool(re.search(r'\b(?:chart|graph|visual|budget)\b',low))
  check=bool(re.search(r'\b(?:checked|verified|compared|tested|rejected|changed|corrected|kept|reviewed)\b',low))
  detail=bool(re.search(r'\b(?:spreadsheet|totals?|source|data|labels?|numbers?|axis|values?|accuracy|calculations?|figures?)\b',low))
  signals={'specific_ai_task':task,'human_decision':check,'concrete_verification':detail};score=4 if all(signals.values()) else 2 if task or check else 0
  missing=[k.replace('_',' ') for k,v in signals.items() if not v]
 return {'competency':competency,'score':score,'signals':signals,'feedback':('Evidence meets all three pilot checks.' if score==4 else 'Revise to demonstrate: '+', '.join(missing)+'.'),'review_required':True,'warning':'Heuristic practice score, not an official grade or proof of mastery.'}

def run_batch(path):
 with open(path,encoding='utf-8-sig',newline='') as f:
  rows=list(csv.DictReader(f))
 results=[]
 for row in rows:
  if not all(k in row for k in ('student_id','competency','answer')):raise ValueError('CSV must have student_id, competency, answer')
  outcome=evaluate(row['competency'],row['answer'])
  results.append({'student_id':row['student_id'],'answer':row['answer'],**outcome})
 return results

def write_outputs(results,out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
 (out/'reassessment_results.json').write_text(json.dumps({'synthetic':True,'results':results},indent=2),encoding='utf-8')
 with (out/'reassessment_results.csv').open('w',encoding='utf-8',newline='') as f:
  writer=csv.writer(f);writer.writerow(['student_id','competency','score','feedback','review_required','answer'])
  for x in results:writer.writerow([x['student_id'],x['competency'],x['score'],x['feedback'],x['review_required'],x['answer']])
 summary={'students':len(results),'by_score':dict(Counter(str(x['score']) for x in results)),'by_competency':{k:{'attempts':sum(x['competency']==k for x in results),'at_4':sum(x['competency']==k and x['score']==4 for x in results)} for k in QUESTIONS},'interpretation':'Synthetic practice evidence only; no actual learning gains or mastery established.'}
 (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 return summary

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--batch');p.add_argument('--student');p.add_argument('--competency',choices=list(QUESTIONS));p.add_argument('--answer');p.add_argument('--out',default='reassessment_output');args=p.parse_args()
 if args.batch:results=run_batch(args.batch)
 else:
  if not(args.student and args.competency and args.answer):p.error('Provide --batch or --student --competency --answer')
  results=[{'student_id':args.student,'answer':args.answer,**evaluate(args.competency,args.answer)}]
 print(json.dumps(write_outputs(results,args.out),indent=2))
