// Host-test stand-in for the core 2.x/3.x BLE library (Bluedroid flavour).
#pragma once
#include <cstdint>
#include <string>
#include <vector>
struct esp_ble_gatts_cb_param_t { struct { uint16_t conn_id; uint16_t mtu; } mtu; };
class BLEServer;
class BLECharacteristic;
class BLEServerCallbacks {
 public:
  virtual ~BLEServerCallbacks() {}
  virtual void onConnect(BLEServer*) {}
  virtual void onDisconnect(BLEServer*) {}
  virtual void onMtuChanged(BLEServer*, esp_ble_gatts_cb_param_t*) {}
};
class BLECharacteristicCallbacks {
 public:
  virtual ~BLECharacteristicCallbacks() {}
  virtual void onWrite(BLECharacteristic*) {}
};
extern std::vector<std::string> mock_notifications;
extern bool mock_subscribed;
class BLECharacteristic {
 public:
  static const uint32_t PROPERTY_NOTIFY = 1, PROPERTY_WRITE = 2, PROPERTY_WRITE_NR = 4;
  explicit BLECharacteristic(std::string uuid) : uuid(uuid) {}
  void setValue(uint8_t* d, size_t n) { value.assign(reinterpret_cast<char*>(d), n); }
  std::string getValue() { return value; }
  void notify() { if (mock_subscribed) mock_notifications.push_back(value); }
  void addDescriptor(void*) {}
  void setCallbacks(BLECharacteristicCallbacks* c) { cb = c; }
  std::string uuid, value;
  BLECharacteristicCallbacks* cb = nullptr;
};
class BLEService {
 public:
  BLECharacteristic* createCharacteristic(const char* uuid, uint32_t) {
    chars.push_back(new BLECharacteristic(uuid));
    return chars.back();
  }
  void start() {}
  std::vector<BLECharacteristic*> chars;
};
class BLEServer {
 public:
  void setCallbacks(BLEServerCallbacks* c) { cb = c; }
  BLEService* createService(const char*) { svc = new BLEService(); return svc; }
  BLEServerCallbacks* cb = nullptr;
  BLEService* svc = nullptr;
};
class BLEAdvertising {
 public:
  void addServiceUUID(const char*) {}
  void setScanResponse(bool) {}
};
extern BLEServer* mock_server;
extern int mock_adv_starts;
extern std::string mock_name;
extern uint16_t mock_local_mtu;
class BLEDevice {
 public:
  static void init(const char* name) { mock_name = name; }
  static void setMTU(uint16_t m) { mock_local_mtu = m; }
  static BLEServer* createServer() { mock_server = new BLEServer(); return mock_server; }
  static BLEAdvertising* getAdvertising() { static BLEAdvertising a; return &a; }
  static void startAdvertising() { mock_adv_starts++; }
};
