// transmission.cpp - see transmission.h. EEE3035 Group 8, data link (AM).
#include "transmission.h"

#include <esp_random.h>

// ---------------------------------------------------------------- PowerAverage
PowerAverage::PowerAverage() { clear(); }

void PowerAverage::clear() {
    for (int ch = 0; ch < CH_COUNT; ch++) {
        _sum[ch] = 0;
        _count[ch] = 0;
    }
}

void PowerAverage::add(int channel, float power_mw) {
    _sum[channel] += power_mw;
    _count[channel]++;
}

int PowerAverage::count(int channel) const { return _count[channel]; }

float PowerAverage::mean(int channel) const {
    return _count[channel] > 0 ? (float)(_sum[channel] / _count[channel]) : NAN;
}

// ----------------------------------------------------------------- MinuteStore
void MinuteStore::add(MinuteRecord& record) {
    record.seq = ++_newest;
    _records[(record.seq - 1) % CAPACITY] = record;
}

const MinuteRecord* MinuteStore::get(uint32_t seq) const {
    if (seq < oldest() || seq > _newest) return nullptr;
    return &_records[(seq - 1) % CAPACITY];
}

uint32_t MinuteStore::newest() const { return _newest; }

uint32_t MinuteStore::oldest() const { return _newest > CAPACITY ? _newest - CAPACITY + 1 : 1; }

// ---------------------------------------------------------------- Transmission
Transmission::Transmission(PowerMonitor& power, SolarTracker& tracker, ServoDriver& servo)
    : _power(power), _tracker(tracker), _servo(servo) {}

void Transmission::begin(const char* name) {
    _ble.begin(name);
    _boot_id = esp_random();  // after the radio is on: then it is truly random

    const uint32_t now = millis();
    _second_start = now;
    startMinute(now);
    _servo_position = _servo.getPosition();
    readSensors();      // so the status line knows which sensors answer
    sendStatus(true);   // to Serial (no phone yet)
}

int Transmission::update(int /* unused */) {
    const uint32_t now = millis();

    if (now - _minute_start >= 60000) closeMinute(now);  // before commands: a run change can't drop a full minute
    String command;
    while (_ble.readCommand(command)) handleCommand(command, now);
    if (now - _second_start >= 1000) sendLive(now);
    readSensors();
    resendOne(now);

    return _ble.connected() ? 1 : 0;
}

// One reading of each INA219 (through PowerMonitor) and of the servo position.
void Transmission::readSensors() {
    for (int ch = 0; ch < CH_COUNT; ch++) {
        Reading reading;
        if (!_power.getReading(ch, reading)) {
            if (_failures[ch] < MISSING_AFTER) _failures[ch]++;
            continue;
        }
        _failures[ch] = 0;
        _second.add(ch, reading.power);
        _minute.add(ch, reading.power);
        if (ch == CH_ARDUINO) _volts = reading.bus_voltage;  // the supply the Nano runs from
    }
    _samples++;

    const int position = _servo.getPosition();
    if (position != _servo_position) _moved = true;
    _servo_position = position;
}

// run <0-999>, panel A, panel B, since <seq>, status. Every command is
// answered with a status line. A new run or panel starts a new minute, so
// each minute belongs to one run.
void Transmission::handleCommand(String command, uint32_t now) {
    command.trim();
    command.toLowerCase();
    int run = _run;
    char panel = _panel;

    if (command == "panel a") {
        panel = 'A';
    } else if (command == "panel b") {
        panel = 'B';
    } else if (command.startsWith("run ") && isNumber(command.substring(4), 3)) {
        run = command.substring(4).toInt();
    } else if (command.startsWith("since ") && isNumber(command.substring(6), 9)) {
        _resend_next = command.substring(6).toInt() + 1;  // send the kept minutes after this one
    }

    if (run != _run || panel != _panel) {
        _run = run;
        _panel = panel;
        startMinute(now);
    }
    sendStatus();
}

void Transmission::startMinute(uint32_t at) {
    _minute.clear();
    _samples = 0;
    _moved = false;
    _minute_start = at;
}

void Transmission::closeMinute(uint32_t now) {
    if (_samples >= (uint32_t)MIN_READINGS) {
        MinuteRecord record;
        record.start_ms = _minute_start;
        // A channel that answered in fewer than half of the readings is left
        // out: its mean would stand for a minute it did not cover.
        for (int ch = 0; ch < CH_COUNT; ch++)
            record.power[ch] = 2 * (uint32_t)_minute.count(ch) >= _samples ? _minute.mean(ch) : NAN;
        record.volts = _minute.count(CH_ARDUINO) > 0 ? _volts : NAN;
        record.sun = _tracker.sun_angle;
        record.servo = _servo_position;
        record.moved = _moved;
        record.samples = _samples > 65535 ? 65535 : _samples;
        record.run = _run;
        record.panel = _panel;
        _store.add(record);
        send(recordLine(record), true);
    }
    // The next minute starts 60 s after this one did (no drift), or now if
    // update() was not called for a whole minute.
    const uint32_t next = _minute_start + 60000;
    startMinute(now - next >= 60000 ? now : next);
}

