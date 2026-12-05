// Single-panel lines (fw=ble3, 3 Dec 2026): mode m=T/F, sen, trk or fix.
// The lines in firmware/ble_transmission/lab_3dec/host_test/e2e_lab_lines.txt
// were made by the real firmware code on the PC (host_test/test_lab.cpp).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import * as P from '../protocol.js';

const sum = (b) => `${b}*${P.xorChecksum(b).toString(16).toUpperCase().padStart(2, '0')}`;
const rec = (body) => P.recordFromFields(P.parseLine(sum(body)).f);
const TRACK = 'M boot=AB12CD34 seq=5 up=265.3 n=619 trk=660.0 ard=300.0 mot=79.1 sen=0.75 use=379.9 V=5.000 sun=124 srv=124 mov=1 m=T run=204 p=A';
const FIXED = 'M boot=AB12CD34 seq=4 up=190.0 n=619 fix=660.0 ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=124 srv=90 mov=0 m=F run=104 p=A';
const OLD = 'M boot=AB12CD34 seq=4 up=180.1 n=619 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 srv=97 mov=0 run=1 p=A';

test('a tracking minute: trk set, fix null (not 0), sen and mode kept', () => {
  const r = rec(TRACK);
  assert.equal(r.trk, 660);
  assert.equal(r.fix, null);
  assert.equal(r.sen, 0.75);
  assert.equal(r.mode, 'T');
  assert.equal(r.run, 204);
  assert.deepEqual(P.powers(r), { trk: 660, fix: null, use: 379.9 });
});

test('a fixed minute: fix set, trk null, mode F', () => {
  const r = rec(FIXED);
  assert.equal(r.fix, 660);
  assert.equal(r.trk, null);
  assert.equal(r.mode, 'F');
  assert.deepEqual(P.powers(r), { trk: null, fix: 660, use: 350.8 });
});

test('the absent panel key of the other mode is not a fault; a missing own key is', () => {
  assert.equal(P.stateAndFault(rec(TRACK)).fault, 0);
  assert.equal(P.stateAndFault(rec(FIXED)).fault, 0);
  assert.equal(P.stateAndFault(rec(TRACK.replace(' trk=660.0', ''))).fault, 1);
  assert.equal(P.stateAndFault(rec(FIXED.replace(' fix=660.0', ''))).fault, 2);
  assert.equal(P.stateAndFault(rec(TRACK.replace(' use=379.9', ''))).fault, 3);
});

test('ThingSpeak entry: same fields as before, the other panel field left out, m in the status', () => {
  const t = rec(TRACK); t.minute = 1796292000;
  const e = P.toEntry(t);
  assert.equal(e.field1, 660);
  assert.ok(!('field2' in e));
  assert.equal(e.field3, 379.9);
  assert.equal(e.field8, 5);
  assert.equal(e.status, 'MOV;r=204;p=A;e=0;b=AB12CD34;m=T');
  const f = rec(FIXED); f.minute = 1796291940;
  const g = P.toEntry(f);
  assert.ok(!('field1' in g));
  assert.equal(g.field2, 660);
  assert.equal(g.status, 'TRK;r=104;p=A;e=0;b=AB12CD34;m=F');
  assert.deepEqual(Object.keys(g).filter((k) => k.startsWith('field')).sort(), ['field2', 'field3', 'field4', 'field5', 'field7', 'field8']);
});

test('CSV: the old columns keep their places; p_sen_mw, mode and moved are added at the end', () => {
  assert.deepEqual(P.CSV_HEADER.slice(-6), ['forwarded', 'p_sen_mw', 'mode', 'moved', 'i_panel_ma', 'ts_panel_quantity']); // 5 Dec: ts_panel_quantity added after i_panel_ma
  assert.equal(P.CSV_HEADER.indexOf('forwarded'), 24);
  const t = rec(TRACK); t.minute = 1796292000;
  const f = rec(FIXED); f.minute = 1796291940;
  const rows = P.toCsv([t, f]).trim().split('\n').map((x) => x.split(','));
  assert.equal(rows.length, 3);
  for (const row of rows) assert.equal(row.length, P.CSV_HEADER.length);
  const col = (row, name) => row[P.CSV_HEADER.indexOf(name)];
  assert.equal(col(rows[1], 'mode'), 'F');
  assert.equal(col(rows[1], 'p_fix_mw'), '660');
  assert.equal(col(rows[1], 'p_trk_mw'), '');
  assert.equal(col(rows[2], 'mode'), 'T');
  assert.equal(col(rows[2], 'p_trk_mw'), '660');
  assert.equal(col(rows[2], 'p_fix_mw'), '');
  assert.equal(col(rows[2], 'p_sen_mw'), '0.75');
  assert.equal(col(rows[2], 'run'), '204');
  assert.equal(col(rows[2], 'moved'), '1');
  assert.equal(col(rows[1], 'moved'), '0');
});

