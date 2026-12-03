// ble_uart.cpp - see ble_uart.h. EEE3035 Group 8, data link (AM).
#include "ble_uart.h"

#if ESP_ARDUINO_VERSION_MAJOR != 2
#error "ble_uart.cpp is written for the BLE library of Arduino-ESP32 2.x: set platform = espressif32@6.9.0 in platformio.ini"
#endif

#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>

// Connect, disconnect and packet size, from the Bluetooth task.
class BleUart::ServerEvents : public BLEServerCallbacks {
  public:
    explicit ServerEvents(BleUart& uart) : _uart(uart) {}

    using BLEServerCallbacks::onConnect;     // (the library also has versions
    using BLEServerCallbacks::onDisconnect;  //  of these with a second argument)

    void onConnect(BLEServer*) override {
        _uart._mtu = 23;  // until the phone asks for bigger packets
        _uart._connected = true;
    }

    void onDisconnect(BLEServer*) override {
        _uart._connected = false;
        BLEDevice::startAdvertising();  // so the phone can find it again
    }

    void onMtuChanged(BLEServer*, esp_ble_gatts_cb_param_t* param) override { _uart._mtu = param->mtu.mtu; }

  private:
    BleUart& _uart;
};

// A command written by the phone, from the Bluetooth task: queued for loop().
class BleUart::CommandEvents : public BLECharacteristicCallbacks {
  public:
    explicit CommandEvents(BleUart& uart) : _uart(uart) {}

    using BLECharacteristicCallbacks::onWrite;

    void onWrite(BLECharacteristic* characteristic) override {
        std::string value = characteristic->getValue();
        char text[COMMAND_SIZE] = {0};
        strncpy(text, value.c_str(), COMMAND_SIZE - 1);
        xQueueSend(_uart._commands, text, 0);  // if 8 are already waiting, this one is dropped
    }

  private:
    BleUart& _uart;
};

void BleUart::begin(const char* name) {
    const char* service_uuid = "6e400001-b5a3-f393-e0a9-e50e24dcca9e";  // Nordic UART service
    const char* rx_uuid = "6e400002-b5a3-f393-e0a9-e50e24dcca9e";       // phone -> board
    const char* tx_uuid = "6e400003-b5a3-f393-e0a9-e50e24dcca9e";       // board -> phone

    _commands = xQueueCreate(8, COMMAND_SIZE);

    BLEDevice::init(name);
    BLEDevice::setMTU(185);  // lets the phone agree packets big enough for a whole line
    BLEServer* server = BLEDevice::createServer();
    server->setCallbacks(new ServerEvents(*this));
    BLEService* service = server->createService(service_uuid);

    _tx = service->createCharacteristic(tx_uuid, BLECharacteristic::PROPERTY_NOTIFY);
    _tx->addDescriptor(new BLE2902());  // lets the phone turn notifications on
    BLECharacteristic* rx = service->createCharacteristic(
        rx_uuid, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
    rx->setCallbacks(new CommandEvents(*this));
    service->start();

    BLEAdvertising* advertising = BLEDevice::getAdvertising();
    advertising->addServiceUUID(service_uuid);
    advertising->setScanResponse(true);  // the name goes in the scan response
    BLEDevice::startAdvertising();
}

bool BleUart::connected() const { return _connected; }

// In pieces that fit the packet size agreed with the phone (20 bytes until
// it asks for more; with Chrome a whole line usually fits in one). The
// receiver joins them up again at the '\n'.
void BleUart::send(const String& text) {
    if (!_connected || _tx == nullptr) return;
    size_t piece = _mtu - 3;
    if (piece < 20) piece = 20;
    for (size_t start = 0; start < text.length(); start += piece) {
        size_t length = text.length() - start;
        if (length > piece) length = piece;
        _tx->setValue((uint8_t*)text.c_str() + start, length);
        _tx->notify();
    }
}

bool BleUart::readCommand(String& command) {
    char text[COMMAND_SIZE];
    if (_commands == nullptr || xQueueReceive(_commands, text, 0) != pdTRUE) return false;
    command = text;
    return true;
}
