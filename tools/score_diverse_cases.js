/* Score diverse problem statements with the shipped problem-framing pack. No model calls. */
'use strict';
const fs = require('fs');
const path = require('path');
const engine = require('../docs/rubric_engine.js');

const root = path.join(__dirname, '..');
const pack = JSON.parse(fs.readFileSync(path.join(root, 'docs/data/rubric_packs/problem-framing.json'), 'utf8'));
const cases = JSON.parse(fs.readFileSync(path.join(root, 'data/diverse_synthetic_cases.json'), 'utf8'));
const rows = cases.map(row => {
  const evaluation = engine.evaluate(pack, row.problem_statement, 'initial');
  const byId = {};
  evaluation.criteria.forEach(item => { byId[item.id] = item; });
  return {
    student_id: row.student_id,
    specific_user: byId.specific_user.score,
    measurable_constraint: byId.measurable_constraint.score,
    user_evidence: engine.evidenceSummary(byId.specific_user),
    constraint_evidence: engine.evidenceSummary(byId.measurable_constraint)
  };
});
process.stdout.write(JSON.stringify(rows));
