/* Instructor ratings stored in localStorage. CSV export is plain text. Shared with Node tests. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.LILRatings = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var KEY = 'lil.instructor.ratings.v1';
  var DIMENSIONS = ['accuracy', 'relevance', 'actionability'];

  function blank() {
    return {accuracy: null, relevance: null, actionability: null, note: ''};
  }

  function score(value) {
    var number = Number(value);
    return number >= 1 && number <= 5 && Math.round(number) === number ? number : null;
  }

  function sanitizeEntry(raw) {
    var entry = blank();
    if (!raw || typeof raw !== 'object') return entry;
    DIMENSIONS.forEach(function (key) { entry[key] = score(raw[key]); });
    entry.note = String(raw.note || '').slice(0, 500);
    return entry;
  }

  function sanitizeStore(raw) {
    var store = {};
    if (!raw || typeof raw !== 'object') return store;
    Object.keys(raw).forEach(function (id) {
      if (!/^[A-Za-z0-9_-]{1,64}$/.test(id)) return;
      var entry = sanitizeEntry(raw[id]);
      if (entry.accuracy || entry.relevance || entry.actionability || entry.note) store[id] = entry;
    });
    return store;
  }

  function isComplete(entry) {
    return !!entry && DIMENSIONS.every(function (key) { return score(entry[key]) !== null; });
  }

  function ratedCount(store, ids) {
    var clean = sanitizeStore(store);
    return (ids || []).filter(function (id) { return isComplete(clean[id]); }).length;
  }

  function progressLabel(rated, total) {
    return 'Rated ' + rated + ' of ' + total;
  }

  function csvCell(value) {
    var text = value == null ? '' : String(value);
    if (/^[=+\-@]/.test(text)) text = "'" + text;
    if (/[",\n\r]/.test(text)) return '"' + text.replace(/"/g, '""') + '"';
    return text;
  }

  function toCsv(records, store) {
    var clean = sanitizeStore(store);
    var lines = ['student_id,competency,validation,accuracy,relevance,actionability,note'];
    (records || []).forEach(function (record) {
      var entry = sanitizeEntry(clean[record.student_id]);
      lines.push([
        record.student_id,
        record.competency,
        record.validation,
        entry.accuracy == null ? '' : entry.accuracy,
        entry.relevance == null ? '' : entry.relevance,
        entry.actionability == null ? '' : entry.actionability,
        entry.note
      ].map(csvCell).join(','));
    });
    return lines.join('\n') + '\n';
  }

  function load(storage) {
    try { return sanitizeStore(JSON.parse(storage.getItem(KEY) || '{}')); }
    catch (error) { return {}; }
  }

  function save(storage, store) {
    try {
      storage.setItem(KEY, JSON.stringify(sanitizeStore(store)));
      return true;
    } catch (error) {
      return false;
    }
  }

  function clear(storage) {
    try {
      storage.removeItem(KEY);
      return true;
    } catch (error) {
      return false;
    }
  }

  return {
    KEY: KEY,
    DIMENSIONS: DIMENSIONS,
    blank: blank,
    sanitizeEntry: sanitizeEntry,
    sanitizeStore: sanitizeStore,
    isComplete: isComplete,
    ratedCount: ratedCount,
    progressLabel: progressLabel,
    toCsv: toCsv,
    load: load,
    save: save,
    clear: clear
  };
});
