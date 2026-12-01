#!/bin/bash
# Builds transmission.cpp on the PC against mock/ and runs every scenario,
# once with the core 2/3 BLE API and once with the core 4 BLEStream API.
set -e
cd "$(dirname "$0")"
for core in 2 4; do
  g++ -std=c++17 -O1 -g -Wall -Wextra -fsanitize=address,undefined -DMOCK_CORE_MAJOR=$core -Imock -I.. \
      test_transmission.cpp -o /tmp/test_tx_core$core
  /tmp/test_tx_core$core
  /tmp/test_tx_core$core missing
  /tmp/test_tx_core$core wrap
done
