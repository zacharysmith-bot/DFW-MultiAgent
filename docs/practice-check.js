/* Deterministic practice signals for the Learning Intervention Lab.
   Shared by the static site and tests/test_practice_check.js. No network, no model. */
(function (root) {
  'use strict';

  var NUMBER_WORDS = 'one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred';
  var UNITS = 'hours?|days?|weeks?|months?|minutes?|shifts?|volunteers?|dollars?|appointments?|receipts?|items?|slots?|miles?|people|percent';
  var AUDIENCE = /\b(?:food pantry coordinators?|club treasurers?|treasurers?|club officers?|coordinators?|receptionists?|librarians?|nurses?|tutors?|organizers?|managers?|directors?|cashiers?|patrons?|faculty|instructors?|volunteers?|staff|(?:nursing|commuter|working|graduate|club)\s+students?|food pantry)\b/gi;
  var QUANTITY = new RegExp('(?:\\$\\s*\\d+(?:\\.\\d+)?)|(?:\\b\\d+(?:\\.\\d+)?\\s*(?:%|percent\\b))|(?:\\b\\d+\\s+(?:[a-z]+\\s+){0,3}(?:' + UNITS + ')\\b)|(?:\\b(?:' + NUMBER_WORDS + ')\\s+(?:[a-z]+\\s+){0,3}(?:' + UNITS + '|%)\\b)', 'gi');
  var TOOL = /\b(?:microsoft\s+excel|excel|libreoffice|google\s+sheets?|spreadsheet(?:\s+app)?|apple\s+numbers)\b|\b(?:in|using|with|via|use)\s+numbers\b/gi;
  var ACTION_VERB = /\b(?:first|select|enter|choose|click|navigate|type|tap)\b/gi;
  var ACTION_TARGET = /\b(?:sheet|tab|date|cell|schedule|attendance|input)\b/gi;
  var AI_TASK_VERB = /\b(?:asked|requested|prompted|used)\b|\bai suggested\b/gi;
  var AI_TASK_OBJECT = /\b(?:charts?|tables?|graphs?|reports?)\b/gi;
  var AI_CHECK = /\b(?:checked|verified|compared|tested|changed|corrected|rejected|revised)\b/gi;
  var AI_DETAIL = /\b(?:data|totals?|counts?|labels?|sources?|spreadsheets?|ax(?:is|es)|figures?)\b/gi;

  function boundaryBefore(text, index) {
    var slice = text.slice(0, index);
    var lower = slice.toLowerCase();
    var edge = 0;
    // A period counts only when it ends a sentence, so attendance.xlsx stays one clause.
    var marks = /[;!?\n]|\.(?=\s|$)/g;
    var mark;
    while ((mark = marks.exec(slice))) {
      if (mark.index > edge) edge = mark.index;
    }
    var contrast = Math.max(lower.lastIndexOf(' but '), lower.lastIndexOf(' however '), lower.lastIndexOf(' although '), lower.lastIndexOf(' yet '));
    if (contrast > edge) edge = contrast;
    return edge;
  }

  function hasNegation(windowText) {
    return /\b(?:never|not|no|without|neither|nor|cannot|can't|dont|don't|didn't|doesn't|won't|haven't|hasn't|hadn't|isn't|aren't|wasn't|weren't)\b|\b(?:did|do|does|have|has|had|is|are|was|were|will|can|could|would|should)\s+not\b|\bfailed to\b/i.test(windowText);
  }

  function negated(text, index) {
    var windowText = text.slice(boundaryBefore(text, index), index);
    var stripped = windowText
      .replace(/\bnot only\b/gi, ' ')
      .replace(/\bnot just\b/gi, ' ')
      .replace(/\bno more than\b/gi, ' ')
      .replace(/\bno fewer than\b/gi, ' ')
      .replace(/\bno less than\b/gi, ' ')
      .replace(/\bnot more than\b/gi, ' ')
      .replace(/\bnot fewer than\b/gi, ' ')
      .replace(/\bnot less than\b/gi, ' ')
      .replace(/\bdon'?t forget\b/gi, ' ')
      .replace(/\bdo not forget\b/gi, ' ')
      .replace(/\bnever forget\b/gi, ' ');
    return hasNegation(stripped);
  }

  function matches(text, regex) {
    var flags = regex.flags.indexOf('g') === -1 ? regex.flags + 'g' : regex.flags;
    var re = new RegExp(regex.source, flags);
    var found = [];
    var match;
    while ((match = re.exec(text))) {
      if (!negated(text, match.index)) found.push(match[0]);
      if (match[0].length === 0) re.lastIndex += 1;
    }
    return found;
  }

  function firstMatch(text, regex) {
    var found = matches(text, regex);
    return found.length ? found[0] : '';
  }

  function signal(label, phrase) {
    return {label: label, detected: Boolean(phrase), evidence: phrase || ''};
  }

  function score(key, answer, second) {
    var text = String(answer || '').toLowerCase();
    var signals;
    if (key === 'problem') {
      signals = [
        signal('Specific user', firstMatch(text, AUDIENCE)),
        signal('Measurable constraint', firstMatch(text, QUANTITY))
      ];
    } else if (key === 'communication') {
      var filename = second ? 'attendance.xlsx' : 'shifts.xlsx';
      var fileAt = text.indexOf(filename);
      var filePhrase = fileAt >= 0 && !negated(text, fileAt) ? filename : '';
      var verbs = matches(text, ACTION_VERB);
      var verb = verbs.filter(function (word) { return word !== 'first'; })[0] || verbs[0] || '';
      var target = firstMatch(text, ACTION_TARGET);
      signals = [
        signal('Correct file', filePhrase),
        signal('Application', firstMatch(text, TOOL)),
        signal('First action', verb && target ? verb + ' … ' + target : '')
      ];
    } else {
      var taskVerb = firstMatch(text, AI_TASK_VERB);
      var taskObject = firstMatch(text, AI_TASK_OBJECT);
      signals = [
        signal('AI task', taskVerb && taskObject ? taskVerb + ' … ' + taskObject : ''),
        signal('Human decision', firstMatch(text, AI_CHECK)),
        signal('Concrete check', firstMatch(text, AI_DETAIL))
      ];
    }
    return {signals: signals, met: signals.every(function (item) { return item.detected; })};
  }

  var api = {score: score};
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.PracticeCheck = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
