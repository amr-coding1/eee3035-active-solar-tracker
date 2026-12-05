// Panel quantity sent to ThingSpeak (5 Dec 2026): current (mA) or power (mW).
// See ../CHANGES_CURRENT_MODE.md. Power mode must stay exactly as before.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as P from '../protocol.js';

const sum = (b) => `${b}*${P.xorChecksum(b).toString(16).toUpperCase().padStart(2, '0')}`;
const rec = (body, minute = 1796292000) => { const r = P.recordFromFields(P.parseLine(sum(body)).f); r.minute = minute; return r; };
// The line of the task: after the x4 mirror the panel INA219's power reads about 0.
const FIXED = 'M boot=AB12CD34 seq=4 up=190.0 n=619 fix=660.0 ima=165.0 ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=124 srv=90 mov=0 m=F run=104 p=A';
const TRACK = 'M boot=AB12CD34 seq=5 up=265.3 n=619 trk=0.0 ima=72.4 ard=300.0 mot=79.1 sen=0.75 use=379.9 V=5.000 sun=124 srv=124 mov=1 m=T run=204 p=A';
const OLD = 'M boot=AB12CD34 seq=4 up=180.1 n=619 trk=507.3 fix=439.3 ard=300.0 mot=50.0 use=350.0 V=5.000 sun=97 srv=97 mov=0 run=1 p=A';
const CUR = { ...P.DEFAULT_CFG, quantity: 'current' };
const POW = { ...P.DEFAULT_CFG, quantity: 'power' };
const fields = (e) => Object.keys(e).filter((k) => k.startsWith('field')).sort();

test('current mode: field1 = ima in mode T, field2 = ima in mode F, field3 = own use in mW, the rest unchanged', () => {
  const t = P.toEntry(rec(TRACK), CUR);
  assert.equal(t.field1, 72.4);
  assert.ok(!('field2' in t));
  assert.equal(t.field3, 379.9);
  const f = P.toEntry(rec(FIXED), CUR);
  assert.ok(!('field1' in f));
  assert.equal(f.field2, 165);
  assert.equal(f.field3, 350.8);
  assert.deepEqual(fields(f), ['field2', 'field3', 'field4', 'field5', 'field7', 'field8']);
  const p = P.toEntry(rec(FIXED), POW);
  for (const k of ['created_at', 'field3', 'field4', 'field5', 'field7', 'field8', 'status']) assert.equal(f[k], p[k], k);
  assert.deepEqual(P.panelValues(rec(TRACK), CUR), { trk: 72.4, fix: null, use: 379.9, quantity: 'current', unit: 'mA' });
});

test('power mode is exactly as before: explicit power, no quantity and the default configuration give the same entry', () => {
  for (const body of [TRACK, FIXED, OLD]) {
    const r = rec(body);
    assert.deepEqual(P.toEntry(r, POW), P.toEntry(r));
    assert.deepEqual(P.toEntry(r, POW), P.toEntry(r, P.DEFAULT_CFG));
    assert.deepEqual(P.toEntry(r, { ...P.DEFAULT_CFG, quantity: 'anything else' }), P.toEntry(r));
    assert.deepEqual({ ...P.panelValues(r, POW) }, { ...P.powers(r), quantity: 'power', unit: 'mW' });
  }
  const f = P.toEntry(rec(FIXED), POW);
  assert.equal(f.field2, 660);
  assert.ok(!('field1' in f));
  assert.equal(P.quantityOf(undefined), 'power');
});

test('behind the x4 mirror the power reads 0: power mode calls the minute dark, current mode does not', () => {
  const r = rec(TRACK); // trk=0.0 mW, ima=72.4 mA
  assert.equal(P.stateAndFault(r, POW).state, 'IDL');
  assert.ok(!('field5' in P.toEntry(r, POW))); // no sun angle while "dark"
  assert.deepEqual(P.stateAndFault(r, CUR), { state: 'MOV', fault: 0 });
  assert.equal(P.toEntry(r, CUR).field5, (124 - 83) * 1);
  assert.equal(P.toEntry(r, CUR).status, 'MOV;r=204;p=A;e=0;b=AB12CD34;m=T');
  // dark in current mode: below cfg.darkMa (1 mA unless set)
  const dim = rec(TRACK.replace('ima=72.4', 'ima=0.4'));
  assert.equal(P.stateAndFault(dim, CUR).state, 'IDL');
  assert.equal(P.stateAndFault(dim, { ...CUR, darkMa: 0.2 }).state, 'MOV');
});

test('current mode, line without ima: the field is left out (never the power), with the panel fault of its mode', () => {
  const t = rec(TRACK.replace(' ima=72.4', '').replace('trk=0.0', 'trk=660.0'));
  const e = P.toEntry(t, CUR);
  assert.ok(!('field1' in e) && !('field2' in e));
  assert.equal(e.field3, 379.9);
  assert.equal(P.stateAndFault(t, CUR).fault, 1);
  const f = rec(FIXED.replace(' ima=165.0', ''));
  assert.ok(!('field2' in P.toEntry(f, CUR)));
  assert.equal(P.stateAndFault(f, CUR).fault, 2);
  assert.equal(P.stateAndFault(f, POW).fault, 0); // the same line is complete in power mode
  // not a number, or clearly negative (INA219 wired backwards): unknown, not 0
  assert.ok(!('field2' in P.toEntry(rec(FIXED.replace('ima=165.0', 'ima=x')), CUR)));
  assert.ok(!('field2' in P.toEntry(rec(FIXED.replace('ima=165.0', 'ima=-40.0')), CUR)));
  assert.equal(P.toEntry(rec(FIXED.replace('ima=165.0', 'ima=-0.3')), CUR).field2, 0); // noise around zero
});

