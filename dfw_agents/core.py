"""DFW v4: deterministic evidence, local-LLM teaching, validated transfer assessment."""
import json,os,pathlib,re,sqlite3,time,uuid
ROOT=pathlib.Path(__file__).resolve().parents[1]
COMPETENCIES={'problem':'Identify a specific user and a measurable constraint','communication':'Give executable README opening instructions and explain all six sections','ai_use':'Document distinct genuine AI tasks and what was checked, changed, kept, or rejected'}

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
  template={k:('' if v=='string' else [] if v=='list' else {}) for k,v in fields.items()}
  messages=[{'role':'system','content':'You are an educational intervention agent. Use only the provided student evidence. Return exactly one JSON object with all required keys. Never invent evidence or assert mastery. No markdown.'},{'role':'user','content':f'Role: {role}\nRequired JSON shape: {json.dumps(template)}\nInput: {json.dumps(payload)[:9000]}\nReturn substantive, relevant JSON values for every field.'}]
  error=''
  for attempt in range(3):
   raw=self.pipe(messages,max_new_tokens=450,do_sample=False,return_full_text=False,pad_token_id=self.pipe.tokenizer.eos_token_id)[0]['generated_text']
   if isinstance(raw,list):raw=raw[-1].get('content','')
   try:
    decoder=json.JSONDecoder();out=None
    for pos,c in enumerate(str(raw)):
     if c=='{':
      try:out,_=decoder.raw_decode(str(raw)[pos:]);break
      except ValueError:pass
    if not isinstance(out,dict):raise ValueError('no JSON object')
    if any(k not in out or out[k] is None or (isinstance(out[k],str) and not out[k].strip()) for k in fields):raise ValueError('missing or empty required fields')
    return out
   except ValueError as exc:
    error=str(exc)
    messages.extend([{'role':'assistant','content':str(raw)[:1200]},{'role':'user','content':f'Invalid: {error}. Repair the answer with exactly these fields: {json.dumps(template)}. Use nonempty substantive values.'}])
  raise ValueError(f'{role}: invalid model output after 3 attempts: {error}')

class Store:
 def __init__(self,path):
  self.conn=sqlite3.connect(str(path));self.conn.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, student TEXT, session TEXT, stage TEXT, payload TEXT, created REAL)');self.conn.commit()
 def add(self,student,session,stage,payload):
  self.conn.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',(str(uuid.uuid4()),student,session,stage,json.dumps(payload),time.time()));self.conn.commit()
 def events(self,student=None,session=None):
  q='SELECT student,session,stage,payload FROM events WHERE 1=1';args=[]
  if student:q+=' AND student=?';args.append(student)
  if session:q+=' AND session=?';args.append(session)
  return [dict(student=x[0],session=x[1],stage=x[2],payload=json.loads(x[3])) for x in self.conn.execute(q+' ORDER BY created,rowid',args)]

def audit(submission):
 try:spec=json.loads(submission.get('spec.json','{}'))
 except ValueError:spec={}
 readme=submission.get('README.md','');sections={}
 for h in ['Purpose','How to open or run','Data','Claims','AI use','Limits']:
  m=re.search(r'^##\s+'+re.escape(h)+r'\s*$',readme,re.M|re.I)
  if not m:sections[h]='';continue
  nxt=re.search(r'^##\s+',readme[m.end():],re.M)
  sections[h]=readme[m.end():m.end()+nxt.start() if nxt else len(readme)].strip()
 entries=[]
 for line in submission.get('ai_log.jsonl','').splitlines():
  if line.strip():
   try:entries.append(json.loads(line))
   except ValueError:pass
 audience=str(spec.get('audience',''));problem=str(spec.get('problem',''));how=sections['How to open or run']
 specific=bool(audience.strip()) and audience.strip().lower() not in ('people','everyone','students','small businesses')
 measurable=bool(re.search(r'\$\s*\d+|\b\d+\s*(?:hours?|days?|weeks?|months?|minutes?|miles?|appointments?|slots?|dollars?|%|applications?)\b',problem,re.I))
 actionable=bool(re.search(r'\b(?:index\.html|\.xlsx|\.py|browser|excel|python|streamlit)\b',how,re.I)) and bool(re.search(r'\b(?:first|then|select|enter|click|choose|run)\b',how,re.I))
 distinct=len({str(x.get('task','')).strip().lower() for x in entries if isinstance(x,dict) and x.get('task')})
 verified=sum(bool(re.search(r'\b(?:checked|tested|changed|rejected|corrected|compared|verified|kept|revised)\b',str(x.get('decision','')),re.I)) for x in entries if isinstance(x,dict))
 gaps={'problem':([] if specific else ['audience too broad'])+([] if measurable else ['no measurable constraint']), 'communication':([] if all(v and v.lower() not in ('tbd','see spec') for v in sections.values()) else ['missing or thin README section'])+([] if actionable else ['opening instructions lack file/tool and first action']), 'ai_use':([] if len(entries)>=3 and distinct>=3 else ['insufficient distinct AI-use entries'])+([] if verified>=2 else ['human checking/changing/rejection not documented'])}
 return {'evidence':{'problem':{'audience':audience,'statement':problem,'specific':specific,'measurable':measurable},'communication':{'opening':how,'sections':sections,'actionable':actionable},'ai_use':{'entries':len(entries),'distinct':distinct,'verified':verified}},'gaps':gaps}

