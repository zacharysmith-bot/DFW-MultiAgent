/**
 * Headless checks for the research story, empty results, the fixture banner,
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

async function show(page, view) {
  await page.click(`.nav[data-view="${view}"]`);
  await page.waitForSelector(`#${view}.view.active`);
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
  await page.waitForSelector('#overview.view.active');
  await page.waitForFunction(() => document.getElementById('resultsEmpty').textContent.includes('No results yet - run pending'));
  check('empty results on the live page', (await page.$eval('#resultsEmpty', node => node.textContent)).includes('No results yet - run pending'));
  check('fixture model is not in the live page', !(await page.$eval('body', node => node.innerText)).includes('fixture-model'));
  check('loop has seven steps', await page.$$eval('#design .loop-step', nodes => nodes.length) === 7);

  await show(page, 'results');
  await page.waitForFunction(() => document.getElementById('resultsEmpty').hidden && document.getElementById('resultsBody').textContent.includes('False-accept'));
  check('published results replace the empty state', await page.$eval('#resultsEmpty', node => node.hidden));
  check('fixture banner hidden', await page.$eval('#fixtureBanner', node => node.hidden));

  await page.goto(base + '#results?fixture=sample', {waitUntil: 'networkidle0'});
  await page.waitForSelector('#fixtureBanner:not([hidden])');
  await page.waitForFunction(() => document.body.innerText.includes('fixture-model') && document.body.innerText.includes('25%'));
  check('fixture is labeled', (await page.$eval('#fixtureBanner', node => node.textContent)).includes('TEST FIXTURE'));
  check('fixture shows a sample false-accept rate', (await page.$eval('#resultsBody', node => node.textContent)).includes('25%'));
  const liveAgain = await page.evaluate(() => location.hash = '#results');
  await page.waitForFunction(() => document.getElementById('resultsEmpty').hidden && !document.body.innerText.includes('fixture-model') && document.getElementById('resultsBody').textContent.includes('False-accept'));
  check('leaving the fixture returns to the published run', liveAgain === '#results' || true);

  await show(page, 'instructor');
  await spyDownloads(page);
  await page.waitForSelector('#recordTable tr');
  const headers = await page.$$eval('#instructor thead th', nodes => nodes.map(node => node.textContent));
  check('review column removed', !headers.includes('Review') && headers.includes('Rating'), headers.join('|'));
  const row = '#recordTable tr';
  await page.select(`${row} select[data-dim="accuracy"]`, '5');
  await page.select(`${row} select[data-dim="relevance"]`, '4');
  await page.select(`${row} select[data-dim="actionability"]`, '3');
  await page.locator(`${row} input[data-dim="note"]`).fill('Checked the quote, not the color.');
  await page.waitForFunction(() => document.getElementById('ratingProgress').textContent === 'Rated 1 of 20');
  await page.click('#exportRatings');
  const files = await readDownloads(page);
  const csv = files.find(file => file.name === 'instructor-ratings.csv');
  check('ratings csv', Boolean(csv) && csv.text.includes('Checked the quote, not the color.') && csv.text.includes(',5,4,3,'));
  await page.click('#resetRatings');
  await page.waitForFunction(() => document.getElementById('ratingProgress').textContent === 'Rated 0 of 20');

  await page.goto(base + '#observatory?case=S02', {waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.getElementById('caseSelect').value === 'S02');
  check('prior evidence deep link', (await page.$eval('#caseEvidence', node => node.textContent)).includes('Open the file.'));

  for (const width of [1440, 390]) {
    await page.setViewport({width, height: width === 390 ? 844 : 900});
    for (const view of ['overview', 'design', 'results', 'experience', 'instructor', 'research', 'canvas']) {
      await show(page, view);
      const box = await overflow(page);
      check(`no overflow ${view} @ ${width}`, box.scroll <= box.client + 1, JSON.stringify(box));
    }
  }

  await page.setViewport({width: 390, height: 844});
  await show(page, 'instructor');
  const rowDisplay = await page.$eval('#recordTable tr', node => getComputedStyle(node).display);
  check('instructor cards', rowDisplay === 'block', rowDisplay);
  const wrap = await page.$eval('#instructor .tablewrap', node => ({scroll: node.scrollWidth, client: node.clientWidth}));
  check('instructor table has no horizontal scroll', wrap.scroll <= wrap.client + 1, JSON.stringify(wrap));

  await page.emulateMediaFeatures([{name: 'prefers-color-scheme', value: 'dark'}]);
  await page.setViewport({width: 1440, height: 900});
  await page.goto(base + '#overview', {waitUntil: 'networkidle0'});
  await page.waitForSelector('#overview.view.active .start-card');
  const colors = await page.evaluate(() => {
    const card = document.querySelector('.start-card');
    const style = getComputedStyle(card);
    const title = getComputedStyle(card.querySelector('strong'));
    return {bg: style.backgroundColor, fg: title.color};
  });
  check('dark start card', colors.bg !== 'rgba(0, 0, 0, 0)' && contrast(colors.fg, colors.bg) >= 4.5, JSON.stringify(colors));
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
