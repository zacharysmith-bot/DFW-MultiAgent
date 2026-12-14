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

  function findRow(rows, name) {
    var list = rows || [];
    for (var i = 0; i < list.length; i += 1) {
      if (list[i].condition === name || list[i].model === name) return list[i];
    }
    return null;
  }

  function countOf(rate, total) {
    var value = Number(rate) * Number(total);
    if (!Number.isFinite(value)) return '—';
    return String(Math.round(value));
  }

  function seconds(ms) {
    var value = Number(ms) / 1000;
    if (!Number.isFinite(value)) return '—';
    return (Math.round(value * 100) / 100).toFixed(2);
  }

  function fraction(row, numeratorKey, denominatorKey) {
    if (!row || row[numeratorKey] === undefined || row[denominatorKey] === undefined) return '—';
    return row[numeratorKey] + ' of ' + row[denominatorKey];
  }

  function link(href, text) {
    var anchor = node('a', '', text);
    anchor.href = href;
    return anchor;
  }

  function reading(summary) {
    var panel = node('article', 'result-card');
    var verification = (summary.verification && summary.verification.rows) || [];
    var scoring = (summary.scoring && summary.scoring.rows) || [];
    var feedback = (summary.feedback && summary.feedback.rows) || [];
    var latency = (summary.latency && summary.latency.rows) || [];
    var loop = (summary.loop && summary.loop.rows) || [];
    var llamaV = findRow(verification, 'llama3.1-8b');
    var qwenV = findRow(verification, 'qwen3.5-9b-off');
    var gemmaV = findRow(verification, 'gemma4-12b-off');
    var ensemble = findRow(verification, 'ensemble');
    var llamaS = findRow(scoring, 'llama3.1-8b');
    var qwenS = findRow(scoring, 'qwen3.5-9b-off');
    var gemmaS = findRow(scoring, 'gemma4-12b-off');
    var llamaF = findRow(feedback, 'llama3.1-8b');
    var qwenF = findRow(feedback, 'qwen3.5-9b-off');
    var gemmaF = findRow(feedback, 'gemma4-12b-off');
    var llamaL = findRow(latency, 'llama3.1:8b');
    var qwenL = findRow(latency, 'qwen3.5:9b');
    var gemmaL = findRow(latency, 'gemma4:12b');
    var title = summary.run_id === 'official-run1' ? 'Official Run 1' : (summary.headline || 'Published run');
    panel.append(node('h2', '', title));
    if (summary.approved_by || summary.approved_on) {
      panel.append(node('p', '', 'Labels: ' + textValue(summary.labels_status) + '. Approved by ' + textValue(summary.approved_by) + ' on ' + textValue(summary.approved_on) + '.'));
    }
    panel.append(node('p', '', 'Local Ollama. Prompt version ' + textValue(summary.prompt_version) + '. Each remote condition planned ' + textValue(summary.call_plan && summary.call_plan.model_calls_each) + ' model calls. Truncation rates in this summary are 0.'));
    panel.append(node('h3', '', 'What held up'));
    if (gemmaV && gemmaS) {
      var caught = Number(gemmaV.n_incorrect) - Number(gemmaV.false_accepts);
      panel.append(node('p', '', 'gemma4 12B marked ' + caught + ' of ' + gemmaV.n_incorrect + ' incorrect explanations as not correct, recalled ' + countOf(gemmaV.recall_correct, gemmaV.n_correct) + ' of ' + gemmaV.n_correct + ' correct explanations, and scored rubric agreement at kappa ' + textValue(gemmaS.quadratic_weighted_kappa) + '.'));
    }
    if (ensemble) {
      panel.append(node('p', '', 'The three-model ensemble accepted ' + ensemble.false_accepts + ' of ' + ensemble.n_incorrect + ' incorrect explanations. It abstained on ' + ensemble.abstentions + ' of ' + ensemble.n + ' explanations and recalled ' + countOf(ensemble.recall_correct, ensemble.n_correct) + ' of ' + ensemble.n_correct + ' correct explanations.'));
    }
    if (gemmaF && gemmaF.rejection_counts) {
      panel.append(node('p', '', 'Feedback that reversed the discount-rate direction was not delivered. gemma4 12B has ' + textValue(gemmaF.rejection_counts.direction_contradiction) + ' direction rejection in this summary, and the loop reports 0 invalid feedback items that reached a student.'));
    }
    if (llamaL && qwenL && gemmaL) {
      panel.append(node('p', '', 'Mean time per call was ' + seconds(llamaL.mean_ms) + ' s, ' + seconds(qwenL.mean_ms) + ' s, and ' + seconds(gemmaL.mean_ms) + ' s.'));
    }
    panel.append(node('h3', '', 'What this run does not show'));
    if (llamaV && qwenV && gemmaV) {
      panel.append(node('p', '', 'No single model abstained: abstentions are ' + llamaV.abstentions + ', ' + qwenV.abstentions + ', and ' + gemmaV.abstentions + ' out of ' + llamaV.n + ' explanations. False accepts were ' + fraction(llamaV, 'false_accepts', 'n_incorrect') + ', ' + fraction(qwenV, 'false_accepts', 'n_incorrect') + ', and ' + fraction(gemmaV, 'false_accepts', 'n_incorrect') + '. Correct recall was ' + countOf(llamaV.recall_correct, llamaV.n_correct) + '/' + llamaV.n_correct + ', ' + countOf(qwenV.recall_correct, qwenV.n_correct) + '/' + qwenV.n_correct + ', and ' + countOf(gemmaV.recall_correct, gemmaV.n_correct) + '/' + gemmaV.n_correct + '. Abstention in the ensemble comes from disagreement, not from a model choosing ambiguous.'));
    }
    if (llamaF && qwenF && gemmaF) {
      var weak = 'Accepted feedback was ' + countOf(llamaF.valid_output_rate, llamaF.n) + ' of ' + llamaF.n + ', ' + countOf(qwenF.valid_output_rate, qwenF.n) + ' of ' + qwenF.n + ', and ' + countOf(gemmaF.valid_output_rate, gemmaF.n) + ' of ' + gemmaF.n + '. Some of that accepted text is weak. The check that blocks a repeated ask does not block a declarative comment on a criterion the gold label already scored 4.';
      if (summary.run_id === 'official-run1') {
        weak += ' In this log that is 1, 3, and 5 accepted comments. The same log accepts a negated-instruction concept on rd-02, an unchecked-number concept from llama on im-08, and file coaching on rd-06 that does not match the mistake.';
      }
      panel.append(node('p', '', weak));
      panel.append(node('p', '', 'The harness inserted the student quote on ' + countOf(llamaF.quote_inserted_rate, llamaF.n) + ', ' + countOf(qwenF.quote_inserted_rate, qwenF.n) + ', and ' + countOf(gemmaF.quote_inserted_rate, gemmaF.n) + ' feedback items. Fallback text replaced rejected feedback on ' + countOf(llamaF.fallback_rate, llamaF.n) + ', ' + countOf(qwenF.fallback_rate, qwenF.n) + ', and ' + countOf(gemmaF.fallback_rate, gemmaF.n) + ' items. Those are system help, not model work.'));
    }
    if (loop.length) {
      var rates = loop.map(function (row) { return row.mastery_rate; });
      var same = rates.every(function (rate) { return rate === rates[0]; });
      panel.append(node('p', '', 'The loop uses scripted students. Scripted mastery is ' + percent(rates[0]) + (same ? ' for every condition in this summary, including the baseline' : ' and is not the same in every row') + '. That figure is not a comparison of the models and it is not a learning gain.'));
    }
    panel.append(node('p', '', 'The set is the approved held-out file: the verification rows cover ' + textValue(llamaV && llamaV.n) + ' explanations, with ' + textValue(llamaV && llamaV.n_correct) + ' correct and ' + textValue(llamaV && llamaV.n_incorrect) + ' incorrect. One instructor approved the labels. Version 4.7 and version 4.8 used the older 75-item regression file and are not directly comparable. An earlier pilot on a superseded draft is not published as a result.'));
    var files = node('p', '');
    files.append(document.createTextNode('Full log and audit, unchanged from the run: '));
    files.append(link('https://github.com/zacharysmith-bot/Learning-Intervention-Lab/blob/main/results/official-run1/raw.jsonl', 'raw.jsonl'));
    files.append(document.createTextNode(', '));
    files.append(link('https://github.com/zacharysmith-bot/Learning-Intervention-Lab/blob/main/results/official-run1/audit.md', 'audit.md'));
    files.append(document.createTextNode(', '));
    files.append(link('https://github.com/zacharysmith-bot/Learning-Intervention-Lab/blob/main/results/official-run1/audit.csv', 'audit.csv'));
    files.append(document.createTextNode('.'));
    panel.append(files);
    return panel;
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
    if (!fixture && summary.status === 'complete' && summary.run_id) {
      body.append(reading(summary));
      fillHome(summary);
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

  function ofCount(part, total) {
    if (part === null || part === undefined || total === null || total === undefined) return '—';
    return part + ' of ' + total;
  }

  function recalled(row) {
    if (!row) return '—';
    var value = Number(row.recall_correct) * Number(row.n_correct);
    if (!Number.isFinite(value)) return '—';
    return Math.round(value) + ' of ' + row.n_correct;
  }

  function accepted(row) {
    if (!row) return '—';
    return countOf(row.valid_output_rate, row.n) + ' of ' + row.n;
  }

  function setText(id, text) {
    var element = document.getElementById(id);
    if (element) element.textContent = text;
  }

  function fillHome(summary) {
    var verification = (summary.verification && summary.verification.rows) || [];
    var scoring = (summary.scoring && summary.scoring.rows) || [];
    var feedback = (summary.feedback && summary.feedback.rows) || [];
    var latency = (summary.latency && summary.latency.rows) || [];
    var ensemble = findRow(verification, 'ensemble');
    var gemmaV = findRow(verification, 'gemma4-12b-off');
    var gemmaS = findRow(scoring, 'gemma4-12b-off');
    var llamaL = findRow(latency, 'llama3.1:8b');
    var qwenL = findRow(latency, 'qwen3.5:9b');
    var gemmaL = findRow(latency, 'gemma4:12b');
    if (ensemble) setText('statEnsemble', ensemble.false_accepts + '/' + ensemble.n_incorrect);
    if (gemmaV) setText('statCaught', (Number(gemmaV.n_incorrect) - Number(gemmaV.false_accepts)) + '/' + gemmaV.n_incorrect);
    if (gemmaS && Number.isFinite(Number(gemmaS.quadratic_weighted_kappa))) {
      setText('statKappa', Number(gemmaS.quadratic_weighted_kappa).toFixed(2));
    }
    if (llamaL && qwenL && gemmaL) {
      var lows = [Number(llamaL.mean_ms), Number(qwenL.mean_ms), Number(gemmaL.mean_ms)].filter(function (value) { return Number.isFinite(value); });
      if (lows.length === 3) {
        var low = Math.min.apply(null, lows) / 1000;
        var high = Math.max.apply(null, lows) / 1000;
        setText('statSeconds', low.toFixed(1) + '–' + high.toFixed(1) + ' s');
      }
    }
    var body = document.getElementById('compareBody');
    if (!body) return;
    var models = [
      ['llama3.1 8B', 'llama3.1-8b', 'llama3.1:8b'],
      ['qwen3.5 9B', 'qwen3.5-9b-off', 'qwen3.5:9b'],
      ['gemma4 12B', 'gemma4-12b-off', 'gemma4:12b'],
      ['3-model ensemble', 'ensemble', '']
    ];
    body.replaceChildren();
    models.forEach(function (spec) {
      var row = node('tr');
      var head = node('th', '', spec[0]);
      head.scope = 'row';
      var ver = findRow(verification, spec[1]);
      var score = findRow(scoring, spec[1]);
      var feed = findRow(feedback, spec[1]);
      var time = spec[2] ? findRow(latency, spec[2]) : null;
      row.append(
        head,
        node('td', '', ver ? ofCount(ver.false_accepts, ver.n_incorrect) : '—'),
        node('td', '', ver ? recalled(ver) : '—'),
        node('td', '', ver ? ofCount(ver.abstentions, ver.n) : '—'),
        node('td', '', score && score.quadratic_weighted_kappa !== undefined && score.quadratic_weighted_kappa !== null && score.condition !== 'ensemble' ? String(score.quadratic_weighted_kappa) : '—'),
        node('td', '', feed ? accepted(feed) : '—'),
        node('td', '', time && time.calls ? seconds(time.mean_ms) : '—')
      );
      body.append(row);
    });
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
