"""DFW no-API multi-agent workflow. Drop-in replacement for dfw_agents/core.py."""
import json
import os
import pathlib
import re
import sqlite3
import time
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPETENCIES = {
    'problem': 'Specific audience and measurable constraint',
    'communication': 'Six substantive README sections and executable opening instructions',
    'ai_use': 'Three distinct genuine AI tasks with human verification',
}
SYSTEM = (
    'You are an evidence-grounded educational assessment assistant. '
    'Return ONE JSON object only, without markdown or commentary. '
    'Use precisely the required top-level field names. Do not invent submission evidence. '
    'A low score does not prove a misconception. Keep values concise.'
)


def _extract_json(text):
    """Extract a JSON object even when a model adds prose or fenced markdown."""
    text = str(text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    decoder = json.JSONDecoder()
    for i, char in enumerate(text):
        if char == '{':
            try:
                value, _ = decoder.raw_decode(text[i:])
                if isinstance(value, dict):
                    return value
            except json.JSONDecodeError:
                continue
    raise ValueError('No valid JSON object in model response')


class LocalModel:
    """One local Hugging Face model serving multiple distinct agent roles."""

    def __init__(self, model_id=None):
        from transformers import pipeline
        import torch
        torch.set_num_threads(min(4, os.cpu_count() or 2))
        model_id = model_id or os.getenv('DFW_LOCAL_MODEL', 'Qwen/Qwen2.5-1.5B-Instruct')
        self.pipe = pipeline('text-generation', model=model_id, device=-1, torch_dtype='auto')
        # Disable conflicting default sampling options in generation_config.
        self.pipe.model.generation_config.temperature = None
        self.pipe.model.generation_config.top_p = None
        self.pipe.model.generation_config.top_k = None

    def _generate(self, messages):
        result = self.pipe(
            messages, max_new_tokens=420, do_sample=False,
            return_full_text=False, pad_token_id=self.pipe.tokenizer.eos_token_id,
        )[0]['generated_text']
        if isinstance(result, list):
            result = result[-1].get('content', '')
        return str(result)

    def complete(self, role, payload, fields):
        names = list(fields)
        template = {key: '' if spec == 'string' else {} if spec == 'object' else []
                    for key, spec in fields.items()}
        prompt = (
            f'Agent role: {role}\n'
            f'Required JSON fields and types: {json.dumps(fields)}\n'
            f'Use exactly these top-level keys: {json.dumps(names)}.\n'
            f'Output JSON shape: {json.dumps(template)}\n'
            f'Input evidence: {json.dumps(payload, ensure_ascii=False)[:10000]}\n'
            'Return the completed JSON object. Do not omit fields.'
        )
        messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prompt}]
        last_error = ''
        for attempt in range(3):
            raw = self._generate(messages)
            try:
                parsed = _extract_json(raw)
                if not isinstance(parsed, dict):
                    raise ValueError('Response is not a JSON object')
                missing = [key for key in names if key not in parsed]
                if missing:
                    raise ValueError('Missing fields: ' + ', '.join(missing))
                # Prevent an empty placeholder from being treated as substantive feedback.
                if any(parsed[key] is None for key in names):
                    raise ValueError('Null value for a required field')
                return parsed
            except (ValueError, json.JSONDecodeError) as exc:
                last_error = str(exc)
                messages.extend([
                    {'role': 'assistant', 'content': raw[:2500]},
                    {'role': 'user', 'content': (
                        'Your response was invalid: ' + last_error + '. '
                        'Correct it now. Output only one valid JSON object with every required field: '
                        + json.dumps(template) + '. Keep each value short.'
                    )},
                ])
        raise ValueError(f'{role} failed JSON validation after 3 attempts: {last_error}')


