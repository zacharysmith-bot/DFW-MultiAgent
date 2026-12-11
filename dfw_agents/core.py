class ChatModel:
    """OpenAI-compatible API client."""

    def __init__(self, endpoint=None, model=None, key=None):
        self.endpoint = endpoint or os.getenv(
            "DFW_LLM_ENDPOINT",
            "http://localhost:11434/v1/chat/completions"
        )
        self.model = model or os.getenv(
            "DFW_LLM_MODEL",
            "llama3.1:8b"
        )
        self.key = (
            key if key is not None
            else os.getenv("DFW_LLM_API_KEY", "")
        )

    def complete(self, role, payload, schema):

        messages = [
            {
                "role": "system",
                "content": (
                    SYSTEM
                    + " Your role: "
                    + role
                    + " Required JSON fields: "
                    + json.dumps(schema)
                )
            },
            {
                "role": "user",
                "content": json.dumps(payload)
            }
        ]

        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.1,
            "response_format": {
                "type": "json_object"
            }
        }).encode()

        headers = {
            "Content-Type": "application/json"
        }

        if self.key:
            headers["Authorization"] = "Bearer " + self.key

        req = urllib.request.Request(
            self.endpoint,
            data=body,
            headers=headers,
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                req, timeout=120
            ) as response:
                result = json.load(response)

        except urllib.error.HTTPError as e:
            error_body = e.read().decode(
                "utf-8", errors="replace"
            )

            # Avoid printing potentially sensitive
            # API response details to public logs.
            raise RuntimeError(
                f"Gemini API HTTP {e.code}: "
                f"{error_body[:1000]}"
                .replace(self.key, "[REDACTED]")
                if self.key
                else f"Gemini API HTTP {e.code}"
            ) from None

        text = result["choices"][0]["message"]["content"]

        text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            text.strip()
        )

        value = json.loads(text)

        if not isinstance(value, dict):
            raise ValueError(
                role + " returned non-object JSON"
            )

        missing = [
            k for k in schema if k not in value
        ]

        if missing:
            raise ValueError(
                role + " missing " + ",".join(missing)
            )

        return value

class Store:
 def __init__(self,path):
  self.conn=sqlite3.connect(str(path));self.conn.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, student TEXT, session TEXT, stage TEXT, payload TEXT, created REAL)');self.conn.commit()
 def add(self,student,session,stage,payload):
  self.conn.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',(str(uuid.uuid4()),student,session,stage,json.dumps(payload),time.time()));self.conn.commit()
 def events(self,student=None,session=None):
  sql='SELECT student,session,stage,payload FROM events WHERE 1=1';args=[]
  if student:sql+=' AND student=?';args.append(student)
  if session:sql+=' AND session=?';args.append(session)
  return [dict(student=r[0],session=r[1],stage=r[2],payload=json.loads(r[3])) for r in self.conn.execute(sql+' ORDER BY created,rowid',args)]

