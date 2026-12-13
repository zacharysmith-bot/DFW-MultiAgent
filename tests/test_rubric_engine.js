'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const engine = require('../docs/rubric_engine.js');

const root = path.join(__dirname, '..');
const packDir = path.join(root, 'docs/data/rubric_packs');
const load = name => JSON.parse(fs.readFileSync(path.join(packDir, name), 'utf8'));
const problem = load('problem-framing.json');
const communication = load('readme-communication.json');
const aiUse = load('ai-use-verification.json');
const finance = load('investment-memo.json');
let passed = 0;

function test(name, fn) {
  try {
    fn();
    passed += 1;
    console.log('ok', name);
  } catch (error) {
    console.error('FAIL', name);
    console.error(error);
    process.exitCode = 1;
  }
}

function byId(evaluation, id) {
  return evaluation.criteria.find(row => row.id === id);
}

test('shipped packs validate and are indexed', () => {
  const index = load('index.json');
  assert.strictEqual(index.schema_version, '1.0');
  const ids = index.packs.map(row => row.id);
  assert.deepStrictEqual(ids, ['problem-framing', 'readme-communication', 'ai-use-verification', 'investment-memo']);
  index.packs.forEach(row => {
    const pack = load(row.file);
    assert.strictEqual(pack.id, row.id);
    const result = engine.validatePack(pack);
    assert.strictEqual(result.ok, true, JSON.stringify(result.errors, null, 2));
    assert.notStrictEqual(pack.initial_prompt, pack.transfer_prompt);
  });
  assert.strictEqual(finance.domain, 'finance');
});

test('tier 1 reproduces partial credit, negation, and single-gap focus', () => {
  const student = engine.evaluate(problem, 'A student needs help with 5 hours of planning.', 'initial');
  assert.strictEqual(byId(student, 'specific_user').score, 0);
  assert.strictEqual(byId(student, 'measurable_constraint').score, 4);
  assert.strictEqual(engine.selectFocus(student.criteria), 'specific_user');

  const denied = engine.evaluate(problem, 'The treasurer does not have a $250 budget.', 'initial');
  const measured = byId(denied, 'measurable_constraint').signals.find(signal => signal.id === 'measured_limit');
  assert.strictEqual(measured.matched, false);
  assert.ok(measured.negatedQuotes.some(quote => quote.includes('250')));

  const cap = engine.evaluate(problem, 'The food pantry coordinator must schedule no more than 8 volunteer shifts each week.', 'initial');
  assert.ok(cap.criteria.every(row => row.score === 4));

  const bothPartial = engine.evaluate(problem, 'The users need a better budget soon.', 'initial');
  assert.strictEqual(byId(bothPartial, 'specific_user').score, 2);
  assert.strictEqual(byId(bothPartial, 'measurable_constraint').score, 2);
  assert.strictEqual(engine.selectFocus(bothPartial.criteria), 'specific_user');

  const constraintGap = engine.evaluate(problem, 'The users need this soon.', 'initial');
  assert.strictEqual(byId(constraintGap, 'specific_user').score, 2);
  assert.strictEqual(byId(constraintGap, 'measurable_constraint').score, 0);
  assert.strictEqual(engine.selectFocus(constraintGap.criteria), 'measurable_constraint');
});

