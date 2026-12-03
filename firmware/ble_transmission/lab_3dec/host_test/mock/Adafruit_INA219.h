// Host-test stand-in for the Adafruit INA219 library. Each read asks the
// test's simulated world (mock_ina) what this address measures right now.
// mock_ina_objects counts how many INA219 objects exist in the program.
#pragma once
#include <cstdint>
#include <functional>

#include "Wire.h"

struct InaWorld {
  bool present;  // answers on the bus
  bool ok;       // this read succeeds
  float volts;   // bus voltage (V)
  float ma;      // current (mA)
};
extern std::function<InaWorld(uint8_t addr, uint32_t ms)> mock_ina;
extern uint32_t mock_millis;
extern int mock_ina_objects;
extern long mock_ina_reads;

class Adafruit_INA219 {
 public:
  explicit Adafruit_INA219(uint8_t addr = 0x40) : addr_(addr) { mock_ina_objects++; }
  ~Adafruit_INA219() { mock_ina_objects--; }
  bool begin(TwoWire* = &Wire) {
    begun_ = true;
    return mock_ina(addr_, mock_millis).present;
  }
  void setCalibration_16V_400mA() { calibrated_400ma = begun_; }  // lab 3 Dec
  bool calibrated_400ma = false;
  float getBusVoltage_V() { return read().volts; }
  float getShuntVoltage_mV() { return read().ma * 0.1f; }  // 0.1 ohm shunt
  float getCurrent_mA() { return read().ma; }
  float getPower_mW() {
    InaWorld w = read();
    return w.volts * w.ma;
  }
  bool success() { return ok_; }

 private:
  InaWorld read() {
    mock_ina_reads++;
    InaWorld w = begun_ ? mock_ina(addr_, mock_millis) : InaWorld{false, false, 0, 0};
    ok_ = w.present && w.ok;
    return w;
  }
  uint8_t addr_;
  bool begun_ = false;
  bool ok_ = false;
};
