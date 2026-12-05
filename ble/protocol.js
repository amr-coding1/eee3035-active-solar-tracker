/**
 * Bluetooth link to the tracker: the pure part (no browser APIs), so it is
 * tested with Node (tests/). EEE3035 Group 8, data link (AM), 1 Dec 2026.
 *
 * The board (firmware/ble_transmission: Transmission, through BleUart) sends
 * text lines over a Nordic UART service:
 *   H fw=ble2 boot=3F2A91C0 up=188.6 rec=3 keep=1440 run=0 p=A trk=ok ...*47   status
 *   L up=189.2 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 run=0 p=A rec=3*26
 *   M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=.. fix=.. ard=.. mot=.. use=.. V=.. sun=97 run=0 p=A*30
 * Powers in mW; up = board uptime in s (for M: when the minute started);
 * *30 = XOR of every character before the '*' (a line that lost a piece on
 * the way fails it and is dropped). Here they become channel-1
 * entries of the data contract v1.5 (docs/CONTRACT.md), so the dashboard,
 * the nightly MATLAB job and analysis/py/report_results.py work unchanged.
 *
 * 3 Dec 2026, single panel (fw=ble3, firmware/ble_transmission/lab_3dec): one
 * panel and two modes. Lines carry m=T (tracking) or m=F (fixed); the panel's
 * power is under trk in mode T and under fix in mode F, and the other key is
 * absent (null here, never 0). sen = the sensing circuit; use = ard + mot + sen;
 * ima = the panel's mean current in mA.
 *   M boot=.. seq=3 up=130.0 n=619 fix=647.8 ima=161.9 ard=300.0 mot=66.2 sen=0.75 use=366.9 V=5.000 sun=124 srv=90 mov=1 m=F run=104 p=A*..
 * Lines without m (fw=ble2, two panels) are read as before.
 *
 * 5 Dec 2026, panel quantity (cfg.quantity, see CHANGES_CURRENT_MODE.md):
 *   'power' (the default here, exactly as before): field1 = trk, field2 = fix, in mW.
 *   'current': field1 = ima in mode T, field2 = ima in mode F, in mA. The gain is
 *   taken from the panel current since 3 Dec, and since 4 Dec the panel INA219
 *   sits behind a x4 current mirror, so its bus voltage and power read about 0.
 * field3 (own use, mW) is the same in both.
 */

export const NUS = {
  service: '6e400001-b5a3-f393-e0a9-e50e24dcca9e',
  rx: '6e400002-b5a3-f393-e0a9-e50e24dcca9e', // page -> board (commands)
  tx: '6e400003-b5a3-f393-e0a9-e50e24dcca9e', // board -> page (lines)
};
export const NAME_PREFIX = 'G8-Solar';

/** Joins notification pieces into lines (the board splits lines to fit the link). */
export class LineAssembler {
  constructor() { this.buf = ''; }
  push(text) {
    this.buf += text;
    const out = [];
    let i;
    while ((i = this.buf.indexOf('\n')) >= 0) {
      out.push(this.buf.slice(0, i).replace(/\r$/, ''));
      this.buf = this.buf.slice(i + 1);
    }
    if (this.buf.length > 4096) this.buf = ''; // never grows without a newline
    return out;
  }
  reset() { this.buf = ''; }
}

export function xorChecksum(text) {
  let x = 0;
  for (let i = 0; i < text.length; i++) x ^= text.charCodeAt(i) & 0xff;
  return x;
}

/**
 * One line -> { type: 'H'|'L'|'M', f: {key: text} }; { type: 'bad', line }
 * when the checksum fails (or a status line has no valid uptime); null for
 * anything that is not a board line.
 */
export function parseLine(line) {
  if (typeof line !== 'string' || line.length < 3 || line[1] !== ' ' || !'HLM'.includes(line[0])) return null;
  const star = line.lastIndexOf('*');
  if (star < 0 || line.length !== star + 3 || !/^[0-9A-F]{2}$/i.test(line.slice(star + 1))) return { type: 'bad', line };
  const body = line.slice(0, star);
  if (xorChecksum(body) !== parseInt(line.slice(star + 1), 16)) return { type: 'bad', line };
  const f = {};
  for (const tok of body.slice(2).split(' ')) {
    const i = tok.indexOf('=');
    if (i > 0) f[tok.slice(0, i)] = tok.slice(i + 1);
  }
  if (line[0] === 'H' && !(f.boot && Number.isFinite(Number(f.up)))) return { type: 'bad', line };
  return { type: line[0], f };
}

