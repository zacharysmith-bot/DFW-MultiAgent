/* Hash routes for the static lab. No network. Shared with Node tests. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  root.LILRouter = api;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var TO_VIEW = {
    overview: 'overview',
    design: 'design',
    results: 'results',
    canvas: 'canvas',
    observatory: 'observatory',
    journey: 'journey',
    instructor: 'instructor',
    practice: 'experience',
    experience: 'experience',
    builder: 'builder',
    research: 'research'
  };
  var TO_HASH = {
    overview: 'overview',
    design: 'design',
    results: 'results',
    canvas: 'canvas',
    observatory: 'observatory',
    journey: 'journey',
    instructor: 'instructor',
    experience: 'practice',
    builder: 'builder',
    research: 'research'
  };
  var COMPETENCIES = {all: true, problem: true, communication: true, ai_use: true};
  var STATUSES = {all: true, accepted: true, rejected: true};

  function cleanToken(value) {
    var text = String(value || '');
    return /^[A-Za-z0-9_-]{1,64}$/.test(text) ? text : '';
  }

  function cleanQuery(value) {
    return String(value || '').replace(/[\u0000-\u001f]/g, '').slice(0, 40);
  }

  function parse(hash) {
    var raw = String(hash || '').replace(/^#/, '').trim();
    var cut = raw.indexOf('?');
    var name = (cut === -1 ? raw : raw.slice(0, cut)).toLowerCase();
    var params = new URLSearchParams(cut === -1 ? '' : raw.slice(cut + 1));
    var competency = params.get('competency') || '';
    var status = params.get('status') || '';
    return {
      view: Object.prototype.hasOwnProperty.call(TO_VIEW, name) ? TO_VIEW[name] : '',
      student: cleanToken(params.get('student')),
      caseId: cleanToken(params.get('case')),
      pack: cleanToken(params.get('pack')),
      competency: COMPETENCIES[competency] ? competency : '',
      status: STATUSES[status] ? status : '',
      q: cleanQuery(params.get('q')),
      fixture: params.get('fixture') === 'sample' ? 'sample' : ''
    };
  }

  function build(state) {
    var source = state || {};
    var view = TO_VIEW[String(source.view || '').toLowerCase()] || 'overview';
    var params = new URLSearchParams();
    if (view === 'journey' && cleanToken(source.student)) params.set('student', cleanToken(source.student));
    if (view === 'observatory' && cleanToken(source.caseId)) params.set('case', cleanToken(source.caseId));
    if (view === 'experience' && cleanToken(source.pack)) params.set('pack', cleanToken(source.pack));
    if (view === 'instructor') {
      if (COMPETENCIES[source.competency] && source.competency !== 'all') params.set('competency', source.competency);
      if (STATUSES[source.status] && source.status !== 'all') params.set('status', source.status);
      var query = cleanQuery(source.q);
      if (query) params.set('q', query);
    }
    if (source.fixture === 'sample') params.set('fixture', 'sample');
    var qs = params.toString();
    return '#' + TO_HASH[view] + (qs ? '?' + qs : '');
  }

  return {parse: parse, build: build, toView: TO_VIEW, toHash: TO_HASH};
});
