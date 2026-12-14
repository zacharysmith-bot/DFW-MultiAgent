'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const router = require('../docs/router.js');
const stats = require('../docs/case_stats.js');
const ratings = require('../docs/ratings.js');

const root = path.join(__dirname, '..');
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

function memoryStorage(initial) {
  const data = Object.assign({}, initial || {});
  return {
    getItem(key) { return Object.prototype.hasOwnProperty.call(data, key) ? data[key] : null; },
    setItem(key, value) { data[key] = String(value); },
    removeItem(key) { delete data[key]; }
  };
}

test('hash routes round-trip the practice, journey, instructor, builder, and observatory views', () => {
  assert.strictEqual(router.parse('#practice?pack=problem-framing').view, 'experience');
  assert.strictEqual(router.parse('#practice?pack=problem-framing').pack, 'problem-framing');
  assert.strictEqual(router.build({view: 'experience', pack: 'investment-memo'}), '#practice?pack=investment-memo');
  assert.strictEqual(router.build(router.parse('#experience?pack=readme-communication')), '#practice?pack=readme-communication');
  assert.strictEqual(router.parse('#overview').view, 'overview');
  assert.strictEqual(router.parse('#design').view, 'design');
  assert.strictEqual(router.parse('#results?fixture=sample').view, 'results');
  assert.strictEqual(router.parse('#results?fixture=sample').fixture, 'sample');
  assert.strictEqual(router.build({view: 'results', fixture: 'sample'}), '#results?fixture=sample');
  assert.strictEqual(router.parse('#canvas').view, 'canvas');
  assert.deepStrictEqual(
    router.parse('#journey?student=S05'),
    {view: 'journey', student: 'S05', caseId: '', pack: '', competency: '', status: '', q: '', fixture: ''}
  );
  assert.strictEqual(router.build({view: 'journey', student: 'S05'}), '#journey?student=S05');
  assert.strictEqual(router.build({view: 'instructor'}), '#instructor');
  assert.strictEqual(router.build({view: 'instructor', competency: 'problem', status: 'rejected', q: 'S01'}), '#instructor?competency=problem&status=rejected&q=S01');
  assert.strictEqual(router.build({view: 'builder'}), '#builder');
  assert.strictEqual(router.build({view: 'research'}), '#research');
  assert.strictEqual(router.build({view: 'observatory', caseId: 'S02'}), '#observatory?case=S02');
  assert.strictEqual(router.build({view: 'observatory'}), '#observatory');
  assert.strictEqual(router.parse('').view, '');
  assert.strictEqual(router.parse('#nope').view, '');
  assert.strictEqual(router.parse('#journey?student=../x').student, '');
  assert.strictEqual(router.parse('#instructor?competency=made-up').competency, '');
});

test('distinct-case disclosure counts repeated V9 patterns, not run ids', () => {
  const records = JSON.parse(fs.readFileSync(path.join(root, 'docs/data/demo_records.json'), 'utf8'));
  assert.strictEqual(records.length, 20);
  assert.strictEqual(stats.distinctCases(records), 3);
  assert.strictEqual(stats.disclosure(records), '3 distinct cases, repeated across 20 runs');
  const unique = records.map((record, index) => Object.assign({}, record, {evidence: 'case ' + 'x'.repeat(index + 1), gap: 'gap ' + 'y'.repeat(index + 1)}));
  assert.strictEqual(stats.distinctCases(unique), 20);
  assert.strictEqual(stats.disclosure([{competency: 'problem', evidence: 'One', gap: 'A'}]), '1 distinct case, repeated across 1 run');
});