const numOrNull = (f, k) => {
  if (!(k in f)) return null;
  const x = Number(f[k]);
  return Number.isFinite(x) ? x : null;
};

/** Fields of an M line -> a record (null if it has no boot or seq). */
export function recordFromFields(f) {
  const seq = numOrNull(f, 'seq');
  const up = numOrNull(f, 'up');
  if (!f.boot || seq === null || up === null) return null;
  return {
    boot: f.boot, seq, up, n: numOrNull(f, 'n'),
    trk: numOrNull(f, 'trk'), fix: numOrNull(f, 'fix'), ard: numOrNull(f, 'ard'), mot: numOrNull(f, 'mot'),
    use: numOrNull(f, 'use'), volts: numOrNull(f, 'V'),
    sun: numOrNull(f, 'sun'), servo: numOrNull(f, 'srv'), moved: f.mov === '1',
    run: numOrNull(f, 'run') ?? 0, panel: f.p === 'B' ? 'B' : 'A',
    sen: numOrNull(f, 'sen'), mode: f.m === 'T' || f.m === 'F' ? f.m : null, // single panel (ble3); null for ble2 lines
    ima: numOrNull(f, 'ima'), // the panel's mean current, mA (null when the line has none)
  };
}

/**
 * The board has no clock: its uptime is mapped to UTC with one offset per
 * boot (wall-clock seconds minus uptime, measured when the page first hears
 * that boot). A record covers [start, start + 60 s); it is filed under the
 * nearest whole UTC minute, so consecutive records land in consecutive minutes.
 */
export const minuteOf = (up, offsetS) => Math.round((offsetS + up) / 60) * 60;

const pad = (n) => String(n).padStart(2, '0');
/** unix s -> 'YYYY-MM-DD HH:MM:00 +0000' (contract created_at). */
export function createdAt(unixS) {
  const d = new Date(unixS * 1000);
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:00 +0000`;
}
export const isoUtc = (unixS) => new Date(unixS * 1000).toISOString().replace('.000Z', 'Z');

/** UK wall-clock text for the CSV (Europe/London; GMT in December). */
export function ukTime(unixS) {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/London', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(unixS * 1000)).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day} ${p.hour}:${p.minute}:${p.second}`;
}

export const DEFAULT_CFG = Object.freeze({ level: 83, sign: 1, darkMw: 5 });

/** A minute mean below this (mW) is a sensor wired backwards, not a small reading. */
export const NEGATIVE_MW = -5;
/** The same for the panel current (mA) in current mode. */
export const NEGATIVE_MA = -5;
/** Current mode: a minute is dark below this panel current (mA) unless cfg.darkMa says otherwise. */
export const DEFAULT_DARK_MA = 1;

// --------------------------------------------------------- panel quantity
/** What fields 1 and 2 carry: name, unit, the text written in the CSV, and the ThingSpeak field names. */
export const QUANTITIES = Object.freeze({
  power: Object.freeze({ id: 'power', word: 'power', unit: 'mW', csv: 'power_mW',
    field1: 'Panel power, tracking (mW)', field2: 'Panel power, fixed (mW)' }),
  current: Object.freeze({ id: 'current', word: 'current', unit: 'mA', csv: 'current_mA',
    field1: 'Panel current, tracking (mA)', field2: 'Panel current, fixed (mA)' }),
});
export const isQuantity = (x) => x === 'current' || x === 'power';
/** The quantity a configuration asks for ('power' unless it says 'current'). */
export const quantityOf = (cfg) => (cfg && cfg.quantity === 'current' ? 'current' : 'power');

/**
 * The quantity to use: the one chosen in the page if there is one; otherwise
 * current when the board's lines carry ima=, power when they do not (two-panel
 * and early single-panel firmware). hasIma: true / false / null (nothing heard yet).
 */
export function resolveQuantity(chosen, hasIma = null) {
  if (isQuantity(chosen)) return chosen;
  return hasIma === false ? 'power' : 'current';
}

/**
 * The chosen quantity, kept in the browser's storage when it allows it and in
 * memory otherwise (storage missing, blocked or full): the choice then lasts
 * until the page is closed. get() -> 'current' | 'power' | null (never chosen).
 */
export function quantitySetting(storage, storageKey = 'g8ble.quantity.v1') {
  let mem = null;
  return {
    get() {
      if (mem) return mem;
      try { const v = storage.getItem(storageKey); return isQuantity(v) ? v : null; } catch { return null; }
    },
    /** Returns true when the browser kept it, false when it is only in memory. */
    set(v) {
      if (!isQuantity(v)) return false;
      mem = v;
      try { storage.setItem(storageKey, v); return storage.getItem(storageKey) === v; } catch { return false; }
    },
  };
}

