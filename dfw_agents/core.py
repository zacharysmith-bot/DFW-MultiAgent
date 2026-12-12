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
        checks = check_files(submission)
        assessment = self.call(student, session, 'assessment_agent', {
            'rubric': COMPETENCIES,
            'assignment': (ROOT / 'assignment' / 'INSTRUCTIONS.md').read_text(),
            'submission': submission,
            'objective_checks': checks,
            'task': 'Describe evidence and missing evidence for all three criteria. Do not invent scores.',
        }, {'evidence_by_criterion': 'object', 'summary': 'string'})
        diagnosis = self.call(student, session, 'diagnostic_agent', {
            'assessment': assessment,
            'objective_checks': checks,
            'task': 'Choose one priority_competency from problem, communication, ai_use. Distinguish observation from hypothesis.',
        }, {'priority_competency': 'string', 'observed_gap': 'string',
            'hypothesis': 'string', 'uncertainty': 'string'})
        key = str(diagnosis['priority_competency']).strip().lower()
        if key not in COMPETENCIES:
            raise ValueError('Diagnostic agent chose invalid competency: ' + key)
        lesson = self.call(student, session, 'instruction_agent', {
            'diagnosis': diagnosis,
            'criterion': COMPETENCIES[key],
            'task': 'Create a tailored explanation, a worked example in another context, and a guided practice prompt.',
        }, {'strategy': 'string', 'explanation': 'string',
            'worked_example': 'string', 'practice_prompt': 'string'})
        question = self.call(student, session, 'reassessment_author_agent', {
            'criterion': key,
            'lesson': lesson,
            'task': 'Generate a new transfer scenario and a private scoring guide. Do not copy the worked example.',
        }, {'question': 'string', 'scoring_guide': 'string', 'expected_evidence': 'string'})
        self.store.add(student, session, 'awaiting_response', {'criterion': key})
        return {'student': student, 'session': session, 'objective_checks': checks,
                'assessment': assessment, 'diagnosis': diagnosis, 'instruction': lesson,
                'reassessment': {'question': question['question']}, 'status': 'awaiting_response'}

    def respond(self, student, session, answer):
        events = self.store.events(student, session)
        if not events or events[-1]['stage'] != 'awaiting_response':
            raise ValueError('No pending question')
        question = next(e['payload'] for e in events if e['stage'] == 'reassessment_author_agent')
        self.store.add(student, session, 'student_answer', {'answer': answer})
        result = self.call(student, session, 'reassessment_evaluator_agent', {
            'question_and_private_guide': question,
            'student_answer': answer,
            'task': 'Evaluate against the guide. Explain evidence, uncertainty, and next step. One item cannot prove mastery.',
        }, {'score': 'integer 0 to 4', 'evidence': 'string', 'feedback': 'string', 'next_step': 'string'})
        self.store.add(student, session, 'instructor_review', {'required': True})
        return {'student': student, 'session': session, 'evaluation': result,
                'status': 'instructor_review'}

    def cohort(self):
        assessments = [e['payload'] for e in self.store.events() if e['stage'] == 'assessment_agent']
        if not assessments:
            return {'status': 'no_data'}
        return self.model.complete('cohort_intelligence_agent', {
            'assessments': assessments,
            'task': 'Identify recurring gaps and suggest instructional changes without judging individual students.',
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

