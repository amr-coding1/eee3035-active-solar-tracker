// transmission.cpp - see transmission.h. EEE3035 Group 8, data link (AM).
// AM lab 3 Dec: single-panel version (modes track / fixed, sen=, m=).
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
    while (readSerialCommand(command)) handleCommand(command, now, true);  // AM lab 3 Dec
    if (now - _second_start >= 1000) sendLive(now);
    readSensors();
    resendOne(now);

    return _ble.connected() ? 1 : 0;
}

// AM lab 3 Dec: see transmission.h.
int Transmission::servoTarget(int sun_angle) const {
    const int target = _fixed ? _fixed_angle : sun_angle;
    return constrain(target, SERVO_MIN, SERVO_MAX);
}

// AM lab 3 Dec: a command typed in the Serial monitor (ended by Enter). Never
// waits: takes the characters that have arrived and returns true at the end
// of a line. A line that is too long is thrown away.
bool Transmission::readSerialCommand(String& command) {
    while (Serial.available() > 0) {
        const char c = (char)Serial.read();
        if (c == '\n' || c == '\r') {
            const bool whole = _serial_length > 0 && _serial_length < sizeof _serial_line;
            _serial_line[whole ? _serial_length : 0] = '\0';
            _serial_length = 0;
            if (whole) {
                command = _serial_line;
                return true;
            }
        } else if (_serial_length < sizeof _serial_line) {
            if (_serial_length < sizeof _serial_line - 1) _serial_line[_serial_length] = c;
            _serial_length++;  // sizeof = too long
        }
    }
    return false;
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
        if (ch == CH_PANEL) {  // AM lab 3 Dec: the panel's current too (ima=)
            _panel_ma_second += reading.current;
            _panel_ma_minute += reading.current;
        }
    }
    _samples++;

    const int position = _servo.getPosition();
    if (position != _servo_position) _moved = true;
    _servo_position = position;
}

// run <0-999>, panel A, panel B, since <seq>, status, mode track,
// mode fixed [<deg>]. Every command is answered with a status line. A new
// run, panel or mode starts a new minute, so each minute belongs to one run
// and one mode.
void Transmission::handleCommand(String command, uint32_t now, bool from_serial) {
    command.trim();
    command.toLowerCase();
    int run = _run;
    char panel = _panel;
    bool fixed = _fixed;        // AM lab 3 Dec
    int angle = _fixed_angle;

    if (command == "mode track") {
        fixed = false;
    } else if (command == "mode fixed") {
        fixed = true;
        if (!_fixed) angle = _servo.getPosition();  // hold it where it is now
    } else if (command.startsWith("mode fixed ") && isNumber(command.substring(11), 3)) {
        fixed = true;
        angle = constrain((int)command.substring(11).toInt(), SERVO_MIN, SERVO_MAX);
    } else if (command == "panel a") {
        panel = 'A';
    } else if (command == "panel b") {
        panel = 'B';
    } else if (command.startsWith("run ") && isNumber(command.substring(4), 3)) {
        run = command.substring(4).toInt();
    } else if (command.startsWith("since ") && isNumber(command.substring(6), 9)) {
        _resend_next = command.substring(6).toInt() + 1;  // send the kept minutes after this one
    }

    if (run != _run || panel != _panel || fixed != _fixed || angle != _fixed_angle) {
        _run = run;
        _panel = panel;
        _fixed = fixed;
        _fixed_angle = angle;
        startMinute(now);
    }
    sendStatus(from_serial);
}

void Transmission::startMinute(uint32_t at) {
    _minute.clear();
    _panel_ma_minute = 0;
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
        record.panel_ma = isnan(record.power[CH_PANEL]) ? NAN : (float)(_panel_ma_minute / _minute.count(CH_PANEL));
        record.volts = _minute.count(CH_ARDUINO) > 0 ? _volts : NAN;
        record.sun = _tracker.sun_angle;
        record.servo = _servo_position;
        record.moved = _moved;
        record.samples = _samples > 65535 ? 65535 : _samples;
        record.run = _run;
        record.panel = _panel;
        record.fixed = _fixed;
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
    const float panel_ma = _second.count(CH_PANEL) > 0 ? (float)(_panel_ma_second / _second.count(CH_PANEL)) : NAN;
    _second.clear();
    _panel_ma_second = 0;
    _second_start += 1000;  // one a second on average
    if (now - _second_start >= 1000) _second_start = now;

    String line = "L up=" + String(now / 1000.0, 1);
    addPowers(line, power, panel_ma, volts, _fixed);
    line += " sun=" + String(_tracker.sun_angle) + " srv=" + String(_servo_position);
    line += String(" m=") + (_fixed ? "F" : "T");
    line += " run=" + String(_run) + " p=" + String(_panel) + " rec=" + String(_store.newest());
    send(line);
}

void Transmission::sendStatus(bool also_to_serial) {
    String line = "H fw=ble3 boot=" + hex8(_boot_id) + " up=" + String(millis() / 1000.0, 1);
    line += " rec=" + String(_store.newest()) + " keep=" + String(MinuteStore::CAPACITY);
    line += " run=" + String(_run) + " p=" + String(_panel);
    // AM lab 3 Dec: the mode, the angle held in mode fixed, and the four
    // sensors (the panel's under trk in mode track, under fix in mode fixed).
    line += String(" m=") + (_fixed ? "F" : "T") + " deg=" + String(_fixed_angle);
    line += String(_fixed ? " fix=" : " trk=") + (_failures[CH_PANEL] < MISSING_AFTER ? "ok" : "missing");
    line += String(" ard=") + (_failures[CH_ARDUINO] < MISSING_AFTER ? "ok" : "missing");
    line += String(" mot=") + (_failures[CH_MOTOR] < MISSING_AFTER ? "ok" : "missing");
    line += String(" sen=") + (_failures[CH_SENSING] < MISSING_AFTER ? "ok" : "missing");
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

// "M boot=.. seq=.. up=.. n=.. trk=..|fix=.. ima=.. ard=.. mot=.. sen=.. use=.. V=.. sun=.. srv=.. mov=.. m=T|F run=.. p=.."
String Transmission::recordLine(const MinuteRecord& record) const {
    String line = "M boot=" + hex8(_boot_id) + " seq=" + String(record.seq);
    line += " up=" + String(record.start_ms / 1000.0, 1) + " n=" + String(record.samples);
    addPowers(line, record.power, record.panel_ma, record.volts, record.fixed);
    line += " sun=" + String(record.sun) + " srv=" + String(record.servo) + " mov=" + String(record.moved ? 1 : 0);
    line += String(" m=") + (record.fixed ? "F" : "T");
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

// AM lab 3 Dec (single panel): the panel's power goes under trk in mode
// track and under fix in mode fixed; the other key is left out (unknown, not
// 0). ard/mot/sen = Nano, servo and sensing-circuit branches;
// use = ard + mot + sen (the tracker's own use), all mW; V = supply volts;
// ima = the panel's current, mA (left out with the panel's power).
void Transmission::addPowers(String& line, const float power[CH_COUNT], float panel_ma, float volts, bool fixed) {
    addField(line, fixed ? "fix" : "trk", power[CH_PANEL], 1);
    addField(line, "ima", panel_ma, 1);
    addField(line, "ard", power[CH_ARDUINO], 1);
    addField(line, "mot", power[CH_MOTOR], 1);
    addField(line, "sen", power[CH_SENSING], 2);  // under 1 mW: two decimals
    addField(line, "use", power[CH_ARDUINO] + power[CH_MOTOR] + power[CH_SENSING], 1);  // unknown if any is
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