const r1 = (x) => Math.round(x * 10) / 10;
const r3 = (x) => Math.round(x * 1000) / 1000;

/**
 * The three powers that go to ThingSpeak, or null where unknown. A clearly
 * negative mean (a reversed sensor) is unknown rather than clamped to 0:
 * clamping a reversed servo branch would make the own use, and so the net
 * gain, look better than it is.
 */
export function powers(rec) {
  const ok = (x) => x !== null && x !== undefined && x > NEGATIVE_MW;
  return {
    trk: ok(rec.trk) ? Math.max(0, rec.trk) : null,
    fix: ok(rec.fix) ? Math.max(0, rec.fix) : null,
    use: ok(rec.use) && (rec.ard == null || ok(rec.ard)) && (rec.mot == null || ok(rec.mot)) && (rec.sen == null || ok(rec.sen)) ? Math.max(0, rec.use) : null,
  };
}

/**
 * What goes to ThingSpeak fields 1 to 3 for this record, or null where
 * unknown: { trk, fix, use, quantity, unit }. Power mode: powers(rec).
 * Current mode: the panel current (mA) under trk in mode T and under fix in
 * mode F; null when the line had no ima= (never the power instead: the channel
 * must not mix mA and mW) or no mode (a two-panel line has one current only).
 * use is the own use in mW in both.
 */
export function panelValues(rec, cfg = DEFAULT_CFG) {
  const p = powers(rec);
  if (quantityOf(cfg) !== 'current') return { ...p, quantity: 'power', unit: 'mW' };
  const i = rec.ima !== null && rec.ima !== undefined && rec.ima > NEGATIVE_MA ? Math.max(0, rec.ima) : null;
  return { trk: rec.mode === 'T' ? i : null, fix: rec.mode === 'F' ? i : null, use: p.use, quantity: 'current', unit: 'mA' };
}

/**
 * Gain of the tracked over the fixed panel from minute records, in percent,
 * in the configured quantity: mean of the tracked values / mean of the fixed
 * values - 1 (each mean over the minutes that have that value). In current
 * mode this is the current gain. It is not an energy (net) gain: currents are
 * not energies, and the own use (mW) cannot be taken off a current.
 */
export function meanGain(records, cfg = DEFAULT_CFG) {
  const mean = (k) => {
    const v = records.map((r) => panelValues(r, cfg)[k]).filter((x) => x !== null);
    return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
  };
  const trk = mean('trk'), fix = mean('fix');
  return { trk, fix, gain: trk !== null && fix > 0 ? 100 * (trk / fix - 1) : null, quantity: quantityOf(cfg) };
}

/** Contract state and fault code of a record (sections 3.1 and 4). */
export function stateAndFault(rec, cfg = DEFAULT_CFG) {
  const p = panelValues(rec, cfg);
  const light = Math.max(p.trk ?? 0, p.fix ?? 0);
  const dark = p.quantity === 'current' ? (cfg.darkMa ?? DEFAULT_DARK_MA) : cfg.darkMw;
  const state = light < dark ? 'IDL' : rec.moved ? 'MOV' : 'TRK';
  // Single panel (rec.mode set): only the key of the mode it was in is expected.
  const noPanel = rec.mode === 'T' ? (p.trk === null ? 1 : 0) : rec.mode === 'F' ? (p.fix === null ? 2 : 0)
    : p.trk === null ? 1 : p.fix === null ? 2 : 0;
  const fault = noPanel || (p.use === null ? 3 : rec.gapBefore ? 6 : 0);
  return { state, fault };
}

/**
 * Record (with .minute set) -> one entry of a ThingSpeak bulk update, as the
 * Wi-Fi firmware would have sent it: powers clamped at 0 (contract 3.1),
 * angles converted to 0 = level, east negative ((raw - level) x sign), the
 * sun angle left out while dark, unknown values left out (never 0).
 * The status also carries b=<boot> (readers ignore unknown keys, contract 4).
 * In current mode fields 1 and 2 are the panel current in mA (panelValues).
 */
