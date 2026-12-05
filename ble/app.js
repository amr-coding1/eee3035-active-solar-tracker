/**
 * Bluetooth link page: Web Bluetooth to the tracker, live view, minute store
 * (localStorage), CSV, and forwarding to ThingSpeak. The protocol, the
 * contract mapping and the forwarding order are in protocol.js (tested).
 * EEE3035 Group 8, data link (AM), 1 Dec 2026.
 */
import * as P from './protocol.js';

const $ = (s) => document.querySelector(s);
const DEMO = new URLSearchParams(location.search).has('demo');
const K_STORE = DEMO ? 'g8ble.demo.store' : 'g8ble.store.v1';
const K_CFG = 'g8ble.cfg.v1';
const K_KEY = 'g8ble.key.v1';
const MAX_RECORDS = 15000; // about 10 days; the oldest forwarded ones go first

// ------------------------------------------------------------ persistence
// Browser storage can be missing or full: the page still works without it.
const load = (k) => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch { return null; } };
const save = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
const drop = (k) => { try { localStorage.removeItem(k); } catch { /* nothing kept */ } };

let store = load(K_STORE) || P.emptyStore();
const cfg = { ...P.DEFAULT_CFG, darkMa: P.DEFAULT_DARK_MA, channel: 3578277, forward: false, auto: true, ...(load(K_CFG) || {}) };
let writeKey = load(K_KEY) || '';

// Panel quantity sent to ThingSpeak in fields 1-2: current (mA) or power (mW).
// The choice is kept by the browser when it can, else in memory (protocol.js).
// Until someone chooses: current when the board's lines carry ima=, else power.
const qSetting = P.quantitySetting((() => { try { return localStorage; } catch { return null; } })());
let qKept = true;        // false when the browser could not keep the choice
let lineHasIma = null;   // the last live line had ima= (null: none heard since the page opened)
function hasIma() {
  if (lineHasIma !== null) return lineHasIma;
  const recs = Object.values(store.records);
  if (!recs.length) return null;
  const newest = recs.reduce((a, r) => (r.minute > a.minute ? r : a));
  return newest.ima !== null && newest.ima !== undefined;
}
const quantity = () => P.resolveQuantity(qSetting.get(), hasIma());
/** The configuration for entries and the CSV, with the quantity in force now. */
const fcfg = () => ({ ...cfg, quantity: quantity() });
let shownQ = null;       // the quantity the labels on the page are for

function saveStore() {
  const recs = Object.entries(store.records);
  if (recs.length > MAX_RECORDS) {
    // Drop the oldest minutes that are already on ThingSpeak (never the others),
    // and stop asking the board for them.
    const sent = recs.filter(([, r]) => r.fwd).sort((a, b) => a[1].minute - b[1].minute);
    for (const [k, r] of sent.slice(0, recs.length - MAX_RECORDS)) {
      delete store.records[k];
      const b = store.boots[r.boot];
      if (b && r.seq >= b.first) b.first = r.seq + 1;
    }
  }
  if (!save(K_STORE, store)) setWarn('#live-warn', 'This browser could not keep the minutes (storage full or blocked): download the CSV before closing the page.');
}
let saveTimer = null, renderTimer = null;
function scheduleSave() { if (!saveTimer) saveTimer = setTimeout(() => { saveTimer = null; saveStore(); }, 3000); }
function scheduleRender() { if (!renderTimer) renderTimer = setTimeout(() => { renderTimer = null; renderMinutes(); }, 500); }
const saveCfg = () => save(K_CFG, { level: cfg.level, sign: cfg.sign, darkMw: cfg.darkMw, darkMa: cfg.darkMa, channel: cfg.channel, forward: cfg.forward, auto: cfg.auto });

// ------------------------------------------------------------------- link
// One transport: real Web Bluetooth, or the simulated board with ?demo=1.
let link = null;          // { send(text), close() }
let lastDevice = null;    // the tracker chosen in the browser's picker
let userClosed = false;
let connBoot = null;      // boot id of the board we are connected to
let lastM = 0, lastSince = 0, badLines = 0;
const seenBoots = new Set(); // boots heard since this page was opened
let wanted = null;           // { run, panel } the board should have (last set here or first heard)
const asm = new P.LineAssembler();
const live = [];          // { t, trk, fix, use } for the chart, last 10 min (trk, fix in the quantity shown)
const logLines = [];

