#include "power_monitor.h"
#include <Arduino.h>

PowerMonitor::PowerMonitor()
    :_initialised{false}
    {} 

bool PowerMonitor::begin(TwoWire *the_wire){ 
    bool all_ok = true; 


    // AM lab 3 Dec: still waits for the panel sensor and prints "where?", but
    // gives up after BEGIN_TIMEOUT_MS so a loose wire cannot hang a power-bank run.
    const unsigned long BEGIN_TIMEOUT_MS = 5000;
    const unsigned long start = millis();
    while (! (_found[0] = _sensors[0].begin(the_wire)) && millis() - start < BEGIN_TIMEOUT_MS){ 
        Serial.print("where?"); 
        delay(100); 
    }
    if (_found[0]){
        _sensors[0].setCalibration_16V_400mA();
    }else{
        all_ok = false;
    }
    // AM lab 3 Dec: the other three, each on its own (the else-if chain
    // stopped at the first one that answered, so 2 and 3 were never begun).
    for (int i = 1; i < CH_COUNT; i++){
        _found[i] = _sensors[i].begin(the_wire);
        if (! _found[i]){ 
            all_ok = false; 
        }
    }
    Serial.print(all_ok);
    return all_ok;

}  

// AM lab 3 Dec: one reading of one INA219 for Transmission. Power = bus
// voltage x current: finer steps than the INA219's own power register.
bool PowerMonitor::getReading(int channel, Reading &reading){
    if (channel < 0 || channel >= CH_COUNT || ! _found[channel]){
        return false;
    }
    Adafruit_INA219 &sensor = _sensors[channel];

    reading.bus_voltage = sensor.getBusVoltage_V();
    if (! sensor.success()) return false;
    reading.shunt_voltage = sensor.getShuntVoltage_mV();
    if (! sensor.success()) return false;
    reading.current = sensor.getCurrent_mA();
    if (! sensor.success()) return false;
    reading.power = reading.bus_voltage * reading.current;
    return true;
}

int PowerMonitor::takeReading(int unused){ 

    Serial.print(" Panel: ");
    Serial.print(_sensors[0].getPower_mW());
    Serial.print("  Motor:");
    Serial.print(_sensors[1].getPower_mW());
    Serial.print("  Tracking System: ");
    Serial.print(_sensors[2].getPower_mW());
    Serial.print("  Arduino: ");
    Serial.print(_sensors[3].getPower_mW());

    Serial.print("\n");
    /*

 
    Serial.print("\n");
    */
    return 0;

}