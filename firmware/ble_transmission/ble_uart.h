// ble_uart.h - "Bluetooth serial" for the Nano ESP32: a Bluetooth LE Nordic
// UART service. Text goes to the phone; one-line commands come back.
// EEE3035 Group 8, data link (AM).
//
// The Nano ESP32 has Bluetooth LE only, so BluetoothSerial.h (Bluetooth
// Classic) does not compile on it. This is the LE equivalent, for the BLE
// library of Arduino-ESP32 2.x (PlatformIO espressif32 6.x and 7.x).
#pragma once

#include <Arduino.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

#include <atomic>

class BLECharacteristic;

class BleUart {
  public:
    static const size_t COMMAND_SIZE = 32;  // longest command kept, with its '\0'

    // Starts advertising as `name`. Call once.
    void begin(const char* name);

    // True while a phone or laptop is connected.
    bool connected() const;

    // Sends text to the phone (nothing happens if none is connected).
    void send(const String& text);

    // Takes the oldest command the phone sent, if there is one.
    bool readCommand(String& command);

  private:
    class ServerEvents;   // the BLE library's callbacks, in ble_uart.cpp
    class CommandEvents;

    BLECharacteristic* _tx = nullptr;          // board -> phone
    QueueHandle_t _commands = nullptr;         // phone -> board, filled by the Bluetooth task
    std::atomic<bool> _connected{false};       // set by the Bluetooth task
    std::atomic<uint16_t> _mtu{23};            // packet size agreed with the phone (+3)
};
