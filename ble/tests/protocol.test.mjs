// Unit tests for ble/protocol.js:  node --test ble/tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  LineAssembler, xorChecksum, parseLine, recordFromFields, minuteOf, createdAt, isoUtc, ukTime,
  toEntry, stateAndFault, toCsv, CSV_HEADER, energiesWh, emptyStore, noteBoot, addRecord, firstMissing,
  planForward, markSent, bulkBody, bulkOk, DEFAULT_CFG, powers,
} from '../protocol.js';

const mLine = (body) => `${body}*${xorChecksum(body).toString(16).toUpperCase().padStart(2, '0')}`;
const M = (seq, up, extra = '') =>
  mLine(`M boot=AB12CD34 seq=${seq} up=${up}.0 n=618 trk=800.0 fix=600.0 ard=300.0 mot=100.0 use=400.0 V=5.012 sun=97${extra} run=0 p=A`);

test('assembler joins pieces and splits lines', () => {
  const a = new LineAssembler();
  assert.deepEqual(a.push('L up=1 tr'), []);
  assert.deepEqual(a.push('k=2\nH fw'), ['L up=1 trk=2']);
  assert.deepEqual(a.push('=ble1\r\nM'), ['H fw=ble1']);
  assert.equal(a.buf, 'M');
  a.push('x'.repeat(5000));
  assert.equal(a.buf, '', 'a runaway line without a newline is dropped');
});

test('parseLine: types, fields, checksum', () => {
  const l = parseLine(mLine('L up=189.2 trk=507.3 sun=97 run=0 p=A rec=3'));
  assert.equal(l.type, 'L');
  assert.equal(l.f.trk, '507.3');
  assert.equal(l.f.rec, '3');
  const m = parseLine(M(4, 180));
  assert.equal(m.type, 'M');
  assert.equal(m.f.boot, 'AB12CD34');
  assert.equal(parseLine(M(4, 180).replace('trk=800.0', 'trk=900.0')).type, 'bad', 'changed text fails the checksum');
  assert.equal(parseLine('M boot=1 seq=1 up=1').type, 'bad', 'no checksum');
  assert.equal(parseLine(`${M(4, 180)}0`).type, 'bad', 'junk after the checksum');
  for (const junk of ['', 'X y=1', 'L', 'Lup=1', null, 42]) assert.equal(parseLine(junk), null);
  assert.equal(parseLine('L up=189.2 trk=507.3 rec=3').type, 'bad', 'live line without its checksum');
  assert.equal(parseLine(mLine('L up=189.2 trk=507.3 rec=3').replace('507.3', '501.3')).type, 'bad', 'live line that lost a piece');
  assert.equal(parseLine(mLine('H fw=ble1 boot=AB up=x rec=3')).type, 'bad', 'status line without a valid uptime');
  assert.equal(parseLine(mLine('H fw=ble1 up=12.0 rec=3')).type, 'bad', 'status line without a boot id');
  // the board's real lines (from the host test)
  for (const real of [
    'M boot=3F2A91C0 seq=4 up=180.1 n=619 trk=464.0 fix=431.8 ard=300.0 mot=150.2 use=450.2 V=5.000 sun=97 run=0 p=A*30',
    'H fw=ble1 boot=3F2A91C0 up=189.1 rec=3 keep=11520 run=0 p=A trk=ok fix=ok ard=ok mot=ok*47',
    'L up=189.2 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 run=0 p=A rec=3*26',
  ]) assert.equal(parseLine(real).type, real[0]);
});

test('powers: a reversed sensor is unknown, not zero', () => {
  const base = { trk: 600, fix: 500, ard: 230, mot: 20, use: 250 };
  assert.deepEqual(powers(base), { trk: 600, fix: 500, use: 250 });
  assert.equal(powers({ ...base, mot: -60, use: 170 }).use, null, 'servo branch reversed: own use unknown');
  assert.equal(powers({ ...base, ard: -230, use: -210 }).use, null);
  assert.equal(powers({ ...base, fix: -400 }).fix, null);
  assert.equal(powers({ ...base, trk: -0.4 }).trk, 0, 'a small negative (offset in the dark) is clamped to 0');
  assert.equal(powers({ trk: 1, fix: 1, use: 5 }).use, 5, 'no branch values: use as given');
  const rec = { ...base, mot: -60, use: 170, run: 0, panel: 'A', boot: 'B', seq: 1, minute: 0, sun: 90, servo: null, volts: 5 };
  assert.equal(stateAndFault(rec).fault, 3);
  assert.equal('field3' in toEntry(rec), false);
  assert.equal(energiesWh([rec]).eUse, 0);
});

