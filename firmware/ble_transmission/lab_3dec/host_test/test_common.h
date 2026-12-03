// Shared parts of the host tests: the mocks' globals, a simulated tracker
// world (panels, Arduino branch, servo current pulses, photodiodes), the
// phone side of the Bluetooth link, and line helpers. Include once per test.
#pragma once
#include <Adafruit_INA219.h>
#include <Arduino.h>
#include <BLEDevice.h>
#include <Servo.h>
#include <Wire.h>

#include <algorithm>
#include <map>
#include <sstream>
#include <vector>

// ------------------------------------------------------------- mock globals
uint32_t mock_millis = 0;
long mock_delay_calls = 0;
int (*mock_analog)(uint8_t) = nullptr;
MockSerial Serial;
TwoWire Wire;
std::function<InaWorld(uint8_t, uint32_t)> mock_ina;
int mock_ina_objects = 0;
long mock_ina_reads = 0;
std::vector<std::pair<uint32_t, int>> mock_servo_writes;
std::vector<std::string> mock_notifications;
bool mock_subscribed = true;
int mock_drop_every = 0;
int mock_descriptors = 0;
BLEServer* mock_server = nullptr;
int mock_adv_starts = 0;
std::string mock_name;
uint16_t mock_local_mtu = 23;

static int failures = 0, checks = 0;
#define CHECK(cond, ...)                                     \
  do {                                                       \
    ++checks;                                                \
    if (!(cond)) {                                           \
      ++failures;                                            \
      printf("FAIL %s:%d: %s  ", __FILE__, __LINE__, #cond); \
      printf(__VA_ARGS__);                                   \
      printf("\n");                                          \
    }                                                        \
  } while (0)

// ------------------------------------------------------- the simulated world
// True values. 0x41 tracked panel, 0x40 fixed panel, 0x43 Arduino branch
// (5 V, 60 mA), 0x42 servo branch: 10 mA holding, 210 mA for 50 ms after
// each servo step (pulse_times).
static std::vector<uint32_t> pulse_times;
static std::map<uint8_t, bool> absent, flaky, rare;
static std::map<uint8_t, uint32_t> dies_at;  // stops answering from this millis()
inline double vOf(uint8_t a, uint32_t ms) {
  const double t = ms / 1000.0;
  switch (a) {
    case 0x41: return 4.0 + 0.5 * sin(2 * M_PI * t / 600.0);
    case 0x40: return 3.8;
    default: return 5.0;
  }
}
inline double maOf(uint8_t a, uint32_t ms) {
  const double t = ms / 1000.0;
  switch (a) {
    case 0x41: return 150 + 50 * sin(2 * M_PI * t / 300.0);
    case 0x40: return 120 + 10 * sin(2 * M_PI * t / 120.0);
    case 0x43: return 60;
    case 0x42: {
      auto it = std::upper_bound(pulse_times.begin(), pulse_times.end(), ms);
      const bool pulse = it != pulse_times.begin() && ms - *(it - 1) < 50;
      return pulse ? 210 : 10;
    }
  }
  return 0;
}
static uint32_t rng = 12345;
inline InaWorld inaWorld(uint8_t a, uint32_t ms) {
  if (absent[a]) return {false, false, 0, 0};
  bool ok = !(dies_at.count(a) && ms >= dies_at[a]);
  if (flaky[a]) { rng = rng * 1103515245u + 12345u; ok = (rng >> 16) % 10 != 0; }  // 10 % of reads fail
  if (rare[a]) { rng = rng * 1103515245u + 12345u; ok = (rng >> 16) % 100 == 0; }   // 99 % fail
  return {true, ok, (float)vOf(a, ms), (float)maOf(a, ms)};
}
inline double trueMean(uint8_t a, uint32_t start, uint32_t len) {
  double s = 0;
  for (uint32_t t = start; t != start + len; t++) s += vOf(a, t) * maOf(a, t);
  return s / len;
}

// --------------------------------------------------------------- the phone
// Connects, then (like Chrome) asks for bigger packets: the agreed size is
// the smaller of the phone's and the board's (mock_local_mtu).
inline void phoneConnect(uint16_t phone_mtu = 517) {
  esp_ble_gatts_cb_param_t p;
  mock_server->callbacks->onConnect(mock_server);
  mock_server->callbacks->onConnect(mock_server, &p);
  if (phone_mtu > 23) {
    p.mtu.conn_id = 0;
    p.mtu.mtu = std::min(phone_mtu, mock_local_mtu);
    mock_server->callbacks->onMtuChanged(mock_server, &p);
  }
}
inline void phoneDisconnect() {
  esp_ble_gatts_cb_param_t p;
  mock_server->callbacks->onDisconnect(mock_server);
  mock_server->callbacks->onDisconnect(mock_server, &p);
}
inline void phoneWrite(const std::string& text) {
  esp_ble_gatts_cb_param_t p;
  BLECharacteristic* rx = mock_server->service->chars[1];
  rx->value = text;
  rx->callbacks->onWrite(rx, &p);  // what BLECharacteristic::handleGATTServerEvent calls
}

// Joins notification pieces back into lines, as the web page does.
struct Assembler {
  std::string buf;
  std::vector<std::string> lines;
  std::vector<uint32_t> times;  // mock_millis when each line arrived
  size_t max_piece = 0;
  void take() {
    for (auto& p : mock_notifications) {
      max_piece = std::max(max_piece, p.size());
      buf += p;
    }
    mock_notifications.clear();
    size_t i;
    while ((i = buf.find('\n')) != std::string::npos) {
      lines.push_back(buf.substr(0, i));
      times.push_back(mock_millis);
      buf.erase(0, i + 1);
    }
  }
  void clear() {
    lines.clear();
    times.clear();
  }
  std::vector<std::string> of(char type) const {
    std::vector<std::string> r;
    for (auto& l : lines)
      if (!l.empty() && l[0] == type) r.push_back(l);
    return r;
  }
};

// Every line ends in "*XX": XOR of everything before the '*'.
inline bool sumOk(const std::string& line) {
  const size_t star = line.rfind('*');
  if (star == std::string::npos || line.size() != star + 3) return false;
  uint8_t x = 0;
  for (size_t i = 0; i < star; i++) x ^= (uint8_t)line[i];
  return strtoul(line.c_str() + star + 1, nullptr, 16) == x;
}
inline std::map<std::string, std::string> fields(const std::string& line) {
  std::map<std::string, std::string> f;
  if (line.size() < 2) return f;
  const size_t star = line.rfind('*');
  std::istringstream in(line.substr(2, star == std::string::npos ? std::string::npos : star - 2));
  std::string tok;
  while (in >> tok) {
    const size_t e = tok.find('=');
    if (e != std::string::npos) f[tok.substr(0, e)] = tok.substr(e + 1);
  }
  return f;
}
inline double num(const std::map<std::string, std::string>& f, const char* k) {
  auto it = f.find(k);
  return it == f.end() ? NAN : atof(it->second.c_str());
}
