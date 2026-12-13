'use strict';
const assert = require('assert');
const {score} = require('../docs/practice-check.js');

function hit(result, label) {
  const found = result.signals.find(item => item.label === label);
  assert.ok(found, 'missing signal ' + label);
  return found;
}

function assertDetected(result, label, snippet) {
  const found = hit(result, label);
  assert.strictEqual(found.detected, true, label + ' should be detected in ' + JSON.stringify(result.signals));
  assert.ok(found.evidence, label + ' should show the matched phrase');
  if (snippet) assert.ok(found.evidence.includes(snippet), found.evidence + ' should include ' + snippet);
}

function assertMissing(result, label) {
  const found = hit(result, label);
  assert.strictEqual(found.detected, false, label + ' should not be detected; evidence=' + found.evidence);
  assert.strictEqual(found.evidence, '');
}

// Strong answers, including forms the old checker missed.
const treasurer = score('problem', 'The club treasurer must track a $250 event budget before Friday.', false);
assert.strictEqual(treasurer.met, true);
assertDetected(treasurer, 'Specific user', 'treasurer');
assertDetected(treasurer, 'Measurable constraint', '$250');

const weeks = score('problem', 'The food pantry coordinator can schedule two weeks of coverage.', false);
assert.strictEqual(weeks.met, true);
assertDetected(weeks, 'Measurable constraint', 'two weeks');

const percent = score('problem', 'The pantry coordinator must keep food waste under 15% each week.', false);
assert.strictEqual(percent.met, true);
assertDetected(percent, 'Measurable constraint', '15%');

const receipts = score('problem', 'The club treasurer will log 12 receipts by Friday.', false);
assert.strictEqual(receipts.met, true);
assertDetected(receipts, 'Measurable constraint', '12 receipts');

const cap = score('problem', 'The food pantry coordinator must schedule no more than 8 volunteer shifts each week.', false);
assert.strictEqual(cap.met, true);
assertDetected(cap, 'Measurable constraint', '8');

// Bare "student" is not a specific audience, and a denied check is not a check.
const bareStudent = score('problem', 'A student needs help with 5 hours of planning.', false);
assert.strictEqual(bareStudent.met, false);
assertMissing(bareStudent, 'Specific user');
assertDetected(bareStudent, 'Measurable constraint', '5');

const deniedBudget = score('problem', 'The treasurer does not have a $250 budget.', false);
assert.strictEqual(deniedBudget.met, false);
assertDetected(deniedBudget, 'Specific user', 'treasurer');
assertMissing(deniedBudget, 'Measurable constraint');

const adultLearners = score('problem', 'Adult learners with evening classes could use a course planner to manage a 90-minute commute.', false);
assert.strictEqual(adultLearners.met, true);
assertDetected(adultLearners, 'Specific user', 'adult learners');
assertDetected(adultLearners, 'Measurable constraint', '90-minute');

const applications = score('problem', 'This project helps people manage five applications due Friday.', false);
assert.strictEqual(applications.met, false);
assertMissing(applications, 'Specific user');
assertDetected(applications, 'Measurable constraint', 'five applications');

const shiftHandoff = score('problem', 'This project helps people manage a 30-minute shift handoff.', false);
assert.strictEqual(shiftHandoff.met, false);
assertDetected(shiftHandoff, 'Measurable constraint', '30-minute');

const volunteerCount = score('problem', 'This project helps people manage 18 volunteer shifts per week.', false);
assert.strictEqual(volunteerCount.met, false);
assertMissing(volunteerCount, 'Specific user');
assertDetected(volunteerCount, 'Measurable constraint', '18');

const volunteerRole = score('problem', 'An event dashboard will help local nonprofit volunteers.', false);
assert.strictEqual(volunteerRole.met, false);
assertDetected(volunteerRole, 'Specific user', 'volunteers');
assertMissing(volunteerRole, 'Measurable constraint');

const budgetTracker = score('problem', 'We will build a budget tracker to improve everything.', false);
assert.strictEqual(budgetTracker.met, false);
assertMissing(budgetTracker, 'Specific user');
assertMissing(budgetTracker, 'Measurable constraint');

const timeTool = score('problem', 'We will build a time-management tool to improve everything.', false);
assert.strictEqual(timeTool.met, false);
assertMissing(timeTool, 'Measurable constraint');

const bareLearner = score('problem', 'A learner needs help with 5 hours of planning.', false);
assert.strictEqual(bareLearner.met, false);
assertMissing(bareLearner, 'Specific user');
assertDetected(bareLearner, 'Measurable constraint', '5');

const sheets = score('communication', 'Open attendance.xlsx in Google Sheets. First navigate to the Attendance sheet and type the date.', true);
assert.strictEqual(sheets.met, true);
assertDetected(sheets, 'Correct file', 'attendance.xlsx');
assertDetected(sheets, 'Application', 'google sheets');
assertDetected(sheets, 'First action', 'navigate');

const numbers = score('communication', 'Open shifts.xlsx in Numbers. First select the Schedule sheet and enter the date.', false);
assert.strictEqual(numbers.met, true);
assertDetected(numbers, 'Application', 'numbers');
assertDetected(numbers, 'First action', 'select');

const notOpened = score('communication', 'Do not open attendance.xlsx in Excel.', true);
assert.strictEqual(notOpened.met, false);
assertMissing(notOpened, 'Correct file');
assertMissing(notOpened, 'Application');

const checked = score('ai_use', 'I asked AI for a chart. I checked the totals against the spreadsheet and corrected the labels.', false);
assert.strictEqual(checked.met, true);
assertDetected(checked, 'AI task', 'asked');
assertDetected(checked, 'Human decision', 'checked');
assertDetected(checked, 'Concrete check', 'totals');

const neverChecked = score('ai_use', 'I asked AI for a chart. I never checked the totals.', false);
assert.strictEqual(neverChecked.met, false);
assertDetected(neverChecked, 'AI task');
assertMissing(neverChecked, 'Human decision');

const didNotVerify = score('ai_use', 'I asked AI to suggest a chart for the report. I did not verify the data.', false);
assert.strictEqual(didNotVerify.met, false);
assertMissing(didNotVerify, 'Human decision');
assertMissing(didNotVerify, 'Concrete check');

const contrast = score('ai_use', 'I asked AI for a summary table. I did not verify the draft, but I checked the totals against the spreadsheet.', false);
assert.strictEqual(contrast.met, true);
assertDetected(contrast, 'Human decision', 'checked');
assertDetected(contrast, 'Concrete check', 'totals');

console.log('practice checker sample responses passed');
