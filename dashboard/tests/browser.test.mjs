// Browser tests for the phone dashboard: real Chrome (Playwright) against the
// mock ThingSpeak server. Run: node --test tests/browser.test.mjs
// Needs: python3, tools/mock_thingspeak.py, Chrome for Testing at /usr/bin/google-chrome,
// Playwright (/opt/npm-tools) and axe-core (AXE_PATH or /tmp/axe/node_modules/axe-core/axe.min.js).
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { readFileSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { chromium } from '/opt/npm-tools/node_modules/playwright/index.mjs';
import { demoRawFeeds } from '../demo.js';
import { parseFeed, summarise, dailySummaries, utcDay, expectedForDay } from '../metrics.js';
import { fmtSig, fmtFixed, fmtSigned } from '../format.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DASH = path.resolve(HERE, '..');
const ROOT = path.resolve(DASH, '..');
const AXE = process.env.AXE_PATH || '/tmp/axe/node_modules/axe-core/axe.min.js';
const NOW = Date.parse('2026-11-20T14:00:00Z');   // virtual "now" for the page (?now=)

function startProc(cmd, args, readyRe) {
  return new Promise((resolve, reject) => {
    const p = spawn(cmd, args, { stdio: ['ignore', 'pipe', 'pipe'] });
    let buf = '';
    const onData = (d) => { buf += d; const m = buf.match(readyRe); if (m) resolve({ p, m }); };
    p.stdout.on('data', onData); p.stderr.on('data', onData);
    p.on('exit', (c) => reject(new Error(`${cmd} exited ${c}: ${buf.slice(-500)}`)));
    setTimeout(() => reject(new Error(`${cmd} not ready: ${buf.slice(-500)}`)), 15000);
  });
}

let mock, web, base, site, browser, feeds, lab;

test.before(async () => {
  const m = await startProc('python3', [path.join(ROOT, 'tools/mock_thingspeak.py'), '--port', '0', '--channel', '1001:W1001:', '--channel', '1002:W1002:', '--channel', '1003:W1003:'], /LISTENING (http:\/\/127\.0\.0\.1:\d+)/);
  mock = m.p; base = m.m[1];
  const w = await startProc('python3', ['-m', 'http.server', '0', '--bind', '127.0.0.1', '--directory', DASH], /port (\d+)/);
  web = w.p; site = `http://127.0.0.1:${w.m[1]}`;

  // Seed channel 1001 with the deterministic demo days ending at NOW (every sample s=1).
  feeds = demoRawFeeds(NOW);
  let t = Math.floor(NOW / 1000) - 3 * 86400;
  for (let i = 0; i < feeds.length; i += 900) {
    const updates = feeds.slice(i, i + 900).map(({ entry_id, ...f }) => f);
    t += 20; // >= 15 s between writes, in mock virtual time
    const r = await fetch(`${base}/channels/1001/bulk_update.json`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Sim-Time': String(t) }, body: JSON.stringify({ write_api_key: 'W1001', updates }) });
    assert.equal(r.status, 202, await r.text());
  }
  // Channel 1002: one agreeing summary (yesterday) and one deliberately wrong one (day before).
  const entries = feeds.map(parseFeed);
  const days = dailySummaries(entries, NOW);
  const row = (d, eTrkFactor) => ({
    created_at: new Date(NOW - 3600_000).toISOString().replace('.000Z', 'Z'),
    field1: (d.eTrk * eTrkFactor).toPrecision(6), field2: d.eFix.toPrecision(6), field3: d.eUse.toPrecision(6),
    field4: d.gGross?.toFixed(4), field5: d.gNet?.toFixed(4), field6: d.mae?.toFixed(4), field7: d.complete.toFixed(4),
    field8: String(d.nUnique), status: `period=day;date=${d.day};v=1.5;ns=${d.nSim};nd=${d.duplicates}`,
  });
  const y = days.find((d) => d.day === utcDay(NOW - 86400_000));
  const yy = days.find((d) => d.day === utcDay(NOW - 2 * 86400_000));
  const r2 = await fetch(`${base}/channels/1002/bulk_update.json`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Sim-Time': String(t + 30) },
    body: JSON.stringify({ write_api_key: 'W1002', updates: [{ ...row(yy, 1.10), created_at: new Date(NOW - 3600_000).toISOString() }, { ...row(y, 1), created_at: new Date(NOW - 3599_000).toISOString() }] }) });
  assert.equal(r2.status, 202, await r2.text());
  // Channel 1003: one panel, panel CURRENT in fields 1-2 (as the Bluetooth page sends it in current
  // mode): 30 min fixed at 60 mA (run 104), then 20 min tracking at 78 mA (run 204), ending at NOW.
  lab = [];
  for (let i = 0; i < 50; i++) {
    const fixed = i < 30;
    lab.push({ created_at: new Date(NOW - (50 - i) * 60_000).toISOString().replace('.000Z', 'Z'), [fixed ? 'field2' : 'field1']: fixed ? 60 : 78,
      field3: 350.8, field4: fixed ? 7 : 41, field5: 41, field7: 5, field8: i + 1, status: `TRK;r=${fixed ? 104 : 204};p=A;e=0;b=AB12CD34;m=${fixed ? 'F' : 'T'}` });
  }
  const r3 = await fetch(`${base}/channels/1003/bulk_update.json`, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Sim-Time': String(t + 60) }, body: JSON.stringify({ write_api_key: 'W1003', updates: lab }) });
  assert.equal(r3.status, 202, await r3.text());
  browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
});

test.after(async () => { await browser?.close(); mock?.kill(); web?.kill(); });

// Channels 1001/1002 hold two-panel POWER data, so these pages are opened in power mode
// (the default is current since 5 Dec 2026; the current-mode tests are at the end).
const liveUrl = (extra = '') => `${site}/index.html?base=${encodeURIComponent(base)}&ch1=1001&ch2=1002&quantity=power&now=${new Date(NOW).toISOString()}${extra}`;
const currentUrl = (extra = '') => `${site}/index.html?base=${encodeURIComponent(base)}&ch1=1003&ch2=1002&now=${new Date(NOW).toISOString()}${extra}`;

async function open(url, opts = {}) {
  const ctx = await browser.newContext({ viewport: opts.viewport || { width: 412, height: 915 }, colorScheme: opts.colorScheme || 'light', acceptDownloads: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.goto(url);
  if (!opts.noWait) await page.waitForFunction(() => document.body.dataset.phase === 'full' || document.body.dataset.state === 'error', null, { timeout: 30000 });
  return { ctx, page, errors };
}

test('live mode: KPIs equal metrics.js on the same samples; MATLAB check agrees/differs as seeded', async () => {
  const { ctx, page, errors } = await open(liveUrl());
  const today = utcDay(NOW);
  const es = feeds.map(parseFeed).filter((e) => utcDay(e.t) === today);
  const s = summarise(es, expectedForDay(today, NOW, es[es.length - 1].t));
  const kpi = async (k) => (await page.textContent(`[data-kpi="${k}"] .kpi-value`)).trim();
  assert.equal(await kpi('eTrk'), fmtSig(s.eTrk));
  assert.equal(await kpi('eFix'), fmtSig(s.eFix));
  assert.equal(await kpi('gNet'), fmtSigned(s.gNet));
  assert.equal(await kpi('mae'), fmtFixed(s.mae));
  const checks = await page.$$eval('#daily-table tbody tr', (trs) => trs.map((tr) => [tr.dataset.date, tr.dataset.matlab]));
  const byDate = Object.fromEntries(checks);
  assert.equal(byDate[utcDay(NOW - 86400_000)], 'agree');
  assert.equal(byDate[utcDay(NOW - 2 * 86400_000)], 'differ');
  assert.equal(byDate[today], 'missing');
  assert.match(await page.textContent('#st-data'), /Simulated/);
  assert.deepEqual(errors, []);
  await ctx.close();
});

test('status timeline: data table lists periods and totals', async () => {
  const { ctx, page } = await open(liveUrl(`&day=${utcDay(NOW - 86400_000)}`));
  await page.click('#fig-status summary');
  await page.waitForSelector('#fig-status table tbody tr'); // the table is built on the async 'toggle' event
  const rows = await page.$$eval('#fig-status table tbody tr', (trs) => trs.map((tr) => [...tr.cells].map((c) => c.textContent)));
  assert.ok(rows.length >= 5, `rows ${rows.length}`);
  assert.ok(rows.some((r) => /No data \(gap\)/.test(r[2])), 'the seeded 15-minute gap shows as a GAP period');
  assert.match(await page.textContent('#fig-status caption'), /Totals: .*Tracking/);
  await ctx.close();
});

test('accessibility: no axe-core violations (WCAG 2.x A/AA), light and dark', { skip: !existsSync(AXE) }, async () => {
  for (const colorScheme of ['light', 'dark']) {
    const { ctx, page } = await open(liveUrl('&vis=power:111'), { colorScheme });
    await page.addScriptTag({ content: readFileSync(AXE, 'utf8') });
    const res = await page.evaluate(async () => {
      // The ThingSpeak iframe is a third-party document; it is checked separately.
      const r = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }, exclude: [['#matlab-grid iframe']] });
      return r.violations.map((v) => `${v.id}: ${v.nodes.length} (${v.nodes[0]?.target})`);
    });
    assert.deepEqual(res, [], `${colorScheme}: ${res.join('; ')}`);
    await ctx.close();
  }
});

test('narrow phone (320 px): no horizontal scrolling', async () => {
  const { ctx, page } = await open(liveUrl(), { viewport: { width: 320, height: 640 } });
  const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  assert.ok(over <= 1, `overflow ${over}px`);
  await ctx.close();
});

test('MATLAB charts: hidden unless configured; only numeric IDs become ThingSpeak iframes', async () => {
  let { ctx, page } = await open(liveUrl());
  assert.equal(await page.isHidden('#matlab'), true);
  await ctx.close();
  ({ ctx, page } = await open(liveUrl('&vis=' + encodeURIComponent('gain:333,power:111,evil:"><b>,status:abc'))));
  const srcs = await page.$$eval('#matlab-grid iframe', (fs) => fs.map((f) => [f.src, f.title]));
  assert.equal(srcs.length, 2);
  assert.match(srcs[0][0], /^https:\/\/thingspeak\.mathworks\.com\/apps\/matlab_visualizations\/111\?/);
  assert.match(srcs[1][1], /Net gain per day/);
  await ctx.close();
});

test('errors are explained in words: unknown channel, host unreachable', async () => {
  let { ctx, page } = await open(`${site}/index.html?base=${encodeURIComponent(base)}&ch1=999999&ch2=&now=${new Date(NOW).toISOString()}`);
  assert.match(await page.textContent('#messages'), /not found/i);
  await ctx.close();
  ({ ctx, page } = await open(`${site}/index.html?base=http://127.0.0.1:9&ch1=1001&ch2=`));
  assert.match(await page.textContent('#messages'), /Cannot reach the data host/);
  await ctx.close();
});

test('CSV export downloads with the documented header', async () => {
  const { ctx, page } = await open(liveUrl());
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#csv-raw')]);
  const text = readFileSync(await dl.path(), 'utf8');
  assert.match(dl.suggestedFilename(), /^G8_raw_\d{8}-\d{8}\.csv$/);   // DMP naming rule
  assert.equal(text.split('\r\n')[0], 'created_at_utc,time_uk,entry_id,seq,p_trk_mw,p_fix_mw,p_use_mw,ang_panel_deg,ang_sun_deg,temp_c,v_supply_v,state,run,panel,fault,sim,status');
  await ctx.close();
});

test('demo mode needs no network and is labelled simulated', async () => {
  const { ctx, page, errors } = await open(`${site}/index.html?demo=1&now=${new Date(NOW).toISOString()}`);
  assert.equal(await page.isVisible('#demo-badge'), true);
  assert.match(await page.textContent('#summary'), /simulated/);
  assert.deepEqual(errors, []);
  await ctx.close();
});

test('keyboard: the first Tab reaches the skip link', async () => {
  const { ctx, page } = await open(liveUrl());
  await page.keyboard.press('Tab');
  assert.equal(await page.evaluate(() => document.activeElement.className), 'skip-link');
  await ctx.close();
});

/* ------------------------------------------------------------ current mode (5 Dec 2026) */

test('current mode is the default: fields 1-2 shown as panel current in mA, current gain, no energy figures', async () => {
  const { ctx, page, errors } = await open(currentUrl());
  assert.equal(await page.getAttribute('body', 'data-quantity'), 'current');
  const es = lab.map((f, i) => parseFeed({ ...f, entry_id: i + 1 }));
  const s = summarise(es, expectedForDay(utcDay(NOW), NOW, es[es.length - 1].t));
  assert.equal(s.mTrk, 78); assert.equal(s.mFix, 60);
  assert.ok(Math.abs(s.gMean - 30) < 1e-9);
  const kpi = async (k, part = '.kpi-value') => (await page.textContent(`[data-kpi="${k}"] ${part}`)).trim();
  assert.equal(await kpi('eTrk'), '78.0'); assert.equal(await kpi('eTrk', '.unit'), 'mA');
  assert.equal(await kpi('eFix'), '60.0'); assert.equal(await kpi('eFix', '.unit'), 'mA');
  assert.match(await kpi('eTrk', 'dt'), /^Mean panel current, tracking$/);
  assert.match(await kpi('eFix', 'dt'), /^Mean panel current, fixed$/);
  assert.equal(await kpi('eUse', '.unit'), 'Wh');                       // own use is still a power: energy stays
  assert.equal(await kpi('eUse'), fmtSig(s.eUse));
  assert.equal(await kpi('gGross', 'dt'), 'Current gain');
  assert.equal(await kpi('gGross'), '+30.0');
  assert.match(await kpi('gGross', '.kpi-note'), /mean I tracked ÷ mean I fixed − 1 \(20 tracking minutes, 30 fixed\)/);
  assert.equal(await kpi('gNet'), 'n/a');
  assert.match(await kpi('gNet', '.kpi-note'), /n\/a in current mode/);
  // the energy gross gain of the same numbers would be 78*20/(60*30) - 1 = -13.3 %: it must not be shown anywhere
  assert.ok(!(await page.textContent('main')).includes('13.3'));
  assert.match(await page.textContent('#st-power'), /Panel current: tracking 78\.0 mA · fixed n\/a · Own use 350\.8 mW/);
  assert.match(await page.textContent('#summary'), /mean panel current was 78\.0 mA over 20 minutes while tracking and 60\.0 mA over 30 minutes while fixed: a current gain of 30\.0%.*net \(energy\) gain: n\/a in current mode/i);
  // charts: the power chart becomes a current chart in mA; the three energy charts are hidden and said to be n/a
  assert.match(await page.textContent('#fig-power figcaption'), /Panel current through the day.*milliamps/);
  assert.match(await page.getAttribute('#fig-power canvas', 'aria-label'), /panel current in milliamps.*78\.0 mA while tracking, 60\.0 mA while fixed/);
  assert.deepEqual(await page.$$eval('#fig-power .legend li', (l) => l.map((x) => x.textContent.trim())), ['Tracking (mA)', 'Fixed (mA)']);
  for (const id of ['fig-energy', 'fig-gain', 'fig-daily-gain']) assert.ok(await page.isHidden(`#${id}`), id);
  assert.match(await page.textContent('#current-mode-note'), /n\/a in current mode/);
  await page.click('#fig-power details summary');
  await page.waitForSelector('#fig-power table thead th');
  assert.deepEqual(await page.$$eval('#fig-power table thead th', (t) => t.map((x) => x.textContent)), ['Hour', 'Tracking mA', 'Fixed mA', 'Own use mW', 'Samples']);
  // daily table
  assert.deepEqual((await page.$$eval('#daily-table thead th', (t) => t.map((x) => x.textContent))).slice(1, 6),
    ['Tracking mA (mean)', 'Fixed mA (mean)', 'Own use Wh', 'Current gain %', 'Net gain %']);
  const row = await page.$$eval('#daily-table tbody tr', (trs) => Object.fromEntries([...trs[0].cells].map((c) => [c.dataset.col, c.textContent])));
  assert.equal(row.mTrk, '78.0'); assert.equal(row.mFix, '60.0');
  assert.match(row.gMean, /^\+30\.0 ▲ gain$/);
  assert.equal(row.gNet, 'n/a in current mode'); assert.equal(row.matlab, 'n/a in current mode');
  // runs: a run held in one mode has a mean current and no gain
  const runs = await page.$$eval('#runs-table tbody tr', (trs) => trs.map((tr) => [...tr.cells].map((c) => c.textContent)));
  assert.deepEqual(runs.map((r) => [r[0], r[5], r[6], r[8], r[9]]), [['Run 104', 'n/a', '60.0', 'n/a', 'n/a in current mode'], ['Run 204', '78.0', 'n/a', 'n/a', 'n/a in current mode']]);
  assert.ok(await page.isHidden('#panels-table'));
  assert.ok(await page.isHidden('#matlab'));
  assert.ok(await page.isDisabled('#csv-energy'));
  assert.match(await page.textContent('#csv-energy-info'), /n\/a in current mode/);
  // CSV: the two columns are named as currents
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#csv-raw')]);
  const text = readFileSync(await dl.path(), 'utf8').split('\r\n');
  assert.equal(text[0], 'created_at_utc,time_uk,entry_id,seq,i_trk_ma,i_fix_ma,p_use_mw,ang_panel_deg,ang_sun_deg,temp_c,v_supply_v,state,run,panel,fault,sim,status');
  assert.match(text[1], /,,60,350\.8,/);
  const [dl2] = await Promise.all([page.waitForEvent('download'), page.click('#csv-runs')]);
  const runsCsvText = readFileSync(await dl2.path(), 'utf8').split('\r\n');
  assert.match(runsCsvText[0], /,i_trk_mean_ma,i_fix_mean_ma,n_trk,n_fix,e_use_wh,gain_current_pct,/);
  assert.ok(!/e_trk_wh|gain_net_pct/.test(runsCsvText[0]));
  assert.deepEqual(errors, []);
  if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}/dashboard_current_mode.png`, fullPage: true });
  await ctx.close();
});

test('current mode: no horizontal scrolling at 320 px; ?quantity=power on the same channel gives the old labels back', async () => {
  const narrow = await open(currentUrl(), { viewport: { width: 320, height: 640 } });
  assert.ok(await narrow.page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
  await narrow.ctx.close();
  const { ctx, page } = await open(currentUrl('&quantity=power'));
  assert.equal(await page.getAttribute('body', 'data-quantity'), 'power');
  assert.match(await page.textContent('[data-kpi="eTrk"] dt'), /Tracked panel energy/);
  assert.equal((await page.textContent('[data-kpi="eTrk"] .unit')).trim(), 'Wh');
  assert.equal(await page.textContent('#st-power-label'), 'Power now');
  assert.ok(await page.isVisible('#fig-energy'));
  assert.ok(!(await page.$('#current-mode-note')));
  await ctx.close();
});

test('current mode accessibility: no axe-core violations', { skip: !existsSync(AXE) }, async () => {
  const { ctx, page } = await open(currentUrl());
  await page.addScriptTag({ path: AXE });
  const res = await page.evaluate(() => window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }));
  assert.deepEqual(res.violations.map((v) => `${v.id}: ${v.nodes.length}`), []);
  await ctx.close();
});

test('demo mode stays in power (its data are simulated two-panel powers)', async () => {
  const { ctx, page } = await open(`${site}/index.html?demo=1`);
  assert.equal(await page.getAttribute('body', 'data-quantity'), 'power');
  assert.equal((await page.textContent('[data-kpi="eTrk"] .unit')).trim(), 'Wh');
  await ctx.close();
});
