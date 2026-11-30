#!/usr/bin/env bash
# Builds and runs the PC tests for transmission_format.h (no board needed).
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined -o /tmp/test_transmission_format test_transmission_format.cpp
/tmp/test_transmission_format
