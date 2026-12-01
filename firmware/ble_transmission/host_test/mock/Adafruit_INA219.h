// Host-test stand-in: readings come from the test (mock_ina_* hooks).
#pragma once
#include <cstdint>
#include <functional>
struct InaReading { bool present; bool ok; float volts; float ma; };
extern std::function<InaReading(uint8_t addr, uint32_t ms)> mock_ina;
extern uint32_t mock_millis;
class Adafruit_INA219 {
 public:
  explicit Adafruit_INA219(uint8_t addr) : addr_(addr) {}
  bool begin() { return mock_ina(addr_, mock_millis).present; }
  float getBusVoltage_V() { InaReading r = mock_ina(addr_, mock_millis); ok_ = r.ok; return r.volts; }
  float getCurrent_mA() { InaReading r = mock_ina(addr_, mock_millis); ok_ = r.ok; return r.ma; }
  bool success() { return ok_; }
 private:
  uint8_t addr_;
  bool ok_ = true;
};
