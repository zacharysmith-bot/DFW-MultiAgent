"""DFW multi-agent assessment, instruction and reassessment orchestration."""
import json
import os
import pathlib
import re
import sqlite3
import time
import urllib.error
import urllib.request
import uuid
from typing import Protocol

ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPETENCIES = {
    'problem': 'Identify a specific audience and measurable constraint, integrated into a problem statement',
    'communication': 'Document all six README sections with specific, executable opening steps',
    'ai_use': 'Document at least three genuine distinct AI tasks and human checking, rejection, or revision',
}
SYSTEM = ('You are a specialized instructional AI agent. Return ONLY valid JSON. '
          'Base every claim on supplied evidence. A score is not proof of a misconception. '
          'Do not invent facts, citations, or student actions. Do not reveal answer keys to students.')


class Model(Protocol):
    def complete(self, role: str, payload: dict, schema: dict) -> dict: ...


class ChatModel:
    """OpenAI-compatible HTTP client, including Gemini and local Ollama."""

    def __init__(self, endpoint=None, model=None, key=None):
        self.endpoint = endpoint or os.getenv('DFW_LLM_ENDPOINT', 'http://localhost:11434/v1/chat/completions')
        self.model = model or os.getenv('DFW_LLM_MODEL', 'llama3.1:8b')
        self.key = key if key is not None else os.getenv('DFW_LLM_API_KEY', '')

    def complete(self, role, payload, schema):
        messages = [
            {'role': 'system', 'content': SYSTEM + ' Your role: ' + role + ' Required JSON fields: ' + json.dumps(schema)},
            {'role': 'user', 'content': json.dumps(payload)},
        ]
        body = json.dumps({
            'model': self.model,
            'messages': messages,
            'temperature': 0.1,
            'response_format': {'type': 'json_object'},
        }).encode('utf-8')
        headers = {'Content-Type': 'application/json'}
        if self.key:
            headers['Authorization'] = 'Bearer ' + self.key
        request = urllib.request.Request(self.endpoint, data=body, headers=headers, method='POST')
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                result = json.load(response)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode('utf-8', errors='replace')
            try:
                error = json.loads(raw).get('error', {})
                detail = str(error.get('message', 'No detailed API message returned'))
                status = str(error.get('status', ''))
            except (ValueError, AttributeError):
                detail, status = 'Provider returned a non-JSON error response', ''
            if self.key:
                detail = detail.replace(self.key, '[REDACTED]')
            detail = re.sub(r'(?i)(?:AIza|AQ\.)[A-Za-z0-9_-]{15,}', '[REDACTED_KEY]', detail)
            raise RuntimeError(f'AI provider HTTP {exc.code} {status}: {detail[:700]}') from None
        text = result['choices'][0]['message']['content']
        text = re.sub(r'^```(?:json)?\s*|\s*```$', '', text.strip())
        value = json.loads(text)
        if not isinstance(value, dict):
            raise ValueError(role + ' returned non-object JSON')
        missing = [field for field in schema if field not in value]
        if missing:
            raise ValueError(role + ' missing ' + ','.join(missing))
        return value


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
        sql, args = 'SELECT student,session,stage,payload FROM events WHERE 1=1', []
        if student:
            sql += ' AND student=?'
            args.append(student)
        if session:
            sql += ' AND session=?'
            args.append(session)
        return [dict(student=row[0], session=row[1], stage=row[2], payload=json.loads(row[3]))
                for row in self.conn.execute(sql + ' ORDER BY created,rowid', args)]


