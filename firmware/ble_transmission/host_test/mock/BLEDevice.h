// Host-test stand-in for the Arduino-ESP32 2.0.x BLE library (Bluedroid):
// the classes and overloads ble_uart.cpp touches. Notifications land in
// mock_notifications; the test plays the phone through the callbacks.
#pragma once
#include <cstdint>
#include <string>
#include <vector>

struct esp_ble_gatts_cb_param_t {
  struct { uint16_t conn_id; uint16_t mtu; } mtu;
};
class BLEServer;
class BLECharacteristic;

class BLEServerCallbacks {
 public:
  virtual ~BLEServerCallbacks() {}
  virtual void onConnect(BLEServer*) {}
  virtual void onConnect(BLEServer*, esp_ble_gatts_cb_param_t*) {}
  virtual void onDisconnect(BLEServer*) {}
  virtual void onDisconnect(BLEServer*, esp_ble_gatts_cb_param_t*) {}
  virtual void onMtuChanged(BLEServer*, esp_ble_gatts_cb_param_t*) {}
};

// As in 2.0.17: the library calls onWrite(c, param), whose default calls
// onWrite(c); onConnect/onDisconnect are both called, defaults do nothing.
class BLECharacteristicCallbacks {
 public:
  virtual ~BLECharacteristicCallbacks() {}
  virtual void onWrite(BLECharacteristic*) {}
  virtual void onWrite(BLECharacteristic* c, esp_ble_gatts_cb_param_t*) { onWrite(c); }
};

class BLEDescriptor {
 public:
  virtual ~BLEDescriptor() {}
};

extern std::vector<std::string> mock_notifications;
extern bool mock_subscribed;
extern int mock_drop_every;  // lose every n-th notification (0 = none), as a congested link might
extern int mock_descriptors;

class BLECharacteristic {
 public:
  static const uint32_t PROPERTY_NOTIFY = 1, PROPERTY_WRITE = 2, PROPERTY_WRITE_NR = 4;
  BLECharacteristic(std::string uuid, uint32_t props) : uuid(uuid), props(props) {}
  void setValue(uint8_t* data, size_t size) { value.assign(reinterpret_cast<char*>(data), size); }
  std::string getValue() { return value; }
  void notify() {
    static int sent = 0;
    if (!mock_subscribed) return;
    if (mock_drop_every > 0 && ++sent % mock_drop_every == 0) return;
    mock_notifications.push_back(value);
  }
  void addDescriptor(BLEDescriptor* d) {  // the library keeps it for the life of the program
    descriptors.push_back(d);
    mock_descriptors++;
  }
  void setCallbacks(BLECharacteristicCallbacks* c) { callbacks = c; }
  std::string uuid, value;
  uint32_t props;
  BLECharacteristicCallbacks* callbacks = nullptr;
  std::vector<BLEDescriptor*> descriptors;
};

class BLEService {
 public:
  explicit BLEService(std::string uuid) : uuid(uuid) {}
  BLECharacteristic* createCharacteristic(const char* uuid, uint32_t props) {
    chars.push_back(new BLECharacteristic(uuid, props));
    return chars.back();
  }
  void start() { started = true; }
  std::string uuid;
  std::vector<BLECharacteristic*> chars;
  bool started = false;
};

class BLEServer {
 public:
  void setCallbacks(BLEServerCallbacks* c) { callbacks = c; }
  BLEService* createService(const char* uuid) {
    service = new BLEService(uuid);
    return service;
  }
  BLEServerCallbacks* callbacks = nullptr;
  BLEService* service = nullptr;
};

class BLEAdvertising {
 public:
  void addServiceUUID(const char* uuid) { service_uuid = uuid; }
  void setScanResponse(bool on) { scan_response = on; }
  std::string service_uuid;
  bool scan_response = false;
};

extern BLEServer* mock_server;
extern int mock_adv_starts;
extern std::string mock_name;
extern uint16_t mock_local_mtu;

class BLEDevice {
 public:
  static void init(const char* name) { mock_name = name; }
  static int setMTU(uint16_t mtu) {
    mock_local_mtu = mtu;
    return 0;
  }
  static BLEServer* createServer() {
    mock_server = new BLEServer();
    return mock_server;
  }
  static BLEAdvertising* getAdvertising() {
    static BLEAdvertising a;
    return &a;
  }
  static void startAdvertising() { mock_adv_starts++; }
};