function setStatus(text, on) {
  const el = $('#status');
  el.textContent = text;
  el.className = `pill ${on ? 'on' : 'off'}`;
  $('#connect').disabled = on;
  $('#disconnect').disabled = !on;
}
function setWarn(sel, text) { $(sel).textContent = text; }

async function connect() {
  userClosed = false;
  if (DEMO) { link = demoBoard(onText, onClosed); onOpened(); return; }
  if (!navigator.bluetooth) {
    setWarn('#unsupported', 'This browser has no Web Bluetooth. Use Chrome or Edge on Android, Mac or Windows, or Bluefy on an iPhone. You can still read the minutes kept here.');
    return;
  }
  try {
    const device = await navigator.bluetooth.requestDevice({ filters: [{ namePrefix: P.NAME_PREFIX }], optionalServices: [P.NUS.service] });
    lastDevice = device;
    device.addEventListener('gattserverdisconnected', onClosed);
    await openGatt(device);
  } catch (e) {
    setStatus(e.name === 'NotFoundError' ? 'No tracker chosen' : `Could not connect: ${e.message}`, false);
  }
}

const within = (ms, p) => Promise.race([p, new Promise((_, no) => setTimeout(() => no(new Error('timed out')), ms))]);

async function openGatt(device) {
  setStatus('Connecting…', false);
  const server = await within(15000, device.gatt.connect());
  const svc = await server.getPrimaryService(P.NUS.service);
  const tx = await svc.getCharacteristic(P.NUS.tx);
  const rx = await svc.getCharacteristic(P.NUS.rx);
  const dec = new TextDecoder();
  tx.addEventListener('characteristicvaluechanged', (ev) => onText(dec.decode(ev.target.value)));
  await tx.startNotifications();
  let chain = Promise.resolve(); // GATT writes one at a time
  const enc = new TextEncoder();
  link = {
    device,
    send: (text) => (chain = chain.then(() => (rx.writeValueWithResponse ? rx.writeValueWithResponse(enc.encode(text)) : rx.writeValue(enc.encode(text)))).catch(() => {})),
    close: () => device.gatt.disconnect(),
  };
  onOpened();
}

function onOpened() {
  asm.reset();
  connBoot = null;
  setStatus(DEMO ? 'Connected (demo board)' : `Connected to ${link.device?.name || 'the tracker'}`, true);
  link.send('status');
}

let retryTimer = null;
function onClosed() {
  link = null;
  connBoot = null;
  setStatus('Not connected', false);
  if (!userClosed && cfg.auto && lastDevice && !DEMO) {
    setStatus('Connection lost: trying again every 5 s…', false);
    clearTimeout(retryTimer);
    retryTimer = setTimeout(async () => {
      try { await openGatt(lastDevice); } catch { onClosed(); }
    }, 5000);
  }
}

function disconnect() {
  userClosed = true;
  clearTimeout(retryTimer);
  if (link) link.close();
}

const send = (text) => { if (link) link.send(text); };

// ------------------------------------------------------------------ lines
function onText(text) {
  for (const line of asm.push(text)) onLine(line);
}

