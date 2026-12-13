"""Deterministic stress test for the 20 diverse synthetic problem statements.

Scores each statement with the problem-framing Rubric Pack (Node engine) and
runs the V9 validator only in approved-instruction mode. No language model is
loaded and no model feedback is written.
"""
import argparse
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SOURCE = ROOT / 'data' / 'diverse_synthetic_cases.json'
PAGES_COPY = ROOT / 'docs' / 'data' / 'diverse_synthetic_cases.json'
SUMMARY_PATH = ROOT / 'docs' / 'data' / 'diverse_case_check.json'

# A designed gap matches only on this strict reading of the 0/2/4 scale.
# Missing means score 0, a general audience means 2, and a complete element means 4.
EXPECTATIONS = {
    'Missing measurable constraint': 'specific user score is 2 or 4, and measurable constraint score is 0',
    'Audience too broad': 'specific user score is 2, and measurable constraint score is 4',
    'No observed problem-framing gap': 'specific user score is 4, and measurable constraint score is 4',
    'Audience and measurable constraint missing': 'specific user score is 0, and measurable constraint score is 0',
}


def score_with_rubric():
    completed = subprocess.run(
        ['node', str(ROOT / 'tools' / 'score_diverse_cases.js')],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    rows = json.loads(completed.stdout)
    if not isinstance(rows, list):
        raise RuntimeError('Rubric scorer did not return a list')
    return {row['student_id']: row for row in rows}


def aligned(gap, user, limit):
    if gap == 'Missing measurable constraint':
        return user in (2, 4) and limit == 0
    if gap == 'Audience too broad':
        return user == 2 and limit == 4
    if gap == 'No observed problem-framing gap':
        return user == 4 and limit == 4
    if gap == 'Audience and measurable constraint missing':
        return user == 0 and limit == 0
    raise ValueError('Unknown designed gap: ' + gap)


def mismatch_text(gap, user, limit, user_evidence, constraint_evidence):
    problems = []
    if gap == 'Missing measurable constraint':
        if user not in (2, 4):
            problems.append(f'specific user scored {user} (expected 2 or 4). Evidence: {user_evidence}')
        if limit != 0:
            problems.append(f'measurable constraint scored {limit} (expected 0). Evidence: {constraint_evidence}')
    elif gap == 'Audience too broad':
        if user != 2:
            problems.append(f'specific user scored {user} (expected 2). Evidence: {user_evidence}')
        if limit != 4:
            problems.append(f'measurable constraint scored {limit} (expected 4). Evidence: {constraint_evidence}')
    elif gap == 'No observed problem-framing gap':
        if user != 4:
            problems.append(f'specific user scored {user} (expected 4). Evidence: {user_evidence}')
        if limit != 4:
            problems.append(f'measurable constraint scored {limit} (expected 4). Evidence: {constraint_evidence}')
    elif gap == 'Audience and measurable constraint missing':
        if user != 0:
            problems.append(f'specific user scored {user} (expected 0). Evidence: {user_evidence}')
        if limit != 0:
            problems.append(f'measurable constraint scored {limit} (expected 0). Evidence: {constraint_evidence}')
    return ' '.join(problems)


def run_benchmark():
    legacy = ROOT / "archive" / "legacy"
    if str(legacy) not in sys.path:
        sys.path.insert(0, str(legacy))
    import v9_feedback

    source = json.loads(SOURCE.read_text(encoding='utf-8'))
    pages = json.loads(PAGES_COPY.read_text(encoding='utf-8'))
    if source != pages:
        raise RuntimeError('data/diverse_synthetic_cases.json and docs/data/diverse_synthetic_cases.json differ')
    if len(source) != 20:
        raise RuntimeError('Expected 20 diverse synthetic cases')
    scores = score_with_rubric()
    v9_cases = [{
        'student_id': row['student_id'],
        'competency': 'problem',
        'submission_excerpt': row['problem_statement'],
        'observed_gap': row['designed_gap'],
    } for row in source]
    # model=None keeps run() on the approved fallback. It does not call QwenFeedback.
    v9_records = v9_feedback.run(v9_cases, model=None)
    if len(v9_records) != len(source):
        raise RuntimeError('V9 did not return one record per diverse case')
    fallback = v9_feedback.approved_feedback('problem')
    cases = []
    fallback_passed = 0
    for row, record in zip(source, v9_records):
        if record.get('mode') != 'approved_instruction_only' or record.get('ai_status') != 'not_requested':
            raise RuntimeError('V9 left approved-instruction mode for ' + row['student_id'])
        if 'raw_ai_feedback' in record or record.get('feedback') != fallback:
            raise RuntimeError('Model feedback appeared without a model for ' + row['student_id'])
        quality = v9_feedback.quality(fallback, record)
        if quality['passed']:
            fallback_passed += 1
        scored = scores.get(row['student_id'])
        if not scored:
            raise RuntimeError('Rubric engine skipped ' + row['student_id'])
        user = scored['specific_user']
        limit = scored['measurable_constraint']
        ok = aligned(row['designed_gap'], user, limit)
        cases.append({
            'student_id': row['student_id'],
            'problem_statement': row['problem_statement'],
            'designed_gap': row['designed_gap'],
            'specific_user': user,
            'measurable_constraint': limit,
            'user_evidence': scored['user_evidence'],
            'constraint_evidence': scored['constraint_evidence'],
            'aligned': ok,
            'mismatch': '' if ok else mismatch_text(row['designed_gap'], user, limit, scored['user_evidence'], scored['constraint_evidence']),
            'v9_mode': record['mode'],
            'v9_ai_status': record['ai_status'],
            'raw_model_feedback_present': False,
            'fallback_quality_passed': bool(quality['passed']),
        })
    aligned_count = sum(1 for row in cases if row['aligned'])
    mismatch_ids = [row['student_id'] for row in cases if not row['aligned']]
    distinct_statements = len({row['problem_statement'] for row in source})
    summary = {
        'schema_version': '1.0',
        'generated_by': 'tools/diverse_case_benchmark.py',
        'source': 'data/diverse_synthetic_cases.json',
        'sources_match': True,
        'rubric_pack': 'problem-framing',
        'llm_invoked': False,
        'model_outputs_fabricated': False,
        'case_count': len(cases),
        'distinct_statements': distinct_statements,
        'aligned_count': aligned_count,
        'mismatch_count': len(mismatch_ids),
        'mismatch_ids': mismatch_ids,
        'v9_mode': 'approved_instruction_only',
        'v9_ai_status': 'not_requested',
        'fallback_quality_passed': fallback_passed,
        'fallback_quality_failed': len(cases) - fallback_passed,
        'expectation': 'A designed gap matches only when missing elements score 0, a general audience scores 2, and a complete element scores 4.',
        'expectation_rules': EXPECTATIONS,
        'headline': (
            f'{len(cases)} distinct synthetic problem statements were scored by the problem-framing rubric pack '
            f'(deterministic Tier 1). {aligned_count} of {len(cases)} designed gaps matched those scores. '
            f'No language model was called and no model feedback was written. '
            f'V9 ran in approved-instruction-only mode for all {len(cases)} cases; '
            f'the shared fallback passed quality checks {fallback_passed} times. '
            f'This is not a model-acceptance rate.'
        ),
        'limitations': [
            'No model feedback was generated for these 20 statements.',
            'V9 evidence-consistency patterns were written for the original repeated excerpts (club treasurers, "Open the file", and an AI chart log). They were applied only to the approved fallback text, not to invented model output.',
            (
                'All designed gaps on this synthetic set matched the problem-framing rubric pack. '
                'That is deterministic pattern coverage, not evidence of learning.'
                if aligned_count == len(cases)
                else 'Designed-gap mismatches are deterministic pattern-coverage limits in the problem-framing rubric pack.'
            ),
        ],
        'cases': cases,
    }
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description='Score diverse synthetic cases without calling a model.')
    parser.add_argument('--write', action='store_true', help='Write docs/data/diverse_case_check.json')
    parser.add_argument('--check', action='store_true', help='Exit 1 if the published summary differs')
    args = parser.parse_args(argv)
    summary = run_benchmark()
    if args.write:
        SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        print(f'Wrote {SUMMARY_PATH}')
    if args.check:
        published = json.loads(SUMMARY_PATH.read_text(encoding='utf-8'))
        if published != summary:
            print('Published diverse-case summary is stale. Re-run with --write.', file=sys.stderr)
            return 1
        print('Published diverse-case summary matches a fresh run.')
    if not args.write and not args.check:
        print(json.dumps({k: summary[k] for k in ('case_count', 'aligned_count', 'mismatch_ids', 'llm_invoked', 'fallback_quality_passed')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