class Workflow:
    def __init__(self, model: Model, store: Store):
        self.model, self.store = model, store

    def _call(self, student, session, role, payload, schema):
        result = self.model.complete(role, payload, schema)
        self.store.add(student, session, role, result)
        return result

    def start(self, student, submission, session=None):
        session = session or str(uuid.uuid4())
        self.store.add(student, session, 'submission', submission)
        instructions = ROOT / 'assignment' / 'INSTRUCTIONS.md'
        published = instructions.read_text() if instructions.exists() else ''
        assessment = self._call(student, session, 'assessment_agent', {
            'submission': submission, 'competencies': COMPETENCIES,
            'published_assignment': published,
            'instruction': 'Score each criterion 0, 2, or 4. Quote exact submission evidence and explain missing evidence. No unsupported diagnosis.'
        }, {'criteria': 'list of objects with competency,score,evidence,reason', 'summary': 'string'})
        criteria = assessment['criteria']
        if (not isinstance(criteria, list)
                or {item.get('competency') for item in criteria} != set(COMPETENCIES)
                or any(type(item.get('score')) is not int or item['score'] not in (0, 2, 4)
                       or not isinstance(item.get('evidence'), str) for item in criteria)):
            raise ValueError('Invalid assessment criteria')
        diagnostic = self._call(student, session, 'diagnostic_agent', {
            'assessment': assessment, 'submission': submission,
            'instruction': 'Rank plausible learning gaps; separate observation from hypothesis. State uncertainty and propose a probe.'
        }, {'priority_competency': 'one competency key or none', 'observed_gap': 'string',
            'hypothesis': 'string', 'uncertainty': 'string', 'diagnostic_probe': 'string'})
        priority = diagnostic['priority_competency']
        if priority not in COMPETENCIES and priority != 'none':
            raise ValueError('Invalid priority')
        if priority != 'none' and next(item for item in criteria if item['competency'] == priority)['score'] == 4:
            raise ValueError('Priority already mastered by rubric')
        if priority == 'none':
            return {'student': student, 'session': session, 'assessment': assessment,
                    'diagnosis': diagnostic, 'status': 'no_intervention'}
        instruction = self._call(student, session, 'instruction_agent', {
            'diagnosis': diagnostic, 'competency': COMPETENCIES[priority], 'submission': submission,
            'instruction': 'Produce an explanation, worked example on a DIFFERENT scenario, guided question and independent practice prompt. Do not reveal reassessment answer.'
        }, {'strategy': 'string', 'explanation': 'string', 'worked_example': 'string',
            'guided_question': 'string', 'practice_prompt': 'string'})
        reassessment = self._call(student, session, 'reassessment_author_agent', {
            'target_competency': priority, 'diagnosis': diagnostic, 'instructional_content': instruction,
            'instruction': 'Create a novel transfer question unrelated to original submission or worked example. Supply an analytic scoring guide and expected evidence.'
        }, {'question': 'string', 'scoring_guide': 'string', 'expected_evidence': 'string'})
        self.store.add(student, session, 'awaiting_student_response', {'competency': priority})
        return {'student': student, 'session': session, 'assessment': assessment,
                'diagnosis': diagnostic, 'instruction': instruction,
                'reassessment': {'question': reassessment['question']}, 'status': 'awaiting_response'}

    def respond(self, student, session, answer):
        events = self.store.events(student, session)
        if not events or events[-1]['stage'] != 'awaiting_student_response':
            raise ValueError('No pending reassessment for this session')
        question = next(item['payload'] for item in events if item['stage'] == 'reassessment_author_agent')
        assessment = next(item['payload'] for item in events if item['stage'] == 'assessment_agent')
        diagnosis = next(item['payload'] for item in events if item['stage'] == 'diagnostic_agent')
        self.store.add(student, session, 'student_reassessment_response', {'answer': answer})
        evaluation = self._call(student, session, 'reassessment_evaluator_agent', {
            'question': question, 'answer': answer, 'target_competency': diagnosis['priority_competency'],
            'initial_assessment': assessment,
            'instruction': 'Evaluate against scoring guide. State exact evidence, limits, and whether another unseen item is needed. Do not equate one response with durable mastery.'
        }, {'score': 'integer 0 to 4', 'evidence': 'string', 'feedback': 'string',
            'remaining_gap': 'string', 'next_step': 'string'})
        if type(evaluation['score']) is not int or not 0 <= evaluation['score'] <= 4:
            raise ValueError('Invalid reassessment score')
        self.store.add(student, session, 'review_queue',
                       {'requires_instructor_review': True, 'reassessment_score': evaluation['score']})
        return {'student': student, 'session': session, 'evaluation': evaluation,
                'status': 'instructor_review_required'}

    def cohort(self):
        assessments = [event for event in self.store.events() if event['stage'] == 'assessment_agent']
        diagnostics = [event for event in self.store.events() if event['stage'] == 'diagnostic_agent']
        if not assessments:
            return {'status': 'no_data'}
        return self.model.complete('cohort_intelligence_agent', {
            'assessments': [event['payload'] for event in assessments],
            'diagnoses': [event['payload'] for event in diagnostics],
            'instruction': 'Aggregate evidence-based difficulties; recommend instructor-reviewable changes. Do not evaluate individual students.'
        }, {'patterns': 'list', 'course_improvements': 'list', 'limitations': 'string'})


def load_submission(folder):
    path = pathlib.Path(folder)
    files = {}
    for name in ['spec.json', 'README.md', 'ai_log.jsonl']:
        file = path / name
        files[name] = file.read_text()[:15000] if file.exists() else '[MISSING]'
    return files