test('recordFromFields', () => {
  const r = recordFromFields(parseLine(M(7, 420, ' srv=95 mov=1')).f);
  assert.equal(r.seq, 7);
  assert.equal(r.up, 420);
  assert.equal(r.trk, 800);
  assert.equal(r.use, 400);
  assert.equal(r.volts, 5.012);
  assert.equal(r.servo, 95);
  assert.equal(r.moved, true);
  assert.equal(r.panel, 'A');
  const noFix = recordFromFields(parseLine(mLine('M boot=AB seq=1 up=0.0 n=600 trk=1.0 run=3 p=B')).f);
  assert.equal(noFix.fix, null);
  assert.equal(noFix.use, null);
  assert.equal(noFix.servo, null);
  assert.equal(noFix.run, 3);
  assert.equal(noFix.panel, 'B');
  assert.equal(recordFromFields({ seq: '1' }), null, 'needs boot, seq, up');
});

test('time: uptime -> nearest UTC minute, created_at, UK time', () => {
  const offset = Date.UTC(2026, 11, 3, 10, 0, 23) / 1000 - 1000; // board up 1000 s at 10:00:23
  const m1 = minuteOf(1000, offset);
  assert.equal(createdAt(m1), '2026-12-03 10:00:00 +0000');
  assert.equal(createdAt(minuteOf(1040, offset)), '2026-12-03 10:01:00 +0000', '10:01:03 -> 10:01');
  for (let k = 0; k < 500; k++) {
    const a = minuteOf(1000 + 60 * k, offset), b = minuteOf(1060 + 60 * k, offset);
    assert.equal(b - a, 60, 'consecutive records land in consecutive minutes');
  }
  assert.equal(isoUtc(m1), '2026-12-03T10:00:00Z');
  assert.equal(ukTime(m1), '2026-12-03 10:00:00', 'GMT in December');
  assert.equal(ukTime(Date.UTC(2026, 6, 1, 10, 0, 0) / 1000), '2026-07-01 11:00:00', 'BST in July');
});

test('toEntry: contract v1.5 channel-1 entry', () => {
  const rec = { ...recordFromFields(parseLine(M(9, 600, ' srv=93 mov=0')).f), minute: Date.UTC(2026, 11, 3, 10, 5) / 1000 };
  const e = toEntry(rec, { level: 83, sign: -1, darkMw: 5 });
  assert.deepEqual(e, {
    created_at: '2026-12-03 10:05:00 +0000', field1: 800, field2: 600, field3: 400, field4: -10, field5: -14,
    field7: 5.012, field8: 9, status: 'TRK;r=0;p=A;e=0;b=AB12CD34',
  });
  // dark: IDL, no sun angle; negative power clamped
  const dark = { ...rec, trk: -0.4, fix: 1.2, moved: true };
  const d = toEntry(dark);
  assert.equal(d.field1, 0);
  assert.equal(d.field5, undefined);
  assert.match(d.status, /^IDL;/);
  // missing sensors -> fault 1/2/3; a gap -> 6
  assert.equal(stateAndFault({ ...rec, trk: null }).fault, 1);
  assert.equal(stateAndFault({ ...rec, fix: null }).fault, 2);
  assert.equal(stateAndFault({ ...rec, use: null }).fault, 3);
  assert.equal(stateAndFault({ ...rec, gapBefore: true }).fault, 6);
  assert.equal(stateAndFault({ ...rec, moved: true }).state, 'MOV');
  const noFix = toEntry({ ...rec, fix: null, use: null, volts: null, servo: null });
  assert.equal('field2' in noFix || 'field3' in noFix || 'field7' in noFix || 'field4' in noFix, false, 'unknown = left out, never 0');
});

test('CSV: dashboard raw-export columns first, rows sorted by time', () => {
  const recs = [10, 9].map((s) => ({ ...recordFromFields(parseLine(M(s, s * 60)).f), minute: 1796292000 + s * 60, fwd: s === 9 }));
  const csv = toCsv(recs, DEFAULT_CFG).trim().split('\n');
  assert.equal(csv[0], CSV_HEADER.join(','));
  assert.deepEqual(CSV_HEADER.slice(0, 17), ['created_at_utc', 'time_uk', 'entry_id', 'seq', 'p_trk_mw', 'p_fix_mw', 'p_use_mw',
    'ang_panel_deg', 'ang_sun_deg', 'temp_c', 'v_supply_v', 'state', 'run', 'panel', 'fault', 'sim', 'status']);
  assert.equal(csv.length, 3);
  assert.equal(csv[1].split(',')[3], '9');
  assert.equal(csv[1].split(',')[CSV_HEADER.indexOf('forwarded')], '1'); // (3 Dec: p_sen_mw, mode, moved now follow it)
});

test('energies (contract 6.2)', () => {
  const e = energiesWh([{ trk: 600, fix: 500, use: 50 }, { trk: 600, fix: 500, use: 50 }]);
  assert.ok(Math.abs(e.eTrk - 0.02) < 1e-12);
  assert.ok(Math.abs(e.gross - 20) < 1e-9);
  assert.ok(Math.abs(e.net - 10) < 1e-9);
});

