// transmission.cpp - Bluetooth LE data link for the tracker. See transmission.h.
// EEE3035 Group 8, data link (AM), 1 Dec 2026.
#include "transmission.h"

#include <Adafruit_INA219.h>
#include <Wire.h>
#include <math.h>
#include <stdarg.h>

#include <atomic>
#if __has_include(<esp_random.h>)
#include <esp_random.h>
#endif

// ------------------------------------------------------------------ settings
// INA219 addresses as labelled in power_monitor.h (0 = not fitted).
enum { TRK, FIX, ARD, MOT, NCH };
static const uint8_t kAddress[NCH] = {
    0x41,  // TRK "Tracking System": the tracked panel
    0x40,  // FIX "Solar Panel": the fixed reference panel
    0x43,  // ARD "Arduino": the Nano's supply branch   } the tracker's own
    0x42,  // MOT "Motor": the servo's supply branch     } use = ARD + MOT
};
static const char* const kName[NCH] = {"trk", "fix", "ard", "mot"};

static const uint32_t kLiveMs = 1000;     // a live line every second
static const uint32_t kMinuteMs = 60000;  // a record every minute
static const uint32_t kMinSamples = 20;   // a minute with fewer readings is not logged

// ------------------------------------------------------------- power sensors
static Adafruit_INA219 ina[NCH] = {Adafruit_INA219(kAddress[TRK]), Adafruit_INA219(kAddress[FIX]),
                                   Adafruit_INA219(kAddress[ARD]), Adafruit_INA219(kAddress[MOT])};
static bool found[NCH];  // answered at begin()
static float live_volts = NAN, minute_volts = NAN;  // latest supply voltage (V) this second / minute

// Mean power of each sensor (mW) since clear().
struct Mean {
  double sum[NCH];
  uint32_t n[NCH];
  void clear() {
    for (int c = 0; c < NCH; c++) { sum[c] = 0; n[c] = 0; }
  }
  void add(int c, float mw) { sum[c] += mw; n[c]++; }
  float get(int c) const { return n[c] ? float(sum[c] / n[c]) : NAN; }
};
static Mean live_mean, minute_mean;

// ------------------------------------------------------------ minute records
struct Record {
  uint32_t seq;       // 1, 2, 3, ... since power-on
  uint32_t start_ms;  // millis() when the minute started
  float mw[NCH];      // minute means (mW); NAN = that sensor gave nothing
  float volts;        // supply voltage (V) at the end of the minute
  int16_t sun;        // sun angle at the end of the minute, as Chimdi's code has it
  int16_t servo;      // servo position at the end of the minute; -1 = not given
  uint16_t samples;   // readings in the minute (about 618 at 97 ms)
  uint16_t run;       // test run id from the phone (0 = no test)
  char panel;         // panel on the tracker, A or B
  bool moved;         // the servo moved during the minute
};
static Record* store = nullptr;  // ring of the newest records
static uint32_t store_size = 0;
static uint32_t newest = 0;      // seq of the newest record (0 = none yet)

static uint32_t oldestKept() { return newest > store_size ? newest - store_size + 1 : 1; }
static const Record* kept(uint32_t seq) {
  if (store_size == 0 || seq < oldestKept() || seq > newest) return nullptr;
  return &store[(seq - 1) % store_size];
}

// --------------------------------------------------------------------- state
static uint32_t boot_id;  // random per power-on, so the phone can tell restarts apart
static uint32_t live_start, minute_start, samples;
static int sun = -1, servo = -1;
static bool servo_given = false, moved = false;
static int run = 0;
static char panel = 'A';
static uint32_t resend_next = 0, resend_last = 0;  // missed records being sent again
static uint32_t resend_at = 0;                     // millis() of the last one

// Set by the Bluetooth task, read in update().
static std::atomic<uint32_t> status_at{0};    // millis() when a status line is due (0 = none)
static std::atomic<int> want_run{0};
static std::atomic<char> want_panel{'A'};
static std::atomic<uint32_t> want_resend{0};  // send kept records from this seq (0 = no)

