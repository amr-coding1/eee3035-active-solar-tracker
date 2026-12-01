// Host-test stand-in for the ESP32 Arduino core: just what transmission.cpp uses.
#pragma once
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#ifndef MOCK_CORE_MAJOR
#define MOCK_CORE_MAJOR 2
#endif
#define ESP_ARDUINO_VERSION_MAJOR MOCK_CORE_MAJOR
#if MOCK_CORE_MAJOR < 3
#define CONFIG_BLUEDROID_ENABLED 1
#endif

extern uint32_t mock_millis;
inline uint32_t millis() { return mock_millis; }

struct MockSerial {
  std::string out;
  void print(const char* s) { out += s; }
};
extern MockSerial Serial;

extern bool mock_psram;
inline void* ps_malloc(size_t n) { return mock_psram ? malloc(n) : nullptr; }
inline uint32_t esp_random() { return 0x3F2A91C0u; }