class Workflow:
 def __init__(self,model:Model,store:Store):self.model=model;self.store=store
 def _call(self,student,session,role,payload,schema):
  result=self.model.complete(role,payload,schema)
  self.store.add(student,session,role,result)
  return result
 def start(self,student,submission,session=None):
  session=session or str(uuid.uuid4())
  self.store.add(student,session,'submission',submission)
  assessment=self._call(student,session,'assessment_agent',{'submission':submission,'competencies':COMPETENCIES,'published_assignment':(ROOT/'assignment/INSTRUCTIONS.md').read_text(),'instruction':'Score each criterion 0, 2, or 4. For each, quote exact submission evidence and explain missing evidence. No unsupported diagnosis.'},{'criteria':'list of objects with competency,score,evidence,reason','summary':'string'})
  criteria=assessment['criteria']
  if not isinstance(criteria,list) or {x.get('competency') for x in criteria}!={*COMPETENCIES} or any(type(x.get('score')) is not int or x['score'] not in (0,2,4) or not isinstance(x.get('evidence'),str) for x in criteria):raise ValueError('Invalid assessment criteria')
  diagnostic=self._call(student,session,'diagnostic_agent',{'assessment':assessment,'submission':submission,'instruction':'Rank plausible learning gaps; separate observation from hypothesis. State uncertainty and propose a probe.'},{'priority_competency':'one competency key or none','observed_gap':'string','hypothesis':'string','uncertainty':'string','diagnostic_probe':'string'})
  priority=diagnostic['priority_competency']
  if priority not in COMPETENCIES and priority!='none':raise ValueError('Invalid priority')
  if priority!='none' and next(x for x in criteria if x['competency']==priority)['score']==4:raise ValueError('Priority already mastered by rubric')
  if priority=='none':return {'student':student,'session':session,'assessment':assessment,'diagnosis':diagnostic,'status':'no_intervention'}
  instruction=self._call(student,session,'instruction_agent',{'diagnosis':diagnostic,'competency':COMPETENCIES[priority],'submission':submission,'instruction':'Produce a short explanation, a worked example on a DIFFERENT scenario, one guided question, and an independent practice prompt. Do not provide the answer to the forthcoming reassessment.'},{'strategy':'string','explanation':'string','worked_example':'string','guided_question':'string','practice_prompt':'string'})
  reassessment=self._call(student,session,'reassessment_author_agent',{'target_competency':priority,'diagnosis':diagnostic,'instructional_content':instruction,'instruction':'Create a novel transfer question unrelated to the original submission or worked example. Supply an explicit analytic scoring guide and expected evidence. Never ask for personal data.'},{'question':'string','scoring_guide':'string','expected_evidence':'string'})
  self.store.add(student,session,'awaiting_student_response',{'competency':priority})
  return {'student':student,'session':session,'assessment':assessment,'diagnosis':diagnostic,'instruction':instruction,'reassessment':{'question':reassessment['question']},'status':'awaiting_response'}
 def respond(self,student,session,answer):
  events=self.store.events(student,session)
  if not events or events[-1]['stage']!='awaiting_student_response':raise ValueError('No pending reassessment for this session')
  question=next(x['payload'] for x in events if x['stage']=='reassessment_author_agent')
  assessment=next(x['payload'] for x in events if x['stage']=='assessment_agent')
  diagnosis=next(x['payload'] for x in events if x['stage']=='diagnostic_agent')
  self.store.add(student,session,'student_reassessment_response',{'answer':answer})
  evaluation=self._call(student,session,'reassessment_evaluator_agent',{'question':question,'answer':answer,'target_competency':diagnosis['priority_competency'],'initial_assessment':assessment,'instruction':'Evaluate independently against scoring guide. State exact evidence, limits, and whether a further unseen item is needed. Do not equate one response with durable mastery.'},{'score':'integer 0 to 4','evidence':'string','feedback':'string','remaining_gap':'string','next_step':'string'})
  if type(evaluation['score']) is not int or not 0<=evaluation['score']<=4:raise ValueError('Invalid reassessment score')
  self.store.add(student,session,'review_queue',{'requires_instructor_review':True,'reassessment_score':evaluation['score']})
  return {'student':student,'session':session,'evaluation':evaluation,'status':'instructor_review_required'}
 def cohort(self):
  assessments=[e for e in self.store.events() if e['stage']=='assessment_agent']
  diagnostics=[e for e in self.store.events() if e['stage']=='diagnostic_agent']
  if not assessments:return {'status':'no_data'}
  return self.model.complete('cohort_intelligence_agent',{'assessments':[e['payload'] for e in assessments],'diagnoses':[e['payload'] for e in diagnostics],'instruction':'Aggregate recurring evidence-based difficulties; recommend instructor-reviewable changes to teaching and assessment. Do not evaluate individual students.'},{'patterns':'list','course_improvements':'list','limitations':'string'})

def load_submission(folder):
 p=pathlib.Path(folder);files={}
 for name in ['spec.json','README.md','ai_log.jsonl']:
  f=p/name;files[name]=f.read_text()[:15000] if f.exists() else '[MISSING]'
 return files
