/* Renders docs/data/free_ai/summary.json. No invented numbers. Text is assigned with textContent. */
(function () {
  'use strict';

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined && text !== null) element.textContent = String(text);
    return element;
  }

  function fixtureRequested() {
    var raw = String(location.hash || '').replace(/^#/, '');
    var cut = raw.indexOf('?');
    if (cut === -1) return false;
    return new URLSearchParams(raw.slice(cut + 1)).get('fixture') === 'sample';
  }

  function percent(value) {
    if (value === null || value === undefined || value === '') return '—';
    var number = Number(value);
    if (!Number.isFinite(number)) return '—';
    return Math.round(number * 1000) / 10 + '%';
  }

  function textValue(value) {
    if (value === null || value === undefined || value === '') return '—';
    return String(value);
  }

  function meter(value) {
    var bar = node('div', 'meter');
    var fill = node('b');
    var number = Number(value);
    fill.style.width = Number.isFinite(number) ? Math.max(0, Math.min(100, number * 100)) + '%' : '0%';
    bar.append(fill);
    return bar;
  }

  function card(title, rows, fields) {
    var panel = node('article', 'result-card');
    panel.append(node('h2', '', title));
    if (!rows.length) {
      panel.append(node('p', 'muted', 'This run did not include this job.'));
      return panel;
    }
    rows.forEach(function (row) {
      var block = node('div');
      var title = row.model || 'model';
      if (row.condition && row.condition !== row.model) title += ' · ' + row.condition;
      block.append(node('h3', '', title));
      fields.forEach(function (field) {
        var line = node('div', 'metric-row');
        line.append(node('span', '', field.label), node('strong', '', field.format(row[field.key])));
        if (field.bar) line.append(meter(row[field.key]));
        block.append(line);
      });
      panel.append(block);
    });
    return panel;
  }

  function render(summary, fixture) {
    var empty = document.getElementById('resultsEmpty');
    var warning = document.getElementById('resultsWarning');
    var body = document.getElementById('resultsBody');
    var banner = document.getElementById('fixtureBanner');
    if (!empty || !body) return;
    body.replaceChildren();
    if (banner) banner.hidden = !fixture;
    var pending = !summary || summary.status === 'no_results' || summary.headline === 'No results yet - run pending';
    if (pending && !fixture) {
      empty.hidden = false;
      empty.textContent = 'No results yet - run pending';
      if (warning) warning.textContent = '';
      return;
    }
    empty.hidden = true;
    if (warning) warning.textContent = summary.warning || summary.loop && summary.loop.reading || '';
    if (summary.prompt_version || (summary.conditions && summary.conditions.length) || summary.validator_note) {
      var protocol = node('article', 'result-card');
      protocol.append(node('h2', '', 'Conditions'));
      if (summary.prompt_version) protocol.append(node('p', 'muted', 'Prompt version ' + summary.prompt_version));
      (summary.conditions || []).forEach(function (row) {
        var thinking = row.thinking === true ? 'thinking on' : row.thinking === false ? 'thinking off' : 'thinking unset';
        var bits = [row.name || row.model, row.model, thinking, row.transport || '', row.num_ctx ? 'num_ctx ' + row.num_ctx : '', row.max_tokens ? 'max_tokens ' + row.max_tokens : '', 'temperature ' + row.temperature];
        protocol.append(node('p', 'muted', bits.filter(function (bit) { return bit !== undefined && bit !== null && bit !== ''; }).join(' · ')));
      });
      if (summary.validator_note) protocol.append(node('p', '', summary.validator_note));
      body.append(protocol);
    }
    var grid = node('div', 'result-grid');
    grid.append(card('Scoring agreement', (summary.scoring && summary.scoring.rows) || [], [
      {key: 'exact_agreement', label: 'Exact agreement', format: percent, bar: true},
      {key: 'within_one_agreement', label: 'Within one level', format: percent, bar: true},
      {key: 'quadratic_weighted_kappa', label: 'Quadratic weighted kappa', format: textValue},
      {key: 'quote_validity', label: 'Quote validity', format: percent, bar: true},
      {key: 'quote_validity_level_gt0', label: 'Quote validity, levels 2 and 4', format: percent, bar: true},
      {key: 'json_validity', label: 'JSON validity', format: percent, bar: true},
      {key: 'truncation_rate', label: 'Truncation', format: percent, bar: true},
      {key: 'n', label: 'Items', format: textValue}
    ]));
    grid.append(card('False accepts and abstention', (summary.verification && summary.verification.rows) || [], [
      {key: 'false_accept_rate', label: 'False-accept rate', format: percent, bar: true},
      {key: 'abstention_rate', label: 'Abstention rate', format: percent, bar: true},
      {key: 'recall_correct', label: 'Recall on correct', format: percent, bar: true},
      {key: 'truncation_rate', label: 'Truncation', format: percent, bar: true},
      {key: 'n', label: 'Items', format: textValue}
    ]));
    grid.append(card('Feedback checks', (summary.feedback && summary.feedback.rows) || [], [
      {key: 'valid_output_rate', label: 'Valid output', format: percent, bar: true},
      {key: 'fallback_rate', label: 'Fallback', format: percent, bar: true},
      {key: 'truncation_rate', label: 'Truncation', format: percent, bar: true},
      {key: 'n', label: 'Items', format: textValue}
    ]));
    grid.append(card('Simulated loop', (summary.loop && summary.loop.rows) || [], [
      {key: 'mastery_rate', label: 'Scripted mastery', format: percent, bar: true},
      {key: 'mean_attempts_to_mastery', label: 'Mean attempts to mastery', format: textValue},
      {key: 'escalations', label: 'Escalations', format: textValue},
      {key: 'invalid_feedback_reached', label: 'Invalid feedback that reached a student', format: textValue}
    ]));
    grid.append(card('Latency', (summary.latency && summary.latency.rows) || [], [
      {key: 'calls', label: 'Model calls', format: textValue},
      {key: 'mean_ms', label: 'Mean milliseconds', format: textValue},
      {key: 'p50_ms', label: 'Median milliseconds', format: textValue}
    ]));
    body.append(grid);
    if (summary.call_plan && summary.call_plan.model_calls_total !== undefined) {
      body.append(node('p', 'muted', 'Planned model calls for this run: ' + summary.call_plan.model_calls_total + '. Baseline calls: ' + (summary.call_plan.baseline_model_calls || 0) + '.'));
    }
  }

  function load() {
    var fixture = fixtureRequested();
    var url = fixture ? 'data/fixtures/sample_summary.json' : 'data/free_ai/summary.json';
    fetch(url, {cache: 'no-store'}).then(function (response) {
      if (!response.ok) throw new Error('missing');
      return response.json();
    }).then(function (summary) {
      render(summary, fixture || summary.fixture === true);
    }).catch(function () {
      render({status: 'no_results', headline: 'No results yet - run pending'}, false);
    });
  }

  window.addEventListener('hashchange', load);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', load);
  else load();
})();