// -------------------------------------------------- commands from the phone
static void handleCommand(const char* text, size_t len) {
  char cmd[40];
  size_t n = 0;
  for (size_t i = 0; i < len && n < sizeof cmd - 1; i++) {
    const char ch = text[i];
    if (ch == '\r' || ch == '\n') break;
    if (n == 0 && ch == ' ') continue;
    cmd[n++] = (char)tolower((unsigned char)ch);
  }
  while (n > 0 && cmd[n - 1] == ' ') n--;
  cmd[n] = '\0';
  if (strcmp(cmd, "panel a") == 0) want_panel = 'A';
  else if (strcmp(cmd, "panel b") == 0) want_panel = 'B';
  else if (strncmp(cmd, "run ", 4) == 0 || strncmp(cmd, "since ", 6) == 0) {
    const bool is_run = cmd[0] == 'r';
    const char* digits = cmd + (is_run ? 4 : 6);
    char* end;
    const long v = strtol(digits, &end, 10);
    if (end != digits && *end == '\0' && v >= 0) {
      if (is_run && v <= 999) want_run = (int)v;
      if (!is_run) want_resend = (uint32_t)v + 1;
    }
  }
  status_at = millis() | 1;  // every command is answered with a status line
}

// ------------------------------------------------------------ Bluetooth link
// A Nordic UART service (the one BLE terminal apps know). Three functions
// hide the BLE library, whose API changed in ESP32 core 4.0:
//   linkBegin(name)  linkUp()  linkSend(text)
#if ESP_ARDUINO_VERSION_MAJOR >= 4
#include <BLE.h>

static BLEStream uart;  // core 4: NUS built in; splits writes to fit the link

static void linkBegin(const char* name) {
  uart.onConnect([](const BLEConnInfo&) { status_at = (millis() + 1500) | 1; });
  uart.onPeerData([](const BLEConnInfo&, const uint8_t* data, size_t len) {
    handleCommand((const char*)data, len);
  });
  uart.begin(name);
}
static bool linkUp() { return uart.isConnected(); }
static bool linkFast() { return false; }  // BLEStream hides the packet size: pace for the smallest
static void linkSend(const char* text) {
  while (uart.available()) uart.read();  // commands arrive in onPeerData
  if (uart.isConnected()) uart.write((const uint8_t*)text, strlen(text));
}

#else  // cores 2.x and 3.x
#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>

static const char* kServiceUuid = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";
static const char* kRxUuid = "6e400002-b5a3-f393-e0a9-e50e24dcca9e";  // phone -> board
static const char* kTxUuid = "6e400003-b5a3-f393-e0a9-e50e24dcca9e";  // board -> phone
static BLECharacteristic* tx = nullptr;
static std::atomic<bool> link_up{false};
static std::atomic<uint16_t> link_mtu{23};

class ServerEvents : public BLEServerCallbacks {
  using BLEServerCallbacks::onConnect;
  using BLEServerCallbacks::onDisconnect;
  void onConnect(BLEServer*) override {
    link_mtu = 23;
    link_up = true;
    status_at = (millis() + 1500) | 1;  // once the phone has subscribed
  }
  void onDisconnect(BLEServer*) override {
    link_up = false;
    BLEDevice::startAdvertising();  // so the phone can find it again
  }
#if defined(CONFIG_BLUEDROID_ENABLED)  // core 2 on the S3
  void onMtuChanged(BLEServer*, esp_ble_gatts_cb_param_t* param) override { link_mtu = param->mtu.mtu; }
#elif defined(CONFIG_NIMBLE_ENABLED)  // core 3 on the S3
  void onMtuChanged(BLEServer*, ble_gap_conn_desc*, uint16_t mtu) override { link_mtu = mtu; }
#endif
};

class CommandEvents : public BLECharacteristicCallbacks {
  using BLECharacteristicCallbacks::onWrite;
  void onWrite(BLECharacteristic* c) override {
    auto value = c->getValue();  // std::string on core 2, String on core 3
    handleCommand(value.c_str(), value.length());
  }
};

