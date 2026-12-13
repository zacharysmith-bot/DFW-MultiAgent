/* Portable rubric engine for the Learning Intervention Lab.
   Tier 1 scores any Rubric Pack in the browser. Tier 3 checks optional model JSON.
   No network. No build step. Shared with Node tests via module.exports. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.RubricEngine = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var SOURCE_DETERMINISTIC = 'Deterministic pre-check';
  var SOURCE_AI = 'AI (validated)';
  var SOURCE_FALLBACK = 'Deterministic fallback (AI rejected)';
  var PLACEHOLDER = /\(missing element\)|\[\s*\.\.\.\s*\]|\[missing(?:\s+element)?\]|\(evidence(?:\s+quote)?\)|\(coaching question\)|\{\{[^}]*\}\}|<placeholder\b|\bTODO\b|\bINSERT\b/i;
  var PACK_KEYS = ['schema_version', 'id', 'title', 'domain', 'version', 'description', 'initial_prompt', 'transfer_prompt', 'criteria', 'exemplars', 'legacy'];
  var CRITERION_KEYS = ['id', 'name', 'description', 'levels', 'required_signals', 'anti_patterns', 'worked_micro_example', 'guiding_question', 'revision_nudge', 'fallback_feedback'];
  var SIGNAL_KEYS = ['id', 'label', 'kind', 'pattern', 'transfer_pattern', 'flags'];
  var ANTI_KEYS = ['id', 'label', 'kind', 'pattern', 'invalidates', 'note'];

  function escapeRegex(value) {
    return String(value).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function boundaryBefore(text, index) {
    var slice = text.slice(0, index);
    var lower = slice.toLowerCase();
    var edge = 0;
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

  function keywordRegex(pattern) {
    var parts = String(pattern).split('|').map(function (part) { return part.trim(); }).filter(Boolean);
    if (!parts.length) throw new Error('empty keyword pattern');
    var body = parts.map(function (token) {
      var lead = /^[A-Za-z0-9_]/.test(token) ? '\\b' : '';
      var tail = /[A-Za-z0-9_]$/.test(token) ? '\\b' : '';
      return lead + escapeRegex(token) + tail;
    }).join('|');
    return new RegExp(body, 'i');
  }

  function unitRegex(pattern) {
    var tokens = String(pattern).split('|').map(function (part) { return part.trim(); }).filter(Boolean);
    var alts = [];
    tokens.forEach(function (token) {
      if (token === '%') {
        alts.push('\\d[\\d,]*(?:\\.\\d+)?\\s*%');
        return;
      }
      if (token === '$') {
        alts.push('\\$\\s*\\d[\\d,]*(?:\\.\\d+)?');
        return;
      }
      var body = escapeRegex(token);
      alts.push('\\d[\\d,]*(?:\\.\\d+)?\\s*' + body + '\\b');
      alts.push('\\b' + body + '\\s*(?:of\\s*)?\\d[\\d,]*(?:\\.\\d+)?');
    });
    if (!alts.length) throw new Error('empty unit pattern');
    return new RegExp(alts.join('|'), 'i');
  }

  function compilePattern(kind, pattern, flags) {
    if (kind === 'keyword') return keywordRegex(pattern);
    if (kind === 'unit') return unitRegex(pattern);
    if (kind === 'regex') {
      var safe = String(flags || 'i').replace(/[^ims]/g, '') || 'i';
      return new RegExp(pattern, safe);
    }
    throw new Error('unknown signal kind ' + kind);
  }

  function activePattern(signal, phase) {
    if (phase === 'transfer' && signal.transfer_pattern) return signal.transfer_pattern;
    return signal.pattern;
  }

  function scan(text, regex) {
    var flags = regex.flags.indexOf('g') === -1 ? regex.flags + 'g' : regex.flags;
    var re = new RegExp(regex.source, flags);
    var quotes = [];
    var negatedQuotes = [];
    var match;
    while ((match = re.exec(text))) {
      if (!match[0]) {
        re.lastIndex += 1;
        continue;
      }
      if (negated(text, match.index)) negatedQuotes.push(match[0]);
      else quotes.push(match[0]);
    }
    return {quotes: quotes, negatedQuotes: negatedQuotes};
  }

  function evaluate(pack, answer, phase) {
    var text = String(answer || '');
    var usePhase = phase === 'transfer' ? 'transfer' : 'initial';
    var criteria = pack.criteria.map(function (criterion, index) {
      var signals = criterion.required_signals.map(function (signal) {
        var found = scan(text, compilePattern(signal.kind, activePattern(signal, usePhase), signal.flags));
        return {
          id: signal.id,
          label: signal.label,
          matched: found.quotes.length > 0,
          quotes: found.quotes,
          negatedQuotes: found.negatedQuotes,
          invalidated: false
        };
      });
      var antiHits = [];
      var trap = false;
      (criterion.anti_patterns || []).forEach(function (anti) {
        var found = scan(text, compilePattern(anti.kind, anti.pattern));
        if (!found.quotes.length) return;
        antiHits.push({id: anti.id, label: anti.label, quote: found.quotes[0], invalidates: anti.invalidates || '*'});
        if (!anti.invalidates || anti.invalidates === '*' || anti.invalidates === 'criterion') {
          trap = true;
          return;
        }
        signals.forEach(function (signal) {
          if (signal.id === anti.invalidates) {
            signal.invalidated = true;
            signal.matched = false;
          }
        });
      });
      var matchedCount = signals.filter(function (signal) { return signal.matched && !signal.invalidated; }).length;
      var score = 0;
      if (!trap && matchedCount > 0) score = matchedCount === signals.length ? 4 : 2;
      return {
        id: criterion.id,
        name: criterion.name,
        index: index,
        score: score,
        trap: trap,
        matchedCount: matchedCount,
        requiredCount: signals.length,
        signals: signals,
        antiHits: antiHits
      };
    });
    return {phase: usePhase, criteria: criteria};
  }

  function evidenceSummary(row) {
    var parts = [];
    row.signals.forEach(function (signal) {
      if (signal.matched) parts.push(signal.label + ': "' + signal.quotes[0] + '"');
      else if (signal.negatedQuotes && signal.negatedQuotes.length) parts.push(signal.label + ': negated "' + signal.negatedQuotes[0] + '"');
      else parts.push(signal.label + ': not detected');
    });
    (row.antiHits || []).forEach(function (hit) {
      parts.push('Anti-pattern ' + hit.label + ': "' + hit.quote + '"');
    });
    return parts.join('; ');
  }

  function selectFocus(rows, mastered) {
    var open = rows.filter(function (row) {
      if (row.score >= 4) return false;
      if (mastered && mastered[row.id]) return false;
      return true;
    });
    if (!open.length) return null;
    open.sort(function (a, b) {
      return a.score - b.score || a.matchedCount - b.matchedCount || a.index - b.index;
    });
    return open[0].id;
  }

  function createProgress(pack) {
    var criteria = {};
    pack.criteria.forEach(function (criterion) {
      criteria[criterion.id] = {
        id: criterion.id,
        name: criterion.name,
        practice_score: null,
        transfer_score: null,
        mastered: false,
        practice_evidence: '',
        transfer_evidence: ''
      };
    });
    return {
      progress_version: 1,
      pack_id: pack.id,
      pack_title: pack.title,
      phase: 'practice',
      practice_cleared: false,
      exemplar_unlocked: false,
      all_mastered: false,
      focus_id: pack.criteria[0] ? pack.criteria[0].id : null,
      criteria: criteria,
      attempts: [],
      updated_at: null
    };
  }

  function validScore(value) {
    return value === 0 || value === 2 || value === 4 ? value : null;
  }

  function normalizeProgress(raw, pack) {
    var fresh = createProgress(pack);
    if (!raw || raw.pack_id !== pack.id || !raw.criteria) return fresh;
    fresh.practice_cleared = Boolean(raw.practice_cleared);
    fresh.exemplar_unlocked = Boolean(raw.exemplar_unlocked) || fresh.practice_cleared;
    fresh.phase = fresh.practice_cleared || raw.phase === 'transfer' ? 'transfer' : 'practice';
    fresh.attempts = Array.isArray(raw.attempts) ? raw.attempts.slice(-40) : [];
    fresh.updated_at = typeof raw.updated_at === 'string' ? raw.updated_at : null;
    pack.criteria.forEach(function (criterion) {
      var prev = raw.criteria[criterion.id];
      if (!prev) return;
      var slot = fresh.criteria[criterion.id];
      slot.practice_score = validScore(prev.practice_score);
      slot.transfer_score = validScore(prev.transfer_score);
      slot.mastered = Boolean(prev.mastered);
      slot.practice_evidence = String(prev.practice_evidence || '');
      slot.transfer_evidence = String(prev.transfer_evidence || '');
    });
    fresh.all_mastered = pack.criteria.every(function (criterion) { return fresh.criteria[criterion.id].mastered; });
    return fresh;
  }

  function applyAttempt(progress, pack, phase, text, evaluation, meta) {
    var next = JSON.parse(JSON.stringify(progress));
    var transfer = phase === 'transfer';
    evaluation.criteria.forEach(function (row) {
      var slot = next.criteria[row.id];
      if (!slot) return;
      var summary = evidenceSummary(row);
      if (transfer) {
        slot.transfer_score = row.score;
        slot.transfer_evidence = summary;
        if (row.score === 4) slot.mastered = true;
      } else {
        slot.practice_score = row.score;
        slot.practice_evidence = summary;
      }
    });
    var practiceClear = pack.criteria.every(function (criterion) { return next.criteria[criterion.id].practice_score === 4; });
    if (!transfer && practiceClear) {
      next.practice_cleared = true;
      next.exemplar_unlocked = true;
    }
    if (next.practice_cleared) next.phase = 'transfer';
    next.all_mastered = pack.criteria.every(function (criterion) { return next.criteria[criterion.id].mastered; });
    next.focus_id = selectFocus(evaluation.criteria);
    var stamp = meta && meta.at ? meta.at : new Date().toISOString();
    next.updated_at = stamp;
    next.attempts.push({
      phase: transfer ? 'transfer' : 'practice',
      text: String(text || ''),
      at: stamp,
      focus_id: next.focus_id,
      feedback_source: meta && meta.feedbackSource ? meta.feedbackSource : '',
      criteria: evaluation.criteria.map(function (row) {
        return {id: row.id, score: row.score, evidence: evidenceSummary(row)};
      })
    });
    if (next.attempts.length > 40) next.attempts = next.attempts.slice(-40);
    return next;
  }

  function describeCoaching(pack, evaluation, aiCall, phase) {
    var focusId = selectFocus(evaluation.criteria);
    var texts = [];
    var sourceLabel = SOURCE_DETERMINISTIC;
    if (!focusId) {
      texts.push(phase === 'transfer'
        ? 'Every criterion scored 4 on the transfer scenario. Provisional mastery is stored in this browser only. This is not a grade or evidence of durable learning.'
        : 'Every criterion scored 4 on the original scenario. The transfer task is now open. A criterion is mastered only after the transfer scenario.');
      if (aiCall && aiCall.state === 'rejected') sourceLabel = SOURCE_FALLBACK;
      return {focusId: null, score: 4, sourceLabel: sourceLabel, texts: texts};
    }
    var row = evaluation.criteria.filter(function (item) { return item.id === focusId; })[0];
    var criterion = pack.criteria.filter(function (item) { return item.id === focusId; })[0];
    if (row.score === 0) texts.push(criterion.worked_micro_example);
    if (!aiCall || aiCall.state === 'off') {
      if (row.score === 0) texts.push(criterion.guiding_question);
      if (row.score === 2) texts.push(criterion.revision_nudge);
    } else if (aiCall.state === 'validated') {
      sourceLabel = SOURCE_AI;
      var aiRow = (aiCall.criteria || []).filter(function (item) { return item.criterion_id === focusId; })[0];
      if (aiRow && aiRow.missing_element) texts.push(aiRow.missing_element);
      if (aiRow && aiRow.coaching_question) texts.push(aiRow.coaching_question);
    } else {
      sourceLabel = SOURCE_FALLBACK;
      texts.push(criterion.fallback_feedback);
    }
    return {focusId: focusId, score: row.score, sourceLabel: sourceLabel, texts: texts, criterion: criterion};
  }

  function leaksAnswer(feedback, exemplar) {
    var sample = String(exemplar || '').toLowerCase().replace(/\s+/g, ' ').trim();
    var haystack = String(feedback || '').toLowerCase().replace(/\s+/g, ' ');
    if (!sample || !haystack) return false;
    if (sample.length >= 24 && haystack.indexOf(sample) !== -1) return true;
    var window = 48;
    if (sample.length < window) return false;
    for (var i = 0; i + window <= sample.length; i += 8) {
      if (haystack.indexOf(sample.slice(i, i + window)) !== -1) return true;
    }
    return false;
  }

  function parseModelJson(raw) {
    if (raw && typeof raw === 'object') return raw;
    var text = String(raw || '').trim();
    var fence = text.match(/```(?:json)?\s*([\s\S]*?)```/i);
    if (fence) text = fence[1].trim();
    try {
      return JSON.parse(text);
    } catch (error) {
      var start = text.indexOf('{');
      var end = text.lastIndexOf('}');
      if (start >= 0 && end > start) return JSON.parse(text.slice(start, end + 1));
      throw error;
    }
  }

  function validateAiFeedback(raw, studentText, criterionIds, exemplar4) {
    var parsed;
    try {
      parsed = parseModelJson(raw);
    } catch (error) {
      return {ok: false, reason: 'json_parse', criteria: []};
    }
    if (!parsed || typeof parsed !== 'object' || !Array.isArray(parsed.criteria)) return {ok: false, reason: 'schema', criteria: []};
    var expected = criterionIds.slice();
    if (parsed.criteria.length !== expected.length) return {ok: false, reason: 'schema', criteria: []};
    var seen = {};
    var clean = [];
    for (var i = 0; i < parsed.criteria.length; i += 1) {
      var row = parsed.criteria[i];
      if (!row || typeof row !== 'object') return {ok: false, reason: 'schema', criteria: []};
      if (typeof row.criterion_id !== 'string' || expected.indexOf(row.criterion_id) === -1 || seen[row.criterion_id]) {
        return {ok: false, reason: 'schema', criteria: []};
      }
      seen[row.criterion_id] = true;
      if (typeof row.met !== 'boolean') return {ok: false, reason: 'schema', criteria: []};
      if (typeof row.evidence_quote !== 'string' || typeof row.missing_element !== 'string' || typeof row.coaching_question !== 'string') {
        return {ok: false, reason: 'schema', criteria: []};
      }
      var fields = [row.evidence_quote, row.missing_element, row.coaching_question];
      if (fields.some(function (field) { return PLACEHOLDER.test(field); })) return {ok: false, reason: 'placeholder', criteria: []};
      if (row.met) {
        if (!row.evidence_quote || String(studentText).indexOf(row.evidence_quote) === -1) return {ok: false, reason: 'evidence_not_in_response', criteria: []};
        if (row.missing_element) return {ok: false, reason: 'schema', criteria: []};
      } else {
        if (row.evidence_quote) return {ok: false, reason: 'schema', criteria: []};
        if (!row.missing_element.trim() || row.coaching_question.trim().length < 8) return {ok: false, reason: 'schema', criteria: []};
      }
      if (leaksAnswer(row.missing_element + '\n' + row.coaching_question, exemplar4)) return {ok: false, reason: 'answer_leak', criteria: []};
      clean.push({
        criterion_id: row.criterion_id,
        met: row.met,
        evidence_quote: row.evidence_quote,
        missing_element: row.missing_element,
        coaching_question: row.coaching_question
      });
    }
    return {ok: true, reason: '', criteria: clean};
  }

  function buildAiMessages(pack, studentText) {
    var shape = '{"criteria":[{"criterion_id":"","met":false,"evidence_quote":"","missing_element":"","coaching_question":""}]}';
    var system = 'You evaluate one student response against one rubric. Return JSON only with this shape: ' + shape + '. Include every criterion id exactly once. When met is true, evidence_quote must be an exact contiguous substring of the student response and missing_element must be empty. When met is false, evidence_quote must be empty. Never write placeholders such as (missing element) or [...]. Never reproduce the strong exemplar.';
    var rubric = pack.criteria.map(function (criterion) {
      return {id: criterion.id, name: criterion.name, description: criterion.description, levels: criterion.levels};
    });
    return [
      {role: 'system', content: system},
      {role: 'user', content: 'Calibrate with these anchor responses.\nScore 0:\n' + pack.exemplars['0'] + '\n\nScore 2:\n' + pack.exemplars['2'] + '\n\nScore 4:\n' + pack.exemplars['4']},
      {role: 'user', content: JSON.stringify({rubric: rubric, student_response: String(studentText || '')})}
    ];
  }

  function unknownKeys(object, allowed, path, errors) {
    if (!object || typeof object !== 'object' || Array.isArray(object)) return;
    Object.keys(object).forEach(function (key) {
      if (allowed.indexOf(key) === -1) errors.push({path: path + '.' + key, message: 'Unexpected field "' + key + '".'});
    });
  }

  function needString(value, path, errors, min, max) {
    if (typeof value !== 'string') {
      errors.push({path: path, message: 'Must be a string.'});
      return '';
    }
    var text = value.trim();
    if (text.length < min) errors.push({path: path, message: 'Enter at least ' + min + ' characters.'});
    if (max && text.length > max) errors.push({path: path, message: 'Use at most ' + max + ' characters.'});
    return text;
  }

  function checkPattern(kind, pattern, path, errors) {
    if (typeof pattern !== 'string' || !pattern.trim()) {
      errors.push({path: path, message: 'Pattern is required.'});
      return;
    }
    if (pattern.length > 1000) {
      errors.push({path: path, message: 'Pattern is too long.'});
      return;
    }
    try {
      compilePattern(kind, pattern);
    } catch (error) {
      errors.push({path: path, message: 'Invalid ' + kind + ' pattern: ' + error.message});
    }
  }

  function validatePack(pack) {
    var errors = [];
    if (!pack || typeof pack !== 'object' || Array.isArray(pack)) {
      return {ok: false, errors: [{path: '', message: 'Rubric pack must be a JSON object.'}]};
    }
    unknownKeys(pack, PACK_KEYS, 'pack', errors);
    if (pack.schema_version !== '1.0') errors.push({path: 'schema_version', message: 'schema_version must be "1.0".'});
    if (typeof pack.id !== 'string' || !/^[a-z0-9][a-z0-9-]{1,63}$/.test(pack.id)) {
      errors.push({path: 'id', message: 'Use a lowercase id with letters, numbers, and hyphens (2–64 characters).'});
    }
    needString(pack.title, 'title', errors, 3, 140);
    needString(pack.domain, 'domain', errors, 2, 80);
    needString(pack.version, 'version', errors, 1, 20);
    needString(pack.description, 'description', errors, 10, 800);
    var initial = needString(pack.initial_prompt, 'initial_prompt', errors, 20, 2000);
    var transfer = needString(pack.transfer_prompt, 'transfer_prompt', errors, 20, 2000);
    if (initial && transfer && initial.toLowerCase() === transfer.toLowerCase()) {
      errors.push({path: 'transfer_prompt', message: 'Transfer prompt must be a new scenario, not a copy of the original prompt.'});
    }
    if (!Array.isArray(pack.criteria) || pack.criteria.length < 1 || pack.criteria.length > 12) {
      errors.push({path: 'criteria', message: 'Include 1 to 12 criteria.'});
    }
    var criterionIds = {};
    (Array.isArray(pack.criteria) ? pack.criteria : []).forEach(function (criterion, index) {
      var path = 'criteria[' + index + ']';
      if (!criterion || typeof criterion !== 'object' || Array.isArray(criterion)) {
        errors.push({path: path, message: 'Criterion must be an object.'});
        return;
      }
      unknownKeys(criterion, CRITERION_KEYS, path, errors);
      if (typeof criterion.id !== 'string' || !/^[a-z][a-z0-9_]{1,63}$/.test(criterion.id)) {
        errors.push({path: path + '.id', message: 'Use a lowercase id starting with a letter. Digits and underscores are allowed.'});
      } else if (criterionIds[criterion.id]) {
        errors.push({path: path + '.id', message: 'Duplicate criterion id "' + criterion.id + '".'});
      } else criterionIds[criterion.id] = true;
      needString(criterion.name, path + '.name', errors, 2, 80);
      needString(criterion.description, path + '.description', errors, 8, 400);
      if (!criterion.levels || typeof criterion.levels !== 'object' || Array.isArray(criterion.levels)) {
        errors.push({path: path + '.levels', message: 'Levels must be an object with keys "0", "2", and "4".'});
      } else {
        unknownKeys(criterion.levels, ['0', '2', '4'], path + '.levels', errors);
        ['0', '2', '4'].forEach(function (level) {
          needString(criterion.levels[level], path + '.levels.' + level, errors, 5, 300);
        });
      }
      if (!Array.isArray(criterion.required_signals) || !criterion.required_signals.length || criterion.required_signals.length > 8) {
        errors.push({path: path + '.required_signals', message: 'Add 1 to 8 required signals.'});
      }
      var signalIds = {};
      (Array.isArray(criterion.required_signals) ? criterion.required_signals : []).forEach(function (signal, signalIndex) {
        var signalPath = path + '.required_signals[' + signalIndex + ']';
        if (!signal || typeof signal !== 'object') {
          errors.push({path: signalPath, message: 'Signal must be an object.'});
          return;
        }
        unknownKeys(signal, SIGNAL_KEYS, signalPath, errors);
        if (typeof signal.id !== 'string' || !/^[a-z][a-z0-9_]{1,63}$/.test(signal.id)) {
          errors.push({path: signalPath + '.id', message: 'Signal id must be lowercase letters, numbers, or underscores.'});
        } else if (signalIds[signal.id]) errors.push({path: signalPath + '.id', message: 'Duplicate signal id "' + signal.id + '".'});
        else signalIds[signal.id] = true;
        needString(signal.label, signalPath + '.label', errors, 2, 80);
        if (['keyword', 'regex', 'unit'].indexOf(signal.kind) === -1) errors.push({path: signalPath + '.kind', message: 'Kind must be keyword, regex, or unit.'});
        else checkPattern(signal.kind, signal.pattern, signalPath + '.pattern', errors);
        if (signal.transfer_pattern) checkPattern(signal.kind, signal.transfer_pattern, signalPath + '.transfer_pattern', errors);
        if (signal.flags && !/^[ims]{1,3}$/.test(signal.flags)) errors.push({path: signalPath + '.flags', message: 'Flags may only include i, m, or s.'});
      });
      if (!Array.isArray(criterion.anti_patterns)) errors.push({path: path + '.anti_patterns', message: 'anti_patterns must be an array (it can be empty).'});
      (Array.isArray(criterion.anti_patterns) ? criterion.anti_patterns : []).forEach(function (anti, antiIndex) {
        var antiPath = path + '.anti_patterns[' + antiIndex + ']';
        if (!anti || typeof anti !== 'object') {
          errors.push({path: antiPath, message: 'Anti-pattern must be an object.'});
          return;
        }
        unknownKeys(anti, ANTI_KEYS, antiPath, errors);
        if (typeof anti.id !== 'string' || !/^[a-z][a-z0-9_]{1,63}$/.test(anti.id)) errors.push({path: antiPath + '.id', message: 'Anti-pattern id is invalid.'});
        needString(anti.label, antiPath + '.label', errors, 2, 80);
        if (['keyword', 'regex'].indexOf(anti.kind) === -1) errors.push({path: antiPath + '.kind', message: 'Anti-pattern kind must be keyword or regex.'});
        else checkPattern(anti.kind, anti.pattern, antiPath + '.pattern', errors);
        if (typeof anti.invalidates !== 'string' || !anti.invalidates) errors.push({path: antiPath + '.invalidates', message: 'Set invalidates to * or a signal id.'});
        else if (anti.invalidates !== '*' && anti.invalidates !== 'criterion' && !signalIds[anti.invalidates]) {
          errors.push({path: antiPath + '.invalidates', message: 'Unknown signal id "' + anti.invalidates + '".'});
        }
      });
      var example = needString(criterion.worked_micro_example, path + '.worked_micro_example', errors, 10, 500);
      var question = needString(criterion.guiding_question, path + '.guiding_question', errors, 8, 240);
      if (question && question.charAt(question.length - 1) !== '?') errors.push({path: path + '.guiding_question', message: 'End the narrow question with a question mark.'});
      var nudge = needString(criterion.revision_nudge, path + '.revision_nudge', errors, 10, 400);
      needString(criterion.fallback_feedback, path + '.fallback_feedback', errors, 10, 400);
      if (pack.exemplars && typeof pack.exemplars['4'] === 'string') {
        if (example && example === pack.exemplars['4'].trim()) errors.push({path: path + '.worked_micro_example', message: 'The micro-example must not be a copy of the strong exemplar.'});
        if (nudge && leaksAnswer(nudge, pack.exemplars['4'])) errors.push({path: path + '.revision_nudge', message: 'The revision nudge repeats the strong exemplar. Leave the answer for the student.'});
      }
    });
    if (!pack.exemplars || typeof pack.exemplars !== 'object' || Array.isArray(pack.exemplars)) {
      errors.push({path: 'exemplars', message: 'Exemplars must be an object with keys "0", "2", and "4".'});
    } else {
      unknownKeys(pack.exemplars, ['0', '2', '4'], 'exemplars', errors);
      var bodies = ['0', '2', '4'].map(function (level) { return needString(pack.exemplars[level], 'exemplars.' + level, errors, 10, 1200); });
      if (bodies[0] && bodies[1] && bodies[0].toLowerCase() === bodies[1].toLowerCase()) errors.push({path: 'exemplars.2', message: 'The partial exemplar must differ from the weak one.'});
      if (bodies[2] && bodies[1] && bodies[2].toLowerCase() === bodies[1].toLowerCase()) errors.push({path: 'exemplars.4', message: 'The strong exemplar must differ from the partial one.'});
      if (bodies[2] && bodies[0] && bodies[2].toLowerCase() === bodies[0].toLowerCase()) errors.push({path: 'exemplars.4', message: 'The strong exemplar must differ from the weak one.'});
    }
    if (pack.legacy) {
      if (!pack.legacy.signals || !Array.isArray(pack.legacy.signals)) errors.push({path: 'legacy.signals', message: 'Legacy signals must be an array.'});
      else pack.legacy.signals.forEach(function (spec, index) {
        if (!spec || typeof spec.label !== 'string') errors.push({path: 'legacy.signals[' + index + ']', message: 'Legacy signal needs a label.'});
      });
    }
    return {ok: errors.length === 0, errors: errors};
  }

  function legacyQuotes(evaluation, criterionId, signalId) {
    var criterion = evaluation.criteria.filter(function (row) { return row.id === criterionId; })[0];
    if (!criterion) return [];
    var signal = criterion.signals.filter(function (item) { return item.id === signalId; })[0];
    if (!signal || !signal.matched || signal.invalidated) return [];
    return signal.quotes || [];
  }

  function legacyScore(pack, answer, second) {
    if (!pack || !pack.legacy || !Array.isArray(pack.legacy.signals)) throw new Error('Pack has no legacy signal map');
    var phase = second === true || second === 'transfer' ? 'transfer' : 'initial';
    var evaluation = evaluate(pack, String(answer || '').toLowerCase(), phase);
    var signals = pack.legacy.signals.map(function (spec) {
      if (spec.all) {
        var parts = spec.all.map(function (part) {
          var quotes = legacyQuotes(evaluation, part.criterion, part.signal);
          var skip = part.skip_evidence || [];
          var preferred = quotes.filter(function (quote) { return skip.indexOf(String(quote).toLowerCase()) === -1; })[0];
          return preferred || quotes[0] || '';
        });
        var detected = parts.every(Boolean);
        return {label: spec.label, detected: detected, evidence: detected ? parts.join(spec.join || ' … ') : ''};
      }
      var quotes = legacyQuotes(evaluation, spec.criterion, spec.signal);
      return {label: spec.label, detected: Boolean(quotes[0]), evidence: quotes[0] || ''};
    });
    return {signals: signals, met: signals.every(function (item) { return item.detected; })};
  }

  function csvEscape(value) {
    var text = value == null ? '' : String(value);
    return /[",\n\r]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  function buildExport(progress, pack, now) {
    var stamp = now || new Date().toISOString();
    var rows = [['record_type', 'timestamp', 'pack_id', 'pack_title', 'phase', 'criterion_id', 'criterion_name', 'practice_score', 'transfer_score', 'mastered', 'evidence', 'response', 'feedback_source']];
    pack.criteria.forEach(function (criterion) {
      var slot = progress.criteria[criterion.id] || {};
      rows.push(['criterion', stamp, pack.id, pack.title, progress.phase, criterion.id, criterion.name, slot.practice_score == null ? '' : slot.practice_score, slot.transfer_score == null ? '' : slot.transfer_score, slot.mastered ? 'yes' : 'no', slot.transfer_evidence || slot.practice_evidence || '', '', '']);
    });
    (progress.attempts || []).forEach(function (attempt) {
      (attempt.criteria || []).forEach(function (row) {
        var criterion = pack.criteria.filter(function (item) { return item.id === row.id; })[0];
        rows.push(['attempt', attempt.at || stamp, pack.id, pack.title, attempt.phase, row.id, criterion ? criterion.name : row.id, '', row.score, '', row.evidence, attempt.text, attempt.feedback_source || '']);
      });
    });
    var csv = rows.map(function (row) { return row.map(csvEscape).join(','); }).join('\n');
    var lines = [
      'Learning Intervention Lab — practice receipt',
      'Rubric pack: ' + pack.title + ' (' + pack.id + ')',
      'Exported: ' + stamp,
      'Status: provisional practice record stored in this browser. Not a grade and not evidence of learning gains.',
      '',
      'Criterion mastery'
    ];
    pack.criteria.forEach(function (criterion) {
      var slot = progress.criteria[criterion.id] || {};
      lines.push('- ' + criterion.name + ': ' + (slot.mastered ? 'mastered on transfer' : 'not mastered') + ' | practice ' + (slot.practice_score == null ? '—' : slot.practice_score) + ' | transfer ' + (slot.transfer_score == null ? '—' : slot.transfer_score));
      if (slot.practice_evidence) lines.push('  Practice evidence: ' + slot.practice_evidence);
      if (slot.transfer_evidence) lines.push('  Transfer evidence: ' + slot.transfer_evidence);
    });
    lines.push('', 'Responses');
    if (!progress.attempts || !progress.attempts.length) lines.push('(no submissions yet)');
    (progress.attempts || []).forEach(function (attempt, index) {
      lines.push((index + 1) + '. ' + attempt.phase + ' @ ' + (attempt.at || stamp));
      lines.push(attempt.text || '(empty response)');
      lines.push('Matched evidence:');
      (attempt.criteria || []).forEach(function (row) {
        var criterion = pack.criteria.filter(function (item) { return item.id === row.id; })[0];
        lines.push('- ' + (criterion ? criterion.name : row.id) + ' score ' + row.score + ': ' + row.evidence);
      });
      if (attempt.feedback_source) lines.push('Feedback source: ' + attempt.feedback_source);
      lines.push('');
    });
    return {csv: csv, text: lines.join('\n'), timestamp: stamp};
  }

  function freeAiPrompt(canvasText) {
    var pasted = String(canvasText || '').trim();
    return [
      'You convert an instructor Canvas rubric and assignment into one Rubric Pack JSON object for the Learning Intervention Lab.',
      'Return JSON only. Do not use markdown fences.',
      'schema_version must be "1.0".',
      'Required fields: id, title, domain, version, description, initial_prompt, transfer_prompt, criteria, exemplars.',
      'id uses lowercase letters, numbers, and hyphens.',
      'initial_prompt and transfer_prompt must be different scenarios that test the same criteria. Do not reuse the same proper nouns or filenames.',
      'Each criterion needs id, name, description, levels with keys "0", "2", and "4", required_signals, anti_patterns, worked_micro_example, guiding_question, revision_nudge, and fallback_feedback.',
      'Each required signal needs id, label, kind (keyword, regex, or unit), pattern, and transfer_pattern when the new scenario uses different words.',
      'keyword patterns are literal alternatives separated by |. regex patterns are JavaScript regular expressions. unit patterns list units separated by |, such as %|percent|basis points, and match only next to a number.',
      'Each anti-pattern needs id, label, kind, pattern, and invalidates set to a signal id or * for traps and negations that must not count as success.',
      'Score 0 means no signal matched or a * anti-pattern fired. Score 2 means some required signals matched. Score 4 means every required signal matched.',
      'guiding_question is one narrow question ending in ?. revision_nudge helps a partial answer without stating the full answer. fallback_feedback is offline coaching with no placeholders such as (missing element) or [...].',
      'exemplars is an object {"0": weak response, "2": partial response, "4": strong response}. Do not copy the strong exemplar into the nudge or the micro-example.',
      'The worked_micro_example should use a different situation from both prompts.',
      '',
      'CANVAS RUBRIC AND ASSIGNMENT:',
      pasted || '(Paste the Canvas rubric and assignment prompt above this line before sending.)'
    ].join('\n');
  }

  return {
    SOURCE_DETERMINISTIC: SOURCE_DETERMINISTIC,
    SOURCE_AI: SOURCE_AI,
    SOURCE_FALLBACK: SOURCE_FALLBACK,
    evaluate: evaluate,
    evidenceSummary: evidenceSummary,
    selectFocus: selectFocus,
    createProgress: createProgress,
    normalizeProgress: normalizeProgress,
    applyAttempt: applyAttempt,
    describeCoaching: describeCoaching,
    validatePack: validatePack,
    validateAiFeedback: validateAiFeedback,
    leaksAnswer: leaksAnswer,
    buildAiMessages: buildAiMessages,
    legacyScore: legacyScore,
    buildExport: buildExport,
    freeAiPrompt: freeAiPrompt,
    compilePattern: compilePattern
  };
});
