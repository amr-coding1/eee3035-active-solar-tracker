// Host tests for transmission.cpp (Bluetooth LE data link). Runs the real
// firmware file on a PC against stand-ins for the Arduino core, the INA219
// library and the BLE library (mock/), with a simulated clock, servo and
// power profile, and checks what reaches the phone.
//
//   ./run_host_tests.sh      (builds twice: core 2/3 BLE API and core 4 BLEStream)
//
// It also writes the raw notification stream of a 30-minute session to
// e2e_notifications.txt for the receiver test (ble/tests/e2e.test.mjs).
#include "../transmission.cpp"  // white-box: the test reaches the file's statics

#include <cassert>
#include <fstream>
#include <map>
#include <sstream>
#include <vector>

uint32_t mock_millis = 0;
MockSerial Serial;
bool mock_psram = true;
std::function<InaReading(uint8_t, uint32_t)> mock_ina;
std::vector<std::string> mock_notifications;
bool mock_subscribed = true;
std::string mock_name;
#if MOCK_CORE_MAJOR < 4
BLEServer* mock_server = nullptr;
int mock_adv_starts = 0;
uint16_t mock_local_mtu = 0;
#endif

static int failures = 0, checks = 0;
#define CHECK(cond, ...)                                    \
  do {                                                      \
    ++checks;                                               \
    if (!(cond)) {                                          \
      ++failures;                                           \
      printf("FAIL %s:%d: %s  ", __FILE__, __LINE__, #cond); \
      printf(__VA_ARGS__);                                  \
      printf("\n");                                         \
    }                                                       \
  } while (0)

// ---------------------------------------------------------------- the link
static void phoneConnect(uint16_t mtu) {
#if MOCK_CORE_MAJOR >= 4
  uart.connected = true;
  uart.mtu = mtu;
  uart.on_connect(BLEConnInfo{});
#else
  mock_server->cb->onConnect(mock_server);
  esp_ble_gatts_cb_param_t p;
  p.mtu.conn_id = 0;
  p.mtu.mtu = mtu;
  mock_server->cb->onMtuChanged(mock_server, &p);
#endif
}
static void phoneDisconnect() {
#if MOCK_CORE_MAJOR >= 4
  uart.connected = false;
#else
  mock_server->cb->onDisconnect(mock_server);
#endif
}
static void phoneWrite(const std::string& s) {
#if MOCK_CORE_MAJOR >= 4
  uart.rx += s;
  uart.on_data(BLEConnInfo{}, (const uint8_t*)s.data(), s.size());
#else
  BLECharacteristic* rx = mock_server->svc->chars[1];
  rx->value = s;
  rx->cb->onWrite(rx);
#endif
}

// Joins the notification pieces back into lines (what the web page does).
struct Assembler {
  std::string buf;
  std::vector<std::string> lines;
  size_t max_piece = 0;
  void take(std::vector<std::string>& pieces) {
    for (auto& p : pieces) {
      max_piece = std::max(max_piece, p.size());
      buf += p;
    }
    pieces.clear();
    size_t i;
    while ((i = buf.find('\n')) != std::string::npos) {
      lines.push_back(buf.substr(0, i));
      buf.erase(0, i + 1);
    }
  }
};

// Every line ends in "*XX" (XOR of everything before the '*').
static bool sumOk(const std::string& line) {
  size_t star = line.rfind('*');
  if (star == std::string::npos || line.size() != star + 3) return false;
  uint8_t x = 0;
  for (size_t i = 0; i < star; i++) x ^= (uint8_t)line[i];
  return strtoul(line.c_str() + star + 1, nullptr, 16) == x;
}
static std::map<std::string, std::string> fields(const std::string& line, bool* sum_ok = nullptr) {
  std::map<std::string, std::string> f;
  std::string body = line;
  size_t star = line.rfind('*');
  if (star != std::string::npos) body = line.substr(0, star);
  if (sum_ok) *sum_ok = sumOk(line);
  std::istringstream in(body.substr(2));
  std::string tok;
  while (in >> tok) {
    size_t e = tok.find('=');
    if (e != std::string::npos) f[tok.substr(0, e)] = tok.substr(e + 1);
  }
  return f;
}
static double num(const std::map<std::string, std::string>& f, const char* k) {
  auto it = f.find(k);
  return it == f.end() ? NAN : atof(it->second.c_str());
}

// ------------------------------------------------- simulated tracker world
// Power profile (true values). The servo steps every 500 ms; the motor draws
// 200 mA extra for 50 ms after each step, 10 mA while holding.
static std::vector<uint32_t> servo_steps;
static std::map<uint8_t, bool> absent, flaky, rare;
static double vOf(uint8_t a, uint32_t ms) {
  double t = ms / 1000.0;
  switch (a) {
    case 0x41: return 4.0 + 0.5 * sin(2 * M_PI * t / 600.0);
    case 0x40: return 3.8;
    default: return 5.0;
  }
}
static double maOf(uint8_t a, uint32_t ms) {
  double t = ms / 1000.0;
  switch (a) {
    case 0x41: return 150 + 50 * sin(2 * M_PI * t / 300.0);
    case 0x40: return 120 + 10 * sin(2 * M_PI * t / 120.0);
    case 0x43: return 60;
    case 0x42: {
      bool pulse = false;
      if (!servo_steps.empty()) {
        auto it = std::upper_bound(servo_steps.begin(), servo_steps.end(), ms);
        if (it != servo_steps.begin()) pulse = ms - *(it - 1) < 50;
      }
      return pulse ? 210 : 10;
    }
  }
  return 0;
}
static uint32_t rng = 12345;
static InaReading ina_world(uint8_t a, uint32_t ms) {
  if (absent[a]) return {false, false, 0, 0};
  bool ok = true;
  if (flaky[a]) { rng = rng * 1103515245u + 12345u; ok = (rng >> 16) % 10 != 0; }  // 10 % of reads fail
  if (rare[a]) { rng = rng * 1103515245u + 12345u; ok = (rng >> 16) % 100 == 0; }   // 99 % fail
  return {true, ok, (float)vOf(a, ms), (float)maOf(a, ms)};
}
static double trueMean(uint8_t a, uint32_t start, uint32_t len) {
  double s = 0;
  for (uint32_t t = start; t < start + len; t++) s += vOf(a, t) * maOf(a, t);
  return s / len;
}

// Chimdi's scheduler: a task runs when millis() - last >= interval.
static Transmission tr;
static uint32_t last_tx = 0, last_servo = 0, tx_interval = 97;
static int sun_angle = 97;
static void runUntil(uint32_t end_ms, Assembler& as) {
  while (mock_millis < end_ms) {
    uint32_t next_tx = last_tx + tx_interval, next_servo = last_servo + 500;
    uint32_t next = std::min(next_tx, next_servo);
    if (next > end_ms) { mock_millis = end_ms; break; }
    mock_millis = next;
    if (mock_millis - last_servo >= 500) { last_servo = mock_millis; servo_steps.push_back(mock_millis); }
    if (mock_millis - last_tx >= tx_interval) { last_tx = mock_millis; tr.update(sun_angle); }
    as.take(mock_notifications);
  }
  as.take(mock_notifications);
}

static void resetWorld() {
  mock_millis = 5000;  // setup() takes a few seconds (sensor averaging, delays)
  last_tx = last_servo = 0;
  servo_steps.clear();
  absent.clear();
  flaky.clear();
  rare.clear();
  mock_notifications.clear();
  Serial.out.clear();
  mock_subscribed = true;
}

static int scenarioMissing();
static int scenarioWrap();

int main(int argc, char** argv) {
  mock_ina = ina_world;
  if (argc > 1 && !strcmp(argv[1], "missing")) return scenarioMissing();
  if (argc > 1 && !strcmp(argv[1], "wrap")) return scenarioWrap();

  // ---------------------------------------------------- 1. start-up
  resetWorld();
  bool all = tr.begin();
  CHECK(all, "all four sensors should be found");
  CHECK(mock_name == "G8-SolarTracker", "name %s", mock_name.c_str());
  CHECK(store_size == 11520, "8 days in PSRAM, got %u", (unsigned)store_size);
  CHECK(Serial.out.find("H fw=ble1 boot=3F2A91C0") != std::string::npos, "status on Serial: %s", Serial.out.c_str());
#if MOCK_CORE_MAJOR < 4
  CHECK(mock_local_mtu == 185, "local MTU %u", mock_local_mtu);
  CHECK(mock_adv_starts == 1, "advertising started %d", mock_adv_starts);
#endif

  // ---------------------------------------------------- 2. nobody connected: nothing sent, minutes kept
  Assembler as;
  runUntil(5000 + 3 * 60000 + 10, as);
  CHECK(as.lines.empty(), "%zu lines with no phone", as.lines.size());
  CHECK(newest == 3, "3 minutes kept, newest %u", (unsigned)newest);

  // ---------------------------------------------------- 3. phone connects (small packets)
  phoneConnect(23);
  runUntil(mock_millis + 2500, as);
  int nh = 0, nl = 0;
  for (auto& l : as.lines) { nh += l[0] == 'H'; nl += l[0] == 'L'; }
  CHECK(nh == 1, "one status line 1.5 s after connect, got %d", nh);
  CHECK(nl >= 2, "live lines once a second, got %d", nl);
  CHECK(as.max_piece <= 20, "pieces fit a 23-byte MTU: %zu", as.max_piece);
  std::string hl;
  for (auto& l : as.lines) if (l[0] == 'H') hl = l;
  auto h = fields(hl);
  CHECK(h["rec"] == "3" && h["keep"] == "11520" && h["trk"] == "ok" && h["mot"] == "ok" && h["boot"] == "3F2A91C0",
        "status: %s", hl.c_str());

  // ---------------------------------------------------- 4. the page asks for what it missed
  as.lines.clear();
  phoneWrite("since 0");
  runUntil(mock_millis + 1500, as);  // 20-byte packets: one record every 300 ms
  std::vector<std::string> m;
  for (auto& l : as.lines) if (l[0] == 'M') m.push_back(l);
  CHECK(m.size() == 3, "3 kept minutes resent, got %zu", m.size());
  for (size_t i = 0; i < m.size(); i++) {
    bool ok;
    auto f = fields(m[i], &ok);
    CHECK(ok, "checksum: %s", m[i].c_str());
    CHECK(f["seq"] == std::to_string(i + 1), "seq order: %s", m[i].c_str());
  }

  // ---------------------------------------------------- 5. bigger packets; 30 minutes of data
  phoneConnect(185);
  as.lines.clear();
  as.max_piece = 0;
  phoneWrite("since 3");
  uint32_t t0 = mock_millis;
  runUntil(t0 + 30 * 60000, as);
  CHECK(as.max_piece <= 182 && as.max_piece > 20, "pieces up to MTU-3: %zu", as.max_piece);
  m.clear();
  nl = 0;
  for (auto& l : as.lines) { if (l[0] == 'M') m.push_back(l); nl += l[0] == 'L'; }
  CHECK(m.size() == 30, "30 minute records, got %zu", m.size());
  int bad_sum = 0;
  for (auto& l : as.lines) bad_sum += !sumOk(l);
  CHECK(bad_sum == 0, "%d lines without a valid checksum", bad_sum);
  CHECK(nl >= 1795 && nl <= 1801, "about one live line a second: %d", nl);
  double worst[NCH] = {0, 0, 0, 0};
  const uint8_t addr[NCH] = {0x41, 0x40, 0x43, 0x42};
  uint32_t prev_seq = 3;
  for (auto& line : m) {
    bool ok;
    auto f = fields(line, &ok);
    CHECK(ok, "checksum %s", line.c_str());
    uint32_t seq = (uint32_t)num(f, "seq");
    CHECK(seq == prev_seq + 1, "seq %u after %u", seq, prev_seq);
    prev_seq = seq;
    uint32_t start = (uint32_t)llround(num(f, "up") * 1000);
    CHECK(num(f, "n") >= 615 && num(f, "n") <= 620, "about 618 readings a minute: %s", f["n"].c_str());
    for (int c = 0; c < NCH; c++) {
      double want = trueMean(addr[c], start, 60000), got = num(f, kName[c]);
      double rel = fabs(got - want) / want;
      worst[c] = std::max(worst[c], rel);
      CHECK(rel < (c == MOT ? 0.06 : 0.005), "%s %.1f vs true %.1f (%s)", kName[c], got, want, line.c_str());
    }
    CHECK(fabs(num(f, "use") - (num(f, "ard") + num(f, "mot"))) <= 0.11, "use = ard + mot: %s", line.c_str());
    CHECK(fabs(num(f, "V") - 5.0) < 1e-6, "supply volts %s", f["V"].c_str());
    CHECK(f["run"] == "0" && f["p"] == "A" && f["sun"] == "97" && !f.count("srv"), "%s", line.c_str());
  }
  printf("worst minute-mean error over 30 min: trk %.3f%%  fix %.3f%%  ard %.3f%%  mot %.2f%% (servo pulses)\n",
         100 * worst[TRK], 100 * worst[FIX], 100 * worst[ARD], 100 * worst[MOT]);
  // Save the stream and the true minute means for the receiver's end-to-end test.
  {
    std::ofstream o("e2e_notifications.txt");
    for (auto& l : as.lines) o << l << "\n";
    std::ofstream e("e2e_expected.json");
    e << "{\"records\": [";
    for (size_t i = 0; i < m.size(); i++) {
      auto f = fields(m[i]);
      uint32_t start = (uint32_t)llround(num(f, "up") * 1000);
      char b[256];
      snprintf(b, sizeof b, "%s{\"seq\": %s, \"trk\": %.4f, \"fix\": %.4f, \"ard\": %.4f, \"mot\": %.4f}", i ? ", " : "",
               f["seq"].c_str(), trueMean(0x41, start, 60000), trueMean(0x40, start, 60000), trueMean(0x43, start, 60000),
               trueMean(0x42, start, 60000));
      e << b;
    }
    e << "]}\n";
  }

  // ---------------------------------------------------- 6. a run starts mid-minute
  as.lines.clear();
  uint32_t t_run = mock_millis + 30500;  // half-way into a minute
  runUntil(t_run, as);
  phoneWrite("RUN 900 ");
  runUntil(t_run + 200, as);
  CHECK(run == 900 && minute_start >= t_run, "run 900 starts a fresh minute (start %u, cmd %u)", (unsigned)minute_start, (unsigned)t_run);
  uint32_t before = newest;
  runUntil(t_run + 60000 + 200, as);
  CHECK(newest == before + 1, "one record in the first minute of run 900");
  bool ok;
  std::string lastM;
  for (auto& l : as.lines) if (l[0] == 'M') lastM = l;
  auto fm = fields(lastM, &ok);
  CHECK(fm["run"] == "900" && fabs(num(fm, "up") * 1000 - t_run) < 200, "first run-900 minute starts at the command: %s", lastM.c_str());
  phoneWrite("panel b");
  runUntil(mock_millis + 61000, as);
  for (auto& l : as.lines) if (l[0] == 'M') lastM = l;
  fm = fields(lastM, &ok);
  CHECK(fm["p"] == "B", "panel B: %s", lastM.c_str());
  phoneWrite("run 0");
  phoneWrite("panel A");
  runUntil(mock_millis + 200, as);
  CHECK(run == 0 && panel == 'A', "back to run 0, panel A");

  // ---------------------------------------------------- 7. commands that must be ignored
  int run_before = run;
  for (const char* bad : {"run -1", "run 1000", "run", "panel c", "since -3", "hello", "", "runner 5", "run 12abc", "run  ", "since x"}) {
    phoneWrite(bad);
    runUntil(mock_millis + 200, as);
    CHECK(run == run_before && panel == 'A', "'%s' changed run/panel", bad);
  }
  CHECK(want_resend.load() == 0 && resend_next == 0, "no resend from a bad command");

  // ---------------------------------------------------- 8. phone leaves and comes back
  phoneDisconnect();
#if MOCK_CORE_MAJOR < 4
  CHECK(mock_adv_starts == 2, "advertising restarted after disconnect (%d)", mock_adv_starts);
#endif
  as.lines.clear();
  uint32_t had = newest;
  runUntil(mock_millis + 5 * 60000, as);
  CHECK(as.lines.empty(), "nothing sent while away (%zu)", as.lines.size());
  CHECK(newest == had + 5, "5 minutes kept while away");
  phoneConnect(185);
  phoneWrite(("since " + std::to_string(had)).c_str());
  runUntil(mock_millis + 2500, as);  // paced: 300 ms a record when the packet size is unknown
  int got = 0;
  for (auto& l : as.lines) if (l[0] == 'M') got++;
  CHECK(got == 5, "the 5 missed minutes arrive on request, got %d", got);

  // ---------------------------------------------------- 9. not subscribed yet: sends are harmless
  mock_subscribed = false;
  runUntil(mock_millis + 3000, as);
  mock_subscribed = true;

  // ---------------------------------------------------- 10. servo position given (optional API)
  as.lines.clear();
  uint32_t t_s = mock_millis;
  for (uint32_t k = 0; k < 60; k++) {
    tr.setServo(90 + (int)(k / 10));  // moves every 10 s
    runUntil(t_s + (k + 1) * 1000, as);
  }
  runUntil(t_s + 61000, as);
  lastM.clear();
  for (auto& l : as.lines) if (l[0] == 'M') lastM = l;
  fm = fields(lastM, &ok);
  CHECK(fm.count("srv") && fm["mov"] == "1", "servo and moved flag: %s", lastM.c_str());
  std::string lastL;
  for (auto& l : as.lines) if (l[0] == 'L') lastL = l;
  CHECK(fields(lastL).count("srv"), "servo in live line: %s", lastL.c_str());

  // ---------------------------------------------------- 11. Serial gets the minute lines
  CHECK(Serial.out.find("[tx] M boot=3F2A91C0 seq=") != std::string::npos, "minute lines on Serial");

  printf("%s: %d checks, %d failed (core %d BLE API)\n", failures ? "FAILED" : "PASSED", checks, failures,
         MOCK_CORE_MAJOR);
  return failures ? 1 : 0;
}

// A sensor that never answered, and one that fails 10 % of its reads.
static int scenarioMissing() {
  resetWorld();
  absent[0x40] = true;  // fixed panel's INA219 not connected
  flaky[0x42] = true;   // motor INA219: loose wire
  bool all = tr.begin();
  rare[0x41] = true;    // tracked INA219 answers about 6 times a minute after start-up
  CHECK(!all, "begin() reports a missing sensor");
  CHECK(Serial.out.find("fix=missing") != std::string::npos && Serial.out.find("mot=ok") != std::string::npos,
        "status names the missing sensor: %s", Serial.out.c_str());
  Assembler as;
  phoneConnect(185);
  runUntil(mock_millis + 2 * 60000 + 100, as);
  std::string lastM;
  for (auto& l : as.lines) if (l[0] == 'M') lastM = l;
  bool ok;
  auto f = fields(lastM, &ok);
  CHECK(ok && !f.count("fix") && f.count("use"), "fix left out, use kept: %s", lastM.c_str());
  CHECK(!f.count("trk"), "a sensor read only a few times in the minute counts as missing: %s", lastM.c_str());
  CHECK(num(f, "n") >= 615, "readings still counted: %s", f["n"].c_str());
  uint32_t start = (uint32_t)llround(num(f, "up") * 1000);
  double want = trueMean(0x42, start, 60000), got = num(f, "mot");
  CHECK(fabs(got - want) / want < 0.10, "motor mean from the reads that worked: %.1f vs %.1f", got, want);
  printf("%s: %d checks, %d failed (missing/flaky sensors)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}

// No PSRAM: 1 day in RAM. After 25 h with no phone the oldest hour is gone;
// "since 0" resends from the oldest minute still kept.
static int scenarioWrap() {
  resetWorld();
  mock_psram = false;
  tr.begin();
  CHECK(store_size == 1440, "1 day in RAM without PSRAM: %u", (unsigned)store_size);
  Assembler as;
  runUntil(mock_millis + 1500u * 60000u + 100, as);
  CHECK(newest == 1500, "1500 minutes made: %u", (unsigned)newest);
  CHECK(oldestKept() == 61 && kept(60) == nullptr && kept(61) != nullptr && kept(1500) != nullptr, "ring keeps 61..1500");
  phoneConnect(185);
  phoneWrite("since 0");
  runUntil(mock_millis + 600 * 1000, as);  // 1440 records: 140 s with big packets, 560 s paced (300 ms, i.e. every 4th update)
  std::vector<uint32_t> seqs;
  for (auto& l : as.lines) if (l[0] == 'M') seqs.push_back((uint32_t)num(fields(l), "seq"));
  CHECK(!seqs.empty() && seqs.front() == 61, "resend starts at the oldest kept: %u", seqs.empty() ? 0 : seqs.front());
  std::vector<uint32_t> old_ones, new_ones;  // new minutes go out live while the old ones are resent
  for (uint32_t s : seqs) (s <= 1500 ? old_ones : new_ones).push_back(s);
  CHECK(old_ones.size() == 1440, "all 1440 kept minutes resent, got %zu", old_ones.size());
  for (size_t i = 1; i < old_ones.size(); i++) CHECK(old_ones[i] == old_ones[i - 1] + 1, "in order at %zu", i);
  CHECK(new_ones.size() >= 2 && new_ones[0] == 1501, "live minutes still sent during the resend (%zu)", new_ones.size());
  printf("%s: %d checks, %d failed (1-day ring, wrap-round)\n", failures ? "FAILED" : "PASSED", checks, failures);
  return failures ? 1 : 0;
}
