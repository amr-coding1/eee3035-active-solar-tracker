#pragma once
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_INA219.h>

// solar panel should be in parallel with a 10k resistor

// AM lab 3 Dec: THE CHANNEL TABLE (single panel). One row per INA219, in the
// order of _sensors[] below. Wired differently at the bench? Change ONLY the
// addresses in _sensors[] so that each row still has the right address:
//
//   row  name         what it measures                    address  line key
//   0    CH_PANEL     the solar panel (and its load)      0x43     trk= (mode track) / fix= (mode fixed)
//   1    CH_MOTOR     the servo                           0x42     mot=
//   2    CH_SENSING   the sensing circuit ("Tracking      0x41     sen=
//                     System": the photodiode arc)
//   3    CH_ARDUINO   the Nano ESP32                      0x40     ard=  (and V=)
//
// (from the labels of takeReading() in commit b60595e)
enum PowerChannel { CH_PANEL, CH_MOTOR, CH_SENSING, CH_ARDUINO, CH_COUNT };

struct Reading{ 
    float bus_voltage; //  V
    float shunt_voltage; // mV
    float current; // mA 
    float power; // mW 
};



class PowerMonitor{
    public: 
        PowerMonitor(); 
        bool begin(TwoWire *theWire = &Wire); 
        int takeReading(int unused );
        bool getReading(int channel, Reading &reading); // AM lab 3 Dec: one reading; false if that INA219 did not answer
        //void powerSave(bool enable); 
       

    private: 
        Adafruit_INA219 _sensors[4] = { 
            Adafruit_INA219(0x43), // CH_PANEL
            Adafruit_INA219(0x42), // CH_MOTOR
            Adafruit_INA219(0x41), // CH_SENSING
            Adafruit_INA219(0x40)  // CH_ARDUINO
        }; 
        bool _found[4] = {false, false, false, false}; // AM lab 3 Dec: answered at begin()

        bool _initialised; 
        //bool isValidChannel(uint8_t channel); 
};

