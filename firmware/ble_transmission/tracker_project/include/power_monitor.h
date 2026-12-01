#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_INA219.h>

struct Reading{ 
    float bus_voltage; //  V
    float shunt_voltage; // mV
    float current; // mA 
    float power; // mW 
};

// The INA219s in _sensors[], in order: 0x43 Arduino, 0x42 Motor (servo),
// 0x41 Tracking System (the panel on the tracker), 0x40 Solar Panel (the fixed panel).
enum PowerChannel { CH_ARDUINO, CH_MOTOR, CH_TRACKED, CH_FIXED, CH_COUNT };

class PowerMonitor{
    public: 
        PowerMonitor(); 
        bool begin(TwoWire *theWire = &Wire); 
        int takeReading(int unused );
        bool getReading(int channel, Reading &reading); // one reading; false if that INA219 did not answer
        //void powerSave(bool enable); 
       

    private: 
        Adafruit_INA219 _sensors[4] = { 
            Adafruit_INA219(0x43), 
            Adafruit_INA219(0x42),
            Adafruit_INA219(0x41), 
            Adafruit_INA219(0x40)
        }; 
        bool _found[4] = {false, false, false, false}; // answered at begin()

        bool _initialised; 
        //bool isValidChannel(uint8_t channel); 
};