test('current mode, two-panel line (no m): one current cannot fill two fields, so both are left out', () => {
  const r = rec(OLD.replace(' ard=', ' ima=120.0 ard='));
  const e = P.toEntry(r, CUR);
  assert.ok(!('field1' in e) && !('field2' in e));
  assert.equal(P.stateAndFault(r, CUR).fault, 1);
  assert.equal(P.toEntry(r, POW).field1, 507.3);
});

test('default: current when the lines carry ima, power when they do not; a choice made in the page wins', () => {
  assert.equal(P.resolveQuantity(null, true), 'current');
  assert.equal(P.resolveQuantity(null, false), 'power');
  assert.equal(P.resolveQuantity(null, null), 'current'); // nothing heard yet
  assert.equal(P.resolveQuantity(undefined), 'current');
  assert.equal(P.resolveQuantity('power', true), 'power');
  assert.equal(P.resolveQuantity('current', false), 'current');
  assert.equal(P.resolveQuantity('mW', false), 'power'); // not a valid choice: as if never chosen
});

test('the setting is kept in storage, and in memory when storage fails', () => {
  const data = new Map();
  const good = { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => { data.set(k, String(v)); } };
  const a = P.quantitySetting(good);
  assert.equal(a.get(), null); // never chosen
  assert.equal(a.set('power'), true);
  assert.equal(data.get('g8ble.quantity.v1'), 'power');
  assert.equal(P.quantitySetting(good).get(), 'power'); // the next visit reads it back
  assert.equal(a.set('volts'), false);
  assert.equal(a.get(), 'power');

  const throwing = { getItem() { throw new Error('SecurityError'); }, setItem() { throw new Error('QuotaExceededError'); } };
  for (const bad of [throwing, undefined, null, {}]) {
    const s = P.quantitySetting(bad);
    assert.equal(s.get(), null);
    assert.equal(s.set('power'), false); // not kept by the browser...
    assert.equal(s.get(), 'power');      // ...but used until the page is closed
    assert.equal(s.set('current'), false);
    assert.equal(s.get(), 'current');
  }
  // full storage: reading works, writing does not; the new choice still wins over the old stored one
  const full = { getItem: () => 'power', setItem() { throw new Error('QuotaExceededError'); } };
  const f = P.quantitySetting(full);
  assert.equal(f.get(), 'power');
  assert.equal(f.set('current'), false);
  assert.equal(f.get(), 'current');
  // rubbish in storage is ignored
  assert.equal(P.quantitySetting({ getItem: () => '{"x":1}', setItem() {} }).get(), null);
});

test('CSV: every raw column as before in both modes, plus ts_panel_quantity', () => {
  assert.equal(P.CSV_HEADER.at(-1), 'ts_panel_quantity');
  assert.equal(P.CSV_HEADER.indexOf('i_panel_ma'), P.CSV_HEADER.length - 2);
  const col = (row, name) => row.split(',')[P.CSV_HEADER.indexOf(name)];
  const r = rec(FIXED);
  const pow = P.csvRow(r, POW), cur = P.csvRow(r, CUR);
  assert.equal(pow, P.csvRow(r)); // power mode = the default
  assert.equal(col(pow, 'ts_panel_quantity'), 'power_mW');
  assert.equal(col(cur, 'ts_panel_quantity'), 'current_mA');
  // the raw keys do not move or change with the mode: power stays power, current stays current
  for (const name of P.CSV_HEADER.slice(0, -1)) assert.equal(col(cur, name), col(pow, name), name);
  assert.equal(col(cur, 'p_fix_mw'), '660');
  assert.equal(col(cur, 'p_trk_mw'), '');
  assert.equal(col(cur, 'i_panel_ma'), '165');
  assert.equal(col(cur, 'p_use_mw'), '350.8');
  assert.equal(cur.split(',').length, P.CSV_HEADER.length);
  // where the modes differ (the mirror minute): state and status are those of the entry that is sent
  const m = rec(TRACK);
  assert.equal(col(P.csvRow(m, POW), 'state'), 'IDL');
  assert.equal(col(P.csvRow(m, CUR), 'state'), 'MOV');
  assert.equal(col(P.csvRow(m, CUR), 'p_trk_mw'), '0');
  assert.equal(col(P.csvRow(m, CUR), 'i_panel_ma'), '72.4');
});

