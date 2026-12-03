// transmission.h - sends the tracker's data to a phone or laptop over
// Bluetooth LE. EEE3035 Group 8, data link (AM).
//
// Transmission owns no sensors. It holds references to the objects main.cpp
// already has and reads their data in update():
//   PowerMonitor  the four INA219s (PowerMonitor::getReading)
//   SolarTracker  sun_angle
//   ServoDriver   the servo position (ServoDriver::getPosition)
//
// In main.cpp, after the other objects:
//   Transmission transmission(powermonitor, solartracker, servodriver);
//   Task<Transmission> transmit_task {97, 0, &transmission, &Transmission::update, 0};
//   setup(): transmission.begin();         (after powermonitor.begin())
//   loop():  executeTask(servo_task, transmission.servoTarget(sun_angle));
//            executeTask(transmit_task, 0);
// 97 ms rather than 100 so its readings drift through the servo's 500 ms steps
// instead of always landing at the same point of one.
//
// What the phone gets (each line ends in *XX, a checksum):
//   L ...  every second: the powers averaged over that second
//   M ...  every minute: the minute's averages; the last 24 h are kept, so a
//          phone that was away gets the missed minutes when it reconnects
//          (a channel that answered in fewer than half of the minute's
//          readings is left out of that minute)
//   H ...  status, as the reply to every command
// Commands: run <0-999>, panel A, panel B, since <seq>, status.
//
// AM lab 3 Dec (single panel, fw=ble3): there is ONE panel and two modes,
//   mode track         the servo follows sun_angle (the default)
//   mode fixed <deg>   the servo is held at <deg> (the angle where the panel
//                      is flat, found at the bench); "mode fixed" alone holds
//                      it where it is now
// Commands come from the phone (Bluetooth) or from the Serial monitor.
// The panel's power is sent as trk= in mode track and as fix= in mode fixed
// (the other key is left out). New keys: sen= the sensing circuit, m=T or
// m=F the mode; use = ard + mot + sen; ima= the panel's current in mA.
// See it on https://amr-coding1.github.io/eee3035-active-solar-tracker/ble/
#pragma once

#include <Arduino.h>

#include "ble_uart.h"
#include "power_monitor.h"
#include "servo_driver.h"
#include "solar_tracker.h"

// Mean power of each PowerMonitor channel over a second or a minute.
class PowerAverage {
  public:
    PowerAverage();
    void clear();
    void add(int channel, float power_mw);
    int count(int channel) const;
    float mean(int channel) const;  // mW; NAN if the channel gave no readings

  private:
    double _sum[CH_COUNT];
    int _count[CH_COUNT];
};

// One minute of data: what an M line carries.
struct MinuteRecord {
    uint32_t seq;            // 1, 2, 3, ... since power-on
    uint32_t start_ms;       // millis() when the minute started
    float power[CH_COUNT];   // mean mW of each PowerMonitor channel (NAN = no data)
    float panel_ma;          // AM lab 3 Dec: mean panel current, mA (NAN = no data)
    float volts;             // supply voltage (V) at the end of the minute
    int16_t sun;             // sun_angle at the end of the minute
    int16_t servo;           // servo position at the end of the minute
    bool moved;              // the servo moved during the minute
    uint16_t samples;        // readings in the minute
    uint16_t run;            // test run number set from the phone (0 = none)
    char panel;              // panel on the tracker: 'A' or 'B'
    bool fixed;              // AM lab 3 Dec: the minute was in mode fixed (else track)
};

// The newest 24 h of minute records.
class MinuteStore {
  public:
    static const uint32_t CAPACITY = 1440;

    void add(MinuteRecord& record);               // gives it the next seq
    const MinuteRecord* get(uint32_t seq) const;  // nullptr if not kept
    uint32_t newest() const;                      // 0 = none yet
    uint32_t oldest() const;                      // oldest seq still kept

  private:
    MinuteRecord _records[CAPACITY];
    uint32_t _newest = 0;
};

class Transmission {
  public:
    Transmission(PowerMonitor& power, SolarTracker& tracker, ServoDriver& servo);

    // Starts Bluetooth. Call once in setup(), after powermonitor.begin().
    void begin(const char* name = "G8-SolarTracker");

    // For Task<Transmission>: one reading of everything, then sends what is
    // due. Returns 1 while a phone is connected, else 0.
    int update(int unused);

    // AM lab 3 Dec: the position main.cpp gives the servo: sun_angle in mode
    // track, the set angle in mode fixed; always within SERVO_MIN..SERVO_MAX.
    int servoTarget(int sun_angle) const;

  private:
    // A reading every 97 ms gives about 618 a minute; a minute with fewer
    // than this (loop() held up for most of it) is not logged.
    static const int MIN_READINGS = 20;
    // A sensor is reported "missing" after this many failed readings in a row (1 s).
    static const int MISSING_AFTER = 10;

    // The objects it reads
    PowerMonitor& _power;
    SolarTracker& _tracker;
    ServoDriver& _servo;

    // Its own objects
    BleUart _ble;
    PowerAverage _second;
    PowerAverage _minute;
    MinuteStore _store;

    uint32_t _boot_id = 0;        // random per power-on: the phone can tell restarts apart
    uint32_t _second_start = 0;   // millis() when this second / minute started
    uint32_t _minute_start = 0;
    uint32_t _samples = 0;        // readings this minute
    int _failures[CH_COUNT] = {MISSING_AFTER, MISSING_AFTER, MISSING_AFTER, MISSING_AFTER};  // in a row
    double _panel_ma_second = 0;  // AM lab 3 Dec: sums of the panel's current (mA) this second / minute;
    double _panel_ma_minute = 0;  // the number of readings is the panel's count in _second / _minute
    float _volts = NAN;           // last supply voltage read on the Arduino channel
    int _servo_position = 0;
    bool _moved = false;          // the servo moved this minute
    int _run = 0;
    char _panel = 'A';
    bool _fixed = false;          // AM lab 3 Dec: mode fixed (false = mode track)
    int _fixed_angle = 83;        // AM lab 3 Dec: servo position held in mode fixed (83 = where ServoDriver starts)
    char _serial_line[BleUart::COMMAND_SIZE];  // AM lab 3 Dec: a command being typed on Serial
    unsigned int _serial_length = 0;
    uint32_t _resend_next = 0;    // next kept minute to send again (0 = none)
    uint32_t _resend_ms = 0;

    void readSensors();
    bool readSerialCommand(String& command);
    void handleCommand(String command, uint32_t now, bool from_serial = false);
    void startMinute(uint32_t at);
    void closeMinute(uint32_t now);
    void sendLive(uint32_t now);
    void sendStatus(bool also_to_serial = false);
    void resendOne(uint32_t now);

    String recordLine(const MinuteRecord& record) const;
    void send(String line, bool also_to_serial = false);
    static void addPowers(String& line, const float power[CH_COUNT], float panel_ma, float volts, bool fixed);
    static void addField(String& line, const char* key, float value, int decimals);
    static String hex8(uint32_t value);
    static bool isNumber(const String& text, unsigned int max_digits);
};