export function toEntry(rec, cfg = DEFAULT_CFG) {
  const e = { created_at: createdAt(rec.minute) };
  const p = panelValues(rec, cfg);
  if (p.trk !== null) e.field1 = r1(p.trk);
  if (p.fix !== null) e.field2 = r1(p.fix);
  if (p.use !== null) e.field3 = r1(p.use);
  const { state, fault } = stateAndFault(rec, cfg);
  if (rec.servo !== null && rec.servo >= 0) e.field4 = r1((rec.servo - cfg.level) * cfg.sign);
  if (state !== 'IDL' && rec.sun !== null) e.field5 = r1((rec.sun - cfg.level) * cfg.sign);
  if (rec.volts !== null) e.field7 = r3(rec.volts);
  e.field8 = rec.seq;
  e.status = `${state};r=${rec.run};p=${rec.panel};e=${fault};b=${rec.boot}${rec.mode ? `;m=${rec.mode}` : ''}${rec.sim ? ';s=1' : ''}`;
  return e;
}

/** Dashboard raw-export columns (analysis/py/ast_metrics.py RAW_CSV_HEADER) + the board's extras. */
export const CSV_HEADER = [
  'created_at_utc', 'time_uk', 'entry_id', 'seq', 'p_trk_mw', 'p_fix_mw', 'p_use_mw', 'ang_panel_deg',
  'ang_sun_deg', 'temp_c', 'v_supply_v', 'state', 'run', 'panel', 'fault', 'sim', 'status',
  'boot', 'uptime_s', 'n_readings', 'p_ard_mw', 'p_mot_mw', 'sun_raw', 'servo_raw', 'forwarded',
  'p_sen_mw', 'mode', 'moved', 'i_panel_ma', // 3 Dec, single panel: added at the end so the earlier columns keep their places
  'ts_panel_quantity', // 5 Dec: what ThingSpeak fields 1-2 carry for this minute: power_mW or current_mA
];
const cell = (x) => (x === null || x === undefined ? '' : String(x));
/**
 * The quantity of a record's ThingSpeak entry: the one it was sent with if it
 * has been forwarded (minutes sent before 5 Dec carry none: they went as
 * power), otherwise the one the configuration would send it with now.
 */
export const recordQuantity = (rec, cfg = DEFAULT_CFG) => (rec.fwd ? (rec.fq === 'current' ? 'current' : 'power') : quantityOf(cfg));
/**
 * One CSV row. The raw columns do not depend on the quantity: p_trk_mw and
 * p_fix_mw are always the panel power and i_panel_ma the panel current.
 * state, fault and status are those of the ThingSpeak entry.
 */
export function csvRow(rec, cfg = DEFAULT_CFG) {
  const q = recordQuantity(rec, cfg);
  const as = { ...cfg, quantity: q };
  const e = toEntry(rec, as);
  const p = powers(rec);
  const { state, fault } = stateAndFault(rec, as);
  return [
    isoUtc(rec.minute), ukTime(rec.minute), '', rec.seq, cell(p.trk === null ? null : r1(p.trk)), cell(p.fix === null ? null : r1(p.fix)), cell(e.field3), cell(e.field4),
    cell(e.field5), '', cell(e.field7), state, rec.run, rec.panel, fault, rec.sim ? 1 : 0, e.status,
    rec.boot, rec.up, cell(rec.n), cell(rec.ard), cell(rec.mot), cell(rec.sun), cell(rec.servo), rec.fwd ? 1 : 0,
    cell(rec.sen), cell(rec.mode), rec.moved ? 1 : 0, cell(rec.ima), QUANTITIES[q].csv,
  ].join(',');
}
export function toCsv(records, cfg = DEFAULT_CFG) {
  const rows = [...records].sort((a, b) => a.minute - b.minute || a.seq - b.seq).map((r) => csvRow(r, cfg));
  return `${CSV_HEADER.join(',')}\n${rows.join('\n')}${rows.length ? '\n' : ''}`;
}

/** Energy over records (contract 6.2: each entry counts 60 s; null counts 0). */
export function energiesWh(records) {
  const sum = (k) => records.reduce((s, r) => s + (powers(r)[k] ?? 0), 0) * 60 / 3600 / 1000;
  const eTrk = sum('trk'), eFix = sum('fix'), eUse = sum('use');
  return {
    eTrk, eFix, eUse,
    gross: eFix > 0 ? (100 * (eTrk - eFix)) / eFix : null,
    net: eFix > 0 ? (100 * (eTrk - eFix - eUse)) / eFix : null,
  };
}

