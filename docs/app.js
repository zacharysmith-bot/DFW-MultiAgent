(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  let records = [], journeys = [], current = 'observatory';
  const names = {problem: 'Problem framing', communication: 'README communication', ai_use: 'Responsible AI use'};
  const views = {
    observatory: ['Learning Observatory', 'Evidence-led insights into instructional gaps and AI feedback quality.'],
    journey: ['Student Learning Journey', 'Explore a complete fictional intervention trajectory.'],
    instructor: ['Instructor Intelligence', 'Review validation decisions and recurring instructional needs.'],
    experience: ['Experience the Intervention', 'Try a browser-only competency exercise and independent transfer task.'],
    research: ['Research & Methodology', 'Understand the evidence, limitations, and next validation steps.']
  };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function clear(id) { $(id).replaceChildren(); }
  function add(id, node) { $(id).append(node); }
  function set(id, text) { $(id).textContent = text == null ? 'Not available' : String(text); }
  function view(name) {
    if (!views[name]) return;
    current = name;
    document.querySelectorAll('.view').forEach(x => x.classList.toggle('active', x.id === name));
    document.querySelectorAll('.nav').forEach(x => {
      const on = x.dataset.view === name;
      x.classList.toggle('active', on);
      x.setAttribute('aria-current', on ? 'page' : 'false');
    });
    set('title', views[name][0]);
    set('subtitle', views[name][1]);
    set('breadcrumb', name.toUpperCase());
    window.scrollTo({top: 0, behavior: 'smooth'});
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
    const arr = records.filter(r => r.competency === key);
    if (!arr.length) return;
    const yes = arr.filter(r => r.validation === 'accepted').length;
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
  function initObservatory() {
    const accepted = records.filter(x => x.validation === 'accepted').length;
    clear('kpis');
    kpi($('kpis'), 'Synthetic feedback cases', records.length, 'V9 precomputed outputs');
    kpi($('kpis'), 'Automatically accepted', accepted, 'Not instructor-approved');
    kpi($('kpis'), 'Validation rejected', records.length - accepted, 'Fallback instruction used');
    kpi($('kpis'), 'Instructor review', records.length, 'Required in all cases');
    set('validationSubtitle', `V9 model responses, ${records.length} synthetic cases`);
    set('rejectionCallout', `The validator rejected ${records.length - accepted} of ${records.length} V9 outputs. Rejection is an engineering safeguard, not an independently verified accuracy judgment.`);
    set('heatmapSubtitle', `Illustrative ${journeys.length}-student profiles, not V9 assessment scores`);
    clear('validationBars');
    Object.keys(names).forEach(bar);
    chosen('caseSelect', records, r => r.student_id + ' · ' + names[r.competency]);
    $('caseSelect').addEventListener('change', caseSummary);
    $('inspectCase').addEventListener('click', () => {
      $('journeySelect').value = $('caseSelect').value;
      renderJourney();
      view('journey');
    });
    caseSummary();
    renderHeatmap();
  }
  function caseSummary() {
    const record = records.find(x => x.student_id === $('caseSelect').value);
    if (!record) return;
    const decision = record.validation === 'accepted' ? 'Accepted by automatic checks' : 'Rejected, approved fallback used';
    set('caseSummary', `${names[record.competency]}\n\nObserved gap: ${record.gap}\n\nValidation: ${decision}\n\n${(record.reasons || []).join('; ') || 'No flagged contradiction'}`);
  }
  function renderHeatmap() {
    clear('heatmap');
    ['', 'Problem', 'README', 'AI use'].forEach(title => add('heatmap', el('div', 'head', title)));
    journeys.forEach(journey => {
      add('heatmap', el('div', 'sid', journey.student_id));
      Object.keys(names).forEach(key => {
        const assessed = key === journey.competency;
        const button = el('button', assessed ? 'd' + journey.initial_score : 'na');
        button.type = 'button';
        button.title = assessed
          ? `${journey.student_id} · ${names[key]} · illustrative initial ${journey.initial_score}/4`
          : `${journey.student_id} · ${names[key]} · Not assessed`;
        button.setAttribute('aria-label', button.title);
        button.addEventListener('click', () => {
          $('journeySelect').value = journey.student_id;
          renderJourney();
          view('journey');
        });
        add('heatmap', button);
      });
    });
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
    const journey = journeys.find(x => x.student_id === $('journeySelect').value);
    if (!journey) return;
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
    const record = records.find(x => x.student_id === journey.student_id);
    clear('journeyFeedback');
    if (!record) return;
    add('journeyFeedback', el('p', '', `V9 validation: ${validationLabel(record.validation)}.`));
    if (record.reasons && record.reasons.length) add('journeyFeedback', el('p', 'muted', record.reasons.join('; ')));
    add('journeyFeedback', el('h3', '', 'Raw model feedback'));
    add('journeyFeedback', el('div', 'textblock', record.raw_feedback));
    add('journeyFeedback', el('h3', '', 'Validated or fallback feedback'));
    add('journeyFeedback', el('div', 'textblock', record.final_feedback));
  }
  function acceptedRatio(competency) {
    const rows = records.filter(r => r.competency === competency);
    const yes = rows.filter(r => r.validation === 'accepted').length;
    return `${yes} / ${rows.length}`;
  }
  function renderInstructor() {
    clear('instructorKpis');
    kpi($('instructorKpis'), 'V9 cases', records.length, 'Precomputed');
    kpi($('instructorKpis'), 'Problem accepted', acceptedRatio('problem'), 'Pattern-based checks');
    kpi($('instructorKpis'), 'README accepted', acceptedRatio('communication'), 'Pattern-based checks');
    kpi($('instructorKpis'), 'AI-use accepted', acceptedRatio('ai_use'), 'Pattern-based checks');
    ['filterCompetency', 'filterStatus', 'filterSearch'].forEach(id => $(id).addEventListener(id === 'filterSearch' ? 'input' : 'change', renderTable));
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
    return records.filter(r => (competency === 'all' || r.competency === competency) && (status === 'all' || (status === 'accepted' ? r.validation === 'accepted' : r.validation !== 'accepted')) && r.student_id.includes(query));
  }
  function renderTable() {
    clear('recordTable');
    const arr = filtered();
    arr.forEach(record => {
      const tr = el('tr');
      const td = el('td');
      const btn = el('button', '', record.student_id);
      btn.type = 'button';
      btn.addEventListener('click', () => {
        $('journeySelect').value = record.student_id;
        renderJourney();
        view('journey');
      });
      td.append(btn);
      tr.append(td, el('td', '', names[record.competency]));
      const status = el('td');
      status.append(el('span', 'tag ' + (record.validation === 'accepted' ? 'ok' : 'bad'), validationLabel(record.validation)));
      tr.append(status, el('td', '', (record.reasons || []).join('; ') || 'No flagged contradiction'), el('td', '', 'Required'));
      add('recordTable', tr);
    });
    set('filterCount', `${arr.length} of ${records.length} fictional records shown`);
  }
  const scenarios = {
    problem: {
      first: 'A student club wants a budget-tracking tool. Identify a specific intended user and a measurable budget or time constraint in one problem statement.',
      second: 'A food pantry needs a volunteer scheduling tool. Identify a specific user and a numeric weekly capacity or time constraint.',
      lesson: 'A clear problem statement names who experiences the need and the measurable limitation that shapes the solution.'
    },
    communication: {
      first: 'A shift planner is saved as shifts.xlsx. Explain how a new user opens it and what they do first.',
      second: 'An attendance workbook is saved as attendance.xlsx. Write reproducible opening instructions.',
      lesson: 'Reproducible instructions name the file, application, and a concrete first action.'
    },
    ai_use: {
      first: 'AI suggested a chart for a club budget report. Document the task and how you independently verified or revised it.',
      second: 'AI suggested a summary table for an event report. Document the task and a concrete human check or change.',
      lesson: 'A responsible AI-use record describes a genuine task and what you checked, changed, kept, or rejected.'
    }
  };
  function signalLine(item) {
    const li = el('li');
    if (item.detected) {
      li.append(document.createTextNode('✓ ' + item.label));
      if (item.evidence) li.append(el('span', 'match', ' — matched "' + item.evidence + '"'));
    } else {
      li.textContent = 'Needs work: ' + item.label;
    }
    return li;
  }
  function initPractice() {
    const update = () => {
      const key = $('practiceCompetency').value;
      set('practiceScenario', scenarios[key].first);
      set('transferScenario', scenarios[key].second);
      $('practiceAnswer').value = '';
      $('transferAnswer').value = '';
      set('practiceResult', 'Complete a practice response to see observable elements and approved instruction.');
      set('practiceMessage', '');
      set('transferResult', '');
    };
    $('practiceCompetency').addEventListener('change', update);
    $('practiceReset').addEventListener('click', update);
    $('practiceCheck').addEventListener('click', () => {
      const answer = $('practiceAnswer').value.trim();
      if (answer.length < 15) {
        set('practiceMessage', 'Please enter a substantive response of at least 15 characters.');
        return;
      }
      const key = $('practiceCompetency').value;
      const result = PracticeCheck.score(key, answer, false);
      clear('practiceResult');
      add('practiceResult', el('h3', '', result.met ? 'All practice signals detected' : 'Some practice signals are missing'));
      const list = el('ul', 'feedback-list');
      result.signals.forEach(item => list.append(signalLine(item)));
      add('practiceResult', list);
      add('practiceResult', el('p', '', scenarios[key].lesson));
      set('practiceMessage', 'This is a rule-based practice check, not an AI evaluation or official score.');
    });
    $('transferCheck').addEventListener('click', () => {
      const answer = $('transferAnswer').value.trim();
      if (answer.length < 15) {
        set('transferResult', 'Please enter at least 15 characters.');
        return;
      }
      const result = PracticeCheck.score($('practiceCompetency').value, answer, true);
      const lines = [(result.met ? 'All transfer signals detected.' : 'Some transfer signals are missing.')];
      result.signals.forEach(item => {
        lines.push(item.detected ? `${item.label}: matched "${item.evidence}"` : `${item.label}: not detected`);
      });
      lines.push('This is provisional browser feedback, not verified mastery.');
      set('transferResult', lines.join('\n'));
    });
    update();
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
  function csvEscape(value) {
    const text = String(value ?? '');
    return /[",\n]/.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text;
  }
  function exportExperience() {
    const key = $('practiceCompetency').value;
    const stages = [
      ['practice', scenarios[key].first, $('practiceAnswer').value, false],
      ['transfer', scenarios[key].second, $('transferAnswer').value, true]
    ];
    const lines = [['competency', 'stage', 'prompt', 'response', 'signal', 'detected', 'matched_phrase']];
    stages.forEach(([stage, prompt, response, second]) => {
      const result = PracticeCheck.score(key, response, second);
      result.signals.forEach(item => lines.push([key, stage, prompt, response, item.label, item.detected ? 'yes' : 'no', item.evidence]));
    });
    download('learning-intervention-lab-experience.csv', lines.map(row => row.map(csvEscape).join(',')).join('\n'), 'text/csv');
  }
  function exportVisible() {
    if (current === 'experience') {
      exportExperience();
      return;
    }
    let data;
    if (current === 'instructor') data = filtered();
    else if (current === 'journey') {
      const journey = journeys.find(x => x.student_id === $('journeySelect').value) || null;
      const record = journey ? records.find(x => x.student_id === journey.student_id) : null;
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
    else data = {records: records.length, illustrative_journeys: journeys.length, real_students: 0};
    download(`learning-intervention-lab-${current}.json`, JSON.stringify(data, null, 2), 'application/json');
  }
  async function init() {
    document.querySelectorAll('.nav').forEach(b => b.addEventListener('click', () => view(b.dataset.view)));
    $('export').addEventListener('click', exportVisible);
    try {
      const res = await Promise.all(['data/demo_records.json', 'data/illustrative_journeys.json'].map(x => fetch(x)));
      if (res.some(r => !r.ok)) throw Error('Data file missing');
      [records, journeys] = await Promise.all(res.map(r => r.json()));
      if (!Array.isArray(records) || !Array.isArray(journeys) || !records.length || !journeys.length) throw Error('Dataset is empty');
      chosen('journeySelect', journeys, r => r.student_id + ' · ' + names[r.competency]);
      $('journeySelect').addEventListener('change', renderJourney);
      set('researchCases', String(records.length));
      set('researchJourneys', String(journeys.length));
      initObservatory();
      renderJourney();
      renderInstructor();
      initPractice();
    } catch (error) {
      set('subtitle', 'Unable to load local data: ' + error.message + '. Publish the complete docs folder to GitHub Pages or serve it over HTTP.');
    }
  }
  init();
})();