class Store:
    def __init__(self, path):
        self.conn = sqlite3.connect(str(path))
        self.conn.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, student TEXT, session TEXT, stage TEXT, payload TEXT, created REAL)')
        self.conn.commit()

    def add(self, student, session, stage, payload):
        self.conn.execute('INSERT INTO events VALUES (?,?,?,?,?,?)',
                          (str(uuid.uuid4()), student, session, stage, json.dumps(payload), time.time()))
        self.conn.commit()

    def events(self, student=None, session=None):
        query = 'SELECT student,session,stage,payload FROM events WHERE 1=1'
        args = []
        if student:
            query += ' AND student=?'
            args.append(student)
        if session:
            query += ' AND session=?'
            args.append(session)
        return [dict(student=x[0], session=x[1], stage=x[2], payload=json.loads(x[3]))
                for x in self.conn.execute(query + ' ORDER BY created,rowid', args)]


def evidence_audit(submission):
    """Deterministic evidence gates. Do not confuse headings with substantive completion."""
    try:
        spec = json.loads(submission.get('spec.json', '{}'))
        if not isinstance(spec, dict): spec = {}
    except (ValueError, TypeError): spec = {}
    readme = submission.get('README.md', '')
    sections = {}
    headings = ['Purpose', 'How to open or run', 'Data', 'Claims', 'AI use', 'Limits']
    for heading in headings:
        match = re.search(r'^##\s+' + re.escape(heading) + r'\s*$', readme, re.M | re.I)
        if not match:
            sections[heading] = ''
            continue
        nxt = re.search(r'^##\s+', readme[match.end():], re.M)
        sections[heading] = readme[match.end():match.end() + nxt.start() if nxt else len(readme)].strip()
    how = sections['How to open or run']
    audience = str(spec.get('audience', '')).strip()
    problem = str(spec.get('problem', '')).strip()
    specific = bool(audience and audience.lower() not in ('people', 'everyone', 'students', 'small businesses'))
    measurable = bool(re.search(r'\$\s*\d+|\b\d+\s*(?:hours?|days?|weeks?|months?|miles?|minutes?|appointments?|slots?|dollars?|%|applications?)\b', problem, re.I))
    actionable = bool(re.search(r'\b(?:index\.html|\.xlsx|\.py|browser|excel|python|streamlit)\b', how, re.I)) and bool(re.search(r'\b(?:first|then|select|enter|click|choose|run)\b', how, re.I))
    substantive = sum(bool(v and v.lower() not in ('tbd', 'see spec', 'n/a')) for v in sections.values())
    entries = []
    for line in submission.get('ai_log.jsonl', '').splitlines():
        if line.strip():
            try:
                obj = json.loads(line)
                if isinstance(obj, dict): entries.append(obj)
            except ValueError: pass
    distinct = len(set(str(e.get('task', '')).strip().lower() for e in entries if e.get('task')))
    verified = sum(bool(re.search(r'\b(?:checked|tested|changed|rejected|corrected|compared|verified|kept|revised)\b', str(e.get('decision', '')), re.I)) for e in entries)
    gaps = {
        'problem': [] if specific and measurable else (["audience is not sufficiently specific"] if not specific else []) + (["no measurable constraint in problem statement"] if not measurable else []),
        'communication': [] if substantive == 6 and actionable else ([f'{6-substantive} README sections lack substantive text'] if substantive < 6 else []) + (['opening instructions lack a file/tool and first action'] if not actionable else []),
        'ai_use': [] if len(entries) >= 3 and distinct >= 3 and verified >= 2 else ([f'{len(entries)} valid AI log entries; at least 3 required'] if len(entries) < 3 else []) + (['AI tasks are not distinct'] if distinct < 3 else []) + (['AI decisions lack evidence of checking/changing/rejecting'] if verified < 2 else []),
    }
    return {'evidence': {'problem': {'audience': audience, 'problem_statement': problem, 'specific_audience': specific, 'measurable_constraint': measurable}, 'communication': {'how_to': how, 'substantive_sections': substantive, 'actionable_opening': actionable}, 'ai_use': {'entries': len(entries), 'distinct_tasks': distinct, 'verified_decisions': verified}}, 'gaps': gaps}