void Transmission::sendLive(uint32_t now) {
    float power[CH_COUNT];
    for (int ch = 0; ch < CH_COUNT; ch++) power[ch] = _second.mean(ch);
    const float volts = _second.count(CH_ARDUINO) > 0 ? _volts : NAN;
    _second.clear();
    _second_start += 1000;  // one a second on average
    if (now - _second_start >= 1000) _second_start = now;

    String line = "L up=" + String(now / 1000.0, 1);
    addPowers(line, power, volts);
    line += " sun=" + String(_tracker.sun_angle) + " srv=" + String(_servo_position);
    line += " run=" + String(_run) + " p=" + String(_panel) + " rec=" + String(_store.newest());
    send(line);
}

void Transmission::sendStatus(bool also_to_serial) {
    String line = "H fw=ble2 boot=" + hex8(_boot_id) + " up=" + String(millis() / 1000.0, 1);
    line += " rec=" + String(_store.newest()) + " keep=" + String(MinuteStore::CAPACITY);
    line += " run=" + String(_run) + " p=" + String(_panel);
    line += String(" trk=") + (_failures[CH_TRACKED] < MISSING_AFTER ? "ok" : "missing");
    line += String(" fix=") + (_failures[CH_FIXED] < MISSING_AFTER ? "ok" : "missing");
    line += String(" ard=") + (_failures[CH_ARDUINO] < MISSING_AFTER ? "ok" : "missing");
    line += String(" mot=") + (_failures[CH_MOTOR] < MISSING_AFTER ? "ok" : "missing");
    send(line, also_to_serial);
}

// One kept minute every 250 ms after a "since", so the link keeps up.
void Transmission::resendOne(uint32_t now) {
    if (_resend_next == 0 || now - _resend_ms < 250) return;
    _resend_ms = now;
    if (_resend_next < _store.oldest()) _resend_next = _store.oldest();

    const MinuteRecord* record = _store.get(_resend_next);
    if (!_ble.connected() || record == nullptr) {
        _resend_next = 0;  // done (caught up with the newest), or the phone has gone
        return;
    }
    send(recordLine(*record));
    _resend_next++;
}

// "M boot=.. seq=.. up=.. n=.. trk=.. fix=.. ard=.. mot=.. use=.. V=.. sun=.. srv=.. mov=.. run=.. p=.."
String Transmission::recordLine(const MinuteRecord& record) const {
    String line = "M boot=" + hex8(_boot_id) + " seq=" + String(record.seq);
    line += " up=" + String(record.start_ms / 1000.0, 1) + " n=" + String(record.samples);
    addPowers(line, record.power, record.volts);
    line += " sun=" + String(record.sun) + " srv=" + String(record.servo) + " mov=" + String(record.moved ? 1 : 0);
    line += " run=" + String(record.run) + " p=" + String(record.panel);
    return line;
}

// Ends the line with "*XX\n", XX = XOR of every character before the '*', so
// the phone can drop a line that lost a piece on the way.
void Transmission::send(String line, bool also_to_serial) {
    uint8_t checksum = 0;
    for (unsigned int i = 0; i < line.length(); i++) checksum ^= (uint8_t)line[i];
    char end[6];
    snprintf(end, sizeof end, "*%02X\n", checksum);
    line += end;

    _ble.send(line);
    if (also_to_serial) {
        Serial.print("[tx] ");
        Serial.print(line);
    }
}

// trk/fix = tracked/fixed panel, ard/mot = Arduino/servo branch,
// use = ard + mot (the tracker's own use), all mW; V = supply volts.
void Transmission::addPowers(String& line, const float power[CH_COUNT], float volts) {
    addField(line, "trk", power[CH_TRACKED], 1);
    addField(line, "fix", power[CH_FIXED], 1);
    addField(line, "ard", power[CH_ARDUINO], 1);
    addField(line, "mot", power[CH_MOTOR], 1);
    addField(line, "use", power[CH_ARDUINO] + power[CH_MOTOR], 1);  // unknown if either is
    addField(line, "V", volts, 3);
}

// " key=value", or nothing if the value is unknown.
void Transmission::addField(String& line, const char* key, float value, int decimals) {
    if (isnan(value)) return;
    line += String(" ") + key + "=" + String(value, decimals);
}

String Transmission::hex8(uint32_t value) {
    char text[9];
    snprintf(text, sizeof text, "%08lX", (unsigned long)value);
    return String(text);
}

bool Transmission::isNumber(const String& text, unsigned int max_digits) {
    if (text.length() == 0 || text.length() > max_digits) return false;
    for (unsigned int i = 0; i < text.length(); i++)
        if (!isdigit((unsigned char)text[i])) return false;
    return true;
}
