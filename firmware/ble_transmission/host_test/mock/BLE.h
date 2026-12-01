// Host-test stand-in for the core 4.0 BLE library: BLEStream only.
#pragma once
#include <cstdint>
#include <cstring>
#include <functional>
#include <string>
#include <vector>
struct BLEConnInfo {};
extern std::vector<std::string> mock_notifications;
extern bool mock_subscribed;
extern std::string mock_name;
class BLEStream {
 public:
  void onConnect(std::function<void(const BLEConnInfo&)> h) { on_connect = h; }
  void onPeerData(std::function<void(const BLEConnInfo&, const uint8_t*, size_t)> h) { on_data = h; }
  int begin(const char* name) { mock_name = name; return 0; }
  bool isConnected() const { return connected; }
  int available() { return (int)rx.size(); }
  int read() { if (rx.empty()) return -1; int c = (unsigned char)rx[0]; rx.erase(0, 1); return c; }
  size_t write(const uint8_t* b, size_t n) {   // the real one splits by MTU - 3
    size_t piece = mtu - 3;
    for (size_t off = 0; off < n; off += piece)
      if (mock_subscribed) mock_notifications.push_back(std::string((const char*)b + off, std::min(piece, n - off)));
    return n;
  }
  std::function<void(const BLEConnInfo&)> on_connect;
  std::function<void(const BLEConnInfo&, const uint8_t*, size_t)> on_data;
  bool connected = false;
  uint16_t mtu = 23;
  std::string rx;
};
