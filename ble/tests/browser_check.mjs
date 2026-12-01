// Browser check of the Bluetooth page with a simulated board behind a fake
// navigator.bluetooth (real Chrome, headless) and a fake ThingSpeak.
//   node ble/tests/browser_check.mjs        (needs Chrome and Playwright)
// Covers: the Web Bluetooth glue (connect, 20-byte notifications, writes),
// fetching missed minutes, run/panel commands, forwarding order and errors,
// auto-reconnect, CSV download, demo mode, and a browser without Bluetooth.
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const root = join(dirname(fileURLToPath(import.meta.url)), '../..');
const port = 8765;
const srv = spawn('python3', ['-m', 'http.server', String(port), '--bind', '127.0.0.1', '--directory', root], { stdio: 'ignore' });
await new Promise((r) => setTimeout(r, 800));
const shots = process.env.SHOTS || '/tmp';
let failures = 0;
const check = (cond, msg) => { if (cond) console.log(`ok   ${msg}`); else { failures++; console.log(`FAIL ${msg}`); } };

// The fake board: the firmware's line formats, 25 minutes kept, live lines
// every 250 ms (fast), answers status / since / run / panel.
const fakeBluetooth = () => {
  const NUS = '6e400001-b5a3-f393-e0a9-e50e24dcca9e';
  const enc = new TextEncoder(), dec = new TextDecoder();
  const xor = (s) => [...s].reduce((x, c) => x ^ c.charCodeAt(0), 0);
  const sum = (b) => `${b}*${xor(b).toString(16).toUpperCase().padStart(2, '0')}`;
  const board = { boot: 'FA4E0001', up: 1500, seq: 0, run: 0, panel: 'A', ard: 231, recs: [], writes: [], connected: false, listeners: [] };
  const mk = (start) => {
    const r = { seq: ++board.seq, up: start, run: board.run, panel: board.panel };
    board.recs.push(r);
    return r;
  };
  for (let s = 0; s < 1500; s += 60) mk(s);
  const mline = (r) => sum(`M boot=${board.boot} seq=${r.seq} up=${r.up.toFixed(1)} n=618 trk=600.0 fix=500.0 ard=230.0 mot=20.0 use=250.0 V=5.010 sun=95 run=${r.run} p=${r.panel}`);
  const notify = (line) => {
    const text = `${line}\n`;
    for (let i = 0; i < text.length; i += 20) {
      const piece = enc.encode(text.slice(i, i + 20));
      const ev = { target: { value: new DataView(piece.buffer) } };
      setTimeout(() => board.connected && board.listeners.forEach((f) => f(ev)), 0);
    }
  };
  const status = () => notify(sum(`H fw=ble1 boot=${board.boot} up=${board.up.toFixed(1)} rec=${board.seq} keep=11520 run=${board.run} p=${board.panel} trk=ok fix=ok ard=ok mot=ok`));
  let minuteStart = 1500;
  setInterval(() => {
    board.up += 1;
    if (board.connected) notify(sum(`L up=${board.up.toFixed(1)} trk=610.0 fix=505.0 ard=${board.ard.toFixed(1)} mot=19.0 use=250.0 V=5.010 sun=95 run=${board.run} p=${board.panel} rec=${board.seq}`));
    if (board.up - minuteStart >= 60) { const r = mk(minuteStart); minuteStart += 60; if (board.connected) notify(mline(r)); }
  }, 250);
  const tx = {
    addEventListener: (t, f) => board.listeners.push(f),
    startNotifications: async () => tx,
  };
  const rx = {
    writeValueWithResponse: async (bytes) => {
      const c = dec.decode(bytes).trim().toLowerCase();
      board.writes.push(c);
      let m;
      if ((m = c.match(/^run (\d+)$/))) { board.run = Number(m[1]); minuteStart = board.up; }
      else if (c === 'panel a' || c === 'panel b') { board.panel = c.slice(-1).toUpperCase(); minuteStart = board.up; }
      else if ((m = c.match(/^since (\d+)$/))) board.recs.filter((r) => r.seq > Number(m[1])).forEach((r, i) => setTimeout(() => notify(mline(r)), 10 * i));
      status();
    },
  };
  const disconnectHandlers = [];
  const device = {
    name: 'G8-SolarTracker',
    addEventListener: (t, f) => disconnectHandlers.push(f),
    gatt: {
      connect: async () => { board.connected = true; board.listeners = []; setTimeout(status, 1500); return device.gatt; },
      disconnect: () => { board.connected = false; disconnectHandlers.forEach((f) => f()); },
      getPrimaryService: async (u) => { if (u !== NUS) throw new Error('no service'); return { getCharacteristic: async (c) => (c.endsWith('0003-b5a3-f393-e0a9-e50e24dcca9e') ? tx : rx) }; },
    },
  };
  window.__board = board;
  window.__drop = () => { board.connected = false; disconnectHandlers.forEach((f) => f()); }; // radio link lost
  window.__reboot = () => { // power-on again: new boot, run 0, panel A, nothing kept
    board.boot = 'FA4E0002'; board.up = 5; board.seq = 0; board.run = 0; board.panel = 'A'; board.recs = []; minuteStart = 5;
    window.__drop();
  };
  navigator.bluetooth = { requestDevice: async (opts) => { window.__opts = opts; return device; } };
};