class Workflow:
 def __init__(self,model,store):self.model,self.store=model,store
 def call(self,student,session,role,payload,fields):
  result=self.model.complete(role,payload,fields);self.store.add(student,session,role,result);return result
 def start(self,student,submission):
  session=str(uuid.uuid4());self.store.add(student,session,'submission',submission)
  findings=audit(submission);self.store.add(student,session,'deterministic_assessment',findings)
  eligible=[k for k in COMPETENCIES if findings['gaps'][k]]
  result={'student':student,'session':session,'evidence_audit':findings}
  if not eligible:return dict(result,status='instructor_review_no_observed_gap')
  # Objective gaps, not unreliable LLM rubric summaries, determine intervention eligibility.
  priority=max(eligible,key=lambda k:(len(findings['gaps'][k]),-list(COMPETENCIES).index(k)))
  try:
   diagnosis=self.call(student,session,'diagnostic_agent',{'competency':priority,'observed_evidence':findings['evidence'][priority],'documented_gaps':findings['gaps'][priority],'task':'Explain the observed gap and a plausible cause, with uncertainty. Do not critique the rubric.'},{'observed_gap':'string','hypothesis':'string','uncertainty':'string'})
   result['diagnosis']=dict(diagnosis,priority_competency=priority)
   lesson=self.call(student,session,'instruction_agent',{'competency':priority,'learning_target':COMPETENCIES[priority],'diagnosis':diagnosis,'documented_gaps':findings['gaps'][priority],'task':'Teach the missing competency using a concrete different scenario, not rubric design.'},{'strategy':'string','explanation':'string','worked_example':'string','practice_prompt':'string'})
   result['instruction']=lesson
   if any(len(str(lesson[k]).split())<5 for k in ('explanation','worked_example','practice_prompt')):raise ValueError('instruction too short')
   question=self.call(student,session,'reassessment_author_agent',{'competency':priority,'learning_target':COMPETENCIES[priority],'lesson':lesson,'task':'Generate a new realistic transfer scenario requiring application of the competency, with a private scoring guide. Avoid generic questions about assignment purpose.'},{'question':'string','scoring_guide':'string','expected_evidence':'string'})
   q=str(question['question'])
   result['reassessment']={'question':q}
   if len(q.split())<12 or re.search(r'(?i)^(what is|describe|explain) (the )?(primary |main )?(goal|purpose|task)',q) or len(str(question['scoring_guide']).split())<5:raise ValueError('reassessment question not sufficiently specific')
  except (ValueError,KeyError,TypeError) as exc:
   self.store.add(student,session,'quality_gate_failure',{'reason':str(exc)})
   return dict(result,status='instructor_review_quality_failure',quality_issue=str(exc))
  self.store.add(student,session,'awaiting_response',{'competency':priority})
  return dict(result,status='awaiting_response')
 def respond(self,student,session,answer):
  events=self.store.events(student,session)
  if not events or events[-1]['stage']!='awaiting_response':raise ValueError('No pending reassessment')
  question=next(x['payload'] for x in events if x['stage']=='reassessment_author_agent')
  self.store.add(student,session,'student_answer',{'answer':answer})
  evaluation=self.call(student,session,'reassessment_evaluator_agent',{'question_and_private_guide':question,'answer':answer,'task':'Evaluate against the guide. One answer is not proof of mastery.'},{'score':'integer 0 to 4','evidence':'string','feedback':'string','next_step':'string'})
  if type(evaluation['score']) is not int or evaluation['score'] not in range(5):raise ValueError('Invalid reassessment score')
  self.store.add(student,session,'instructor_review',{'required':True})
  return {'student':student,'session':session,'evaluation':evaluation,'status':'instructor_review'}
 def cohort(self):
  audits=[e['payload'] for e in self.store.events() if e['stage']=='deterministic_assessment']
  if not audits:return {'status':'no_data'}
  counts={k:sum(bool(a['gaps'][k]) for a in audits) for k in COMPETENCIES}
  return self.model.complete('cohort_intelligence_agent',{'gap_counts':counts,'task':'Summarize recurring instructional gaps and suggest faculty-reviewable course improvements.'},{'patterns':'list','instructional_changes':'list','limitations':'string'})

def load_submission(folder):
 p=pathlib.Path(folder)
 return {n:(p/n).read_text() if (p/n).exists() else '[MISSING]' for n in ('spec.json','README.md','ai_log.jsonl')}
