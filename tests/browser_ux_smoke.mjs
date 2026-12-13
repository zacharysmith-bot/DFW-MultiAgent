/**
 * Headless checks for the landing strip, evidence layout, heatmap, hash routing,
 * instructor ratings, and narrow layout.
 *   CHROME_PATH=/usr/local/bin/google-chrome node tests/browser_ux_smoke.mjs
 */
import { createRequire } from 'node:module';
import { existsSync } from 'node:fs';

function loadPuppeteer() {
  const hint = process.env.PUPPETEER_CORE || '/tmp/lil-puppeteer/node_modules/puppeteer-core/package.json';
  if (existsSync(hint)) return createRequire(hint)('puppeteer-core');
  return createRequire(import.meta.url)('puppeteer-core');
}
const puppeteer = loadPuppeteer();

const base = process.env.LAB_URL || 'http://127.0.0.1:8765/index.html';
const chrome = process.env.CHROME_PATH || '/usr/local/bin/google-chrome';
const failures = [];

function check(name, ok, detail) {
  if (ok) console.log('ok', name);
  else {
    console.error('FAIL', name, detail || '');
    failures.push(name + (detail ? ': ' + detail : ''));
  }
}

function contrast(a, b) {
  const lin = channel => {
    const c = channel / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  const lum = color => {
    const parts = color.match(/\d+/g).map(Number);
    return 0.2126 * lin(parts[0]) + 0.7152 * lin(parts[1]) + 0.0722 * lin(parts[2]);
  };
  const hi = Math.max(lum(a), lum(b));
  const lo = Math.min(lum(a), lum(b));
  return (hi + 0.05) / (lo + 0.05);
}

async function overflow(page) {
  return page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth
  }));
}

async function spyDownloads(page) {
  await page.evaluate(() => {
    window.__files = [];
    if (window.__downloadSpy) return;
    window.__downloadSpy = true;
    const original = HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click = function () {
      if (this.download) window.__files.push({name: this.download, href: this.href});
      return original.apply(this, arguments);
    };
  });
}

async function readDownloads(page) {
  return page.evaluate(async () => {
    const out = [];
    for (const file of window.__files || []) {
      const text = await (await fetch(file.href)).text();
      out.push({name: file.name, text});
    }
    window.__files = [];
    return out;
  });
}

const browser = await puppeteer.launch({
  executablePath: chrome,
  headless: 'new',
  args: ['--no-sandbox', '--disable-dev-shm-usage']
});
const page = await browser.newPage();
const errors = [];
page.on('pageerror', error => errors.push(String(error)));
page.setDefaultTimeout(15000);

