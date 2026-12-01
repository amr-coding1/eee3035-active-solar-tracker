#!/bin/bash
# PC tests of the Bluetooth transmission (no board needed):
#   1. the drop-in files and the copies in tracker_project/ are the same;
#   2. structure: no INA219 in the transmission files, and nothing outside a
#      class (every symbol transmission.cpp / ble_uart.cpp define belongs to
#      Transmission, PowerAverage, MinuteStore or BleUart);
#   3. the scenarios of test_transmission.cpp and the whole-program test
#      (Chimdi's main.cpp: setup() + loop()), with AddressSanitizer and UBSan,
#      in C++11 like the ESP32 2.0.x core;
#   4. the Bluetooth task and loop() at the same time, with ThreadSanitizer;
#   5. if PlatformIO is installed, tracker_project/ built for the board with
#      -Wall -Wextra (the only check of the real Arduino String and BLE headers).
set -e
cd "$(dirname "$0")"
HERE=$(pwd)
TX=..
PROJ=../tracker_project
OUT=$(mktemp -d)

echo "== 1. copies"
for f in transmission.h ble_uart.h; do cmp "$TX/$f" "$PROJ/include/$f"; done
for f in transmission.cpp ble_uart.cpp; do cmp "$TX/$f" "$PROJ/src/$f"; done
echo "tracker_project has the same four files"

echo "== 2. structure"
if grep -n "Adafruit_INA219" $TX/transmission.* $TX/ble_uart.*; then echo "FAIL: INA219 used in the transmission files"; exit 1; fi
echo "no Adafruit_INA219 in transmission.* or ble_uart.*"
g++ -std=gnu++11 -c -Imock -I$PROJ/include $TX/transmission.cpp -o $OUT/transmission.o
g++ -std=gnu++11 -c -Imock -I$PROJ/include $TX/ble_uart.cpp -o $OUT/ble_uart.o
# Defined symbols of kinds T/t (code), D/d, B/b, R/r (data): inline code from the
# mocks is weak (W) and not listed. Anything not in one of the four classes is "free".
FREE=$(nm -C --defined-only $OUT/transmission.o $OUT/ble_uart.o | awk '$2 ~ /^[TtDdBbRr]$/ {$1=""; $2=""; print substr($0, 3)}' |
       grep -vE '^((vtable|typeinfo|typeinfo name) for )?(Transmission|PowerAverage|MinuteStore|BleUart)::' |
       grep -vE '^std::|^__gthread' | sort -u || true)  # (internal helpers of the C++ library headers the mocks use)
if [ -n "$FREE" ]; then echo "FAIL: defined outside the classes:"; echo "$FREE"; exit 1; fi
echo "every symbol is a member of Transmission, PowerAverage, MinuteStore or BleUart"

echo "== 3. scenarios"
BASE="-std=gnu++11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -Imock -I$PROJ/include -I."
STRICT="-Wall -Wextra -Woverloaded-virtual -Werror"
# Ours (and the changed power_monitor.cpp, main.cpp) with every warning an error. Chimdi's
# unchanged files keep their own warnings (unused 'unused' parameters, variables).
for f in $TX/transmission.cpp $TX/ble_uart.cpp test_transmission.cpp test_integration.cpp; do
  g++ $BASE $STRICT -c $f -o $OUT/$(basename $f .cpp).o
done
for f in power_monitor main; do
  g++ $BASE $STRICT -Wno-unused-parameter -c $PROJ/src/$f.cpp -o $OUT/$f.o
done
for f in servo_driver solar_tracker; do g++ $BASE -w -c $PROJ/src/$f.cpp -o $OUT/$f.o; done
LIBS="$OUT/power_monitor.o $OUT/servo_driver.o $OUT/solar_tracker.o $OUT/transmission.o $OUT/ble_uart.o"
g++ $BASE $OUT/test_transmission.o $LIBS -o $OUT/test_transmission
g++ $BASE $OUT/test_integration.o $OUT/main.o $LIBS -o $OUT/test_integration
for s in main missing wrap gap millis_wrap queue coverage tick lossy; do
  if ! RESULT=$(cd "$HERE" && $OUT/test_transmission $s 2>&1); then echo "$RESULT" | grep -E "FAIL|ERROR" | head -20; exit 1; fi
  echo "$RESULT" | tail -2
done
if ! RESULT=$($OUT/test_integration 2>&1); then echo "$RESULT" | grep -E "FAIL|ERROR" | head -20; exit 1; fi
echo "$RESULT" | tail -2

echo "== 4. the Bluetooth task and loop() at once (ThreadSanitizer)"
TSAN="-std=gnu++11 -O1 -g -fsanitize=thread -Imock -I$PROJ/include -I."
g++ $TSAN -w test_threads.cpp $PROJ/src/power_monitor.cpp $PROJ/src/servo_driver.cpp $PROJ/src/solar_tracker.cpp \
    $TX/transmission.cpp $TX/ble_uart.cpp -o $OUT/test_threads -lpthread
if ! RESULT=$(TSAN_OPTIONS=halt_on_error=1 $OUT/test_threads 2>&1); then echo "$RESULT" | head -40; exit 1; fi
echo "$RESULT" | tail -1

echo "== 5. the real target (only if PlatformIO is installed; first run downloads the platform)"
if command -v pio > /dev/null; then
  cp -r $PROJ $OUT/proj && rm -rf $OUT/proj/.pio
  printf '\nbuild_src_flags = -Wall -Wextra\n' >> $OUT/proj/platformio.ini
  (cd $OUT/proj && pio run > $OUT/pio.log 2>&1) || { tail -30 $OUT/pio.log; exit 1; }
  # Chimdi's solar_tracker.cpp has three old unused-variable warnings; nothing else may warn.
  if grep -E "warning|error" $OUT/pio.log | grep -v "src/solar_tracker.cpp"; then echo "FAIL: warnings on the target"; exit 1; fi
  grep -E "RAM:|Flash:" $OUT/pio.log
else
  echo "(skipped: no pio)"
fi
echo "ALL HOST TESTS PASSED"