test('the setting is switched in the middle of a run: sent minutes keep what they were sent with', () => {
  const store = P.emptyStore();
  P.noteBoot(store, 'AB12CD34', 600, 1796292600);
  const line = (seq, mode, ima) => P.recordFromFields(P.parseLine(sum(
    `M boot=AB12CD34 seq=${seq} up=${(seq * 60).toFixed(1)} n=619 ${mode === 'T' ? 'trk' : 'fix'}=0.0 ima=${ima.toFixed(1)} ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=124 srv=90 mov=0 m=${mode} run=104 p=A`)).f);
  for (let s = 1; s <= 4; s++) P.addRecord(store, line(s, s % 2 ? 'F' : 'T', 60 + s));
  // minutes 1-2 go out in power mode
  let plan = P.planForward(store, 2);
  const first = JSON.parse(P.bulkBody('KEY', plan.batch, POW)).updates;
  assert.deepEqual(first.map((u) => [u.field1, u.field2]), [[undefined, 0], [0, undefined]]);
  P.markSent(store, plan.batch, plan.cursor, POW);
  // the setting changes; minutes 3-4 go out in current mode, 1-2 are not sent again
  plan = P.planForward(store);
  assert.deepEqual(plan.batch.map((r) => r.seq), [3, 4]);
  const second = JSON.parse(P.bulkBody('KEY', plan.batch, CUR)).updates;
  assert.deepEqual(second.map((u) => [u.field1, u.field2]), [[undefined, 63], [64, undefined]]);
  P.markSent(store, plan.batch, plan.cursor, CUR);
  P.addRecord(store, line(5, 'F', 65)); // not sent yet
  const q = (cfg) => P.toCsv(Object.values(store.records), cfg).trim().split('\n').slice(1).map((l) => l.split(',').at(-1));
  assert.deepEqual(q(CUR), ['power_mW', 'power_mW', 'current_mA', 'current_mA', 'current_mA']);
  assert.deepEqual(q(POW), ['power_mW', 'power_mW', 'current_mA', 'current_mA', 'power_mW']); // only the unsent minute follows the setting
  assert.deepEqual(Object.values(store.records).map((r) => P.recordQuantity(r, POW)), ['power', 'power', 'current', 'current', 'power']);
  // a minute sent before this change has no fq: it went as power
  const before = { ...line(9, 'T', 70), minute: 1796292000, fwd: true };
  assert.equal(P.recordQuantity(before, CUR), 'power');
  // markSent without a configuration = power (as before)
  const s2 = P.emptyStore(); P.noteBoot(s2, 'AB12CD34', 600, 1796292600); P.addRecord(s2, line(1, 'F', 61));
  const p2 = P.planForward(s2); P.markSent(s2, p2.batch, p2.cursor);
  assert.equal(p2.batch[0].fq, 'power');
});

test('the board changes mode in the middle of a run: the current moves from field2 to field1', () => {
  const a = P.toEntry(rec(FIXED, 1796292000), CUR);
  const b = P.toEntry(rec(FIXED.replace('fix=660.0', 'trk=660.0').replace('m=F', 'm=T').replace('seq=4', 'seq=5'), 1796292060), CUR);
  assert.deepEqual([a.field1, a.field2, b.field1, b.field2], [undefined, 165, 165, undefined]);
});

test('gain in the chosen quantity: mean tracked / mean fixed - 1; in current mode it is the current gain', () => {
  const mk = (mode, ima, mw) => rec(`M boot=AB12CD34 seq=1 up=60.0 n=619 ${mode === 'T' ? 'trk' : 'fix'}=${mw.toFixed(1)} ima=${ima.toFixed(1)} ard=300.0 mot=50.0 sen=0.75 use=350.8 V=5.000 sun=124 srv=90 mov=0 m=${mode} run=104 p=A`);
  // three fixed minutes at 60 mA, two tracked at 78 mA: +30 % whatever the number of minutes in each mode
  const recs = [mk('F', 60, 100), mk('F', 60, 100), mk('F', 60, 100), mk('T', 78, 169), mk('T', 78, 169)];
  const c = P.meanGain(recs, CUR);
  assert.equal(c.quantity, 'current');
  assert.equal(c.trk, 78);
  assert.equal(c.fix, 60);
  assert.ok(Math.abs(c.gain - 30) < 1e-9);
  // the same minutes in power: 169 / 100 = 1.69 = 1.3 squared (why the group moved to current on 3 Dec)
  assert.ok(Math.abs(P.meanGain(recs, POW).gain - 69) < 1e-9);
  assert.equal(P.meanGain(recs.slice(0, 3), CUR).gain, null); // only fixed minutes
  assert.equal(P.meanGain(recs.slice(3), CUR).gain, null);    // only tracked minutes
  assert.equal(P.meanGain([], CUR).gain, null);
  assert.deepEqual(Object.keys(c).sort(), ['fix', 'gain', 'quantity', 'trk']); // no net gain here
});

test('ThingSpeak field names for the two modes', () => {
  assert.equal(P.QUANTITIES.current.field1, 'Panel current, tracking (mA)');
  assert.equal(P.QUANTITIES.current.field2, 'Panel current, fixed (mA)');
  assert.equal(P.QUANTITIES.current.unit, 'mA');
  assert.equal(P.QUANTITIES.power.unit, 'mW');
});
