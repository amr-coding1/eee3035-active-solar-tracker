// Host-test stand-in for the ESP32 Arduino core (2.0.x): only what the
// tracker's files use. The clock is simulated: delay() moves it on.
#pragma once
#include <cctype>
#include <cmath>
#include <math.h>  // isnan, NAN in the global namespace, as on the ESP32
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

#define ESP_ARDUINO_VERSION_MAJOR 2
#define CONFIG_BLUEDROID_ENABLED 1

extern uint32_t mock_millis;
extern long mock_delay_calls;
inline unsigned long millis() { return mock_millis; }
inline void delay(uint32_t ms) {
  mock_delay_calls++;
  mock_millis += ms;
}

#define A0 1
#define A1 2
#define A2 3
#define A3 4
extern int (*mock_analog)(uint8_t pin);
inline uint16_t analogRead(uint8_t pin) { return (uint16_t)(mock_analog ? mock_analog(pin) : 0); }
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))

// Arduino String: the subset used, same behaviour (numbers in base 10,
// floats with the given decimals, + and += concatenate).
class String {
 public:
  String(const char* s = "") : s_(s ? s : "") {}
  explicit String(char c) : s_(1, c) {}
  explicit String(int v) : s_(std::to_string(v)) {}
  explicit String(unsigned int v) : s_(std::to_string(v)) {}
  explicit String(long v) : s_(std::to_string(v)) {}
  explicit String(unsigned long v) : s_(std::to_string(v)) {}
  explicit String(float v, unsigned int decimals = 2) : s_(fmt(v, decimals)) {}
  explicit String(double v, unsigned int decimals = 2) : s_(fmt(v, decimals)) {}
  unsigned int length() const { return (unsigned int)s_.size(); }
  const char* c_str() const { return s_.c_str(); }
  char operator[](unsigned int i) const { return i < s_.size() ? s_[i] : 0; }
  String& operator+=(const String& o) { s_ += o.s_; return *this; }
  String& operator+=(const char* o) { s_ += o; return *this; }
  String& operator+=(char c) { s_ += c; return *this; }
  bool operator==(const char* o) const { return s_ == o; }
  bool operator==(const String& o) const { return s_ == o.s_; }
  bool startsWith(const String& p) const { return s_.compare(0, p.s_.size(), p.s_) == 0; }
  String substring(unsigned int from) const { return from >= s_.size() ? String("") : String(s_.substr(from).c_str()); }
  long toInt() const { return atol(s_.c_str()); }
  void trim() {
    size_t a = 0, b = s_.size();
    while (a < b && isspace((unsigned char)s_[a])) a++;
    while (b > a && isspace((unsigned char)s_[b - 1])) b--;
    s_ = s_.substr(a, b - a);
  }
  void toLowerCase() {
    for (auto& c : s_) c = (char)tolower((unsigned char)c);
  }

 private:
  static std::string fmt(double v, unsigned int d) {
    char b[64];
    snprintf(b, sizeof b, "%.*f", (int)d, v);
    return b;
  }
  std::string s_;
};
inline String operator+(const String& a, const String& b) { String r(a); r += b; return r; }
inline String operator+(const String& a, const char* b) { String r(a); r += b; return r; }
inline String operator+(const char* a, const String& b) { String r(a); r += b; return r; }

struct MockSerial {
  std::string out;
  std::string in;  // lab 3 Dec: what was typed in the Serial monitor
  int available() const { return (int)in.size(); }
  int read() {
    if (in.empty()) return -1;
    const int c = (unsigned char)in[0];
    in.erase(0, 1);
    return c;
  }
  void begin(unsigned long) {}
  explicit operator bool() const { return true; }
  void print(const char* s) { out += s; }
  void print(const String& s) { out += s.c_str(); }
  void print(int v) { out += std::to_string(v); }
  void print(double v) { out += String(v, 2).c_str(); }
  template <class T> void println(const T& v) { print(v); out += "\r\n"; }
  void println() { out += "\r\n"; }
};
extern MockSerial Serial;
