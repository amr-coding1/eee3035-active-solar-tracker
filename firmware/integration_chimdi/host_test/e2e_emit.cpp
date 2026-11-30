// e2e_emit: simulates a 2-hour bench run at 1 Hz through MinuteAccumulator and
// build_bulk_json (the code the board runs), writes the bulk-update bodies a
// board would POST (batches of <= 120 records) to files, and prints the exact
// energies of the 1 Hz input so the e2e script can compare them with what the
// Python reference computes from the mock ThingSpeak channel.
#include <math.h>
#include <stdio.h>
#include <string.h>

#include <string>
#include <vector>

#include "../include/transmission_format.h"

int main(int argc, char** argv) {
  const char* outdir = argc > 1 ? argv[1] : ".";
  const uint32_t t0 = 1796033700;  // 2026-11-30 10:15:00 UTC
  const int seconds = 2 * 3600;
  tx::MinuteAccumulator acc;
  std::vector<tx::Record> recs;
  double e_trk = 0, e_fix = 0, e_use = 0;  // Wh, from the 1 Hz input (complete minutes only)
  double m_trk = 0, m_fix = 0, m_use = 0;  // running sums of the current minute
  uint32_t seq = 1;
  int prev_servo = -1;
  for (int i = 0; i <= seconds; ++i) {
    const uint32_t now = t0 + i;
    // Lamp moves 15 deg every 10 min from -45 to +45 (the agreed method, sped up);
    // tracked panel follows with a cosine loss, fixed panel stays level.
    const double lamp = -45.0 + 15.0 * ((i / 600) % 7);
    const int servo = 90 + static_cast<int>(lamp);  // raw servo degrees (level = 90)
    const double base = 600.0;                       // mW at normal incidence
    tx::Sample s;
    s.trk_ok = s.fix_ok = s.use_ok = true;
    s.trk_mw = static_cast<float>(base * cos((lamp - (servo - 90)) * M_PI / 180.0));
    s.fix_mw = static_cast<float>(base * cos(lamp * M_PI / 180.0));
    s.use_mw = (servo != prev_servo && prev_servo >= 0) ? 900.0f : 120.0f;  // servo move costs extra
    s.v_supply = 5.02f;
    s.panel_ok = true;
    s.panel_deg = tx::to_contract_deg(static_cast<float>(servo), 90.0f, 1);
    s.sun_ok = true;
    s.sun_deg = static_cast<float>(lamp);
    s.moving = (prev_servo >= 0 && servo != prev_servo);
    prev_servo = servo;
    // Expected energy straight from the 1 Hz input (independent of the
    // accumulator): every second of the 120 complete minutes counts 1 s.
    if (i < seconds) {
      e_trk += s.trk_mw / 3600.0 / 1000.0;
      e_fix += s.fix_mw / 3600.0 / 1000.0;
      e_use += s.use_mw / 3600.0 / 1000.0;
    }
    tx::Record r;
    if (acc.add(now, s, &r)) {
      r.seq = seq++;
      r.run = 7;
      r.panel = 'A';
      recs.push_back(r);
    }
    (void)m_trk; (void)m_fix; (void)m_use;
  }
  int file = 0;
  for (size_t i = 0; i < recs.size(); i += 120) {
    const size_t n = recs.size() - i < 120 ? recs.size() - i : 120;
    const std::string body = tx::build_bulk_json("WRITEKEY", recs.data() + i, n);
    char path[512];
    snprintf(path, sizeof path, "%s/batch_%02d.json", outdir, file++);
    FILE* f = fopen(path, "w");
    fwrite(body.data(), 1, body.size(), f);
    fclose(f);
  }
  printf("{\"records\":%zu,\"batches\":%d,\"E_trk\":%.6f,\"E_fix\":%.6f,\"E_use\":%.6f}\n", recs.size(), file,
         e_trk, e_fix, e_use);
  return 0;
}
