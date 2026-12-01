// End to end without a board: the firmware's own notification stream (written
// by firmware/ble_transmission/host_test, 30 simulated minutes with servo
// pulses) -> this page's parser -> ThingSpeak entries and the dashboard CSV ->
// the Python reference (analysis/py/ast_metrics.py) gives the same energies,
// and every minute mean is within tolerance of the true mean.
//   node --test ble/tests/
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  LineAssembler, parseLine, recordFromFields, emptyStore, noteBoot, addRecord, planForward, markSent, toEntry,
  toCsv, energiesWh,
} from '../protocol.js';

const here = dirname(fileURLToPath(import.meta.url));
const ht = join(here, '../../firmware/ble_transmission/host_test');
const lines = readFileSync(join(ht, 'e2e_notifications.txt'), 'utf8');
const truth = JSON.parse(readFileSync(join(ht, 'e2e_expected.json'), 'utf8')).records;

test('firmware stream -> records -> entries -> CSV -> Python reference', () => {
  // Feed the stream in 20-byte pieces, as over a 23-byte MTU link.
  const asm = new LineAssembler();
  const got = [];
  for (let i = 0; i < lines.length; i += 20) got.push(...asm.push(lines.slice(i, i + 20)));
  const st = emptyStore();
  const t0 = Date.UTC(2026, 11, 3, 10, 0, 0) / 1000;
  let nBad = 0, nL = 0;
  for (const line of got) {
    const p = parseLine(line);
    if (!p) continue;
    if (p.type === 'bad') nBad++;
    if (p.type === 'L') nL++;
    if (p.type === 'H') {
      const b = noteBoot(st, p.f.boot, Number(p.f.up), t0 + Number(p.f.up)); // page clock = 10:00 + uptime
      b.keep = Number(p.f.keep);
      b.first = Number(p.f.rec) + 1; // this page starts from the minute after the status line
      st.cursor = { boot: p.f.boot, seq: b.first };
    }
    if (p.type === 'M') addRecord(st, recordFromFields(p.f));
  }
  assert.equal(nBad, 0);
  assert.ok(nL > 1700);
  const recs = Object.values(st.records);
  assert.equal(recs.length, truth.length);
  for (const t of truth) {
    const r = st.records[`3F2A91C0:${t.seq}`];
    for (const k of ['trk', 'fix', 'ard']) assert.ok(Math.abs(r[k] - t[k]) / t[k] < 0.005, `${k} seq ${t.seq}: ${r[k]} vs ${t[k]}`);
    assert.ok(Math.abs(r.mot - t.mot) / t.mot < 0.06, `mot seq ${t.seq}: ${r.mot} vs ${t.mot}`);
  }
  // Forward everything (as the page would, in batches).
  const sent = [];
  for (;;) {
    const { batch, cursor } = planForward(st, 7);
    if (!batch.length) break;
    sent.push(...batch.map((r) => toEntry(r)));
    markSent(st, batch, cursor);
  }
  assert.equal(sent.length, truth.length);
  for (let i = 1; i < sent.length; i++) assert.ok(sent[i].created_at > sent[i - 1].created_at, 'strictly increasing minutes');
  assert.ok(sent.every((e) => /^TRK;r=0;p=A;e=0;b=3F2A91C0$/.test(e.status)));
  // Energies: page vs truth vs the Python reference reading the page's CSV.
  const page = energiesWh(recs);
  const trueE = energiesWh(truth.map((t) => ({ trk: t.trk, fix: t.fix, use: t.ard + t.mot })));
  for (const k of ['eTrk', 'eFix']) assert.ok(Math.abs(page[k] - trueE[k]) / trueE[k] < 0.002, `${k}`);
  assert.ok(Math.abs(page.eUse - trueE.eUse) / trueE.eUse < 0.01, `eUse ${page.eUse} vs ${trueE.eUse}`);
  const dir = mkdtempSync(join(tmpdir(), 'ble-e2e-'));
  const csvPath = join(dir, 'G8_ble.csv');
  writeFileSync(csvPath, toCsv(recs));
  const py = `
import sys, json
sys.path.insert(0, ${JSON.stringify(join(here, '../../analysis/py'))})
import ast_metrics as am
es = am.read_raw_csv(${JSON.stringify(csvPath)})
wh = lambda k: sum(max(0.0, e[k] or 0.0) for e in es) * 60 / 3600 / 1000
print(json.dumps({"n": len(es), "eTrk": wh("p_trk"), "eFix": wh("p_fix"), "eUse": wh("p_use"),
                  "states": sorted(set(e["state"] for e in es)), "runs": sorted(set(e["run"] for e in es))}))
`;
  const ref = JSON.parse(execFileSync('python3', ['-I', '-c', py], { encoding: 'utf8' }));
  assert.equal(ref.n, truth.length);
  assert.deepEqual(ref.states, ['TRK']);
  assert.deepEqual(ref.runs, [0]);
  for (const k of ['eTrk', 'eFix', 'eUse']) {
    assert.ok(Math.abs(ref[k] - page[k]) < 2e-5, `${k}: python ${ref[k]} vs page ${page[k]} (1 dp rounding in the CSV)`);
  }
});