test('a clearly negative sensing reading makes the own use unknown, like the other branches', () => {
  assert.equal(P.powers(rec(TRACK.replace('sen=0.75', 'sen=-9.0'))).use, null);
  assert.equal(P.powers(rec(TRACK.replace('sen=0.75', 'sen=-0.2'))).use, 379.9); // noise around zero is fine
});

test('two-panel lines (fw=ble2) are read exactly as before', () => {
  const r = rec(OLD);
  assert.equal(r.mode, null);
  assert.equal(r.sen, null);
  r.minute = 1796292000;
  const e = P.toEntry(r);
  assert.equal(e.status, 'TRK;r=1;p=A;e=0;b=AB12CD34');
  assert.equal(e.field1, 507.3);
  assert.equal(e.field2, 439.3);
  assert.equal(P.stateAndFault(rec(OLD.replace(' fix=439.3', ''))).fault, 2);
  const row = P.csvRow(r).split(',');
  assert.equal(row.length, P.CSV_HEADER.length);
  assert.deepEqual(row.slice(-5), ['', '', '0', '', 'power_mW']);
});

test('lines made by the lab firmware on the PC: all parse, every minute has one panel key matching its mode', () => {
  const text = readFileSync(new URL('../../firmware/ble_transmission/lab_3dec/host_test/e2e_lab_lines.txt', import.meta.url), 'utf8');
  const lines = text.trim().split('\n');
  const parsed = lines.map(P.parseLine);
  assert.ok(lines.length >= 10);
  assert.equal(parsed.filter((p) => !p || p.type === 'bad').length, 0);
  const h = parsed.find((p) => p.type === 'H');
  assert.equal(h.f.fw, 'ble3');
  assert.ok(['T', 'F'].includes(h.f.m) && Number.isFinite(Number(h.f.deg)));
  const store = P.emptyStore();
  P.noteBoot(store, h.f.boot, Number(h.f.up), 1796292000);
  let track = 0, fixed = 0;
  for (const p of parsed.filter((x) => x.type === 'M')) {
    const r = P.recordFromFields(p.f);
    if (!P.addRecord(store, r)) continue; // (the file has one minute twice: sent live and again after "since")
    assert.equal(r.trk !== null, r.mode === 'T');
    assert.equal(r.fix !== null, r.mode === 'F');
    assert.ok(r.ima > 0 && Math.abs((r.trk ?? r.fix) - 4.0 * r.ima) < 0.3); // the PC test's panel sits at 4 V
    assert.ok(r.sen !== null && Math.abs(r.use - (r.ard + r.mot + r.sen)) < 0.11);
    assert.equal(P.stateAndFault(r).fault, 0);
    if (r.mode === 'T') track++; else fixed++;
  }
  assert.ok(track >= 3 && fixed >= 2);
  const { batch } = P.planForward(store);
  assert.equal(batch.length, track + fixed);
  for (const p of parsed.filter((x) => x.type === 'L')) assert.ok(('trk' in p.f) !== ('fix' in p.f) && 'sen' in p.f && 'm' in p.f);
});

test('ima: the panel current goes into the record and the i_panel_ma CSV column, and (power mode) not to ThingSpeak', () => {
  const WITH = TRACK.replace(' ard=', ' ima=165.0 ard=');
  const r = rec(WITH); r.minute = 1796292000;
  assert.equal(r.ima, 165);
  assert.equal(r.trk, 660);
  const row = P.csvRow(r).split(',');
  assert.equal(row.length, P.CSV_HEADER.length);
  assert.equal(row.at(-2), '165');
  assert.equal(row.at(-1), 'power_mW');
  assert.equal(row[P.CSV_HEADER.indexOf('i_panel_ma')], '165');
  const without = rec(TRACK); without.minute = r.minute;
  assert.deepEqual(P.toEntry(r), P.toEntry(without)); // the entry sent to ThingSpeak is the same with or without ima
});

test('lines without ima (ble2, and ble3 before ima was added) are read as before: ima null, empty cell', () => {
  for (const body of [OLD, TRACK, FIXED]) {
    const r = rec(body); r.minute = 1796292000;
    assert.equal(r.ima, null);
    assert.equal(P.csvRow(r).split(',').at(-2), '');
    assert.equal(P.stateAndFault(r).fault, 0);
  }
  assert.equal(rec(TRACK.replace(' ard=', ' ima=x ard=')).ima, null); // not a number: unknown
});