// ------------------------------------------------------------------ store
/**
 * What the page keeps (in localStorage): every minute record, per boot what
 * the board told us, and how far forwarding to ThingSpeak has got.
 *   boots[b] = { offset, keep, newest, first, order }
 *     offset: UTC s minus uptime; keep: how many minutes the board keeps;
 *     newest: newest seq the board has made; first: lowest seq we want
 *   cursor = { boot, seq }: the next record to forward
 */
export function emptyStore() {
  return { v: 1, records: {}, boots: {}, bootOrder: [], cursor: null, lastSentMinute: 0 };
}
export const key = (boot, seq) => `${boot}:${seq}`;

/** Learns a boot (first time: sets its clock offset). nowS = page clock (s). */
export function noteBoot(store, boot, upS, nowS) {
  let b = store.boots[boot];
  if (!b) {
    b = store.boots[boot] = { offset: nowS - upS, keep: null, newest: 0, first: 1 };
    store.bootOrder.push(boot);
    if (!store.cursor) store.cursor = { boot, seq: 1 };
  }
  return b;
}

/**
 * Adds a record. Returns true if it is new. The boot must already be known
 * from a status line: a minute line's uptime is when that minute started,
 * which may be hours ago for a resent one, so it cannot set the clock offset.
 */
export function addRecord(store, rec) {
  const b = store.boots[rec.boot];
  if (!b) return false;
  const k = key(rec.boot, rec.seq);
  if (store.records[k]) return false;
  rec.minute = minuteOf(rec.up, b.offset);
  rec.fwd = false;
  store.records[k] = rec;
  if (rec.seq > b.newest) b.newest = rec.seq;
  return true;
}

/** Lowest seq the board still keeps for this boot. */
const oldestOnBoard = (b) => (b.keep ? Math.max(1, b.newest - b.keep + 1) : 1);

/**
 * The first minute that the board still has but the page does not, for the
 * boot the page is connected to (null if none): ask for it with
 * `since <seq - 1>`.
 */
export function firstMissing(store, boot) {
  const b = store.boots[boot];
  if (!b) return null;
  const lo = Math.max(b.first, oldestOnBoard(b));
  for (let s = lo; s <= b.newest; s++) if (!store.records[key(boot, s)]) return s;
  return null;
}

/**
 * Next batch to forward, oldest first, at most `max` entries. Walks the
 * cursor through each boot in seq order: a missing minute the board still
 * has stops the walk (it will be fetched); one the board no longer has, or
 * one of an earlier boot (lost in the restart), is skipped and the next
 * record carries fault 6. Minutes not later than the last one sent are
 * skipped, so the channel's timestamps keep increasing.
 */
export function planForward(store, max = 960) {
  const batch = [];
  if (!store.cursor) return { batch, cursor: null };
  let { boot, seq } = store.cursor;
  let last = store.lastSentMinute;
  let gap = false;
  while (batch.length < max) {
    const b = store.boots[boot];
    if (!b) break;
    const rec = store.records[key(boot, seq)];
    const bi = store.bootOrder.indexOf(boot);
    const later = store.bootOrder[bi + 1];
    if (rec) {
      if (rec.minute > last) {
        rec.gapBefore = rec.gapBefore || gap;
        batch.push(rec);
        last = rec.minute;
      }
      gap = false;
      seq++;
      continue;
    }
    if (seq <= b.newest && (later !== undefined || seq < oldestOnBoard(b))) {
      gap = true; // lost for good (overwritten, or the board restarted): skip it
      seq++;
      continue;
    }
    if (seq <= b.newest) break; // the board still has it: wait for it
    if (later === undefined) break; // caught up with the live boot
    boot = later; // this boot is finished: on to the next one
    seq = store.boots[later].first;
  }
  return { batch, cursor: { boot, seq } };
}

/** After ThingSpeak accepted a batch (cfg: the one its body was made with). */
export function markSent(store, batch, cursor, cfg = DEFAULT_CFG) {
  for (const r of batch) { r.fwd = true; r.fq = quantityOf(cfg); }
  if (batch.length) store.lastSentMinute = Math.max(store.lastSentMinute, batch[batch.length - 1].minute);
  store.cursor = cursor;
}

/** Body of POST /channels/<id>/bulk_update.json. */
export function bulkBody(writeKey, batch, cfg = DEFAULT_CFG) {
  return JSON.stringify({ write_api_key: writeKey, updates: batch.map((r) => toEntry(r, cfg)) });
}

/** ThingSpeak bulk update accepted: HTTP 202 (or 200) and "success":true. */
export const bulkOk = (status, text) => (status === 202 || status === 200) && /"success"\s*:\s*true/.test(text);
