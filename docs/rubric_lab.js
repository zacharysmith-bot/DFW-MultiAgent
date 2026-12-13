/* Practice lab, optional free/local AI drawer, and in-browser Rubric Pack builder.
   Strings from packs, students, and models are assigned with textContent only. */
(function () {
  'use strict';
  const engine = window.RubricEngine;
  if (!engine || !document.getElementById('packSelect')) return;

  const $ = id => document.getElementById(id);
  const PROGRESS_KEY = 'lil.rubric.progress.v1';
  const CUSTOM_KEY = 'lil.rubric.customPack';
  const ACTIVE_KEY = 'lil.rubric.activePackId';
  const AI_KEY = 'lil.rubric.aiSettings';

  let shipped = [];
  let customPack = null;
  let pack = null;
  let progress = null;
  let draft = null;
  let busy = false;
  let aiSettings = loadAiSettings();

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function download(filename, text, type) {
    const blob = new Blob([text], {type: type});
    const url = URL.createObjectURL(blob);
    const link = el('a');
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function loadMap() {
    try { return JSON.parse(localStorage.getItem(PROGRESS_KEY)) || {}; }
    catch (error) { return {}; }
  }

  function saveProgress() {
    if (!pack || !progress) return;
    const all = loadMap();
    all[pack.id] = progress;
    localStorage.setItem(PROGRESS_KEY, JSON.stringify(all));
  }

  function loadAiSettings() {
    const defaults = {enabled: false, baseUrl: 'http://127.0.0.1:8787/v1', model: 'qwen2.5:7b', apiKey: ''};
    try {
      const saved = JSON.parse(sessionStorage.getItem(AI_KEY) || 'null');
      if (!saved || typeof saved !== 'object') return defaults;
      return {
        enabled: Boolean(saved.enabled),
        baseUrl: typeof saved.baseUrl === 'string' && saved.baseUrl ? saved.baseUrl : defaults.baseUrl,
        model: typeof saved.model === 'string' && saved.model ? saved.model : defaults.model,
        apiKey: typeof saved.apiKey === 'string' ? saved.apiKey : ''
      };
    } catch (error) {
      return defaults;
    }
  }

  function saveAiSettings() {
    aiSettings = {
      enabled: $('aiEnabled').checked,
      baseUrl: $('aiBase').value.trim() || 'http://127.0.0.1:8787/v1',
      model: $('aiModel').value.trim() || 'qwen2.5:7b',
      apiKey: $('aiKey').value
    };
    sessionStorage.setItem(AI_KEY, JSON.stringify(aiSettings));
  }

  function readStoredCustom() {
    const raw = sessionStorage.getItem(CUSTOM_KEY) || localStorage.getItem(CUSTOM_KEY);
    if (!raw) return null;
    try {
      const parsed = JSON.parse(raw);
      return engine.validatePack(parsed).ok ? parsed : null;
    } catch (error) {
      return null;
    }
  }

  function storeCustom(next) {
    customPack = next;
    const text = JSON.stringify(next);
    localStorage.setItem(CUSTOM_KEY, text);
    sessionStorage.setItem(CUSTOM_KEY, text);
  }

  function option(value, label) {
    const node = el('option', '', label);
    node.value = value;
    return node;
  }

  function rebuildSelect(selected) {
    const select = $('packSelect');
    select.replaceChildren();
    shipped.forEach(item => select.append(option(item.id, item.title + ' · ' + item.domain)));
    if (customPack) select.append(option('__custom__', 'Custom · ' + customPack.title));
    if (selected) select.value = selected;
  }

  function rebuildTemplates(selectedId) {
    const select = $('builderTemplate');
    select.replaceChildren(option('', 'Blank pack'));
    shipped.forEach(item => select.append(option(item.id, item.title)));
    if (selectedId) select.value = selectedId;
  }

  function scoreText(value) {
    return value === 0 || value === 2 || value === 4 ? String(value) : '—';
  }

  function showEmpty() {
    const box = $('practiceResult');
    box.className = 'empty-state';
    box.replaceChildren(document.createTextNode('Submit a response to see matched evidence and coaching for one gap.'));
  }

  function renderMastery() {
    const list = $('masteryList');
    list.replaceChildren();
    if (!pack || !progress) return;
    pack.criteria.forEach(criterion => {
      const slot = progress.criteria[criterion.id];
      const row = el('div', 'rp-mastery');
      const state = slot.mastered ? 'Mastered on transfer' : 'Not mastered';
      row.append(
        el('strong', '', criterion.name),
        el('span', '', 'Practice ' + scoreText(slot.practice_score) + ' · Transfer ' + scoreText(slot.transfer_score)),
        el('span', 'rp-badge ' + (slot.mastered ? 'det' : 'wait'), state)
      );
      list.append(row);
    });
  }

  function renderChrome() {
    $('packBlurb').textContent = pack.title + ' · ' + pack.domain + '. ' + pack.description + ' Provisional check only — not a grade or a learning-gain claim.';
    $('practiceScenario').textContent = pack.initial_prompt;
    $('transferScenario').textContent = pack.transfer_prompt;
    const open = Boolean(progress.practice_cleared);
    $('transferBlock').hidden = !open;
    $('transferLock').textContent = open
      ? 'Transfer is open. A criterion is mastered only when this new scenario scores 4. Mastery stays on this device until you reset.'
      : 'The transfer scenario stays locked until every criterion scores 4 on the original prompt.';
    $('revealExemplar').hidden = !progress.exemplar_unlocked;
    if (!progress.exemplar_unlocked) {
      $('exemplarBox').hidden = true;
      $('exemplarBox').replaceChildren();
    }
    renderMastery();
  }

  function quote(parent, label, quoteText, kind) {
    parent.append(document.createTextNode(label + (kind === 'miss' ? '' : ': ' + kind + ' “')));
    if (kind !== 'miss') {
      parent.append(el('span', 'rp-quote', quoteText));
      parent.append(document.createTextNode('”'));
    } else parent.textContent = label;
  }

  function renderEvidence(evaluation, focusId) {
    const wrap = el('div');
    evaluation.criteria.forEach(row => {
      const card = el('div', 'rp-criterion' + (row.id === focusId ? ' is-focus' : ''));
      card.append(el('h3', '', row.name + ' · score ' + row.score));
      const criterion = pack.criteria.find(item => item.id === row.id);
      if (criterion && criterion.levels) card.append(el('p', 'muted', criterion.levels[String(row.score)] || ''));
      const list = el('ul', 'feedback-list');
      row.signals.forEach(signal => {
        const item = el('li');
        if (signal.matched && signal.quotes.length) quote(item, signal.label, signal.quotes[0], 'matched');
        else if (signal.negatedQuotes && signal.negatedQuotes.length) quote(item, signal.label, signal.negatedQuotes[0], 'negated');
        else item.textContent = signal.label + ': not detected';
        list.append(item);
      });
      row.antiHits.forEach(hit => {
        const item = el('li');
        quote(item, 'Anti-pattern ' + hit.label, hit.quote, 'matched');
        list.append(item);
      });
      card.append(list);
      if (row.id !== focusId && row.score < 4) {
        card.append(el('p', 'muted', 'Evidence only. Coaching stays on the single highest-leverage gap.'));
      }
      wrap.append(card);
    });
    return wrap;
  }

  function badgeClass(label) {
    if (label === engine.SOURCE_AI) return 'ai';
    if (label === engine.SOURCE_FALLBACK) return 'fall';
    return 'det';
  }

  function renderCoaching(coaching) {
    const card = el('div', 'rp-coach');
    card.append(el('span', 'rp-badge ' + badgeClass(coaching.sourceLabel), coaching.sourceLabel));
    const texts = coaching.texts.slice();
    if (coaching.score === 0 && texts.length) {
      card.append(el('h3', '', 'Worked micro-example'));
      card.append(el('p', 'rp-example', texts.shift()));
      if (texts.length) card.append(el('h3', '', coaching.sourceLabel === engine.SOURCE_DETERMINISTIC ? 'Narrow question' : 'Coaching'));
    } else if (coaching.score === 2 && coaching.sourceLabel === engine.SOURCE_DETERMINISTIC) {
      card.append(el('h3', '', 'Revision nudge'));
    } else if (texts.length) {
      card.append(el('h3', '', coaching.focusId ? 'Coaching' : 'Next step'));
    }
    texts.forEach(text => card.append(el('p', '', text)));
    return card;
  }

  function renderResult(evaluation, coaching, heading) {
    const box = $('practiceResult');
    box.className = '';
    box.replaceChildren(el('h3', '', heading), renderEvidence(evaluation, coaching.focusId), renderCoaching(coaching));
    box.focus();
  }

  function chatUrl(base) {
    const trimmed = String(base || '').trim().replace(/\/+$/, '');
    if (/\/chat\/completions$/i.test(trimmed)) return trimmed;
    return trimmed + '/chat/completions';
  }

  async function callAi(text) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 20000);
    try {
      const headers = {'Content-Type': 'application/json'};
      if (aiSettings.apiKey) headers.Authorization = 'Bearer ' + aiSettings.apiKey;
      const response = await fetch(chatUrl(aiSettings.baseUrl), {
        method: 'POST',
        headers: headers,
        signal: controller.signal,
        body: JSON.stringify({
          model: aiSettings.model,
          temperature: 0,
          messages: engine.buildAiMessages(pack, text),
          lil_context: {
            student_response: text,
            exemplar_4: pack.exemplars['4'],
            criterion_ids: pack.criteria.map(criterion => criterion.id)
          }
        })
      });
      if (!response.ok) return {state: 'rejected', reason: 'http_' + response.status};
      const data = await response.json();
      if (data.lil_validation && data.lil_validation.ok === false) return {state: 'rejected', reason: data.lil_validation.reason || 'rejected'};
      const content = data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content;
      const verdict = engine.validateAiFeedback(content, text, pack.criteria.map(criterion => criterion.id), pack.exemplars['4']);
      if (!verdict.ok) return {state: 'rejected', reason: verdict.reason};
      return {state: 'validated', criteria: verdict.criteria};
    } catch (error) {
      return {state: 'rejected', reason: 'unreachable'};
    } finally {
      clearTimeout(timer);
    }
  }

  async function submit(phase) {
    if (!pack || busy) return;
    const transfer = phase === 'transfer';
    if (transfer && !progress.practice_cleared) {
      $('transferResult').textContent = 'Finish the original scenario before the transfer task.';
      return;
    }
    const field = $(transfer ? 'transferAnswer' : 'practiceAnswer');
    const text = field.value.trim();
    const status = $(transfer ? 'transferResult' : 'practiceMessage');
    if (text.length < 15) {
      status.textContent = 'Please enter a substantive response of at least 15 characters.';
      return;
    }
    busy = true;
    $('practiceCheck').disabled = true;
    $('transferCheck').disabled = true;
    status.textContent = aiSettings.enabled ? 'Checking evidence. Optional model coaching is on for this tab.' : 'Checking evidence in the browser.';
    try {
      const evaluation = engine.evaluate(pack, text, transfer ? 'transfer' : 'initial');
      let aiCall = {state: 'off'};
      if (aiSettings.enabled) aiCall = await callAi(text);
      const coaching = engine.describeCoaching(pack, evaluation, aiCall, transfer ? 'transfer' : 'initial');
      progress = engine.applyAttempt(progress, pack, transfer ? 'transfer' : 'initial', text, evaluation, {feedbackSource: coaching.sourceLabel});
      saveProgress();
      renderChrome();
      renderResult(evaluation, coaching, transfer ? 'Transfer check' : 'Original scenario');
      status.textContent = coaching.sourceLabel + (progress.all_mastered ? ' Provisional mastery is stored on this device.' : '');
    } finally {
      busy = false;
      $('practiceCheck').disabled = false;
      $('transferCheck').disabled = false;
    }
  }

  function activatePack(value) {
    const next = value === '__custom__' ? customPack : shipped.find(item => item.id === value);
    if (!next) return;
    pack = next;
    if ($('packSelect').value !== value) $('packSelect').value = value;
    sessionStorage.setItem(ACTIVE_KEY, value);
    progress = engine.normalizeProgress(loadMap()[pack.id], pack);
    $('practiceAnswer').value = '';
    $('transferAnswer').value = '';
    $('practiceMessage').textContent = '';
    $('transferResult').textContent = '';
    showEmpty();
    renderChrome();
    const practice = [...(progress.attempts || [])].reverse().find(item => item.phase === 'practice');
    const transfer = [...(progress.attempts || [])].reverse().find(item => item.phase === 'transfer');
    if (practice) $('practiceAnswer').value = practice.text;
    if (transfer) $('transferAnswer').value = transfer.text;
  }

  function currentReceipt() {
    return engine.buildExport(progress, pack, new Date().toISOString());
  }

  function downloadCsv() {
    if (!pack || !progress) return;
    const receipt = currentReceipt();
    download('rubric-pack-' + pack.id + '-receipt.csv', receipt.csv, 'text/csv');
  }

  function downloadText() {
    if (!pack || !progress) return;
    const receipt = currentReceipt();
    download('rubric-pack-' + pack.id + '-receipt.txt', receipt.text, 'text/plain');
  }

  function resetProgress() {
    if (!pack) return;
    const all = loadMap();
    delete all[pack.id];
    localStorage.setItem(PROGRESS_KEY, JSON.stringify(all));
    progress = engine.createProgress(pack);
    $('practiceAnswer').value = '';
    $('transferAnswer').value = '';
    $('practiceMessage').textContent = 'Progress for this pack was cleared on this device.';
    $('transferResult').textContent = '';
    showEmpty();
    renderChrome();
  }

  function revealExemplar() {
    if (!pack || !progress || !progress.exemplar_unlocked) return;
    const box = $('exemplarBox');
    box.hidden = false;
    box.replaceChildren(
      el('h3', '', 'Strong anchor for the original scenario'),
      el('p', 'muted', 'This model answer is for the original scenario. The transfer task needs the same kind of evidence in the new context.'),
      el('p', 'rp-example', pack.exemplars['4'])
    );
  }

  function applyUploaded(text, statusNode) {
    let parsed;
    try { parsed = JSON.parse(text); }
    catch (error) {
      statusNode.textContent = 'That file is not valid JSON.';
      return null;
    }
    const result = engine.validatePack(parsed);
    if (!result.ok) {
      statusNode.textContent = result.errors.slice(0, 4).map(error => error.path + ': ' + error.message).join(' ');
      return null;
    }
    storeCustom(parsed);
    rebuildSelect('__custom__');
    activatePack('__custom__');
    statusNode.textContent = 'Custom pack loaded: ' + parsed.title + '.';
    return parsed;
  }

  function field(labelText, value, oninput, multiline) {
    const label = el('label');
    label.append(el('span', '', labelText));
    const input = el(multiline ? 'textarea' : 'input');
    input.value = value || '';
    input.addEventListener('input', () => oninput(input.value));
    label.append(input);
    return label;
  }

  function selectField(labelText, values, current, oninput) {
    const label = el('label');
    label.append(el('span', '', labelText));
    const select = el('select');
    values.forEach(value => select.append(option(value, value)));
    select.value = values.indexOf(current) === -1 ? values[0] : current;
    select.addEventListener('change', () => oninput(select.value));
    label.append(select);
    return label;
  }

  function nextId(items, prefix) {
    const used = {};
    items.forEach(item => { used[item.id] = true; });
    let n = items.length + 1;
    let id = prefix + '_' + n;
    while (used[id]) {
      n += 1;
      id = prefix + '_' + n;
    }
    return id;
  }

  function blankCriterion() {
    return {
      id: 'criterion_1',
      name: '',
      description: '',
      levels: {'0': '', '2': '', '4': ''},
      required_signals: [{id: 'signal_1', label: '', kind: 'keyword', pattern: ''}],
      anti_patterns: [],
      worked_micro_example: '',
      guiding_question: '',
      revision_nudge: '',
      fallback_feedback: ''
    };
  }

  function blankPack() {
    return {
      schema_version: '1.0',
      id: 'my-rubric',
      title: '',
      domain: '',
      version: '1.0.0',
      description: '',
      initial_prompt: '',
      transfer_prompt: '',
      criteria: [blankCriterion()],
      exemplars: {'0': '', '2': '', '4': ''}
    };
  }

  function syncMeta() {
    draft.id = $('packId').value.trim();
    draft.title = $('packTitle').value;
    draft.domain = $('packDomain').value;
    draft.version = $('packVersion').value;
    draft.description = $('packDescription').value;
    draft.initial_prompt = $('initialPrompt').value;
    draft.transfer_prompt = $('transferPrompt').value;
    draft.exemplars['0'] = $('exemplar0').value;
    draft.exemplars['2'] = $('exemplar2').value;
    draft.exemplars['4'] = $('exemplar4').value;
  }

  function exportPack() {
    syncMeta();
    const copy = JSON.parse(JSON.stringify(draft));
    delete copy.legacy;
    (copy.criteria || []).forEach(criterion => {
      (criterion.required_signals || []).forEach(signal => {
        if (!signal.transfer_pattern) delete signal.transfer_pattern;
        if (!signal.flags) delete signal.flags;
      });
      (criterion.anti_patterns || []).forEach(anti => { if (!anti.note) delete anti.note; });
    });
    return copy;
  }

  function setBuilderStatus(text) {
    $('builderStatus').textContent = text;
  }

  function validateBuilder() {
    const result = engine.validatePack(exportPack());
    const list = $('builderErrors');
    list.replaceChildren();
    if (result.ok) {
      list.append(el('li', '', 'This pack matches the Rubric Pack schema.'));
      return result;
    }
    result.errors.forEach(error => list.append(el('li', '', (error.path || 'pack') + ': ' + error.message)));
    return result;
  }

  function fillForm() {
    $('packId').value = draft.id || '';
    $('packTitle').value = draft.title || '';
    $('packDomain').value = draft.domain || '';
    $('packVersion').value = draft.version || '';
    $('packDescription').value = draft.description || '';
    $('initialPrompt').value = draft.initial_prompt || '';
    $('transferPrompt').value = draft.transfer_prompt || '';
    $('exemplar0').value = draft.exemplars && draft.exemplars['0'] || '';
    $('exemplar2').value = draft.exemplars && draft.exemplars['2'] || '';
    $('exemplar4').value = draft.exemplars && draft.exemplars['4'] || '';
    renderCriteria();
    validateBuilder();
  }

  function adopt(packObject) {
    draft = JSON.parse(JSON.stringify(packObject));
    delete draft.legacy;
    if (!draft.exemplars) draft.exemplars = {'0': '', '2': '', '4': ''};
    if (!Array.isArray(draft.criteria) || !draft.criteria.length) draft.criteria = [blankCriterion()];
    fillForm();
  }

  function button(label, className, onClick) {
    const node = el('button', className, label);
    node.type = 'button';
    node.addEventListener('click', onClick);
    return node;
  }

  function renderCriteria() {
    const host = $('builderCriteria');
    host.replaceChildren();
    draft.criteria.forEach((criterion, index) => {
      const card = el('fieldset', 'builder-card');
      card.append(el('legend', '', 'Criterion ' + (index + 1)));
      card.append(field('Id', criterion.id, value => { criterion.id = value.trim(); validateBuilder(); }));
      card.append(field('Name', criterion.name, value => { criterion.name = value; validateBuilder(); }));
      card.append(field('Description', criterion.description, value => { criterion.description = value; validateBuilder(); }, true));
      card.append(field('Level 0', criterion.levels['0'], value => { criterion.levels['0'] = value; validateBuilder(); }, true));
      card.append(field('Level 2', criterion.levels['2'], value => { criterion.levels['2'] = value; validateBuilder(); }, true));
      card.append(field('Level 4', criterion.levels['4'], value => { criterion.levels['4'] = value; validateBuilder(); }, true));
      (criterion.required_signals || []).forEach((signal, signalIndex) => {
        const block = el('div', 'builder-sub');
        block.append(el('h3', '', 'Signal ' + (signalIndex + 1)));
        block.append(field('Signal id', signal.id, value => { signal.id = value.trim(); validateBuilder(); }));
        block.append(field('Label', signal.label, value => { signal.label = value; validateBuilder(); }));
        block.append(selectField('Kind', ['keyword', 'regex', 'unit'], signal.kind, value => { signal.kind = value; validateBuilder(); }));
        block.append(field('Pattern', signal.pattern, value => { signal.pattern = value; validateBuilder(); }, true));
        block.append(field('Transfer pattern (optional)', signal.transfer_pattern || '', value => { signal.transfer_pattern = value; validateBuilder(); }, true));
        block.append(button('Remove signal', 'outline', () => {
          if (criterion.required_signals.length === 1) {
            setBuilderStatus('Each criterion needs at least one signal.');
            return;
          }
          criterion.required_signals.splice(signalIndex, 1);
          renderCriteria();
          validateBuilder();
        }));
        card.append(block);
      });
      card.append(button('Add signal', 'outline', () => {
        criterion.required_signals.push({id: nextId(criterion.required_signals, 'signal'), label: '', kind: 'keyword', pattern: ''});
        renderCriteria();
        validateBuilder();
      }));
      (criterion.anti_patterns || []).forEach((anti, antiIndex) => {
        const block = el('div', 'builder-sub');
        block.append(el('h3', '', 'Anti-pattern ' + (antiIndex + 1)));
        block.append(field('Anti-pattern id', anti.id, value => { anti.id = value.trim(); validateBuilder(); }));
        block.append(field('Label', anti.label, value => { anti.label = value; validateBuilder(); }));
        block.append(selectField('Kind', ['keyword', 'regex'], anti.kind || 'keyword', value => { anti.kind = value; validateBuilder(); }));
        block.append(field('Pattern', anti.pattern, value => { anti.pattern = value; validateBuilder(); }, true));
        block.append(field('Invalidates (* or a signal id)', anti.invalidates || '*', value => { anti.invalidates = value.trim(); validateBuilder(); }));
        block.append(button('Remove anti-pattern', 'outline', () => {
          criterion.anti_patterns.splice(antiIndex, 1);
          renderCriteria();
          validateBuilder();
        }));
        card.append(block);
      });
      card.append(button('Add anti-pattern', 'outline', () => {
        criterion.anti_patterns.push({id: nextId(criterion.anti_patterns, 'trap'), label: '', kind: 'keyword', pattern: '', invalidates: '*'});
        renderCriteria();
        validateBuilder();
      }));
      card.append(field('Worked micro-example', criterion.worked_micro_example, value => { criterion.worked_micro_example = value; validateBuilder(); }, true));
      card.append(field('Narrow question', criterion.guiding_question, value => { criterion.guiding_question = value; validateBuilder(); }));
      card.append(field('Revision nudge', criterion.revision_nudge, value => { criterion.revision_nudge = value; validateBuilder(); }, true));
      card.append(field('Fallback feedback', criterion.fallback_feedback, value => { criterion.fallback_feedback = value; validateBuilder(); }, true));
      card.append(button('Remove criterion', 'outline', () => {
        if (draft.criteria.length === 1) {
          setBuilderStatus('A pack needs at least one criterion.');
          return;
        }
        draft.criteria.splice(index, 1);
        renderCriteria();
        validateBuilder();
      }));
      host.append(card);
    });
  }

  function bindMeta() {
    const pairs = [
      ['packId', value => { draft.id = value.trim(); }],
      ['packTitle', value => { draft.title = value; }],
      ['packDomain', value => { draft.domain = value; }],
      ['packVersion', value => { draft.version = value; }],
      ['packDescription', value => { draft.description = value; }],
      ['initialPrompt', value => { draft.initial_prompt = value; }],
      ['transferPrompt', value => { draft.transfer_prompt = value; }],
      ['exemplar0', value => { draft.exemplars['0'] = value; }],
      ['exemplar2', value => { draft.exemplars['2'] = value; }],
      ['exemplar4', value => { draft.exemplars['4'] = value; }]
    ];
    pairs.forEach(([id, apply]) => {
      $(id).addEventListener('input', () => {
        apply($(id).value);
        validateBuilder();
      });
    });
  }

  function copyPrompt() {
    const prompt = engine.freeAiPrompt($('canvasSource').value);
    $('freePromptOut').value = prompt;
    const done = () => setBuilderStatus('Copied the free-AI prompt. Paste it into any free model, then paste the JSON result below.');
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(prompt).then(done).catch(() => {
        $('freePromptOut').focus();
        $('freePromptOut').select();
        setBuilderStatus('Clipboard permission was blocked. The prompt is selected in the box below.');
      });
    } else {
      $('freePromptOut').focus();
      setBuilderStatus('The prompt is in the box below.');
    }
  }

  function applyPastedJson() {
    let parsed;
    try { parsed = JSON.parse($('pasteJson').value); }
    catch (error) {
      setBuilderStatus('That text is not valid JSON.');
      return;
    }
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      setBuilderStatus('A Rubric Pack has to be a JSON object.');
      return;
    }
    adopt(parsed);
    const result = validateBuilder();
    setBuilderStatus(result.ok ? 'JSON applied. Schema check passed.' : 'JSON applied. The schema check lists what to fix.');
    const match = shipped.find(item => item.id === parsed.id);
    $('builderTemplate').value = match ? match.id : '';
  }

  function downloadPack() {
    const body = exportPack();
    const result = engine.validatePack(body);
    download((body.id || 'rubric-pack') + '.json', JSON.stringify(body, null, 2) + '\n', 'application/json');
    setBuilderStatus(result.ok ? 'Downloaded a valid Rubric Pack.' : 'Downloaded the current draft. The schema check still lists errors.');
  }

  function testInLab() {
    const body = exportPack();
    const result = engine.validatePack(body);
    if (!result.ok) {
      setBuilderStatus('Fix the schema errors before testing this pack in the lab.');
      $('builderErrors').focus();
      return;
    }
    storeCustom(body);
    rebuildSelect('__custom__');
    activatePack('__custom__');
    const nav = document.querySelector('.nav[data-view="experience"]');
    if (nav) nav.click();
    $('practiceMessage').textContent = 'Custom pack "' + body.title + '" is loaded for this browser.';
  }

  function openAiDialog() {
    $('aiEnabled').checked = aiSettings.enabled;
    $('aiBase').value = aiSettings.baseUrl;
    $('aiModel').value = aiSettings.model;
    $('aiKey').value = aiSettings.apiKey;
    $('aiStatus').textContent = 'The key is kept in session storage for this tab and is not written into the repository.';
    if (!$('aiDialog').open) $('aiDialog').showModal();
  }

  function wire() {
    $('packSelect').addEventListener('change', () => {
      activatePack($('packSelect').value);
      if (window.LILApp && window.LILApp.onPack) {
        const packId = customPack && pack === customPack ? 'custom' : (pack ? pack.id : '');
        window.LILApp.onPack(packId);
      }
    });
    $('packUpload').addEventListener('change', () => {
      const file = $('packUpload').files && $('packUpload').files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        applyUploaded(String(reader.result || ''), $('practiceMessage'));
        $('packUpload').value = '';
      };
      reader.readAsText(file);
    });
    $('practiceCheck').addEventListener('click', () => submit('initial'));
    $('transferCheck').addEventListener('click', () => submit('transfer'));
    $('practiceReset').addEventListener('click', resetProgress);
    $('revealExemplar').addEventListener('click', revealExemplar);
    $('exportCsv').addEventListener('click', downloadCsv);
    $('exportText').addEventListener('click', downloadText);
    $('practiceAnswer').addEventListener('keydown', event => {
      if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') submit('initial');
    });
    $('transferAnswer').addEventListener('keydown', event => {
      if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') submit('transfer');
    });
    $('aiSettingsOpen').addEventListener('click', openAiDialog);
    $('aiSave').addEventListener('click', () => {
      saveAiSettings();
      $('aiStatus').textContent = aiSettings.enabled ? 'Saved for this tab. The next check may call your endpoint.' : 'Saved. AI coaching is off.';
    });
    $('aiForget').addEventListener('click', () => {
      $('aiKey').value = '';
      saveAiSettings();
      $('aiStatus').textContent = 'The API key was removed from this tab.';
    });
    $('aiClose').addEventListener('click', () => $('aiDialog').close());
    $('builderTemplate').addEventListener('change', () => {
      const chosen = shipped.find(item => item.id === $('builderTemplate').value);
      adopt(chosen || blankPack());
      setBuilderStatus(chosen ? 'Loaded ' + chosen.title + ' as a template. Downloads do not change the shipped file.' : 'Blank pack. The schema check shows what is still required.');
    });
    $('builderUpload').addEventListener('change', () => {
      const file = $('builderUpload').files && $('builderUpload').files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        $('pasteJson').value = String(reader.result || '');
        applyPastedJson();
        $('builderUpload').value = '';
      };
      reader.readAsText(file);
    });
    $('copyPrompt').addEventListener('click', copyPrompt);
    $('applyJson').addEventListener('click', applyPastedJson);
    $('addCriterion').addEventListener('click', () => {
      const criterion = blankCriterion();
      criterion.id = nextId(draft.criteria, 'criterion');
      draft.criteria.push(criterion);
      renderCriteria();
      validateBuilder();
    });
    $('downloadPack').addEventListener('click', downloadPack);
    $('testPack').addEventListener('click', testInLab);
    bindMeta();
    $('builderErrors').tabIndex = -1;
    $('practiceResult').setAttribute('aria-live', 'polite');
  }

  async function init() {
    wire();
    draft = blankPack();
    try {
      const indexResponse = await fetch('data/rubric_packs/index.json', {cache: 'no-store'});
      if (!indexResponse.ok) throw new Error('Rubric pack index is missing');
      const index = await indexResponse.json();
      const files = await Promise.all(index.packs.map(row => fetch('data/rubric_packs/' + row.file, {cache: 'no-store'})));
      if (files.some(response => !response.ok)) throw new Error('A rubric pack file is missing');
      shipped = await Promise.all(files.map(response => response.json()));
      shipped.forEach(item => {
        const result = engine.validatePack(item);
        if (!result.ok) throw new Error(item.id + ' failed schema validation');
      });
      customPack = readStoredCustom();
      const route = window.LILRouter ? window.LILRouter.parse(location.hash) : null;
      const hashPack = route && route.view === 'experience' ? route.pack : '';
      const selected = sessionStorage.getItem(ACTIVE_KEY);
      let initial = selected === '__custom__' && customPack ? '__custom__' : (shipped.some(item => item.id === selected) ? selected : shipped[0].id);
      if (hashPack === 'custom' && customPack) initial = '__custom__';
      else if (hashPack && shipped.some(item => item.id === hashPack)) initial = hashPack;
      rebuildSelect(initial);
      rebuildTemplates('problem-framing');
      adopt(shipped.find(item => item.id === 'problem-framing') || shipped[0]);
      activatePack(initial);
      if (window.LILApp && window.LILApp.syncPack) window.LILApp.syncPack();
      setBuilderStatus('Shipped packs are templates. Edit freely, then test or download. The repository files do not change.');
    } catch (error) {
      $('packBlurb').textContent = error.message + '. Serve the docs folder over HTTP so the rubric packs can load.';
      setBuilderStatus(error.message);
    }
  }

  window.LILRubric = {
    exportVisible(which) {
      if (which === 'builder') downloadPack();
      else downloadCsv();
    },
    selectPack(id) {
      if (!id) return;
      const value = id === 'custom' ? '__custom__' : id;
      const available = value === '__custom__' ? Boolean(customPack) : shipped.some(item => item.id === value);
      if (!available) return;
      const already = $('packSelect').value === value && pack && ((value === '__custom__' && pack === customPack) || (value !== '__custom__' && pack.id === value));
      if (already) return;
      activatePack(value);
    },
    getPackId() {
      if (!pack) return '';
      if (customPack && pack === customPack) return 'custom';
      return pack.id;
    }
  };
  init();
})();
