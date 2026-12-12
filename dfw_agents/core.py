"""DFW agents, no remote API required. Each role uses a shared local model."""
import json, pathlib, re, sqlite3, time, uuid
ROOT=pathlib.Path(__file__).resolve().parents[1]
COMPETENCIES={'problem':'Specific audience and measurable constraint','communication':'Six substantive README sections and executable opening instructions','ai_use':'Three distinct genuine AI tasks with human verification'}
SYSTEM='Return only a valid JSON object. Ground claims in the submission. Do not invent evidence. Do not claim a misconception is certain. Keep responses concise.'
class LocalModel:
    def __init__(self,model_id='Qwen/Qwen2.5-0.5B-Instruct'):
        from transformers import pipeline
        import torch
        torch.set_num_threads(4)
        self.pipe=pipeline('text-generation',model=model_id,device=-1,torch_dtype='auto')
    def complete(self,role,payload,fields):
        prompt=[{'role':'system','content':SYSTEM+' Role: '+role+' Required fields: '+json.dumps(fields)}, {'role':'user','content':json.dumps(payload)}]
        output=self.pipe(prompt,max_new_tokens=360,do_sample=False,return_full_text=False)[0]['generated_text']
        if isinstance(output,list):output=output[-1].get('content','')
        text=str(output).strip()
        match=re.search(r'\{.*\}',text,re.S)
        if not match:raise ValueError(role+' did not return JSON: '+text[:180])
        result=json.loads(match.group())
        if not isinstance(result,dict) or any(k not in result for k in fields):raise ValueError(role+' omitted required JSON fields')
        return result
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
class Workflow:
    def __init__(self,model,store):self.model,self.store=model,store
    def call(self,student,session,role,payload,fields):
        output=self.model.complete(role,payload,fields);self.store.add(student,session,role,output);return output
    def start(self,student,submission):
        session=str(uuid.uuid4());self.store.add(student,session,'submission',submission)
        # Objective evidence remains deterministic; LLM interprets and explains, not overrides checks.
        checks=check_files(submission)
        assessment=self.call(student,session,'assessment_agent',{'rubric':COMPETENCIES,'assignment':(ROOT/'assignment/INSTRUCTIONS.md').read_text(),'submission':submission,'objective_checks':checks,'task':'Explain observed evidence per criterion. Do not invent scores.'},{'evidence_by_criterion':'object','summary':'string'})
        diagnosis=self.call(student,session,'diagnostic_agent',{'assessment':assessment,'objective_checks':checks,'task':'Identify one highest-priority gap; priority_competency must be problem, communication, or ai_use; explain uncertainty.'},{'priority_competency':'string','observed_gap':'string','hypothesis':'string','uncertainty':'string'})
        key=str(diagnosis['priority_competency']).strip()
        if key not in COMPETENCIES:raise ValueError('Invalid diagnosis competency '+key)
        lesson=self.call(student,session,'instruction_agent',{'diagnosis':diagnosis,'criterion':COMPETENCIES[key],'task':'Create an individualized explanation, worked example in another context, and a guided practice prompt.'},{'strategy':'string','explanation':'string','worked_example':'string','practice_prompt':'string'})
        question=self.call(student,session,'reassessment_author_agent',{'criterion':key,'lesson':lesson,'task':'Generate an independent new scenario requiring transfer; include scoring guide, but keep guide private.'},{'question':'string','scoring_guide':'string','expected_evidence':'string'})
        self.store.add(student,session,'awaiting_response',{'criterion':key})
        return {'student':student,'session':session,'objective_checks':checks,'assessment':assessment,'diagnosis':diagnosis,'instruction':lesson,'reassessment':{'question':question['question']},'status':'awaiting_response'}
    def respond(self,student,session,answer):
        events=self.store.events(student,session)
        if not events or events[-1]['stage']!='awaiting_response':raise ValueError('No pending question')
        question=next(e['payload'] for e in events if e['stage']=='reassessment_author_agent')
        self.store.add(student,session,'student_answer',{'answer':answer})
        result=self.call(student,session,'reassessment_evaluator_agent',{'question_and_private_guide':question,'student_answer':answer,'task':'Evaluate against the guide; explain evidence, uncertainty, and next instructional step. One item cannot prove mastery.'},{'score':'integer 0 to 4','evidence':'string','feedback':'string','next_step':'string'})
        self.store.add(student,session,'instructor_review',{'required':True})
        return {'student':student,'session':session,'evaluation':result,'status':'instructor_review'}
    def cohort(self):
        assessments=[e['payload'] for e in self.store.events() if e['stage']=='assessment_agent']
        if not assessments:return {'status':'no_data'}
        return self.model.complete('cohort_intelligence_agent',{'assessments':assessments,'task':'Identify recurring gaps and recommend changes to course instruction, not judgments about individual students.'},{'patterns':'list','instructional_changes':'list','limitations':'string'})
def check_files(files):
    spec=json.loads(files.get('spec.json','{}'))
    readme=files.get('README.md','')
    entries=[]
    for line in files.get('ai_log.jsonl','').splitlines():
        if line.strip():entries.append(json.loads(line))
    headings=['Purpose','How to open or run','Data','Claims','AI use','Limits']
    return {'spec_fields_present':all(str(spec.get(k,'')).strip() for k in ['title','problem','audience','path','version']), 'readme_headings_present':{h:bool(re.search(r'^##\s+'+re.escape(h)+r'\s*$',readme,re.M|re.I)) for h in headings},'ai_log_entries':len(entries),'ai_log_distinct_tasks':len(set(str(e.get('task','')) for e in entries))}
def load_submission(folder):
    p=pathlib.Path(folder)
    return {name:(p/name).read_text() if (p/name).exists() else '[MISSING]' for name in ['spec.json','README.md','ai_log.jsonl']}
