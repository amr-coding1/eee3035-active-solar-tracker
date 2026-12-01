#include "power_monitor.h"
#include <Arduino.h>

PowerMonitor::PowerMonitor()
    :_initialised{false}
    {} 

bool PowerMonitor::begin(TwoWire *the_wire){ 
    bool all_ok = true; 

    for (int i = 0; i < CH_COUNT; i++){ // all four, each on its own
        _found[i] = _sensors[i].begin(the_wire);
        if (! _found[i]){ 
            all_ok = false; 
        }
    }

    return all_ok;

}  

// One reading of one INA219. Power = bus voltage x current: finer steps
// than the INA219's own power register (2 mW).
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

    Serial.print("Arduino: ");
    Serial.print(_sensors[0].getPower_mW());
    Serial.print("  Motor:");
    Serial.print(_sensors[1].getPower_mW());
    Serial.print("  Tracking System: ");
    Serial.print(_sensors[2].getPower_mW());
    Serial.print("  Solar Panel: ");
    Serial.print(_sensors[3].getPower_mW());
    Serial.print("\n");

    return 0;

}