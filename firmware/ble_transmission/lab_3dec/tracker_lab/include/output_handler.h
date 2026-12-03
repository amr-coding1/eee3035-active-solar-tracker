#pragma once 
#include <Arduino.h>
#include "servo_driver.h"
#include "solar_tracker.h"
#include "power_monitor.h"
#include <hd44780.h>



class OutputHandler{ 

    public: 
        OutputHandler(ServoDriver &servo_address, SolarTracker &solar_address, PowerMonitor &power_monitor_address); 

        bool begin(); 
        bool beginLcd(); 

        int updateLcd(); 



    private: 
        ServoDriver &Servo; 
        SolarTracker &Solar; 
        PowerMonitor &Power; 
        bool LCD_connected; 
        bool bluetooth_connected; 




}; 