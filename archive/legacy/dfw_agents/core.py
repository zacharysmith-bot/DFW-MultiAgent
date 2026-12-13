"""DFW v5: evidence-first agentic intervention with competency contracts."""
import json,os,pathlib,re,sqlite3,time,uuid
ROOT=pathlib.Path(__file__).resolve().parents[1]
COMPETENCIES={
 'problem':'Write a problem statement identifying a specific audience and measurable constraint.',
 'communication':'Write reproducible README opening instructions naming a file/tool and first action.',
 'ai_use':'Document authentic AI tasks and what was kept, changed, rejected, or checked.'}
CONTRACTS={
 'problem':{'concept':'Specific audience plus measurable time, budget, count, or distance constraint, linked in one project problem statement.', 'example':'A campus food pantry coordinator must schedule 12 volunteer shifts before Friday.', 'practice':'A library wants a new reservation tool. Name a specific user and a numeric operating constraint, then combine them in one problem statement.', 'transfer':'A community clinic needs a new appointment scheduling tool. Identify a specific intended user, a measurable time, budget, or capacity constraint, and write one problem statement connecting them.', 'guide':'4: specific user, numeric or otherwise concrete measurable constraint, and coherent connection; 2: only user or constraint, or weak connection; 0: neither.', 'expected':'A specific clinic-related user plus a measurable limit such as 20 appointments per day.'},
 'communication':{'concept':'A new reader needs the exact file or tool and an actionable first step, plus meaningful documentation.', 'example':'Open tracker.xlsx in Excel. First select Inputs and enter the weekly budget.', 'practice':'Write two steps for opening a new volunteer scheduler so a classmate can reproduce them.', 'transfer':'You are documenting a library shift planner stored in shifts.xlsx. Write opening instructions that tell a new reader exactly which tool/file to open and what to do first.', 'guide':'4: names shifts.xlsx and Excel or equivalent tool, plus actionable first step; 2: file/tool or action only; 0: vague or missing.', 'expected':'Open shifts.xlsx in Excel; first select the Schedule sheet and enter the shift date.'},
 'ai_use':{'concept':'An AI-use entry should identify a genuine distinct task and explain a human check, change, rejection, or acceptance decision.', 'example':'Asked AI to suggest opening instructions; tested the steps, fixed the filename, and kept the corrected version.', 'practice':'Write a truthful log entry for a different AI-assisted project task, including what you verified.', 'transfer':'Suppose you used AI to suggest a chart for a club budget report. Write an honest AI-use log entry describing the specific request and how you checked, changed, kept, or rejected the suggestion.', 'guide':'4: specific task and concrete human verification/decision; 2: specific task without meaningful check; 0: placeholder or no task.', 'expected':'Task, prompt summary, and a truthful concrete verification or decision.'}}

class LocalModel:
 def __init__(self,model_id=None):
  from transformers import pipeline
  import torch
  torch.set_num_threads(4)
  self.pipe=pipeline('text-generation',model=model_id or os.getenv('DFW_LOCAL_MODEL','Qwen/Qwen2.5-1.5B-Instruct'),device=-1,torch_dtype='auto')
  self.pipe.model.generation_config.temperature=None
  self.pipe.model.generation_config.top_p=None
  self.pipe.model.generation_config.top_k=None
 def complete(self,role,payload,fields):
  shape={k:('' if v=='string' else [] if v=='list' else {}) for k,v in fields.items()}
  messages=[{'role':'system','content':'You are a specialized instructional agent. Use only the provided evidence and competency contract. Return exactly one JSON object with every requested field and nonempty values. Do not discuss rubric design, invent evidence, or claim confirmed misconceptions.'},{'role':'user','content':f'Role: {role}\nRequired JSON shape: {json.dumps(shape)}\nInput: {json.dumps(payload)[:9000]}\nReturn short substantive JSON.'}]
  for attempt in range(3):
   raw=self.pipe(messages,max_new_tokens=420,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
   if isinstance(raw,list):raw=raw[-1].get('content','')
   obj=None;decoder=json.JSONDecoder()
   for pos,ch in enumerate(str(raw)):
    if ch=='{':
     try:obj,_=decoder.raw_decode(str(raw)[pos:]);break
     except ValueError:pass
   if isinstance(obj,dict) and all(k in obj and obj[k] is not None and (not isinstance(obj[k],str) or obj[k].strip()) for k in fields):return obj
   messages.extend([{'role':'assistant','content':str(raw)[:1000]},{'role':'user','content':'Repair the invalid output. All required keys must be present with nonempty values: '+json.dumps(shape)}])
  raise ValueError(role+' failed JSON output after three attempts')

class Store:
 def __init__(self,path):
  self.conn=sqlite3.connect(str(path));self.conn.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, student TEXT, session TEXT, stage TEXT, payload TEXT, created REAL)');self.conn.commit()
 def close(self):
  self.conn.close()
 def add(self,student,session,stage,payload):
  self.conn.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',(str(uuid.uuid4()),student,session,stage,json.dumps(payload),time.time()));self.conn.commit()
 def events(self,student=None,session=None):
  q='SELECT student,session,stage,payload FROM events WHERE 1=1';args=[]
  if student:q+=' AND student=?';args.append(student)
  if session:q+=' AND session=?';args.append(session)
  return [dict(student=x[0],session=x[1],stage=x[2],payload=json.loads(x[3])) for x in self.conn.execute(q+' ORDER BY created,rowid',args)]