class Workflow:
    def __init__(self, model, store):
        self.model, self.store = model, store

    def call(self, student, session, role, payload, fields):
        output = self.model.complete(role, payload, fields)
        self.store.add(student, session, role, output)
        return output

    def start(self, student, submission):
        session = str(uuid.uuid4())
        self.store.add(student, session, 'submission', submission)
        audit = evidence_audit(submission)
        self.store.add(student, session, 'evidence_audit', audit)
        gaps = audit['gaps']
        eligible = [key for key in ('problem', 'communication', 'ai_use') if gaps[key]]
        if not eligible:
            return {'student': student, 'session': session, 'evidence_audit': audit,
                    'status': 'instructor_review_no_detected_gap'}
        # Require the AI to interpret student evidence, not the rubric itself.
        assessment = self.call(student, session, 'assessment_agent', {
            'rubric': COMPETENCIES, 'observed_evidence': audit['evidence'],
            'documented_gaps': gaps,
            'task': 'Explain each of the three criteria using specific supplied evidence. Do not critique the rubric or invent facts. Each criterion must have a substantive explanation.'
        }, {'evidence_by_criterion': 'object', 'summary': 'string'})
        ev = assessment['evidence_by_criterion']
        if not isinstance(ev, dict) or any(not str(ev.get(k, '')).strip() for k in COMPETENCIES):
            self.store.add(student, session, 'quality_gate_failure', {'stage': 'assessment', 'reason': 'Missing substantive evidence per criterion'})
            return {'student': student, 'session': session, 'evidence_audit': audit, 'assessment': assessment,
                    'status': 'instructor_review_assessment_quality_failure'}
        # A deterministic evidence gate controls the priority; the AI explains the plausible cause.
        priority = max(eligible, key=lambda k: (len(gaps[k]), -list(COMPETENCIES).index(k)))
        diagnosis = self.call(student, session, 'diagnostic_agent', {
            'target_competency': priority, 'documented_gap': gaps[priority],
            'evidence': audit['evidence'][priority], 'assessment': ev[priority],
            'task': 'Explain this documented deficiency. Separate observable omission from uncertain cause. Do not evaluate rubric design.'
        }, {'observed_gap': 'string', 'hypothesis': 'string', 'uncertainty': 'string'})
        if not all(str(diagnosis.get(k, '')).strip() for k in ('observed_gap', 'hypothesis', 'uncertainty')):
            self.store.add(student, session, 'quality_gate_failure', {'stage': 'diagnosis'})
            return {'student': student, 'session': session, 'evidence_audit': audit, 'assessment': assessment,
                    'diagnosis': diagnosis, 'status': 'instructor_review_diagnosis_quality_failure'}
        lesson = self.call(student, session, 'instruction_agent', {
            'competency': priority, 'learning_target': COMPETENCIES[priority],
            'documented_gap': gaps[priority], 'diagnosis': diagnosis,
            'task': 'Teach the student the missing competency using a NEW realistic context. Do not discuss rubric design. Provide a concrete example and practice prompt.'
        }, {'strategy': 'string', 'explanation': 'string', 'worked_example': 'string', 'practice_prompt': 'string'})
        if any(len(str(lesson.get(k, '')).split()) < 5 for k in ('explanation', 'worked_example', 'practice_prompt')):
            self.store.add(student, session, 'quality_gate_failure', {'stage': 'instruction'})
            return {'student': student, 'session': session, 'evidence_audit': audit, 'diagnosis': diagnosis,
                    'instruction': lesson, 'status': 'instructor_review_instruction_quality_failure'}
        question = self.call(student, session, 'reassessment_author_agent', {
            'competency': priority, 'learning_target': COMPETENCIES[priority],
            'documented_gap': gaps[priority], 'lesson': lesson,
            'task': 'Create a NEW practical scenario requiring the student to demonstrate this competency, not recall the assignment purpose. Supply private scoring guide and expected evidence.'
        }, {'question': 'string', 'scoring_guide': 'string', 'expected_evidence': 'string'})
        q = str(question['question']).strip()
        generic = bool(re.search(r'(?i)^(what is|describe|explain) (the )?(primary |main )?(goal|purpose|task)', q))
        if generic or len(q.split()) < 12 or len(str(question['scoring_guide']).split()) < 5:
            self.store.add(student, session, 'quality_gate_failure', {'stage': 'reassessment', 'reason': 'Generic or insufficient transfer question'})
            return {'student': student, 'session': session, 'evidence_audit': audit, 'diagnosis': diagnosis,
                    'instruction': lesson, 'reassessment': {'question': q},
                    'status': 'instructor_review_reassessment_quality_failure'}
        self.store.add(student, session, 'awaiting_response', {'criterion': priority})
        return {'student': student, 'session': session, 'evidence_audit': audit, 'assessment': assessment,
                'diagnosis': dict(diagnosis, priority_competency=priority), 'instruction': lesson,
                'reassessment': {'question': q}, 'status': 'awaiting_response'}

    def respond(self, student, session, answer):
        events = self.store.events(student, session)
        if not events or events[-1]['stage'] != 'awaiting_response':
            raise ValueError('No pending question')
        question = next(e['payload'] for e in events if e['stage'] == 'reassessment_author_agent')
        self.store.add(student, session, 'student_answer', {'answer': answer})
        result = self.call(student, session, 'reassessment_evaluator_agent', {
            'question_and_private_guide': question, 'student_answer': answer,
            'task': 'Evaluate the response against the private guide. Explain evidence, uncertainty and next step. Do not claim durable mastery.'
        }, {'score': 'integer 0 to 4', 'evidence': 'string', 'feedback': 'string', 'next_step': 'string'})
        if type(result['score']) is not int or result['score'] not in range(5):
            raise ValueError('Reassessment score must be an integer from 0 to 4')
        self.store.add(student, session, 'instructor_review', {'required': True})
        return {'student': student, 'session': session, 'evaluation': result, 'status': 'instructor_review'}

    def cohort(self):
        audits = [e['payload'] for e in self.store.events() if e['stage'] == 'evidence_audit']
        if not audits:
            return {'status': 'no_data'}
        counts = {k: sum(bool(a['gaps'][k]) for a in audits) for k in COMPETENCIES}
        return self.model.complete('cohort_intelligence_agent', {
            'counts': counts, 'evidence_summaries': [a['gaps'] for a in audits],
            'task': 'Suggest instructor-reviewable instructional changes for recurring gaps; do not evaluate students.'
        }, {'patterns': 'list', 'instructional_changes': 'list', 'limitations': 'string'})


def check_files(files):
    try:
        spec = json.loads(files.get('spec.json', '{}'))
    except (ValueError, TypeError):
        spec = {}
    readme = files.get('README.md', '')
    entries = []
    for line in files.get('ai_log.jsonl', '').splitlines():
        if line.strip():
            try:
                entries.append(json.loads(line))
            except ValueError:
                entries.append({})
    headings = ['Purpose', 'How to open or run', 'Data', 'Claims', 'AI use', 'Limits']
    return {
        'spec_fields_present': all(str(spec.get(k, '')).strip() for k in ['title', 'problem', 'audience', 'path', 'version']),
        'readme_headings_present': {h: bool(re.search(r'^##\s+' + re.escape(h) + r'\s*$', readme, re.M | re.I)) for h in headings},
        'ai_log_entries': len(entries),
        'ai_log_distinct_tasks': len(set(str(e.get('task', '')) for e in entries)),
    }


def load_submission(folder):
    path = pathlib.Path(folder)
    return {name: (path / name).read_text() if (path / name).exists() else '[MISSING]'
            for name in ['spec.json', 'README.md', 'ai_log.jsonl']}