function onLine(line) {
  logLines.push(line);
  if (logLines.length > 60) logLines.shift();
  const p = P.parseLine(line);
  if (!p) return;
  const now = Date.now() / 1000;
  if (p.type === 'bad') { badLines++; return; }
  if (p.type === 'H') {
    connBoot = p.f.boot;
    const restarted = seenBoots.size > 0 && !seenBoots.has(connBoot);
    seenBoots.add(connBoot);
    if (!wanted) wanted = { run: Number(p.f.run), panel: p.f.p };
    const boardMode = modeCommand(p.f); // null for a two-panel (ble2) board
    if (boardMode && !wanted.mode) wanted.mode = boardMode;
    if (restarted) {
      const at = new Date().toLocaleTimeString('en-GB');
      setWarn('#restart-warn', `The board restarted (new power-on) before ${at}: the minutes around the restart are lost.`
        + (Number(p.f.run) !== wanted.run || p.f.p !== wanted.panel ? ` Run ${wanted.run} and panel ${wanted.panel} were sent to it again.` : ''));
      if (Number(p.f.run) !== wanted.run) send(`run ${wanted.run}`);
      if (p.f.p !== wanted.panel) send(`panel ${wanted.panel}`);
      if (boardMode && wanted.mode && boardMode !== wanted.mode) send(wanted.mode); // a restart puts the board back in mode track
    }
    const b = P.noteBoot(store, connBoot, Number(p.f.up), now);
    b.keep = Number(p.f.keep) || b.keep;
    b.newest = Math.max(b.newest, Number(p.f.rec) || 0);
    const missing = ['trk', 'fix', 'ard', 'mot', 'sen'].filter((k) => p.f[k] === 'missing');
    setWarn('#live-warn', missing.length ? `Power sensor not answering: ${missing.join(', ')} (check the wiring and the address in power_monitor.h).` : '');
    $('#run-now').textContent = `Now: run ${p.f.run}, panel ${p.f.p}.`;
    markPanel(p.f.p);
    markMode(p.f);
    scheduleSave();
  } else if (p.type === 'L') {
    const had = lineHasIma;
    lineHasIma = 'ima' in p.f;
    if (had !== lineHasIma || quantity() !== shownQ) applyQuantity(); // first line of a board with (or without) ima=
    onLive(p.f, now);
    if (connBoot) {
      const b = store.boots[connBoot];
      b.newest = Math.max(b.newest, Number(p.f.rec) || 0);
    }
  } else if (p.type === 'M') {
    // Only after this connection's status line (it sets the clock offset);
    // a minute missed here stays on the board and is fetched with "since".
    const rec = P.recordFromFields(p.f);
    if (!rec || rec.boot !== connBoot) return;
    if (DEMO) rec.sim = true;
    lastM = now;
    if (P.addRecord(store, rec)) { scheduleSave(); scheduleRender(); }
  }
  syncMissing(now);
}

// Ask the board for minutes it has and this page does not (one request at a
// time: the board resends about ten a second).
function syncMissing(now) {
  if (!link || !connBoot || !store.boots[connBoot]?.keep) return;
  if (now - lastSince < 15 || now - lastM < 3) return;
  const s = P.firstMissing(store, connBoot);
  if (s !== null) { lastSince = now; send(`since ${s - 1}`); }
}