def audit(files):
 try:spec=json.loads(files.get('spec.json','{}'))
 except (ValueError,TypeError):spec={}
 readme=files.get('README.md','');sections={}
 for h in ['Purpose','How to open or run','Data','Claims','AI use','Limits']:
  m=re.search(r'^##\s+'+re.escape(h)+r'\s*$',readme,re.M|re.I)
  if not m:sections[h]='';continue
  nxt=re.search(r'^##\s+',readme[m.end():],re.M)
  sections[h]=readme[m.end():m.end()+nxt.start() if nxt else len(readme)].strip()
 entries=[]
 for line in files.get('ai_log.jsonl','').splitlines():
  if line.strip():
   try:
    entry=json.loads(line)
    if isinstance(entry,dict):entries.append(entry)
   except ValueError:pass
 audience=str(spec.get('audience',''));problem=str(spec.get('problem',''));how=sections['How to open or run']
 specific=bool(audience.strip()) and audience.strip().lower() not in ('people','everyone','students','small businesses')
 measurable=bool(re.search(r'\$\s*\d+|\b\d+\s*(?:hours?|days?|weeks?|months?|minutes?|miles?|appointments?|slots?|dollars?|%|applications?)\b',problem,re.I))
 actionable=bool(re.search(r'\b(?:index\.html|\.xlsx|\.py|browser|excel|python|streamlit)\b',how,re.I)) and bool(re.search(r'\b(?:first|then|select|enter|click|choose|run)\b',how,re.I))
 distinct=len({str(x.get('task','')).strip().lower() for x in entries if x.get('task')})
 verified=sum(bool(re.search(r'\b(?:checked|tested|changed|rejected|corrected|compared|verified|kept|revised)\b',str(x.get('decision','')),re.I)) for x in entries)
 gaps={'problem':([] if specific else ['audience too broad'])+([] if measurable else ['no measurable constraint']), 'communication':([] if all(v and v.lower() not in ('tbd','see spec') for v in sections.values()) else ['missing or thin README section'])+([] if actionable else ['opening instructions lack file/tool and first action']), 'ai_use':([] if len(entries)>=3 and distinct>=3 else ['insufficient distinct AI-use entries'])+([] if verified>=2 else ['human checking/changing/rejection not documented'])}
 return {'evidence':{'problem':{'audience':audience,'statement':problem,'specific':specific,'measurable':measurable},'communication':{'opening':how,'sections':sections,'actionable':actionable},'ai_use':{'entries':len(entries),'distinct':distinct,'verified':verified}},'gaps':gaps}

