/**
 * Headless Chrome pass for the static lab.
 * Run from the repo root while docs/ is served:
 *   CHROME_PATH=/usr/local/bin/google-chrome node tests/browser_rubric_smoke.mjs
 * Requires puppeteer-core (npm install puppeteer-core). Not part of CI.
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

async function overflow(page) {
  return page.evaluate(() => ({
    scroll: document.documentElement.scrollWidth,
    client: document.documentElement.clientWidth
  }));
}

async function openView(page, name) {
  await page.click(`.nav[data-view="${name}"]`);
  await page.waitForSelector(`#${name}.view.active`);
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
  await page.waitForSelector('#overview.view.active h1, #title');
  await page.waitForFunction(() => document.getElementById('title').textContent.includes('formative loop'));
  check('overview question', (await page.$eval('#overview', node => node.textContent)).includes('without teaching something false'));
  check('research boundary', (await page.$eval('.banner', node => node.textContent.toLowerCase())).includes('learning gain'));
  check('empty results copy', (await page.$eval('#resultsEmpty', node => node.textContent)).includes('No results yet - run pending'));

  await page.goto(base + '#journey?student=S05', {waitUntil: 'networkidle0'});
  await page.waitForFunction(() => document.getElementById('journeySelect').value === 'S05');
  check('journey options', await page.$eval('#journeySelect', node => node.options.length > 0));
  await spyDownloads(page);
  await openView(page, 'instructor');
  check('instructor rows', await page.$eval('#recordTable', node => node.querySelectorAll('tr').length > 0));
  await openView(page, 'research');
  check('research counts', (await page.$eval('#researchCases', node => node.textContent)).trim() !== '—');

  await openView(page, 'experience');
  await page.waitForFunction(() => document.querySelectorAll('#packSelect option').length >= 4);
  check('problem prompt', (await page.$eval('#practiceScenario', node => node.textContent)).includes('budget-tracking'));
  await page.select('#packSelect', 'investment-memo');
  await page.waitForFunction(() => document.getElementById('practiceScenario').textContent.includes('equity index fund'));
  check('finance pack switch', true);
  await page.select('#packSelect', 'problem-framing');
  await page.waitForFunction(() => document.getElementById('practiceScenario').textContent.includes('budget-tracking'));

  await page.locator('#practiceAnswer').fill('Someone should make the app easier for everyone soon.');
  await page.click('#practiceCheck');
  await page.waitForFunction(() => document.getElementById('practiceResult').textContent.includes('Deterministic pre-check'));
  const weak = await page.$eval('#practiceResult', node => node.textContent);
  check('score 0 micro-example', weak.includes('Worked micro-example') && weak.includes('campus clinic'));
  check('single gap', (weak.match(/Worked micro-example/g) || []).length === 1 && weak.includes('Evidence only'));
  check('score 0 hides nudge heading', !weak.includes('Revision nudge'));
  check('transfer still locked', await page.$eval('#transferBlock', node => node.hidden));

  await page.locator('#practiceAnswer').fill('The club treasurer needs a better way to watch the budget.');
  await page.click('#practiceCheck');
  await page.waitForFunction(() => document.getElementById('practiceResult').textContent.includes('Revision nudge'));
  const partial = await page.$eval('#practiceResult', node => node.textContent);
  check('score 2 nudge', partial.includes('Revision nudge') && !partial.includes('campus clinic') && !partial.includes('$250 before Friday'));

  await page.locator('#practiceAnswer').fill('The club treasurer must keep the spring event budget within $250 before Friday.');
  await page.click('#practiceCheck');
  await page.waitForFunction(() => document.getElementById('transferBlock').hidden === false);
  check('transfer unlocked', await page.$eval('#revealExemplar', node => node.hidden === false));
  await page.click('#revealExemplar');
  check('exemplar revealed', (await page.$eval('#exemplarBox', node => node.textContent)).includes('$250'));

  await page.locator('#transferAnswer').fill('The food pantry coordinator must schedule no more than 8 volunteer shifts each week.');
  await page.click('#transferCheck');
  await page.waitForFunction(() => document.getElementById('masteryList').textContent.includes('Mastered on transfer'));
  check('mastery count', (await page.$eval('#masteryList', node => node.textContent.match(/Mastered on transfer/g) || [])).length === 2);

  await page.click('#exportCsv');
  await page.click('#exportText');
  const files = await readDownloads(page);
  const csv = files.find(file => file.name.endsWith('.csv'));
  const receipt = files.find(file => file.name.endsWith('.txt'));
  check('csv export', Boolean(csv) && csv.text.includes('Problem Framing') && csv.text.includes('food pantry coordinator') && csv.text.includes('mastered'));
  check('text receipt', Boolean(receipt) && receipt.text.includes('practice receipt') && receipt.text.includes('Rubric pack: Problem Framing') && receipt.text.includes('Matched evidence:'));

  await page.reload({waitUntil: 'networkidle0'});
  await spyDownloads(page);
  await openView(page, 'experience');
  await page.waitForFunction(() => document.getElementById('masteryList').textContent.includes('Mastered on transfer'));
  check('progress persisted', (await page.$eval('#practiceAnswer', node => node.value)).includes('$250'));
  await page.click('#practiceReset');
  await page.waitForFunction(() => !document.getElementById('masteryList').textContent.includes('Mastered on transfer'));
  check('reset clears mastery', (await page.$eval('#masteryList', node => node.textContent)).includes('Not mastered'));

  await openView(page, 'builder');
  await page.waitForFunction(() => document.getElementById('packTitle').value === 'Problem Framing');
  await page.locator('#canvasSource').fill('Transit fares rubric for a city case.');
  await page.click('#copyPrompt');
  await page.waitForFunction(() => document.getElementById('freePromptOut').value.includes('Transit fares rubric for a city case.'));
  const prompt = await page.$eval('#freePromptOut', node => node.value);
  check('free-ai prompt', prompt.includes('transfer_prompt') && prompt.includes('anti_patterns') && prompt.includes('Transit fares rubric'));
  await page.focus('#packTitle');
  await page.keyboard.down('Control');
  await page.keyboard.press('KeyA');
  await page.keyboard.up('Control');
  await page.keyboard.press('Backspace');
  await page.waitForFunction(() => document.getElementById('builderErrors').textContent.includes('title'));
  await page.click('#testPack');
  check('invalid pack stays in builder', (await page.$eval('#title', node => node.textContent)) === 'Rubric Pack Builder');
  await page.locator('#packTitle').fill('Problem Framing');
  await page.click('#testPack');
  await page.waitForSelector('#experience.view.active');
  check('test in practice lab', (await page.$eval('#packBlurb', node => node.textContent)).includes('Problem Framing'));

  await page.click('#aiSettingsOpen');
  await page.waitForSelector('#aiDialog', {visible: true});
  await page.click('#aiEnabled');
  await page.locator('#aiBase').fill('http://127.0.0.1:9/v1');
  await page.locator('#aiKey').fill('test-key-not-real');
  await page.click('#aiSave');
  await page.click('#aiClose');
  const storage = await page.evaluate(() => ({
    session: sessionStorage.getItem('lil.rubric.aiSettings') || '',
    local: localStorage.getItem('lil.rubric.aiSettings')
  }));
  check('api key session only', storage.session.includes('test-key-not-real') && storage.local == null);
  check('api key not in page text', !(await page.$eval('body', node => node.innerText)).includes('test-key-not-real'));
  await page.locator('#practiceAnswer').fill('Someone should make the app easier for everyone soon.');
  await page.click('#practiceCheck');
  await page.waitForFunction(() => document.getElementById('practiceResult').textContent.includes('Deterministic fallback (AI rejected)'), {timeout: 10000});
  check('ai rejection falls back', (await page.$eval('#practiceResult', node => node.textContent)).includes('Deterministic fallback (AI rejected)'));

  for (const width of [1440, 390]) {
    await page.setViewport({width, height: width === 390 ? 844 : 900});
    for (const name of ['overview', 'design', 'results', 'instructor', 'experience', 'builder', 'research', 'canvas']) {
      await openView(page, name);
      const box = await overflow(page);
      check(`no overflow ${name} @ ${width}`, box.scroll <= box.client + 1, JSON.stringify(box));
    }
  }

  await page.emulateMediaFeatures([{name: 'prefers-color-scheme', value: 'dark'}]);
  await page.reload({waitUntil: 'networkidle0'});
  await openView(page, 'experience');
  const bg = await page.$eval('html', node => getComputedStyle(node).backgroundColor);
  check('dark mode', bg !== 'rgb(243, 246, 250)' && bg !== 'rgba(0, 0, 0, 0)', bg);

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
console.log('browser smoke passed');
