# Review of the tracker firmware at commit 77558f0 (for Chimdi)

AM, 30 Nov 2026, as second on firmware. I read the code and compiled it on two PlatformIO versions; the board was not run. The code is Chimdi's, so these are suggestions with code you can paste, not changes in the `am/transmission` branch. The branch touches his files in only three places: the `while (!Serial)` timeout (the data link needs it), a one-line `position()` getter in `servo_driver.h`, and pinning the platform in `platformio.ini` (a separate commit, easy to drop).

## Must fix before Thursday

1. **The build breaks on a fresh PlatformIO install.** PlatformIO now installs espressif32 8.0.0 (Arduino-ESP32 3.3.12). With it, `arduino-libraries/Servo@1.3.0` fails: `'SOC_LEDC_TIMER_BIT_WIDE_NUM' was not declared` in `ServoTimers.h`. The same code builds on espressif32 6.9.0 (Arduino-ESP32 2.0.17), which is probably what is on your laptop. Anyone else who installs PlatformIO today cannot build it. Two fixes, both compiled here:
   - pin the platform: `platform = espressif32@6.9.0` in `platformio.ini` (one line, nothing else changes); **or**
   - use the ESP32 servo library that is already in `lib_deps`: `#include <ESP32Servo.h>` instead of `<Servo.h>` in `servo_driver.h`, and delete the `arduino-libraries/Servo` line.
2. **`while (!Serial)` stops the tracker without a laptop.** On a power bank nothing opens the serial port, so `setup()` never finishes: no tracking, no data. That rules out outdoor runs, the 24 h run and the demo. The branch changes it to give up after 2 s.
3. **The servo chases targets outside 20–146°.** `set()` constrains `_current_position`, not the target. For a target of 170 it writes 147 every 500 ms forever (one degree past your limit) and never reports "arrived". Constrain the target instead:
   ```cpp
   int ServoDriver::set(int position){
       position = constrain(position, 20, 146);           // the target, not the current position
       if (abs(position - _current_position) <= 3) return 1;   // deadband: see 4
       _current_position += (position > _current_position) ? 1 : -1;
       servo.write(_current_position);
       return 0;
   }
   ```
   (The AI review AA posted on 27 Nov found this one too. That is a good concrete example for the AI section of Chapter 5: the AI was right, and we checked it by reading the code.)
4. **No deadband.** A one-degree flicker in the sun angle makes the servo step back and forth for ever. That costs energy (P_use) and looks like shaking. A ±3° deadband (above) costs at most cos 3° = 0.14 % of panel output.

## Should fix

5. **Ambient light pulls the angle towards 90°.** The weighted average uses the raw readings, and the offset subtraction is commented out (`// - _offsets[i]`). Room light adds roughly the same amount to all four sensors, which pulls the estimate towards the middle of the arc (90°). Under the lamp in a lit lab that is a systematic pointing error. The cheapest fix, with no calibration: subtract the smallest of the four readings before weighting:
   ```cpp
   float lo = average_readings[0];
   for (int i = 1; i < 4; i++) lo = min(lo, average_readings[i]);
   // in the loop: int temp = average_readings[i] - lo;
   ```
   When all four are equal (overcast, diffuse light), the code already returns 90 + 1, so the panel lies flat. Flat is the right place for diffuse light: the literature shows a flat panel collects more than a tracked one under overcast skies.
6. **`PowerMonitor::begin()` skips sensors.** It uses `else if`, so after the first failure the rest are never started. `_sensors[3]` (0x40) is never started at all. It is commented out in `main.cpp` today, and the data link reads the INA219s itself, but fix it if you turn it back on.
7. **Serial noise.** `executeTask()` prints the argument on every run with no newline, which buries everything else on the monitor. Delete `Serial.print(argument);`.
8. Small things: the `+ 1` in `weighted_sum / sum + 1`; unused variables in `readSensors()` (compiler warnings); `RESISTORVALUE`/`CURRENTSENSITIVITY` are unused.

## The shaking (video 27 Nov): mechanical and power first, then code

- **Why it rocks.** A hobby servo is a position controller. With an unbalanced panel it holds against gravity, overshoots, corrects, and so on. The gravity torque is *m·g·d*, where *d* is how far the panel's centre of mass sits from the rotation axis. For example, 0.25 kg at 8 cm gives 0.25 × 9.81 × 0.08 ≈ 0.20 N·m ≈ 2 kg·cm. That is a third of the 6 kg·cm rating before inertia, and the rating is at 6 V, not 5 V.
- **1. Balance the panel (free).** Put the axis through the panel's centre of mass, or add a counterweight (nuts, coins) until the panel stays at any angle with the servo unplugged. Then the servo only overcomes friction. It stops rocking, it draws almost nothing while holding (lower P_use, better net gain), and it can be switched off between moves.
- **2. Code.** Constrain the target, add the deadband, and keep the slow 1° steps. Moving every 30–60 s instead of every 500 ms is plenty: the lamp steps 15° per "hour".
- **3. Power.** Give the servo its own 5–6 V feed (or the power bank's second port) with a 470–1000 µF capacitor across the servo leads and a common ground. Current spikes on a long thin USB lead make the servo's controller twitch.
- **4. Only then a bigger servo.** For example the 15 kg·cm metal-gear one Chimdi found. First ask Lawrence whether the lab has an MG996R in stock: it is free and keeps us inside £125. Any free item goes into the Chapter 5 costing.
- **Measure it.** The own-use channel (`tx ina`) shows the servo current while holding. A steady high current means the servo is fighting gravity, and that current is P_use. Record before and after balancing: that is a result for Chapter 4.