test('instructor ratings persist, count complete cases, and export CSV', () => {
  const storage = memoryStorage();
  assert.deepStrictEqual(ratings.load(storage), {});
  const store = {
    S01: {accuracy: 5, relevance: 4, actionability: 3, note: 'Checked the quote'},
    S02: {accuracy: 2, relevance: null, actionability: 1, note: ''},
    S09: {accuracy: 9, relevance: 1, actionability: 1, note: ''},
    '../nope': {accuracy: 5, relevance: 5, actionability: 5, note: 'drop me'}
  };
  assert.strictEqual(ratings.save(storage, store), true);
  const loaded = ratings.load(storage);
  assert.strictEqual(loaded.S01.note, 'Checked the quote');
  assert.strictEqual(loaded.S02.relevance, null);
  assert.strictEqual(loaded.S09.accuracy, null);
  assert.strictEqual(loaded['../nope'], undefined);
  assert.strictEqual(ratings.ratedCount(loaded, ['S01', 'S02', 'S03']), 1);
  assert.strictEqual(ratings.progressLabel(1, 20), 'Rated 1 of 20');
  const csv = ratings.toCsv([
    {student_id: 'S01', competency: 'problem', validation: 'evidence_rejected'},
    {student_id: 'S02', competency: 'communication', validation: 'accepted'}
  ], loaded);
  assert.ok(csv.startsWith('student_id,competency,validation,accuracy,relevance,actionability,note\n'));
  assert.ok(csv.includes('S01,problem,evidence_rejected,5,4,3,Checked the quote'));
  assert.ok(csv.includes('S02,communication,accepted,2,,1,'));
  const quoted = ratings.toCsv([
    {student_id: 'S03', competency: 'ai_use', validation: 'quality_rejected'}
  ], {S03: {accuracy: 1, relevance: 1, actionability: 1, note: 'He said "no", then paused'}});
  assert.ok(quoted.includes('"He said ""no"", then paused"'));
  const formula = ratings.toCsv([
    {student_id: 'S04', competency: 'problem', validation: 'accepted'}
  ], {S04: {accuracy: 1, relevance: 1, actionability: 1, note: '=SUM(A1)'}});
  assert.ok(formula.includes("'=SUM(A1)"));
  assert.strictEqual(ratings.clear(storage), true);
  assert.deepStrictEqual(ratings.load(storage), {});
  assert.strictEqual(ratings.load(memoryStorage({[ratings.KEY]: '{'})).constructor, Object);
});

test('static page exposes the new entry points without innerHTML assignment', () => {
  const html = fs.readFileSync(path.join(root, 'docs/index.html'), 'utf8');
  assert.ok(html.includes('data-view="experience"'));
  assert.ok(html.includes('Student Practice'));
  assert.ok(html.includes('Instructor Review'));
  assert.ok(html.includes('id="statGrid"'));
  assert.ok(html.includes('id="compareTable"'));
  assert.ok(html.includes('What this shows'));
  assert.ok(html.includes('id="runLimits"'));
  assert.ok(html.includes('id="fullLoop"'));
  assert.ok(html.includes('Full loop (heldout_v2)'));
  assert.ok(html.includes('id="loopTable"'));
  assert.ok(html.includes('No results yet - run pending'));
  assert.ok(html.includes('id="resultsEmpty"'));
  assert.ok(html.includes('id="fixtureBanner"'));
  assert.ok(html.includes('id="sampleDisclosure"'));
  assert.ok(html.includes('id="caseEvidence"'));
  assert.ok(html.includes('id="exportRatings"'));
  assert.ok(html.includes('id="resetRatings"'));
  assert.ok(html.includes('data-lil-experiments'));
  assert.ok(html.includes('href="experiments.html"'));
  assert.ok(!html.includes('<th>Review</th>'));
  assert.ok(html.includes('ux.css'));
  assert.ok(!html.includes('fixture-model'));
  const css = fs.readFileSync(path.join(root, 'docs/ux.css'), 'utf8');
  assert.ok(css.includes('min-height:24px'));
  assert.ok(css.includes('#instructor tr{'));
  ['docs/app.js', 'docs/router.js', 'docs/case_stats.js', 'docs/ratings.js', 'docs/lab3-link.js', 'docs/results.js', 'docs/ux.css'].forEach(file => {
    assert.ok(!fs.readFileSync(path.join(root, file), 'utf8').includes('innerHTML'), file);
  });
});

if (!process.exitCode) console.log(passed + ' lab UX tests passed');
