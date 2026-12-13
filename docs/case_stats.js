/* Distinct-case count for repeated V9 runs. Shared with Node tests. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.LILCaseStats = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  function fold(value) {
    return String(value || '').toLowerCase().replace(/\d+/g, '#').replace(/\s+/g, ' ').trim();
  }

  function caseKey(record) {
    return [record && record.competency || '', fold(record && record.evidence), fold(record && record.gap)].join('\u001f');
  }

  function distinctCases(records) {
    var seen = new Set();
    (records || []).forEach(function (record) { seen.add(caseKey(record)); });
    return seen.size;
  }

  function disclosure(records) {
    var runs = (records || []).length;
    var distinct = distinctCases(records);
    var noun = distinct === 1 ? 'case' : 'cases';
    var runWord = runs === 1 ? 'run' : 'runs';
    return distinct + ' distinct ' + noun + ', repeated across ' + runs + ' ' + runWord;
  }

  return {fold: fold, caseKey: caseKey, distinctCases: distinctCases, disclosure: disclosure};
});