class Workflow:
 def __init__(self,model,store):self.model,self.store=model,store
 def call(self,student,session,role,payload,fields):
  out=self.model.complete(role,payload,fields);self.store.add(student,session,role,out);return out
 def start(self,student,submission):
  session=str(uuid.uuid4());self.store.add(student,session,'submission',submission)
  findings=audit(submission);self.store.add(student,session,'deterministic_assessment',findings)
  result={'student':student,'session':session,'evidence_audit':findings}
  eligible=[k for k in COMPETENCIES if findings['gaps'][k]]
  if not eligible:return dict(result,status='instructor_review_no_observed_gap')
  priority=max(eligible,key=lambda k:(len(findings['gaps'][k]),-list(COMPETENCIES).index(k)))
  contract=CONTRACTS[priority]
  # Deterministic contracts establish the actual learning objective; model personalizes within it.
  try:
   diagnosis=self.call(student,session,'diagnostic_agent',{'competency':priority,'student_evidence':findings['evidence'][priority],'observed_gaps':findings['gaps'][priority],'learning_target':contract['concept'],'task':'State observable omission, plausible reason and meaningful uncertainty. Never merely repeat the gap as the hypothesis.'},{'observed_gap':'string','hypothesis':'string','uncertainty':'string'})
   if not isinstance(diagnosis['uncertainty'],str) or len(diagnosis['uncertainty'].split())<3:raise ValueError('diagnostic uncertainty not meaningful')
   result['diagnosis']=dict(diagnosis,priority_competency=priority)
  except (ValueError,TypeError,KeyError) as exc:
   self.store.add(student,session,'diagnostic_review',{'reason':str(exc)})
   result['diagnosis']={'priority_competency':priority,'observed_gap':'; '.join(findings['gaps'][priority]),'hypothesis':'Not established','uncertainty':'Reason for omission requires further student evidence.'}
   result['diagnostic_review_required']=True
  try:
   personalization=self.call(student,session,'instruction_agent',{'competency':priority,'student_evidence':findings['evidence'][priority],'observed_gaps':findings['gaps'][priority],'required_concept':contract['concept'],'approved_example':contract['example'],'task':'Write a short student-facing explanation directly teaching the required concept, not general project management. Use the approved example as anchor.'},{'explanation':'string','guided_question':'string'})
   text=str(personalization['explanation'])
   # Model cannot replace the canonical lesson or transfer item.
   if len(text.split())<12:raise ValueError('instruction too short')
  except (ValueError,TypeError,KeyError) as exc:
   self.store.add(student,session,'instruction_review',{'reason':str(exc)})
   personalization={'explanation':'Review the worked example and identify how it demonstrates the missing competency.','guided_question':'Which detail makes the example measurable?'}
   result['instruction_review_required']=True
  result['instruction']={'strategy':'competency-specific worked example and guided practice','concept':contract['concept'],'explanation':personalization['explanation'],'worked_example':contract['example'],'guided_question':personalization['guided_question'],'practice_prompt':contract['practice']}
  # Approved transfer items and scoring guides are deterministic. A small LLM cannot silently replace them.
  self.store.add(student,session,'reassessment_author_agent',{'question':contract['transfer'],'scoring_guide':contract['guide'],'expected_evidence':contract['expected'],'source':'instructor-authored competency bank'})
  result['reassessment']={'question':contract['transfer'],'source':'approved competency bank'}
  self.store.add(student,session,'awaiting_response',{'competency':priority})
  return dict(result,status='awaiting_response')
 def respond(self,student,session,answer):
  events=self.store.events(student,session)
  if not events or events[-1]['stage']!='awaiting_response':raise ValueError('No pending reassessment')
  q=next(e['payload'] for e in events if e['stage']=='reassessment_author_agent')
  self.store.add(student,session,'student_answer',{'answer':answer})
  try:
   evaluation=self.call(student,session,'reassessment_evaluator_agent',{'question_and_private_guide':q,'student_answer':answer,'task':'Evaluate against the guide; explain specific evidence and uncertainty. One item does not establish durable mastery.'},{'score':'integer 0 to 4','evidence':'string','feedback':'string','next_step':'string'})
   if type(evaluation['score']) is not int or evaluation['score'] not in (0,1,2,3,4):raise ValueError('invalid score')
  except (ValueError,TypeError,KeyError) as exc:
   evaluation={'score':None,'evidence':'Automated evaluation unavailable','feedback':'Instructor review required','next_step':'Instructor scores the response against the approved guide.'}
   self.store.add(student,session,'evaluation_failure',{'reason':str(exc)})
  self.store.add(student,session,'instructor_review',{'required':True})
  return {'student':student,'session':session,'evaluation':evaluation,'status':'instructor_review'}
 def cohort(self):
  audits=[e['payload'] for e in self.store.events() if e['stage']=='deterministic_assessment']
  if not audits:return {'status':'no_data'}
  counts={k:sum(bool(a['gaps'][k]) for a in audits) for k in COMPETENCIES}
  return {'gap_counts':counts,'total_submissions':len(audits),'interpretation':'Observed submission gaps only; instructor must determine course changes.'}

def load_submission(folder):
 p=pathlib.Path(folder)
 return {n:(p/n).read_text() if (p/n).exists() else '[MISSING]' for n in ('spec.json','README.md','ai_log.jsonl')}