static void linkBegin(const char* name) {
  BLEDevice::init(name);
  BLEDevice::setMTU(185);  // allow bigger packets if the phone agrees
  BLEServer* server = BLEDevice::createServer();
  server->setCallbacks(new ServerEvents());
  BLEService* service = server->createService(kServiceUuid);
  tx = service->createCharacteristic(kTxUuid, BLECharacteristic::PROPERTY_NOTIFY);
#if !defined(CONFIG_NIMBLE_ENABLED)
  tx->addDescriptor(new BLE2902());  // lets the phone switch notifications on (NimBLE adds it itself)
#endif
  BLECharacteristic* rx = service->createCharacteristic(
      kRxUuid, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  rx->setCallbacks(new CommandEvents());
  service->start();
  BLEAdvertising* adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(kServiceUuid);
  adv->setScanResponse(true);  // the name goes in the scan response
  BLEDevice::startAdvertising();
}
static bool linkUp() { return link_up; }
static bool linkFast() { return link_mtu.load() >= 100; }  // a whole line per packet
// Sends a line in pieces that fit the link (20 bytes unless the phone agreed
// bigger packets); the page joins them up again at the '\n'.
static void linkSend(const char* text) {
  if (!link_up || tx == nullptr) return;
  const size_t len = strlen(text);
  size_t piece = link_mtu.load() - 3;
  if (piece < 20) piece = 20;
  for (size_t off = 0; off < len; off += piece) {
    const size_t n = (len - off < piece) ? len - off : piece;
    tx->setValue((uint8_t*)(text + off), n);
    tx->notify();
  }
}
#endif

// -------------------------------------------------------------- text lines
struct Line {
  char text[224];
  size_t len = 0;
  Line() { text[0] = '\0'; }
  void add(const char* fmt, ...) {
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(text + len, sizeof text - len, fmt, ap);
    va_end(ap);
    if (n > 0) len = (len + n < sizeof text) ? len + n : sizeof text - 1;
  }
};

// The tracker's own use: every fitted consumption sensor (unknown if one gave nothing).
static float ownUse(const float mw[NCH]) {
  if (!kAddress[ARD] && !kAddress[MOT]) return NAN;
  float sum = 0;
  for (int c = ARD; c <= MOT; c++) {
    if (!kAddress[c]) continue;
    if (isnan(mw[c])) return NAN;
    sum += mw[c];
  }
  return sum;
}

static void addPowers(Line& l, const float mw[NCH], float v) {
  for (int c = 0; c < NCH; c++)
    if (!isnan(mw[c])) l.add(" %s=%.1f", kName[c], mw[c]);
  const float use = ownUse(mw);
  if (!isnan(use)) l.add(" use=%.1f", use);
  if (!isnan(v)) l.add(" V=%.3f", v);
}

// Ends a line with "*XX\n": XX = XOR of every character before the '*', so
// the page can drop a line that lost a piece on the way.
static void finish(Line& l) {
  uint8_t x = 0;
  for (size_t i = 0; i < l.len; i++) x ^= (uint8_t)l.text[i];
  l.add("*%02X\n", x);
}

// "M boot=.. seq=.. up=.. n=.. trk=.. ... run=.. p=A*XX"
static void formatRecord(const Record& r, Line& l) {
  l.add("M boot=%08lX seq=%lu up=%.1f n=%u", (unsigned long)boot_id, (unsigned long)r.seq, r.start_ms / 1000.0,
        (unsigned)r.samples);
  addPowers(l, r.mw, r.volts);
  l.add(" sun=%d", r.sun);
  if (r.servo >= 0) l.add(" srv=%d mov=%d", r.servo, r.moved ? 1 : 0);
  l.add(" run=%u p=%c", (unsigned)r.run, r.panel);
  finish(l);
}

static void formatStatus(Line& l) {
  l.add("H fw=ble1 boot=%08lX up=%.1f rec=%lu keep=%lu run=%d p=%c", (unsigned long)boot_id,
        millis() / 1000.0, (unsigned long)newest, (unsigned long)store_size, run, panel);
  for (int c = 0; c < NCH; c++)
    if (kAddress[c]) l.add(" %s=%s", kName[c], found[c] ? "ok" : "missing");
  finish(l);
}

// ------------------------------------------------------------------ minutes
static void startMinute(uint32_t at) {
  minute_mean.clear();
  minute_volts = NAN;
  samples = 0;
  moved = false;
  minute_start = at;
}

static void closeMinute(uint32_t now) {
  if (samples >= kMinSamples) {
    Record r;
    r.seq = newest + 1;
    r.start_ms = minute_start;
    for (int c = 0; c < NCH; c++)  // a sensor read fewer than kMinSamples times counts as missing
      r.mw[c] = minute_mean.n[c] >= kMinSamples ? minute_mean.get(c) : NAN;
    r.volts = minute_volts;
    r.sun = (int16_t)sun;
    r.servo = servo_given ? (int16_t)servo : (int16_t)-1;
    r.samples = samples > 65535 ? 65535 : (uint16_t)samples;
    r.run = (uint16_t)run;
    r.panel = panel;
    r.moved = moved;
    if (store_size > 0) store[(r.seq - 1) % store_size] = r;
    newest = r.seq;
    Line l;
    formatRecord(r, l);
    linkSend(l.text);
    Serial.print("\n[tx] ");
    Serial.print(l.text);
  }
  // The next minute starts 60 s after this one did (no drift), or now if
  // update() was not called for a whole minute.
  const uint32_t next = minute_start + kMinuteMs;
  startMinute(now - next >= kMinuteMs ? now : next);
}

// ------------------------------------------------------------- Transmission
Transmission::Transmission() {}

bool Transmission::begin(const char* name) {
  // Power sensors: Adafruit's 32 V / 2 A setting, 0.1 mA steps.
  bool all_found = true;
  for (int c = 0; c < NCH; c++) {
    found[c] = kAddress[c] != 0 && ina[c].begin();
    if (kAddress[c] != 0 && !found[c]) all_found = false;
  }

  // Minute store: 8 days in PSRAM (the Nano ESP32 has 8 MB), else 1 day in RAM.
  store_size = 8 * 1440;
  store = (Record*)ps_malloc(store_size * sizeof(Record));
  if (store == nullptr) {
    store_size = 1440;
    store = (Record*)malloc(store_size * sizeof(Record));
    if (store == nullptr) store_size = 0;
  }

  boot_id = esp_random();
  linkBegin(name);

  live_start = millis();
  startMinute(live_start);
  Line l;
  formatStatus(l);
  Serial.print("\n[tx] ");
  Serial.print(l.text);
  return all_found;
}

int Transmission::update(int sun_angle) {
  const uint32_t now = millis();
  sun = sun_angle;

  // 1. One reading of each power sensor. P = bus voltage x current: the
  //    INA219's own power register only has 2 mW steps.
  for (int c = 0; c < NCH; c++) {
    if (!found[c]) continue;
    const float v = ina[c].getBusVoltage_V();
    if (!ina[c].success()) continue;
    const float ma = ina[c].getCurrent_mA();
    if (!ina[c].success()) continue;
    live_mean.add(c, v * ma);
    minute_mean.add(c, v * ma);
    if (c == ARD || (c == MOT && !found[ARD])) live_volts = minute_volts = v;
  }
  samples++;

  // 2. Run or panel changed from the phone: drop the part-minute and start
  //    a new one, so every record belongs to one run.
  const int r = want_run.load();
  const char p = want_panel.load();
  if (r != run || p != panel) {
    run = r;
    panel = p;
    startMinute(now);
  }

  // 3. Live line once a second.
  if (now - live_start >= kLiveMs) {
    float mw[NCH];
    for (int c = 0; c < NCH; c++) mw[c] = live_mean.get(c);
    Line l;
    l.add("L up=%.1f", now / 1000.0);
    addPowers(l, mw, live_volts);
    l.add(" sun=%d", sun);
    if (servo_given) l.add(" srv=%d", servo);
    l.add(" run=%d p=%c rec=%lu", run, panel, (unsigned long)newest);
    finish(l);
    linkSend(l.text);
    live_mean.clear();
    live_volts = NAN;
    live_start += kLiveMs;  // keeps an average of one a second
    if (now - live_start >= kLiveMs) live_start = now;
  }

  // 4. Record once a minute.
  if (now - minute_start >= kMinuteMs) closeMinute(now);

  // 5. Status line, and the missed records, when the phone asks.
  const uint32_t due = status_at.load();
  if (due != 0 && (int32_t)(now - due) >= 0) {
    status_at = 0;
    Line l;
    formatStatus(l);
    linkSend(l.text);
  }
  const uint32_t from = want_resend.exchange(0);
  if (from != 0) {
    resend_next = from;
    resend_last = newest;
  }
  // One record at a time, paced to the link: about 10 a second with big
  // packets, 2.5 a second with 20-byte ones (no queue for the stack to overflow).
  if (resend_next != 0 && now - resend_at >= (linkFast() ? 90u : 300u)) {
    resend_at = now;
    if (resend_next < oldestKept()) resend_next = oldestKept();
    const Record* rec = kept(resend_next);
    if (linkUp() && rec != nullptr && resend_next <= resend_last) {
      Line l;
      formatRecord(*rec, l);
      linkSend(l.text);
      resend_next++;
    } else {
      resend_next = 0;  // done, nothing kept, or the phone has gone
    }
  }
  return linkUp() ? 1 : 0;
}

void Transmission::setServo(int position) {
  if (servo_given && position != servo) moved = true;
  servo = position;
  servo_given = true;
}

bool Transmission::connected() { return linkUp(); }