try {
  await page.setViewport({width: 1440, height: 900});
  await page.goto(base, {waitUntil: 'networkidle0'});
  await spyDownloads(page);
  await page.waitForSelector('#sampleDisclosure');
  await page.waitForFunction(() => document.getElementById('sampleDisclosure').textContent.includes('3 distinct cases, repeated across 20 runs'));
  check('start here cards', await page.$$eval('.start-card', nodes => nodes.map(node => node.dataset.entry).join(',')) === 'practice,instructor,research');
  check('sample disclosure', (await page.$eval('#sampleDisclosure', node => node.textContent)).includes('3 distinct cases, repeated across 20 runs'));

  const cells = await page.$$eval('.heatmap button', nodes => nodes.map(node => ({
    text: node.textContent.trim(),
    height: parseFloat(getComputedStyle(node).height),
    label: node.getAttribute('aria-label') || ''
  })));
  const scored = cells.filter(cell => ['0', '2', '4'].includes(cell.text));
  const blank = cells.filter(cell => cell.text === '—');
  check('heatmap scores', scored.length === 20, String(scored.length));
  check('heatmap not assessed', blank.length === 40, String(blank.length));
  check('heatmap height', cells.every(cell => cell.height >= 24), String(Math.min(...cells.map(cell => cell.height))));
  check('heatmap not assessed label', blank.every(cell => cell.label.includes('Not assessed')));

  await page.waitForSelector('#caseEvidence .evidence-col');
  const columns = await page.$$eval('#caseEvidence .evidence-col h3', nodes => nodes.map(node => node.textContent));
  check('evidence headings', columns.join('|') === 'Student excerpt|Raw model feedback|Final feedback', columns.join('|'));
  const evidenceText = await page.$eval('#caseEvidence', node => node.textContent);
  check('evidence bodies', evidenceText.includes('student club treasurers') && evidenceText.includes('Your excerpt effectively') && evidenceText.includes('The missing element is:'));
  const tracks = await page.$eval('.evidence-grid', node => getComputedStyle(node).gridTemplateColumns.split(' ').length);
  check('evidence side by side', tracks === 3, String(tracks));

  const experiment = await page.$eval('aside a.nav[href="experiments.html"]', node => node.textContent);
  check('sidebar experiment center', experiment.includes('Experiment Center'));
  check('header has no experiment button', !(await page.$eval('.top-actions', node => node.textContent)).includes('Experiment Center'));

  await page.click('[data-entry="instructor"]');
  await page.waitForSelector('#instructor.view.active');
  check('instructor entry', (await page.evaluate(() => location.hash)).startsWith('#instructor'));
  await page.goBack();
  await page.waitForSelector('#observatory.view.active');
  await page.click('[data-entry="practice"]');
  await page.waitForSelector('#experience.view.active');
  await page.waitForFunction(() => location.hash.startsWith('#practice'));
  check('student practice hash', (await page.evaluate(() => location.hash)).startsWith('#practice'));
  await page.goBack();
  await page.waitForFunction(() => location.hash.startsWith('#observatory') && document.getElementById('observatory').classList.contains('active'));
  check('back restores observatory', true);

  await page.goto(base + '#journey?student=S05', {waitUntil: 'networkidle0'});
  await spyDownloads(page);
  await page.waitForFunction(() => document.getElementById('journeySelect').value === 'S05' && document.getElementById('journey').classList.contains('active'));
  await page.reload({waitUntil: 'networkidle0'});
  await spyDownloads(page);
  await page.waitForFunction(() => document.getElementById('journeySelect').value === 'S05' && document.getElementById('journey').classList.contains('active'));
  check('journey deep link survives reload', true);
  await page.evaluate(() => { location.hash = '#instructor'; });
  await page.waitForSelector('#instructor.view.active');
  await page.goBack();
  await page.waitForFunction(() => location.hash.includes('student=S05') && document.getElementById('journey').classList.contains('active'));
  await page.goForward();
  await page.waitForSelector('#instructor.view.active');
  check('forward restores instructor', true);

  const headers = await page.$$eval('#instructor thead th', nodes => nodes.map(node => node.textContent));
  check('review column removed', !headers.includes('Review') && headers.includes('Rating'), headers.join('|'));
  check('review note', (await page.$eval('#reviewNote', node => node.textContent)).includes('required'));

  const row = '#recordTable tr';
  await page.select(`${row} select[data-dim="accuracy"]`, '5');
  await page.select(`${row} select[data-dim="relevance"]`, '4');
  await page.select(`${row} select[data-dim="actionability"]`, '3');
  await page.locator(`${row} input[data-dim="note"]`).fill('Checked the quote, not the color.');
  await page.waitForFunction(() => document.getElementById('ratingProgress').textContent === 'Rated 1 of 20');
  check('rating progress', true);
  await page.click('#exportRatings');
  const files = await readDownloads(page);
  const csv = files.find(file => file.name === 'instructor-ratings.csv');
  check('ratings csv', Boolean(csv) && csv.text.includes('student_id,competency,validation,accuracy,relevance,actionability,note') && csv.text.includes('Checked the quote, not the color.') && csv.text.includes(',5,4,3,'), csv && csv.text.slice(0, 240));
  await page.reload({waitUntil: 'networkidle0'});
  await spyDownloads(page);
  await page.waitForSelector('#instructor.view.active');
  await page.waitForFunction(() => {
    const select = document.querySelector('#recordTable select[data-dim="accuracy"]');
    return select && select.value === '5' && document.getElementById('ratingProgress').textContent === 'Rated 1 of 20';
  });
  check('ratings survive reload', true);
  await page.click('#resetRatings');
  await page.waitForFunction(() => document.getElementById('ratingProgress').textContent === 'Rated 0 of 20');
  check('ratings reset', await page.evaluate(() => localStorage.getItem('lil.instructor.ratings.v1') === null || localStorage.getItem('lil.instructor.ratings.v1') === '{}'));

  await page.goto(base + '#practice?pack=investment-memo', {waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.getElementById('practiceScenario').textContent.includes('equity index fund'));
  check('practice pack deep link', (await page.evaluate(() => location.hash)).includes('pack=investment-memo'));
  await page.goto(base + '#builder', {waitUntil: 'networkidle0'});
  await page.waitForSelector('#builder.view.active');
  check('builder hash', (await page.$eval('#title', node => node.textContent)) === 'Rubric Pack Builder');
  await page.goto(base + '#observatory?case=S02', {waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.getElementById('caseSelect').value === 'S02');
  check('observatory case deep link', (await page.$eval('#caseEvidence', node => node.textContent)).includes('Open the file.'));

  await page.click('[data-entry="research"]');
  await page.waitForSelector('#research.view.active');
  await page.waitForFunction(() => document.getElementById('diverseSummary').textContent.includes('No language model was called'));
  check('diverse summary', (await page.$eval('#diverseSummary', node => node.textContent)).includes('20 of 20'));
  const diverseDetail = await page.$eval('#diverseDetail', node => node.textContent);
  check('diverse coverage', diverseDetail.includes('All designed gaps') && !diverseDetail.includes('did not match') && !diverseDetail.includes('S14'), diverseDetail.slice(0, 400));

  await page.setViewport({width: 390, height: 844});
  await page.evaluate(() => { location.hash = '#observatory'; });
  await page.waitForSelector('#observatory.view.active');
  const startTracks = await page.$eval('.start-grid', node => getComputedStyle(node).gridTemplateColumns.split(' ').length);
  const evidenceTracks = await page.$eval('.evidence-grid', node => getComputedStyle(node).gridTemplateColumns.split(' ').length);
  check('mobile start stack', startTracks === 1, String(startTracks));
  check('mobile evidence stack', evidenceTracks === 1, String(evidenceTracks));
  let box = await overflow(page);
  check('no overflow observatory @ 390', box.scroll <= box.client + 1, JSON.stringify(box));
  await page.evaluate(() => { location.hash = '#instructor'; });
  await page.waitForSelector('#instructor.view.active');
  const rowDisplay = await page.$eval('#recordTable tr', node => getComputedStyle(node).display);
  check('instructor cards', rowDisplay === 'block', rowDisplay);
  const wrap = await page.$eval('#instructor .tablewrap', node => ({scroll: node.scrollWidth, client: node.clientWidth}));
  check('instructor table has no horizontal scroll', wrap.scroll <= wrap.client + 1, JSON.stringify(wrap));
  box = await overflow(page);
  check('no overflow instructor @ 390', box.scroll <= box.client + 1, JSON.stringify(box));
  const mobileHeat = await page.$eval('.heatmap button', node => parseFloat(getComputedStyle(node).height));
  check('mobile heatmap height', mobileHeat >= 24, String(mobileHeat));

  await page.evaluate(() => { location.hash = '#observatory'; });
  await page.waitForSelector('#observatory.view.active');
  await page.emulateMediaFeatures([{name: 'prefers-color-scheme', value: 'dark'}]);
  await page.reload({waitUntil: 'networkidle0'});
  await page.waitForSelector('#observatory.view.active .heatmap button.na');
  const colors = await page.evaluate(() => {
    const scoredCell = document.querySelector('.heatmap button.d0, .heatmap button.d2, .heatmap button.d4');
    const na = document.querySelector('.heatmap button.na');
    const scoredStyle = getComputedStyle(scoredCell);
    const naStyle = getComputedStyle(na);
    return {
      scoredText: scoredCell.textContent.trim(),
      scoredColor: scoredStyle.color,
      scoredBg: scoredStyle.backgroundColor,
      naText: na.textContent.trim(),
      naColor: naStyle.color,
      naBg: naStyle.backgroundColor,
      start: getComputedStyle(document.querySelector('.start-card')).backgroundColor
    };
  });
  check('dark heatmap text', ['0', '2', '4'].includes(colors.scoredText) && colors.naText === '—', JSON.stringify(colors));
  check('dark scored contrast', contrast(colors.scoredColor, colors.scoredBg) >= 4.5, JSON.stringify(colors));
  check('dark not-assessed contrast', contrast(colors.naColor, colors.naBg) >= 4.5, JSON.stringify(colors));
  check('dark start card', colors.start !== 'rgba(0, 0, 0, 0)');
  check('no page errors', errors.length === 0, errors.join(' | '));
} catch (error) {
  console.error(error);
  failures.push(error.stack || String(error));
} finally {
  await browser.close();
}

if (failures.length) {
  console.error('\n' + failures.length + ' browser check(s) failed');
  process.exit(1);
}
console.log('browser UX smoke passed');