// ------------------------------------------------------------------- live
const fmt = (x, dp = 1) => (x === null || x === undefined || !Number.isFinite(x) ? '–' : x.toFixed(dp));
function onLive(f, now) {
  const n = (k) => (k in f ? Number(f[k]) : null);
  const cur = quantity() === 'current';
  const ima = n('ima'), use = n('use');
  // Current mode: the panel current, under "tracked" in mode T and "fixed" in mode F.
  const trk = cur ? (f.m === 'T' ? ima : null) : n('trk');
  const fix = cur ? (f.m === 'F' ? ima : null) : n('fix');
  const backwards = ['trk', 'fix', 'ard', 'mot', 'sen'].filter((k) => n(k) !== null && n(k) < P.NEGATIVE_MW);
  const imaBack = cur && ima !== null && ima < P.NEGATIVE_MA;
  if (imaBack) backwards.push('ima');
  setWarn('#neg-warn', backwards.length ? `Negative ${imaBack ? 'reading' : 'power'} on ${backwards.join(', ')}: that INA219 is probably wired backwards (swap IN+ and IN−). Until it is fixed its minutes count as unknown, not as zero.` : '');
  setWarn('#quantity-warn', !cur ? '' : !('ima' in f) ? 'This board\'s lines have no ima= (panel current): fields 1 and 2 are left empty in current mode. Choose "power (mW)" for this firmware.'
    : f.m !== 'T' && f.m !== 'F' ? 'This board\'s lines have no mode (m=T or m=F): the panel current cannot be put under tracking or fixed, so fields 1 and 2 are left empty. Choose "power (mW)" for this firmware.' : '');
  $('#v-trk').textContent = fmt(trk);
  $('#v-fix').textContent = fmt(fix);
  $('#v-use').textContent = fmt(use);
  $('#u-use').textContent = `mW (Arduino ${fmt(n('ard'))} + motor ${fmt(n('mot'))}${'sen' in f ? ` + sensing ${fmt(n('sen'), 2)}` : ''})`;
  $('#v-ang').textContent = `${f.sun ?? '–'}${'srv' in f ? ` / ${f.srv}` : ''}`;
  $('#v-volts').textContent = fmt(n('V'), 3);
  $('#u-up').textContent = `V · board up ${fmtUp(n('up'))}${cur ? (n('trk') ?? n('fix')) !== null ? ` · panel power ${fmt(n('trk') ?? n('fix'))} mW` : '' : 'ima' in f ? ` · panel ${fmt(n('ima'))} mA` : ''}`;
  const inRun = connBoot ? Object.values(store.records).filter((r) => r.boot === connBoot && r.run === Number(f.run)).length : 0;
  $('#run-now').textContent = `Now: run ${f.run}, panel ${f.p}${Number(f.run) ? `; ${inRun} minute${inRun === 1 ? '' : 's'} logged in this run` : ''}.`;
  markPanel(f.p);
  if ('m' in f) markMode(f);
  live.push({ t: now, trk, fix, use });
  while (live.length && live[0].t < now - 600) live.shift();
  const minute = live.filter((x) => x.t >= now - 60);
  const avg = (k) => { const v = minute.map((x) => x[k]).filter((x) => x !== null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
  const aT = avg('trk'), aF = avg('fix'), aU = avg('use');
  if (cur) {
    // Current gain = mean I tracked / mean I fixed - 1, over the ten minutes kept here (one panel:
    // the two modes come one after the other). No net gain: a current is not an energy.
    const mean = (k) => { const v = live.map((x) => x[k]).filter((x) => x !== null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
    const iT = mean('trk'), iF = mean('fix');
    $('#v-net').textContent = iF > 0 && iT !== null ? fmt(100 * (iT / iF - 1)) : '–';
  } else {
    $('#v-net').textContent = aF > 0 && aT !== null && aU !== null ? fmt((100 * (aT - aF - aU)) / aF) : '–';
  }
  drawChart();
}
const fmtUp = (s) => (s === null ? '–' : s < 3600 ? `${Math.floor(s / 60)} min` : `${(s / 3600).toFixed(1)} h`);

function markPanel(p) {
  $('#panel-a').setAttribute('aria-pressed', String(p === 'A'));
  $('#panel-b').setAttribute('aria-pressed', String(p === 'B'));
  $('#panel-a').classList.toggle('primary', p === 'A');
  $('#panel-b').classList.toggle('primary', p === 'B');
}

// Single panel (fw=ble3): the mode the board is in, as the command that sets it.
function modeCommand(f) {
  if (f.m === 'T') return 'mode track';
  if (f.m === 'F') return 'deg' in f ? `mode fixed ${f.deg}` : 'mode fixed';
  return null;
}
function markMode(f) {
  const known = f.m === 'T' || f.m === 'F';
  $('#mode-track').setAttribute('aria-pressed', String(f.m === 'T'));
  $('#mode-fixed').setAttribute('aria-pressed', String(f.m === 'F'));
  $('#mode-track').classList.toggle('primary', f.m === 'T');
  $('#mode-fixed').classList.toggle('primary', f.m === 'F');
  const word = P.QUANTITIES[quantity()].word;
  if (known) $('#mode-now').textContent = f.m === 'T' ? `Mode: tracking (the panel ${word} is in "Tracked panel").`
    : `Mode: fixed${'deg' in f ? ` at servo value ${f.deg}` : ''} (the panel ${word} is in "Fixed panel").`;
}

// Labels and units for the quantity in force (tiles, chart, minutes table, setting).
function applyQuantity() {
  const q = quantity();
  const { unit, word } = P.QUANTITIES[q];
  const cur = q === 'current';
  if (shownQ !== null && shownQ !== q) { // the buffer holds the other unit
    live.length = 0;
    for (const id of ['#v-trk', '#v-fix', '#v-net']) $(id).textContent = '–';
  }
  shownQ = q;
  $('#quantity').value = q;
  $('#k-trk').textContent = `Tracked panel ${word}`;
  $('#k-fix').textContent = `Fixed panel ${word}`;
  $('#u-trk').textContent = cur ? 'mA (panel current while tracking)' : unit;
  $('#u-fix').textContent = cur ? 'mA (panel current while fixed)' : unit;
  $('#k-net').textContent = cur ? 'Current gain, last 10 min' : 'Net gain this minute';
  $('#u-net').textContent = cur ? '% = mean I tracked ÷ mean I fixed − 1. Net (energy) gain: not applicable in current mode' : '% over the fixed panel';
  $('#l-use').hidden = cur; // own use is in mW: not on a mA axis (it stays in its tile)
  $('#chart').setAttribute('aria-label', cur
    ? 'Panel current in mA over the last ten minutes: while tracking and while fixed'
    : 'Power over the last ten minutes: tracked panel, fixed panel and the tracker\'s own use');
  $('#th-trk').textContent = `Tracked ${unit}`;
  $('#th-fix').textContent = `Fixed ${unit}`;
  $('#th-net').textContent = cur ? 'Net % (n/a: current)' : 'Net %';
  const chosen = qSetting.get();
  $('#quantity-now').textContent = (cur
    ? `Fields 1 and 2 carry the panel current in mA (field 1 while tracking, field 2 while fixed); field 3 is the own use in mW. ThingSpeak field names: "${P.QUANTITIES.current.field1}", "${P.QUANTITIES.current.field2}".`
    : `Fields 1 and 2 carry the panel power in mW (as before 5 Dec); field 3 is the own use in mW. ThingSpeak field names: "${P.QUANTITIES.power.field1}", "${P.QUANTITIES.power.field2}".`)
    + (chosen ? (qKept ? '' : ' This browser could not keep the choice: it lasts until the page is closed.')
      : hasIma() === null ? ' Not chosen yet: current, unless the board\'s lines turn out to have no ima=.'
        : ` Not chosen by hand: ${cur ? 'the board\'s lines carry ima=' : 'the board\'s lines have no ima='}.`);
  if (!cur) setWarn('#quantity-warn', '');
  renderMinutes();
  drawChart();
}

function drawChart() {
  const c = $('#chart');
  const dpr = window.devicePixelRatio || 1;
  const w = c.clientWidth, h = c.clientHeight;
  if (!w || !h) return;
  c.width = w * dpr; c.height = h * dpr;
  const g = c.getContext('2d');
  g.scale(dpr, dpr);
  const css = getComputedStyle(document.documentElement);
  const col = (v) => css.getPropertyValue(v).trim();
  const now = Date.now() / 1000;
  const cur = quantity() === 'current'; // mA: the panel current only (own use is in mW)
  const vals = live.flatMap((x) => (cur ? [x.trk, x.fix] : [x.trk, x.fix, x.use])).filter((x) => x !== null);
  const top = Math.max(10, ...vals) * 1.1;
  const L = 44, B = 18;
  g.strokeStyle = col('--grid'); g.fillStyle = col('--muted'); g.font = '11px system-ui'; g.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = (h - B) * (1 - i / 4);
    g.beginPath(); g.moveTo(L, y); g.lineTo(w, y); g.stroke();
    g.fillText(`${Math.round((top * i) / 4)}`, 2, Math.max(10, y));
  }
  g.fillText(cur ? 'mA (panel current) · last 10 min' : 'mW · last 10 min', L + 4, h - 4);
  const series = [['trk', '--s-trk', []], ['fix', '--s-fix', [6, 4]], ['use', '--s-use', [2, 3]]].slice(0, cur ? 2 : 3);
  for (const [k, v, dash] of series) {
    g.strokeStyle = col(v); g.lineWidth = 2; g.setLineDash(dash); g.beginPath();
    let pen = false;
    for (const x of live) {
      if (x[k] === null) { pen = false; continue; }
      const px = L + ((w - L) * (x.t - (now - 600))) / 600, py = (h - B) * (1 - x[k] / top);
      if (pen) g.lineTo(px, py); else g.moveTo(px, py);
      pen = true;
    }
    g.stroke();
  }
  g.setLineDash([]);
}

// ---------------------------------------------------------------- minutes
function renderMinutes() {
  const recs = Object.values(store.records);
  const fwd = recs.filter((r) => r.fwd).length;
  const runs = [...new Set(recs.map((r) => r.run))].sort((a, b) => a - b);
  $('#counts').textContent = recs.length
    ? `${recs.length} minutes kept on this device (${fwd} on ThingSpeak, ${recs.length - fwd} not yet); runs ${runs.join(', ')}.${badLines ? ` ${badLines} damaged lines ignored.` : ''}${DEMO ? ' Demo: simulated, never forwarded.' : ''}`
    : 'No minutes yet.';
  const cur = quantity() === 'current';
  const newest = recs.sort((a, b) => b.minute - a.minute).slice(0, 15);
  $('#rows').replaceChildren(...newest.map((r) => {
    const tr = document.createElement('tr');
    const net = r.fix > 0 && r.trk !== null && r.use !== null ? (100 * (r.trk - r.fix - r.use)) / r.fix : null;
    const i = cur ? P.panelValues(r, { ...cfg, quantity: 'current' }) : null; // mA; no energy net gain from currents
    const cells = [P.createdAt(r.minute).slice(0, 16), `${r.run}${r.mode ? ` ${r.mode}` : ''}`, fmt(cur ? i.trk : r.trk), fmt(cur ? i.fix : r.fix), fmt(r.use), cur ? 'n/a' : fmt(net), r.sun ?? '–', r.n ?? '–', r.fwd ? 'yes' : 'not yet'];
    for (const v of cells) { const td = document.createElement('td'); td.textContent = String(v); tr.append(td); }
    return tr;
  }));
}

function downloadCsv() {
  const recs = Object.values(store.records);
  if (!recs.length) return;
  const days = recs.map((r) => P.isoUtc(r.minute).slice(0, 10).replace(/-/g, '')).sort();
  const name = `G8_${DEMO ? 'demo' : 'ble'}_${days[0]}-${days[days.length - 1]}.csv`;
  const url = URL.createObjectURL(new Blob([P.toCsv(recs, fcfg())], { type: 'text/csv;charset=utf-8' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

let clearArmed = 0;
function clearMinutes() {
  const btn = $('#clear');
  if (Date.now() - clearArmed > 5000) {
    clearArmed = Date.now();
    btn.textContent = 'Press again to clear (download the CSV first)';
    setTimeout(() => { btn.textContent = 'Clear the minutes kept on this device'; }, 5000);
    return;
  }
  clearArmed = 0;
  store = P.emptyStore();
  drop(K_STORE);
  channelChecked = 0; // re-read the channel's newest entry: nothing already there is sent again
  btn.textContent = 'Clear the minutes kept on this device';
  renderMinutes();
  if (link) send('status');
}

// ------------------------------------------------------------- ThingSpeak
let fwdBusy = false, fwdFailures = 0, nextFwd = 0, channelChecked = 0;
const fwdStatus = (t) => { $('#fwd-status').textContent = t; };

async function forwardTick() {
  if (!cfg.forward || DEMO || fwdBusy || Date.now() < nextFwd) return;
  if (!writeKey) { fwdStatus('Type the channel write key first.'); return; }
  fwdBusy = true;
  try {
    if (channelChecked !== cfg.channel) {
      // Never send a minute older than the channel's newest entry.
      const r = await fetch(`https://api.thingspeak.com/channels/${cfg.channel}/feeds/last.json`);
      const j = r.ok ? await r.json().catch(() => null) : null;
      if (j && j.created_at) store.lastSentMinute = Math.max(store.lastSentMinute, Date.parse(j.created_at) / 1000);
      channelChecked = cfg.channel;
    }
    const { batch, cursor } = P.planForward(store, 960);
    if (!batch.length) { fwdStatus(fwdFailures ? '' : 'Up to date.'); return; }
    const sentAs = fcfg(); // one quantity for the whole request, noted on each minute once accepted
    const res = await fetch(`https://api.thingspeak.com/channels/${cfg.channel}/bulk_update.json`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: P.bulkBody(writeKey, batch, sentAs),
    });
    const text = await res.text();
    if (P.bulkOk(res.status, text)) {
      P.markSent(store, batch, cursor, sentAs);
      saveStore();
      fwdFailures = 0;
      nextFwd = Date.now() + 20000;
      fwdStatus(`Sent ${batch.length} minute${batch.length > 1 ? 's' : ''} at ${new Date().toLocaleTimeString('en-GB')}${sentAs.quantity === 'current' ? ' (fields 1–2: panel current, mA)' : ''}.`);
      renderMinutes();
    } else if (res.status === 401 || res.status === 403 || res.status === 404) {
      cfg.forward = false; saveCfg(); $('#forward').checked = false;
      fwdStatus(`ThingSpeak refused (HTTP ${res.status}): check the channel and the write key. Forwarding is off; nothing was lost.`);
    } else {
      throw new Error(`HTTP ${res.status}`);
    }
  } catch (e) {
    channelChecked = 0; // the request may have reached ThingSpeak: re-read its newest entry first
    fwdFailures++;
    const wait = Math.min(600, 20 * 2 ** Math.min(fwdFailures, 5));
    nextFwd = Date.now() + wait * 1000;
    fwdStatus(`Upload failed (${e.message}); trying again in ${wait} s. The minutes stay here.`);
  } finally {
    fwdBusy = false;
  }
}

// ------------------------------------------------------------- demo board
// A simulated board for ?demo=1: same lines as the firmware, 30 minutes of
// history, answers run/panel/since/status. Marked simulated; never forwarded.
function demoBoard(deliver, closed) {
  const boot = 'DE30DE30';
  let up = 1800, run = 0, panel = 'A', seq = 0, timer = null;
  const recs = [];
  const sum = (b) => `${b}*${P.xorChecksum(b).toString(16).toUpperCase().padStart(2, '0')}`;
  const pw = (t) => {
    const sun = 90 + 40 * Math.sin(t / 900);
    const trk = 520 + 60 * Math.sin(t / 300), fix = trk * (0.78 + 0.05 * Math.cos(t / 700));
    return { trk, fix, ard: 230 + 5 * Math.sin(t / 50), mot: 40 + 60 * Math.max(0, Math.sin(t / 20)), sun: Math.round(sun) };
  };
  const mline = (r) => sum(`M boot=${boot} seq=${r.seq} up=${r.up.toFixed(1)} n=618 trk=${r.trk.toFixed(1)} fix=${r.fix.toFixed(1)} ard=${r.ard.toFixed(1)} mot=${r.mot.toFixed(1)} use=${(r.ard + r.mot).toFixed(1)} V=5.012 sun=${r.sun} run=${r.run} p=${r.panel}`);
  const make = (start) => { const v = pw(start + 30); const r = { seq: ++seq, up: start, run, panel, ...v }; recs.push(r); return r; };
  for (let s = 0; s < 1800; s += 60) make(s);
  let minuteStart = 1800;
  const out = (t) => setTimeout(() => deliver(`${sum(t)}\n`), 30);
  const status = () => out(`H fw=ble2 boot=${boot} up=${up.toFixed(1)} rec=${seq} keep=1440 run=${run} p=${panel} trk=ok fix=ok ard=ok mot=ok`);
  timer = setInterval(() => {
    up += 1;
    const v = pw(up);
    out(`L up=${up.toFixed(1)} trk=${v.trk.toFixed(1)} fix=${v.fix.toFixed(1)} ard=${v.ard.toFixed(1)} mot=${v.mot.toFixed(1)} use=${(v.ard + v.mot).toFixed(1)} V=5.012 sun=${v.sun} run=${run} p=${panel} rec=${seq}`);
    if (up - minuteStart >= 60) { const r = make(minuteStart); setTimeout(() => deliver(`${mline(r)}\n`), 30); minuteStart += 60; }
  }, 1000);
  return {
    device: { name: 'G8-SolarTracker (demo)' },
    send(cmd) {
      const c = cmd.trim().toLowerCase();
      let m;
      if ((m = c.match(/^run (\d{1,3})$/))) { run = Number(m[1]); minuteStart = up; }
      else if (c === 'panel a' || c === 'panel b') { panel = c.slice(-1).toUpperCase(); minuteStart = up; }
      else if ((m = c.match(/^since (\d+)$/))) recs.filter((r) => r.seq > Number(m[1])).forEach((r, i) => setTimeout(() => deliver(`${mline(r)}\n`), 40 + i * 25));
      status();
    },
    close() { clearInterval(timer); setTimeout(closed, 10); },
  };
}

// ------------------------------------------------------------------- wire up
function bindSettings() {
  $('#auto').checked = cfg.auto;
  $('#level').value = cfg.level;
  $('#sign').value = String(cfg.sign);
  $('#dark').value = cfg.darkMw;
  $('#channel').value = cfg.channel;
  $('#forward').checked = cfg.forward && !DEMO;
  $('#forward').disabled = DEMO;
  $('#key').value = writeKey;
  $('#remember').checked = !!load(K_KEY);
  const num = (sel, k, int) => $(sel).addEventListener('change', (e) => {
    const v = Number(e.target.value);
    if (Number.isFinite(v)) { cfg[k] = int ? Math.round(v) : v; saveCfg(); renderMinutes(); }
  });
  num('#level', 'level', true);
  num('#dark', 'darkMw', false);
  $('#dark-ma').value = cfg.darkMa;
  num('#dark-ma', 'darkMa', false);
  $('#quantity').addEventListener('change', (e) => { qKept = qSetting.set(e.target.value); applyQuantity(); });
  num('#channel', 'channel', true);
  $('#sign').addEventListener('change', (e) => { cfg.sign = Number(e.target.value); saveCfg(); });
  $('#auto').addEventListener('change', (e) => { cfg.auto = e.target.checked; saveCfg(); });
  $('#forward').addEventListener('change', (e) => { cfg.forward = e.target.checked; saveCfg(); nextFwd = 0; fwdFailures = 0; fwdStatus(''); });
  $('#key').addEventListener('input', (e) => {
    writeKey = e.target.value.trim();
    if ($('#remember').checked) save(K_KEY, writeKey);
  });
  $('#remember').addEventListener('change', (e) => { if (e.target.checked) save(K_KEY, writeKey); else drop(K_KEY); });
}

$('#connect').addEventListener('click', connect);
$('#disconnect').addEventListener('click', disconnect);
const setRun = (v) => { wanted = { ...(wanted || { panel: 'A' }), run: v }; send(`run ${v}`); };
const setPanel = (p) => { wanted = { ...(wanted || { run: 0 }), panel: p }; send(`panel ${p}`); };
$('#run-set').addEventListener('click', () => {
  const v = Math.round(Number($('#run-id').value));
  if (v >= 0 && v <= 999) setRun(v);
});
$('#run-end').addEventListener('click', () => setRun(0));
$('#panel-a').addEventListener('click', () => setPanel('A'));
$('#panel-b').addEventListener('click', () => setPanel('B'));
const setMode = (command) => { wanted = { ...(wanted || { run: 0, panel: 'A' }), mode: command }; send(command); };
$('#mode-track').addEventListener('click', () => setMode('mode track'));
$('#mode-fixed').addEventListener('click', () => {
  const v = Math.round(Number($('#mode-deg').value));
  if ($('#mode-deg').value !== '' && v >= 0 && v <= 180) setMode(`mode fixed ${v}`);
});
$('#csv').addEventListener('click', downloadCsv);
$('#clear').addEventListener('click', clearMinutes);
window.addEventListener('resize', drawChart);
window.addEventListener('pagehide', () => saveStore());
bindSettings();
applyQuantity(); // also draws the minutes table
if (DEMO) $('#board').insertAdjacentHTML('beforeend', ' <strong>Demo mode: a simulated board, nothing is sent to ThingSpeak.</strong>');
if (!DEMO && !navigator.bluetooth) setWarn('#unsupported', 'This browser has no Web Bluetooth. Use Chrome or Edge on Android, Mac or Windows, or Bluefy on an iPhone. You can still read and download the minutes kept here.');
setInterval(() => { forwardTick(); $('#log').textContent = logLines.join('\n'); }, 2000);
