// The Bluetooth task and loop() at the same time, under ThreadSanitizer: a
// second thread plays the BLE stack (connects, agrees the packet size,
// writes commands, disconnects) while the main thread runs update(). The only
// things the two threads share are BleUart's queue and atomics; TSan reports
// any other shared access.
#include <thread>

#include "power_monitor.h"
#include "servo_driver.h"
#include "solar_tracker.h"
#include "test_common.h"
#include "transmission.h"

static PowerMonitor power;
static SolarTracker tracker;
static ServoDriver servo;
static Transmission tx(power, tracker, servo);

int main() {
  mock_ina = inaWorld;
  mock_millis = 5000;
  power.begin();
  servo.begin();
  tx.begin();
  BLEServer* server = mock_server;  // read once here: the "stack" thread uses its own copy
  std::atomic<bool> done{false};
  std::thread stack([&]() {
    esp_ble_gatts_cb_param_t p;
    BLECharacteristic* rx = server->service->chars[1];
    for (int i = 0; i < 3000; i++) {
      if (i % 500 == 0) {
        server->callbacks->onConnect(server);
        p.mtu.mtu = (i / 500) % 2 ? 23 : 185;
        server->callbacks->onMtuChanged(server, &p);
      }
      rx->value = (i % 3 == 0) ? "status" : (i % 3 == 1) ? "run 7" : "since 0";
      rx->callbacks->onWrite(rx, &p);
      if (i % 500 == 499) server->callbacks->onDisconnect(server);
      std::this_thread::yield();
    }
    done = true;
  });
  long updates = 0;
  while (!done || updates < 1000) {
    mock_millis += 97;
    tx.update(0);
    mock_notifications.clear();
    updates++;
  }
  stack.join();
  printf("PASSED: %ld updates while the other thread wrote 3000 commands (ThreadSanitizer)\n", updates);
  return 0;
}
