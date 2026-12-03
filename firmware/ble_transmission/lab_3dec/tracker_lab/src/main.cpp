

#include <Arduino.h>
#include "power_monitor.h"
#include "servo_driver.h"
#include "task.h"
#include "solar_tracker.h"
#include "transmission.h" // AM lab 3 Dec


ServoDriver servodriver; 
PowerMonitor powermonitor; 
SolarTracker solartracker; 
Transmission transmission(powermonitor, solartracker, servodriver); // AM lab 3 Dec


Task<ServoDriver> servo_task = {100,0, &servodriver, &ServoDriver::set,0}; 
Task<PowerMonitor> power_task {100,0, &powermonitor, &PowerMonitor::takeReading}; 
Task<SolarTracker> track_task {100,0, &solartracker, &SolarTracker::findAngle,0}; 
Task<Transmission> transmit_task {97,0, &transmission, &Transmission::update,0}; // AM lab 3 Dec


template <typename T> 
int executeTask(Task <T> &task, int argument){ 
  if(millis() - task.last_run_time >= task.interval){ 
     task.last_run_time = millis(); 
   
     task.last_output = (task.object->*task.execute)(argument);
     return task.last_output; 
    
  }
  return task.last_output; 
}

// AM lab 3 Dec: the unfinished Transmit() stub was here (it did not compile:
// no `task` or `argument`). Transmission::update() runs as transmit_task instead.

unsigned long moveservotime = 0; 
unsigned long readingtime = 0; 
int sun_angle = 0;

void setup() {
  Serial.begin(115200);


  while (!Serial && millis() < 10000) { // AM lab 3 Dec: waits for Serial, but starts anyway after 10 s (power bank)
    delay(1);
  }

  Serial.println("setup"); 
  servodriver.begin();  
  powermonitor.begin(); 
  solartracker.begin(); 
  transmission.begin(); // AM lab 3 Dec
  delay(2000);
}

void loop() {
  //Serial.println("loop");
  executeTask(power_task,0); 
  sun_angle = executeTask(track_task,0);  

  executeTask(servo_task,transmission.servoTarget(sun_angle)); // AM lab 3 Dec: sun_angle in mode track, the set angle in mode fixed
  executeTask(transmit_task,0); // AM lab 3 Dec


}


  