const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', headless: true });
try {
  // ------------------------------------------------ 1. real path with a fake board
  const ctx = await browser.newContext({ acceptDownloads: true, viewport: { width: 1100, height: 1500 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  await page.addInitScript(fakeBluetooth);
  const posts = [];
  let reply = { status: 202, body: '{"success":true}' };
  await page.route('https://api.thingspeak.com/**', async (route) => {
    const req = route.request();
    if (req.method() === 'GET') return route.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: '{"created_at":"2026-11-13T14:38:00Z","entry_id":9465}' });
    posts.push({ url: req.url(), body: JSON.parse(req.postData()) });
    return route.fulfill({ status: reply.status, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: reply.body });
  });
  await page.goto(`http://127.0.0.1:${port}/ble/`);
  await page.click('#connect');
  await page.waitForFunction(() => document.querySelector('#status').textContent.startsWith('Connected'));
  const opts = await page.evaluate(() => window.__opts);
  check(opts.filters[0].namePrefix === 'G8-Solar' && opts.optionalServices[0] === '6e400001-b5a3-f393-e0a9-e50e24dcca9e', 'picker filters on the name and asks for the UART service');
  await page.waitForFunction(() => /^2[5-9] minutes kept/.test(document.querySelector('#counts').textContent), null, { timeout: 15000 });
  check(true, `missed minutes fetched: ${await page.textContent('#counts')}`);
  const writes = await page.evaluate(() => window.__board.writes);
  check(writes[0] === 'status' && writes.includes('since 0'), `page asked for status then since 0: ${writes.join(' | ')}`);
  check((await page.textContent('#v-trk')) === '610.0', 'live tile shows the tracked panel');
  check((await page.textContent('#v-use')) === '250.0', 'live tile shows own use');
  // run and panel
  await page.fill('#run-id', '900');
  await page.click('#run-set');
  await page.click('#panel-b');
  await page.waitForFunction(() => document.querySelector('#run-now').textContent.includes('run 900, panel B'));
  check(true, 'run 900 and panel B confirmed by the board');
  // forwarding
  await page.fill('#key', 'TESTKEY123');
  await page.check('#forward');
  await page.waitForFunction(() => /Sent \d+ minute/.test(document.querySelector('#fwd-status').textContent), null, { timeout: 15000 });
  const first = posts[0];
  check(first && first.url.endsWith('/channels/3578277/bulk_update.json'), 'posts to the channel-1 bulk update');
  const ups = first.body.updates;
  check(first.body.write_api_key === 'TESTKEY123', 'uses the key typed in the page');
  check(ups.length >= 25 && ups.every((u, i) => i === 0 || u.created_at > ups[i - 1].created_at), `${ups.length} entries, strictly increasing created_at`);
  check(ups.every((u) => /^TRK;r=0;p=A;e=0;b=FA4E0001$/.test(u.status) && u.field1 === 600 && u.field3 === 250 && u.field8 >= 1), 'entries follow the contract');
  check((await page.evaluate(() => localStorage.getItem('g8ble.key.v1'))) === null, 'key not stored unless "remember" is ticked');
  // auto-reconnect after the radio link drops
  await page.evaluate(() => window.__drop());
  await page.waitForFunction(() => document.querySelector('#status').textContent.includes('trying again'));
  await page.waitForFunction(() => document.querySelector('#status').textContent.startsWith('Connected'), null, { timeout: 12000 });
  check(true, 'reconnects by itself after the link drops');
  // the board restarts mid-run: the page sends run 900 and panel B again
  await page.evaluate(() => window.__reboot());
  await page.waitForFunction(() => /restarted/.test(document.querySelector('#restart-warn').textContent), null, { timeout: 15000 });
  await page.waitForFunction(() => window.__board.run === 900 && window.__board.panel === 'B', null, { timeout: 5000 });
  check(true, `after a restart the page re-sends run 900 / panel B: ${await page.textContent('#restart-warn')}`);
  // a sensor wired backwards
  await page.evaluate(() => { window.__board.ard = -231; });
  await page.waitForFunction(() => /wired backwards/.test(document.querySelector('#neg-warn').textContent), null, { timeout: 5000 });
  check(true, 'warns about a reversed sensor');
  await page.evaluate(() => { window.__board.ard = 231; });
  // a refused key stops forwarding and keeps the data
  reply = { status: 401, body: '{"status":"401","error":{"error_code":"error_auth_required"}}' };
  await page.evaluate(() => { window.__board.up += 0; });
  await page.waitForFunction(() => /refused \(HTTP 401\)/.test(document.querySelector('#fwd-status').textContent), null, { timeout: 60000 });
  check(!(await page.isChecked('#forward')), 'HTTP 401: forwarding switched off, minutes kept');
  // CSV
  const [dl] = await Promise.all([page.waitForEvent('download'), page.click('#csv')]);
  const csv = readFileSync(await dl.path(), 'utf8').trim().split('\n');
  check(csv[0].startsWith('created_at_utc,time_uk,entry_id,seq,p_trk_mw') && csv.length >= 27, `CSV ${dl.suggestedFilename()}: ${csv.length - 1} rows`);
  check(csv.slice(1).some((l) => l.includes(',900,B,')), 'CSV has the run-900 / panel-B minutes');
  await page.screenshot({ path: `${shots}/ble_page_connected.png`, fullPage: true });
  const real = errors.filter((e) => !/status of 401/.test(e)); // the 401 above is on purpose
  check(real.length === 0, `no page errors (${real.join(' | ')})`);
  await ctx.close();

  // ------------------------------------------------ 2. demo mode
  const demo = await browser.newPage({ viewport: { width: 400, height: 900 } });
  await demo.goto(`http://127.0.0.1:${port}/ble/?demo=1`);
  await demo.click('#connect');
  await demo.waitForFunction(() => /^30 minutes kept/.test(document.querySelector('#counts').textContent), null, { timeout: 15000 });
  check(await demo.isDisabled('#forward'), 'demo: forwarding disabled');
  check((await demo.textContent('#counts')).includes('Demo: simulated'), 'demo: marked simulated');
  await demo.waitForTimeout(2500);
  await demo.screenshot({ path: `${shots}/ble_page_demo_phone.png`, fullPage: true });
  await demo.close();

  // ------------------------------------------------ 3. no Web Bluetooth (Safari, Firefox)
  const plain = await browser.newPage();
  await plain.addInitScript(() => { Object.defineProperty(navigator, 'bluetooth', { value: undefined }); });
  await plain.goto(`http://127.0.0.1:${port}/ble/`);
  check((await plain.textContent('#unsupported')).includes('no Web Bluetooth'), 'explains what to use when the browser has no Web Bluetooth');
  await plain.close();
} finally {
  await browser.close();
  srv.kill();
}
console.log(failures ? `FAILED: ${failures}` : 'PASSED: browser check');
process.exit(failures ? 1 : 0);