// ---------------------------------------------------------------- store
const now0 = Date.UTC(2026, 11, 3, 9, 0, 0) / 1000;
const rec = (boot, seq, extra = {}) => ({
  ...recordFromFields(parseLine(mLine(`M boot=${boot} seq=${seq} up=${60 * seq}.0 n=618 trk=8.0 fix=6.0 ard=3.0 mot=1.0 use=4.0 V=5.000 sun=90 run=0 p=A`)).f),
  ...extra,
});

test('store: duplicates ignored, offset fixed per boot, missing minutes found', () => {
  const st = emptyStore();
  noteBoot(st, 'B1', 0, now0); // first heard at uptime 0
  assert.equal(addRecord(st, rec('B1', 1)), true);
  assert.equal(addRecord(st, rec('B1', 1)), false, 'same boot+seq twice');
  assert.equal(addRecord(st, rec('B7', 1)), false, 'unknown boot: needs its status line first');
  assert.equal(st.records['B1:1'].minute, now0 + 60, 'offset taken when the boot was first heard');
  addRecord(st, rec('B1', 2));
  addRecord(st, rec('B1', 5));
  assert.equal(firstMissing(st, 'B1'), 3);
  st.boots.B1.keep = 2; // the board keeps only 2: seq 4 and 5
  assert.equal(firstMissing(st, 'B1'), 4);
  assert.equal(firstMissing(st, 'nope'), null);
});

test('forwarding: in order, waits for minutes the board still has, skips lost ones', () => {
  const st = emptyStore();
  noteBoot(st, 'B1', 0, now0);
  st.boots.B1.keep = 100;
  for (const s of [1, 2, 4]) addRecord(st, rec('B1', s));
  let p = planForward(st);
  assert.deepEqual(p.batch.map((r) => r.seq), [1, 2], 'stops before 3, which the board still has');
  markSent(st, p.batch, p.cursor);
  assert.equal(st.lastSentMinute, now0 + 120);
  assert.deepEqual(planForward(st).batch, [], 'still waiting for 3');
  addRecord(st, rec('B1', 3));
  p = planForward(st);
  assert.deepEqual(p.batch.map((r) => r.seq), [3, 4]);
  markSent(st, p.batch, p.cursor);
  // 5 and 6 never arrive and the board then restarts (new boot): they are lost
  st.boots.B1.newest = 6;
  noteBoot(st, 'B2', 0, now0 + 600);
  st.boots.B2.keep = 100;
  addRecord(st, rec('B2', 1));
  p = planForward(st);
  assert.deepEqual(p.batch.map((r) => `${r.boot}:${r.seq}`), ['B2:1']);
  assert.equal(p.batch[0].gapBefore, true, 'the first record after the loss carries fault 6');
  assert.match(toEntry(p.batch[0]).status, /;e=6;/);
  markSent(st, p.batch, p.cursor);
  assert.deepEqual(st.cursor, { boot: 'B2', seq: 2 });
});

test('forwarding: overwritten on the board = lost; never goes back in time; batch cap', () => {
  const st = emptyStore();
  noteBoot(st, 'B1', 0, now0);
  st.boots.B1.keep = 10;
  for (let s = 95; s <= 100; s++) addRecord(st, rec('B1', s));
  st.boots.B1.newest = 100; // oldest on the board: 91
  let p = planForward(st);
  assert.deepEqual(p.batch, [], '91-94 are still on the board: wait');
  for (let s = 91; s <= 94; s++) addRecord(st, rec('B1', s));
  p = planForward(st);
  assert.equal(p.batch[0].seq, 91, '1-90 skipped as lost');
  assert.equal(p.batch[0].gapBefore, true);
  assert.equal(p.batch.length, 10);
  // a record whose minute is not later than the last one sent is skipped
  markSent(st, p.batch, p.cursor);
  addRecord(st, { ...rec('B1', 101), up: 60 * 99 }); // same minute as seq 99
  assert.deepEqual(planForward(st).batch, []);
  // cap
  const big = emptyStore();
  noteBoot(big, 'B9', 0, now0);
  for (let s = 1; s <= 2000; s++) addRecord(big, rec('B9', s));
  assert.equal(planForward(big, 960).batch.length, 960);
});

test('bulk body and response check', () => {
  const st = emptyStore();
  noteBoot(st, 'B1', 0, now0);
  addRecord(st, rec('B1', 1));
  const body = JSON.parse(bulkBody('KEY', [st.records['B1:1']]));
  assert.equal(body.write_api_key, 'KEY');
  assert.equal(body.updates.length, 1);
  assert.equal(body.updates[0].field8, 1);
  assert.equal(bulkOk(202, '{"success":true}'), true);
  assert.equal(bulkOk(200, '{"success": true}'), true);
  assert.equal(bulkOk(202, '{"success":false}'), false);
  assert.equal(bulkOk(401, '{"status":"401","error":{}}'), false);
});
