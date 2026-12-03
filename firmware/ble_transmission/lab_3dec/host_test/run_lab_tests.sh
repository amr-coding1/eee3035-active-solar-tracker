#!/bin/bash
# PC tests of the lab build (no board needed). Uses copies of the mocks of
# ../../host_test (with Serial input and setCalibration added).
#   1. the changed files with every warning an error (C++11, like the board);
#   2. test_lab.cpp: tracker_lab/src/main.cpp, setup() + loop(), with
#      AddressSanitizer and UBSan: main, nopanel, nosensing;
#   3. nothing defined outside a class in transmission.cpp / ble_uart.cpp.
set -e
cd "$(dirname "$0")"
PROJ=../tracker_lab
OUT=$(mktemp -d)
BASE="-std=gnu++11 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined -Imock -I$PROJ/include -I."
STRICT="-Wall -Wextra -Woverloaded-virtual -Werror"
for f in transmission ble_uart power_monitor; do g++ $BASE $STRICT -Wno-unused-parameter -c $PROJ/src/$f.cpp -o $OUT/$f.o; done
# main.cpp: Chimdi's power_task line has a missing-initialiser warning of its own
g++ $BASE $STRICT -Wno-unused-parameter -Wno-missing-field-initializers -c $PROJ/src/main.cpp -o $OUT/main.o
for f in servo_driver solar_tracker; do g++ $BASE -w -c $PROJ/src/$f.cpp -o $OUT/$f.o; done
g++ $BASE -Wall -Wno-unused-function -c test_lab.cpp -o $OUT/test_lab.o
g++ $BASE $OUT/*.o -o $OUT/test_lab
for s in main nopanel nosensing; do
  if ! RESULT=$($OUT/test_lab $s 2>&1); then echo "$RESULT" | grep -E "FAIL|ERROR" | head -20; exit 1; fi
  echo "$RESULT" | tail -1
done
g++ -std=gnu++11 -c -Imock -I$PROJ/include $PROJ/src/transmission.cpp -o $OUT/t.o
g++ -std=gnu++11 -c -Imock -I$PROJ/include $PROJ/src/ble_uart.cpp -o $OUT/b.o
FREE=$(nm -C --defined-only $OUT/t.o $OUT/b.o | awk '$2 ~ /^[TtDdBbRr]$/ {$1=""; $2=""; print substr($0, 3)}' |
       grep -vE '^((vtable|typeinfo|typeinfo name) for )?(Transmission|PowerAverage|MinuteStore|BleUart)::' |
       grep -vE '^std::|^__gthread' | sort -u || true)
if [ -n "$FREE" ]; then echo "FAIL: defined outside the classes:"; echo "$FREE"; exit 1; fi
echo "every symbol is a member of Transmission, PowerAverage, MinuteStore or BleUart"
echo "ALL LAB HOST TESTS PASSED"