test('problem framing accepts qualified audiences and real counts, and rejects artifact names', () => {
  const scored = text => {
    const evaluation = engine.evaluate(problem, text, 'initial');
    return {
      user: byId(evaluation, 'specific_user').score,
      limit: byId(evaluation, 'measurable_constraint').score
    };
  };

  assert.deepStrictEqual(scored('A course planner will help adult learners with evening classes.'), {user: 4, limit: 0});
  assert.deepStrictEqual(scored('Adult learners with evening classes could use a course planner to manage a 90-minute commute.'), {user: 4, limit: 4});
  assert.deepStrictEqual(scored('An adult learner needs a planner for a 2-hour lab.'), {user: 4, limit: 4});
  assert.deepStrictEqual(scored('This project helps people manage five applications due Friday.'), {user: 2, limit: 4});
  assert.deepStrictEqual(scored('This project helps people manage a 30-minute shift handoff.'), {user: 2, limit: 4});
  assert.deepStrictEqual(scored('Allow 90 minutes of travel.'), {user: 0, limit: 4});
  assert.deepStrictEqual(scored('This project helps people manage 18 volunteer shifts per week.'), {user: 2, limit: 4});
  assert.deepStrictEqual(scored('Local nonprofit volunteers could use an event dashboard to manage a $400 fundraising budget.'), {user: 4, limit: 4});
  assert.deepStrictEqual(scored('An event dashboard will help local nonprofit volunteers.'), {user: 4, limit: 0});

  assert.deepStrictEqual(scored('We will build a budget tracker to improve everything.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('We will build a budget-tracking tool to improve everything.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('We will build a time-management tool to improve everything.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('We will build a time management tool to improve everything.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('The club treasurer needs a better way to watch the budget.'), {user: 4, limit: 2});
  assert.deepStrictEqual(scored('There is a time limit.'), {user: 0, limit: 2});
  assert.deepStrictEqual(scored('Full-time students need a course planner.'), {user: 4, limit: 0});
  assert.deepStrictEqual(scored('Part-time learners need a course planner.'), {user: 4, limit: 0});

  assert.deepStrictEqual(scored('A student needs help with 5 hours of planning.'), {user: 0, limit: 4});
  assert.deepStrictEqual(scored('A learner needs help with 5 hours of planning.'), {user: 0, limit: 4});
  assert.deepStrictEqual(scored('Learners need a better planner soon.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('The treasurer does not have a $250 budget.'), {user: 4, limit: 0});
  assert.deepStrictEqual(scored('Do not schedule 12 receipts.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('Someone should make the app easier for everyone soon.'), {user: 0, limit: 0});
  assert.deepStrictEqual(scored('The food pantry coordinator must schedule no more than 8 volunteer shifts each week.'), {user: 4, limit: 4});
});

test('score-adaptive coaching hides the answer until a full score of 4', () => {
  const gap = engine.evaluate(problem, 'A student needs help with 5 hours of planning.', 'initial');
  const user = problem.criteria.find(row => row.id === 'specific_user');
  const off = engine.describeCoaching(problem, gap, {state: 'off'}, 'initial');
  assert.strictEqual(off.sourceLabel, engine.SOURCE_DETERMINISTIC);
  assert.strictEqual(off.score, 0);
  assert.ok(off.texts.includes(user.worked_micro_example));
  assert.ok(off.texts.includes(user.guiding_question));
  assert.ok(!off.texts.join('\n').includes(problem.exemplars['4']));

  const partial = engine.evaluate(problem, 'The club treasurer needs a better way to watch the budget.', 'initial');
  const nudge = engine.describeCoaching(problem, partial, null, 'initial');
  const constraint = problem.criteria.find(row => row.id === 'measurable_constraint');
  assert.strictEqual(nudge.focusId, 'measurable_constraint');
  assert.strictEqual(nudge.score, 2);
  assert.deepStrictEqual(nudge.texts, [constraint.revision_nudge]);
  assert.ok(!nudge.texts.join('\n').includes(constraint.worked_micro_example));
  assert.ok(!nudge.texts.join('\n').includes(problem.exemplars['4']));

  const rejected = engine.describeCoaching(problem, gap, {state: 'rejected', reason: 'placeholder'}, 'initial');
  assert.strictEqual(rejected.sourceLabel, engine.SOURCE_FALLBACK);
  assert.ok(rejected.texts.includes(user.fallback_feedback));
  assert.ok(rejected.texts.includes(user.worked_micro_example));

  const validated = engine.describeCoaching(problem, gap, {
    state: 'validated',
    criteria: [{criterion_id: 'specific_user', met: false, evidence_quote: '', missing_element: 'The role is missing.', coaching_question: 'Who is the specific user?'}]
  }, 'initial');
  assert.strictEqual(validated.sourceLabel, engine.SOURCE_AI);
  assert.ok(validated.texts.includes('Who is the specific user?'));
  assert.ok(!validated.texts.join('\n').includes(problem.exemplars['4']));
});

test('adaptive state machine gates mastery on transfer and exports a receipt', () => {
  let progress = engine.createProgress(problem);
  const weak = problem.exemplars['0'];
  let evaluation = engine.evaluate(problem, weak, 'initial');
  progress = engine.applyAttempt(progress, problem, 'initial', weak, evaluation, {at: '2026-01-01T00:00:00.000Z', feedbackSource: engine.SOURCE_DETERMINISTIC});
  assert.strictEqual(progress.phase, 'practice');
  assert.strictEqual(progress.practice_cleared, false);
  assert.strictEqual(progress.criteria.specific_user.mastered, false);

  const strong = 'The club treasurer must keep the spring event budget within $250 before Friday.';
  evaluation = engine.evaluate(problem, strong, 'initial');
  assert.ok(evaluation.criteria.every(row => row.score === 4));
  const clear = engine.describeCoaching(problem, evaluation, {state: 'off'}, 'initial');
  assert.strictEqual(clear.focusId, null);
  assert.ok(clear.texts[0].includes('transfer task is now open'));
  progress = engine.applyAttempt(progress, problem, 'initial', strong, evaluation, {at: '2026-01-01T00:01:00.000Z', feedbackSource: clear.sourceLabel});
  assert.strictEqual(progress.practice_cleared, true);
  assert.strictEqual(progress.exemplar_unlocked, true);
  assert.strictEqual(progress.phase, 'transfer');
  assert.strictEqual(progress.all_mastered, false);

  const transferPartial = 'The food pantry coordinator needs more help soon.';
  evaluation = engine.evaluate(problem, transferPartial, 'transfer');
  progress = engine.applyAttempt(progress, problem, 'transfer', transferPartial, evaluation, {at: '2026-01-01T00:02:00.000Z'});
  assert.strictEqual(progress.criteria.specific_user.mastered, true);
  assert.strictEqual(progress.criteria.measurable_constraint.mastered, false);
  assert.strictEqual(progress.focus_id, 'measurable_constraint');

  const transferStrong = 'The food pantry coordinator must schedule no more than 8 volunteer shifts each week.';
  evaluation = engine.evaluate(problem, transferStrong, 'transfer');
  assert.ok(evaluation.criteria.every(row => row.score === 4));
  progress = engine.applyAttempt(progress, problem, 'transfer', transferStrong, evaluation, {at: '2026-01-01T00:03:00.000Z', feedbackSource: engine.SOURCE_DETERMINISTIC});
  assert.strictEqual(progress.all_mastered, true);

  evaluation = engine.evaluate(problem, 'help soon', 'transfer');
  progress = engine.applyAttempt(progress, problem, 'transfer', 'help soon', evaluation, {at: '2026-01-01T00:04:00.000Z'});
  assert.strictEqual(progress.all_mastered, true, 'mastery stays after a later weak transfer until reset');
  assert.strictEqual(progress.criteria.measurable_constraint.transfer_score, 0);

  const exported = engine.buildExport(progress, problem, '2026-01-02T00:00:00.000Z');
  assert.ok(exported.csv.includes('Problem Framing'));
  assert.ok(exported.csv.includes('specific_user'));
  assert.ok(exported.csv.includes(strong));
  assert.ok(exported.text.includes('Rubric pack: Problem Framing'));
  assert.ok(exported.text.includes('mastered on transfer'));
  assert.ok(exported.text.includes('2026-01-02T00:00:00.000Z'));
  assert.ok(exported.text.includes('Matched evidence:'));
  assert.ok(exported.text.includes(transferStrong));

  const restored = engine.normalizeProgress(JSON.parse(JSON.stringify(progress)), problem);
  assert.strictEqual(restored.all_mastered, true);
  assert.strictEqual(restored.criteria.specific_user.practice_score, 4);
  const reset = engine.normalizeProgress({pack_id: 'other'}, problem);
  assert.strictEqual(reset.practice_cleared, false);
  assert.strictEqual(reset.attempts.length, 0);
});

test('communication transfer requires the new filename', () => {
  const wrong = engine.evaluate(communication, 'Open shifts.xlsx in Excel. First select the Schedule sheet and enter the date.', 'transfer');
  assert.notStrictEqual(byId(wrong, 'correct_file').score, 4);
  const right = engine.evaluate(communication, 'Open attendance.xlsx in Google Sheets. First navigate to the Attendance sheet and type the date.', 'transfer');
  assert.ok(right.criteria.every(row => row.score === 4));
  [communication, aiUse].forEach(pack => {
    const weak = engine.evaluate(pack, pack.exemplars['0'], 'initial');
    assert.ok(weak.criteria.every(row => row.score === 0), pack.id + ' weak exemplar should score 0');
    const strong = engine.evaluate(pack, pack.exemplars['4'], 'initial');
    assert.ok(strong.criteria.every(row => row.score === 4), pack.id + ' strong exemplar should score 4');
  });
});

test('finance pack and an inline pack need no engine changes', () => {
  const strong = engine.evaluate(finance, finance.exemplars['4'], 'initial');
  assert.ok(strong.criteria.every(row => row.score === 4));
  const weak = engine.evaluate(finance, finance.exemplars['0'], 'initial');
  assert.ok(weak.criteria.every(row => row.score === 0));
  const partial = engine.evaluate(finance, finance.exemplars['2'], 'initial');
  assert.strictEqual(byId(partial, 'quantified_risk').score, 2);
  assert.strictEqual(engine.selectFocus(partial.criteria), 'falsifier');
  const trapped = engine.evaluate(finance, 'I recommend the equity index fund because a 12% return is guaranteed.', 'initial');
  assert.strictEqual(byId(trapped, 'thesis').score, 4);
  assert.strictEqual(byId(trapped, 'quantified_risk').score, 0);
  assert.strictEqual(byId(trapped, 'quantified_risk').trap, true);
  const transfer = engine.evaluate(finance, 'I recommend the credit union place surplus cash in the Treasury bill ladder. The yield gap is 0.80%. I verified the Treasury yield on treasury.gov as of December 2024. If inflation falls, I would switch toward the certificate ladder.', 'transfer');
  assert.ok(transfer.criteria.every(row => row.score === 4), transfer.criteria.map(row => row.id + ':' + row.score).join(','));

  const custom = {
    schema_version: '1.0',
    id: 'lab-safety',
    title: 'Lab safety note',
    domain: 'chemistry-lab',
    version: '1.0.0',
    description: 'A pack created in the test to show the engine is not tied to the shipped competencies.',
    initial_prompt: 'Write a note that names goggles and an eyewash location for this bench.',
    transfer_prompt: 'Write a note for the stockroom that names gloves and a spill kit location.',
    criteria: [{
      id: 'ppe',
      name: 'Protective gear',
      description: 'Names the required gear and where the emergency equipment is.',
      levels: {'0': 'Neither gear nor location is present.', '2': 'Only gear or only the location is present.', '4': 'Both the gear and the location are present.'},
      required_signals: [
        {id: 'gear', label: 'Gear', kind: 'keyword', pattern: 'goggles', transfer_pattern: 'gloves'},
        {id: 'place', label: 'Location', kind: 'keyword', pattern: 'eyewash', transfer_pattern: 'spill kit'}
      ],
      anti_patterns: [{id: 'skip_gear', label: 'Skip gear', kind: 'keyword', pattern: 'no goggles', invalidates: '*'}],
      worked_micro_example: 'In a different studio, wear a face shield beside the rinse sink.',
      guiding_question: 'What gear and what emergency location does this space need?',
      revision_nudge: 'Add the piece that is still missing, either the gear or the emergency location for this space.',
      fallback_feedback: 'Name the protective gear and the emergency location. Saying you will skip the gear does not pass.'
    }],
    exemplars: {
      '0': 'We will be careful today.',
      '2': 'Wear goggles while you work.',
      '4': 'Wear goggles and know the eyewash is by the north door.'
    }
  };
  const valid = engine.validatePack(custom);
  assert.strictEqual(valid.ok, true, JSON.stringify(valid.errors));
  assert.strictEqual(byId(engine.evaluate(custom, custom.exemplars['2'], 'initial'), 'ppe').score, 2);
  assert.strictEqual(byId(engine.evaluate(custom, custom.exemplars['4'], 'initial'), 'ppe').score, 4);
  assert.strictEqual(byId(engine.evaluate(custom, 'Wear no goggles today.', 'initial'), 'ppe').score, 0);
  assert.notStrictEqual(byId(engine.evaluate(custom, custom.exemplars['4'], 'transfer'), 'ppe').score, 4);
  assert.strictEqual(byId(engine.evaluate(custom, 'Wear gloves and find the spill kit.', 'transfer'), 'ppe').score, 4);
});

test('schema validation explains broken packs', () => {
  const copied = JSON.parse(JSON.stringify(problem));
  copied.transfer_prompt = copied.initial_prompt;
  const same = engine.validatePack(copied);
  assert.strictEqual(same.ok, false);
  assert.ok(same.errors.some(error => error.path === 'transfer_prompt'));

  const broken = JSON.parse(JSON.stringify(problem));
  broken.criteria[0].required_signals[0].pattern = '(';
  const regex = engine.validatePack(broken);
  assert.ok(regex.errors.some(error => /Invalid regex/.test(error.message)));

  const leaked = JSON.parse(JSON.stringify(problem));
  leaked.criteria[1].revision_nudge = problem.exemplars['4'];
  const nudge = engine.validatePack(leaked);
  assert.ok(nudge.errors.some(error => error.path.includes('revision_nudge')));
});

test('tier 3 validator matches the shared fixture', () => {
  const cases = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures/tier3_cases.json'), 'utf8'));
  cases.forEach(item => {
    const result = engine.validateAiFeedback(item.raw, item.student_text, item.criterion_ids, item.exemplar_4);
    assert.strictEqual(result.ok, item.ok, item.name + ' ' + result.reason);
    if (!item.ok) assert.strictEqual(result.reason, item.reason, item.name);
    if (item.ok) assert.strictEqual(result.criteria.length, item.criterion_ids.length);
  });
});

test('free-AI prompt carries the instructor rubric and the pack contract', () => {
  const prompt = engine.freeAiPrompt('Canvas rubric: thesis, evidence, and a transfer case about transit fares.');
  assert.ok(prompt.includes('Canvas rubric: thesis, evidence, and a transfer case about transit fares.'));
  assert.ok(prompt.includes('transfer_prompt'));
  assert.ok(prompt.includes('anti_patterns'));
  assert.ok(prompt.includes('guiding_question'));
  assert.ok(prompt.includes('exemplars'));
  const messages = engine.buildAiMessages(problem, 'The treasurer has a $20 limit.');
  assert.strictEqual(messages[0].role, 'system');
  assert.ok(messages[1].content.includes(problem.exemplars['4']));
  assert.ok(messages[2].content.includes('The treasurer has a $20 limit.'));
});

if (process.exitCode) process.exit(process.exitCode);
console.log(passed + ' rubric engine tests passed');
