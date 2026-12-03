#pragma once 
#include <Arduino.h>
#include <Servo.h>
#define PIN 9 
// AM lab 3 Dec: the two limits that were written as 20,146 in set(), named so
// Transmission keeps "mode fixed <deg>" inside the same range. Same values:
// 83 - 63 and 83 + 63. For the 60 degree hard stop agreed on 2 Dec, make
// them 23 and 143 (if 83 is still the middle).
#define SERVO_MIN 20
#define SERVO_MAX 146




class ServoDriver{ 

    public: 
        ServoDriver();
        void begin();  
        int set(int position); 
        int getPosition() { return _current_position; } // AM lab 3 Dec: for Transmission (srv=)

    private: 
        Servo servo; 
        int _current_position = 83;

};