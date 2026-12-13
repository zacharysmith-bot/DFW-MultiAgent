(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const router = window.LILRouter;
  const caseStats = window.LILCaseStats;
  const ratings = window.LILRatings;
  let records = [], journeys = [], current = 'overview';
  let lock = false;
  let hashing = false;
  const state = {
    view: 'overview',
    student: '',
    caseId: '',
    pack: '',
    competency: 'all',
    status: 'all',
    q: '',
    fixture: ''
  };
  const names = {problem: 'Problem framing', communication: 'README communication', ai_use: 'Responsible AI use'};
  const views = {
    overview: ['Can free AI run the formative loop?', 'Assessment, diagnosis, instruction, verification, transfer, and instructor oversight. The proposition is still unproven.'],
    design: ['Experiment design', 'Four narrow jobs, a fresh held-out set, and a deterministic baseline.'],
    results: ['Results', 'Tables render only from a published local run. Until then, this page stays empty on purpose.'],
    canvas: ['Canvas roadmap', 'The data contracts are ready. No course connection is live.'],
    observatory: ['Prior V9 evidence', 'Precomputed synthetic feedback. Not a learning-gain result.'],
    journey: ['Illustrative journeys', 'Fictional trajectories, separate from model output.'],
    instructor: ['Instructor tools', 'Rate V9 feedback and inspect the case record. Ratings stay in this browser.'],
    experience: ['Try it', 'Practice any rubric pack. One gap is coached at a time, and mastery waits for the transfer task.'],
    builder: ['Rubric Pack Builder', 'Adapt a rubric in the browser. Packs stay on this device until you download them.'],
    research: ['Methods and limitations', 'What has been measured, what was contaminated, and what this study still cannot claim.']
  };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function clear(id) { $(id).replaceChildren(); }
  function add(id, node) { $(id).append(node); }
  function set(id, text) {
    const node = $(id);
    if (node) node.textContent = text == null ? 'Not available' : String(text);
  }
  function hasOption(id, value) {
    return Array.from($(id).options || []).some(option => option.value === value);
  }
  function hashSnapshot() {
    const pack = window.LILRubric && window.LILRubric.getPackId ? (window.LILRubric.getPackId() || state.pack) : state.pack;
    const firstCase = records[0] && records[0].student_id;
    return {
      view: state.view,
      student: state.student,
      caseId: state.caseId && state.caseId !== firstCase ? state.caseId : '',
      pack: pack,
      competency: state.competency,
      status: state.status,
      q: state.q,
      fixture: state.fixture
    };
  }
  function sameRoute(hash, snapshot) {
    if (!router) return false;
    const parsed = router.parse(hash);
    const expected = router.parse(router.build(snapshot));
    return ['view', 'student', 'caseId', 'pack', 'competency', 'status', 'q', 'fixture'].every(key => parsed[key] === expected[key]);
  }
  function writeHash(mode) {
    if (lock || !router) return;
    const snapshot = hashSnapshot();
    if (sameRoute(location.hash, snapshot)) return;
    const next = router.build(snapshot);
    if (mode === 'replace') {
      history.replaceState(null, '', next);
      return;
    }
    hashing = true;
    try { location.hash = next; }
    finally { hashing = false; }
  }
  function show(name, historyMode) {
    if (!views[name]) return;
    current = name;
    state.view = name;
    document.querySelectorAll('.view').forEach(viewNode => viewNode.classList.toggle('active', viewNode.id === name));
    document.querySelectorAll('.nav[data-view]').forEach(button => {
      const on = button.dataset.view === name;
      button.classList.toggle('active', on);
      button.setAttribute('aria-current', on ? 'page' : 'false');
    });
    set('title', views[name][0]);
    set('subtitle', views[name][1]);
    set('breadcrumb', (router ? router.toHash[name] : name).toUpperCase());
    window.scrollTo({top: 0, behavior: historyMode === 'push' ? 'smooth' : 'auto'});
    if (historyMode === 'push') {
      const title = $('title');
      title.setAttribute('tabindex', '-1');
      title.focus({preventScroll: true});
    }
    if (historyMode && historyMode !== 'none') writeHash(historyMode);
  }
  function kpi(parent, label, value, sub) {
    const card = el('div', 'kpi');
    card.append(el('div', 'label', label), el('strong', '', String(value)), el('small', '', sub), el('div', 'stripe'));
    parent.append(card);
  }
  function chosen(id, items, label) {
    clear(id);
    items.forEach(item => {
      const opt = el('option', '', label(item));
      opt.value = item.student_id;
      add(id, opt);
    });
  }
  function validationLabel(value) {
    const labels = {accepted: 'Accepted', evidence_rejected: 'Evidence rejected', quality_rejected: 'Quality rejected'};
    return labels[value] || String(value || 'Unknown').replace(/_/g, ' ');
  }
  function bar(key) {
    const arr = records.filter(record => record.competency === key);
    if (!arr.length) return;
    const yes = arr.filter(record => record.validation === 'accepted').length;
    const wrap = el('div');
    const label = el('div', 'barline');
    label.append(el('span', '', names[key]), el('strong', '', `${yes} accepted · ${arr.length - yes} rejected`));
    const track = el('div', 'bar');
    const good = el('div', 'accept');
    good.style.width = (100 * yes / arr.length) + '%';
    const bad = el('div', 'reject');
    bad.style.width = (100 * (arr.length - yes) / arr.length) + '%';
    track.append(good, bad);
    wrap.append(label, track);
    add('validationBars', wrap);
  }
  function evidenceGrid(record) {
    const grid = el('div', 'evidence-grid');
    [
      ['Student excerpt', record.evidence],
      ['Raw model feedback', record.raw_feedback],
      ['Final feedback', record.final_feedback]
    ].forEach(([title, text]) => {
      const column = el('article', 'evidence-col');
      column.append(el('h3', '', title), el('div', 'textblock', text || 'Not available'));
      grid.append(column);
    });
    return grid;
  }
  function fillEvidence(id, record) {
    const host = $(id);
    if (!host) return;
    host.replaceChildren();
    if (!record) {
      host.append(el('p', 'muted', 'No V9 record is available for this selection.'));
      return;
    }
    host.append(evidenceGrid(record));
  }
  function initObservatory() {
    const accepted = records.filter(record => record.validation === 'accepted').length;
    const note = caseStats ? caseStats.disclosure(records) : '';
    const disclosure = note
      ? `Sample-size note: ${note}. Acceptance ratios describe these repeated patterns, not broad generalization.`
      : '';
    clear('kpis');
    kpi($('kpis'), 'Synthetic feedback cases', records.length, 'V9 precomputed outputs');
    kpi($('kpis'), 'Automatically accepted', accepted, 'Not instructor-approved');
    kpi($('kpis'), 'Validation rejected', records.length - accepted, 'Fallback instruction used');
    kpi($('kpis'), 'Instructor review', records.length, 'Required in all cases');
    set('validationSubtitle', `V9 model responses, ${records.length} synthetic cases`);
    set('sampleDisclosure', disclosure);
    set('rejectionCallout', `The validator rejected ${records.length - accepted} of ${records.length} V9 outputs. Rejection is an engineering safeguard, not an independently verified accuracy judgment.`);
    set('heatmapSubtitle', `Illustrative ${journeys.length}-student profiles, not V9 assessment scores`);
    clear('validationBars');
    Object.keys(names).forEach(bar);
    chosen('caseSelect', records, record => record.student_id + ' · ' + names[record.competency]);
    $('caseSelect').addEventListener('change', () => {
      state.caseId = $('caseSelect').value;
      caseSummary();
      if (!lock && current === 'observatory') writeHash('push');
    });
    $('inspectCase').addEventListener('click', () => openJourney($('caseSelect').value));
    caseSummary();
    renderHeatmap();
  }
  function caseSummary() {
    const record = records.find(item => item.student_id === $('caseSelect').value);
    if (!record) return;
    state.caseId = record.student_id;
    const decision = record.validation === 'accepted' ? 'Accepted by automatic checks' : 'Rejected, approved fallback used';
    const reasons = (record.reasons || []).join('; ');
    set('caseSummary', `${names[record.competency]} · ${decision}${reasons ? '\n' + reasons : ''}`);
    fillEvidence('caseEvidence', record);
  }
  function renderHeatmap() {
    clear('heatmap');
    ['', 'Problem', 'README', 'AI use'].forEach(title => add('heatmap', el('div', 'head', title)));
    journeys.forEach(journey => {
      add('heatmap', el('div', 'sid', journey.student_id));
      Object.keys(names).forEach(key => {
        const assessed = key === journey.competency;
        const button = el('button', assessed ? 'd' + journey.initial_score : 'na', assessed ? String(journey.initial_score) : '—');
        button.type = 'button';
        const label = assessed
          ? `${journey.student_id} · ${names[key]} · illustrative initial ${journey.initial_score}/4`
          : `${journey.student_id} · ${names[key]} · Not assessed`;
        button.title = label;
        button.setAttribute('aria-label', label);
        button.addEventListener('click', () => openJourney(journey.student_id));
        add('heatmap', button);
      });
    });
  }
  function openJourney(studentId) {
    state.student = studentId;
    if (hasOption('journeySelect', studentId)) $('journeySelect').value = studentId;
    renderJourney();
    show('journey', 'push');
  }
  function journeySteps(journey) {
    const steps = [
      ['01', 'Original submission', journey.project_statement],
      ['02', 'Targeted gap', journey.initial_gap],
      ['03', 'Instruction', journey.instruction]
    ];
    if (journey.first_question || journey.first_response) {
      steps.push(['04', 'First practice prompt', journey.first_question]);
      steps.push(['05', 'First practice response', journey.first_response]);
      steps.push(['06', 'Transfer prompt', journey.transfer_question]);
      steps.push(['07', 'Transfer response', journey.transfer_response]);
    } else {
      steps.push(['04', 'Transfer prompt', journey.transfer_question]);
      steps.push(['05', 'Transfer response', journey.transfer_response]);
    }
    return steps;
  }
  function renderJourney() {
    const journey = journeys.find(item => item.student_id === $('journeySelect').value);
    if (!journey) return;
    state.student = journey.student_id;
    set('journeyPill', journey.trajectory === 'improved' ? 'Illustrated improvement' : 'Illustrated unchanged');
    clear('journeyContent');
    const wrap = el('div', 'journey-grid');
    journeySteps(journey).forEach(([n, heading, text]) => {
      const card = el('div', 'journey-step');
      card.append(el('div', 'n', n), el('h3', '', heading), el('p', '', text));
      wrap.append(card);
    });
    add('journeyContent', wrap);
    add('journeyContent', el('p', 'muted', `Illustrative practice scores: ${journey.initial_score}/4 → ${journey.latest_score}/4 on the transfer response. These values were constructed for the interface, not measured after AI instruction. The first practice prompt is a different task from the transfer prompt.`));
    const record = records.find(item => item.student_id === journey.student_id);
    clear('journeyFeedback');
    if (!record) return;
    add('journeyFeedback', el('p', '', `V9 validation: ${validationLabel(record.validation)}.`));
    if (record.reasons && record.reasons.length) add('journeyFeedback', el('p', 'muted', record.reasons.join('; ')));
    add('journeyFeedback', evidenceGrid(record));
  }
  function acceptedRatio(competency) {
    const rows = records.filter(record => record.competency === competency);
    const yes = rows.filter(record => record.validation === 'accepted').length;
    return `${yes} / ${rows.length}`;
  }
  function ratingStore() {
    return ratings ? ratings.load(localStorage) : {};
  }
  function updateProgress() {
    if (!ratings) return;
    const ids = records.map(record => record.student_id);
    set('ratingProgress', ratings.progressLabel(ratings.ratedCount(ratingStore(), ids), ids.length));
  }
  function persistRating(studentId, mutate) {
    if (!ratings) return;
    const store = ratingStore();
    const next = ratings.sanitizeEntry(store[studentId]);
    mutate(next);
    store[studentId] = next;
    if (!ratings.save(localStorage, store)) set('ratingStatus', 'This browser blocked local storage, so the rating was not saved.');
    else set('ratingStatus', '');
    updateProgress();
  }
  function ratingControls(record) {
    const entry = ratings.sanitizeEntry(ratingStore()[record.student_id]);
    const box = el('div', 'rate-controls');
    ratings.DIMENSIONS.forEach(dimension => {
      const label = el('label');
      label.append(el('span', '', dimension.charAt(0).toUpperCase() + dimension.slice(1)));
      const select = el('select');
      select.dataset.dim = dimension;
      select.setAttribute('aria-label', `${dimension} for ${record.student_id}`);
      const empty = el('option', '', '—');
      empty.value = '';
      select.append(empty);
      for (let score = 1; score <= 5; score += 1) {
        const option = el('option', '', String(score));
        option.value = String(score);
        select.append(option);
      }
      select.value = entry[dimension] ? String(entry[dimension]) : '';
      select.addEventListener('change', () => {
        persistRating(record.student_id, next => { next[dimension] = select.value ? Number(select.value) : null; });
      });
      label.append(select);
      box.append(label);
    });
    const noteLabel = el('label');
    noteLabel.append(el('span', '', 'Note'));
    const note = el('input');
    note.type = 'text';
    note.maxLength = 500;
    note.dataset.dim = 'note';
    note.value = entry.note || '';
    note.autocomplete = 'off';
    note.placeholder = 'Optional';
    note.setAttribute('aria-label', `Note for ${record.student_id}`);
    note.addEventListener('input', () => {
      persistRating(record.student_id, next => { next.note = note.value; });
    });
    noteLabel.append(note);
    box.append(noteLabel);
    return box;
  }
  function labeledCell(label, content) {
    const cell = el('td');
    cell.append(el('span', 'cell-label', label));
    if (typeof content === 'string') cell.append(document.createTextNode(content));
    else cell.append(content);
    return cell;
  }
  function renderInstructor() {
    clear('instructorKpis');
    kpi($('instructorKpis'), 'V9 cases', records.length, 'Precomputed');
    kpi($('instructorKpis'), 'Problem accepted', acceptedRatio('problem'), 'Pattern-based checks');
    kpi($('instructorKpis'), 'README accepted', acceptedRatio('communication'), 'Pattern-based checks');
    kpi($('instructorKpis'), 'AI-use accepted', acceptedRatio('ai_use'), 'Pattern-based checks');
    ['filterCompetency', 'filterStatus'].forEach(id => $(id).addEventListener('change', () => {
      state.competency = $('filterCompetency').value;
      state.status = $('filterStatus').value;
      renderTable();
      if (!lock && current === 'instructor') writeHash('push');
    }));
    $('filterSearch').addEventListener('input', () => {
      state.q = $('filterSearch').value.slice(0, 40);
      renderTable();
      if (!lock && current === 'instructor') writeHash('replace');
    });
    $('exportRatings').addEventListener('click', exportRatings);
    $('resetRatings').addEventListener('click', resetRatings);
    renderTable();
    clear('recommendations');
    [
      ['Problem framing', 'Investigate recurring false claims that a named audience is missing, and feedback that replaces a measurable constraint with a looser goal. Add independent instructor ratings before adjusting validation.'],
      ['README communication', 'Review why vague opening instructions were praised. Test diverse README examples with partially correct steps.'],
      ['Responsible AI use', 'Inspect accepted outputs for unfilled placeholders and false acceptance. Passing a pattern-based check is not proof of instructional correctness.']
    ].forEach(([heading, text]) => {
      const div = el('div');
      div.append(el('h3', '', heading), el('p', '', text));
      add('recommendations', div);
    });
  }
  function filtered() {
    const competency = $('filterCompetency').value;
    const status = $('filterStatus').value;
    const query = $('filterSearch').value.trim().toUpperCase();
    return records.filter(record => (competency === 'all' || record.competency === competency) && (status === 'all' || (status === 'accepted' ? record.validation === 'accepted' : record.validation !== 'accepted')) && record.student_id.includes(query));
  }
  function renderTable() {
    clear('recordTable');
    filtered().forEach(record => {
      const tr = el('tr');
      const button = el('button', '', record.student_id);
      button.type = 'button';
      button.addEventListener('click', () => openJourney(record.student_id));
      tr.append(
        labeledCell('Student', button),
        labeledCell('Competency', names[record.competency]),
        labeledCell('Validation', el('span', 'tag ' + (record.validation === 'accepted' ? 'ok' : 'bad'), validationLabel(record.validation))),
        labeledCell('Reason', (record.reasons || []).join('; ') || 'No flagged contradiction'),
        labeledCell('Rating', ratingControls(record))
      );
      add('recordTable', tr);
    });
    set('filterCount', `${filtered().length} of ${records.length} fictional records shown`);
    updateProgress();
  }
  function exportRatings() {
    if (!ratings) return;
    download('instructor-ratings.csv', ratings.toCsv(records, ratingStore()), 'text/csv');
    set('ratingStatus', 'Exported ratings for all ' + records.length + ' cases. Blank scores are cases you have not finished.');
  }
  function resetRatings() {
    if (!ratings) return;
    if (!ratings.clear(localStorage)) {
      set('ratingStatus', 'This browser blocked local storage, so ratings could not be cleared.');
      return;
    }
    renderTable();
    set('ratingStatus', 'Ratings cleared on this device.');
  }
  function download(filename, text, type) {
    const blob = new Blob([text], {type});
    const url = URL.createObjectURL(blob);
    const link = el('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function exportVisible() {
    if (current === 'experience' || current === 'builder') {
      if (window.LILRubric && window.LILRubric.exportVisible) window.LILRubric.exportVisible(current);
      return;
    }
    let data;
    if (current === 'instructor') data = filtered();
    else if (current === 'journey') {
      const journey = journeys.find(item => item.student_id === $('journeySelect').value) || null;
      const record = journey ? records.find(item => item.student_id === journey.student_id) : null;
      data = {
        illustrative_journey: journey,
        v9_feedback: record ? {
          student_id: record.student_id,
          competency: record.competency,
          validation: record.validation,
          validation_label: validationLabel(record.validation),
          reasons: record.reasons || [],
          gap: record.gap,
          evidence: record.evidence,
          raw_feedback: record.raw_feedback,
          final_feedback: record.final_feedback,
          provenance: record.provenance
        } : null
      };
    } else if (current === 'observatory') data = records;
    else data = {records: records.length, illustrative_journeys: journeys.length, real_students: 0, distinct_cases: caseStats ? caseStats.distinctCases(records) : null};
    download(`learning-intervention-lab-${current}.json`, JSON.stringify(data, null, 2), 'application/json');
  }
  function renderDiverse(summary) {
    set('diverseSummary', summary.headline || '');
    const box = $('diverseDetail');
    if (!box) return;
    box.replaceChildren();
    (summary.limitations || []).forEach(text => box.append(el('p', '', text)));
    if (summary.expectation) box.append(el('p', 'muted', summary.expectation));
    const mismatches = (summary.cases || []).filter(row => !row.aligned);
    if (!mismatches.length) return;
    box.append(el('h3', '', 'Designed gaps the deterministic pack did not match'));
    const list = el('ul', 'mismatch-list');
    mismatches.forEach(row => {
      list.append(el('li', '', `${row.student_id}: ${row.designed_gap}. ${row.mismatch}`));
    });
    box.append(list);
  }
  async function loadDiverse() {
    try {
      const response = await fetch('data/diverse_case_check.json', {cache: 'no-store'});
      if (!response.ok) throw new Error('missing');
      renderDiverse(await response.json());
    } catch (error) {
      set('diverseSummary', 'The diverse-case check summary could not be loaded from data/diverse_case_check.json.');
    }
  }
  function syncControls() {
    if (!$('filterCompetency')) return;
    if (['all', 'problem', 'communication', 'ai_use'].includes(state.competency)) $('filterCompetency').value = state.competency;
    if (['all', 'accepted', 'rejected'].includes(state.status)) $('filterStatus').value = state.status;
    $('filterSearch').value = state.q || '';
    if (records.length) {
      if (state.caseId && hasOption('caseSelect', state.caseId)) $('caseSelect').value = state.caseId;
      else if ($('caseSelect').options.length) $('caseSelect').selectedIndex = 0;
      if ($('caseSelect').value) state.caseId = $('caseSelect').value;
      caseSummary();
      if (state.student && hasOption('journeySelect', state.student)) $('journeySelect').value = state.student;
      else if ($('journeySelect').options.length) $('journeySelect').selectedIndex = 0;
      if ($('journeySelect').value) state.student = $('journeySelect').value;
      renderJourney();
      renderTable();
    }
    if (window.LILRubric && state.view === 'experience' && state.pack && window.LILRubric.selectPack) {
      window.LILRubric.selectPack(state.pack);
    }
  }
  function applyHash(hash) {
    const parsed = router ? router.parse(hash) : {view: '', student: '', caseId: '', pack: '', competency: '', status: '', q: ''};
    const view = parsed.view || 'overview';
    lock = true;
    try {
      if (view === 'journey') state.student = parsed.student;
      if (view === 'observatory') state.caseId = parsed.caseId;
      if (view === 'experience' && parsed.pack) state.pack = parsed.pack;
      state.fixture = parsed.fixture || '';
      if (view === 'instructor') {
        state.competency = parsed.competency || 'all';
        state.status = parsed.status || 'all';
        state.q = parsed.q || '';
      }
      show(view, 'none');
      syncControls();
    } finally {
      lock = false;
    }
    writeHash('replace');
  }
  function onPack(packId) {
    state.pack = packId || state.pack;
    if (!lock && current === 'experience') writeHash('push');
  }
  function syncPack() {
    if (!window.LILRubric || !window.LILRubric.getPackId) return;
    const live = window.LILRubric.getPackId();
    if (state.view === 'experience' && state.pack && live && state.pack !== live && window.LILRubric.selectPack) {
      window.LILRubric.selectPack(state.pack);
    }
    const chosenPack = window.LILRubric.getPackId();
    if (chosenPack) state.pack = chosenPack;
    if (state.view === 'experience') writeHash('replace');
  }
  function bind() {
    document.querySelectorAll('.nav[data-view]').forEach(button => {
      button.addEventListener('click', () => show(button.dataset.view, 'push'));
    });
    document.querySelectorAll('[data-entry]').forEach(button => {
      button.addEventListener('click', () => {
        const entry = {
          practice: 'experience',
          instructor: 'instructor',
          research: 'research',
          results: 'results',
          design: 'design',
          canvas: 'canvas',
          overview: 'overview'
        }[button.dataset.entry];
        if (entry) show(entry, 'push');
      });
    });
    document.querySelectorAll('[data-open-view]').forEach(button => {
      button.addEventListener('click', () => show(button.dataset.openView, 'push'));
    });
    $('export').addEventListener('click', exportVisible);
    window.addEventListener('hashchange', () => {
      if (hashing) return;
      applyHash(location.hash);
    });
  }
  async function init() {
    bind();
    applyHash(location.hash);
    try {
      const responses = await Promise.all(['data/demo_records.json', 'data/illustrative_journeys.json'].map(path => fetch(path)));
      if (responses.some(response => !response.ok)) throw Error('Data file missing');
      [records, journeys] = await Promise.all(responses.map(response => response.json()));
      if (!Array.isArray(records) || !Array.isArray(journeys) || !records.length || !journeys.length) throw Error('Dataset is empty');
      chosen('journeySelect', journeys, record => record.student_id + ' · ' + names[record.competency]);
      $('journeySelect').addEventListener('change', () => {
        state.student = $('journeySelect').value;
        renderJourney();
        if (!lock && current === 'journey') writeHash('push');
      });
      set('researchCases', String(records.length));
      set('researchJourneys', String(journeys.length));
      const pattern = caseStats ? caseStats.disclosure(records) : '';
      set('researchCaseNote', pattern
        ? `Precomputed Qwen outputs. ${pattern}. These ratios are not a broad generalization.`
        : 'Precomputed Qwen outputs across repeated synthetic competency patterns.');
      initObservatory();
      renderInstructor();
      applyHash(location.hash);
      loadDiverse();
    } catch (error) {
      set('subtitle', 'Unable to load local data: ' + error.message + '. Publish the complete docs folder to GitHub Pages or serve it over HTTP.');
    }
  }
  window.LILApp = {onPack: onPack, syncPack: syncPack, applyHash: applyHash};
  init();
})();
