// Host-test stand-in for the servo library: records every write (time, angle).
#pragma once
#include <cstdint>
#include <utility>
#include <vector>

extern uint32_t mock_millis;
extern std::vector<std::pair<uint32_t, int>> mock_servo_writes;

class Servo {
 public:
  void attach(int) {}
  void write(int angle) { mock_servo_writes.push_back({mock_millis, angle}); }
};
