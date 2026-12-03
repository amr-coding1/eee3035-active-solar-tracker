// Host-test stand-in for FreeRTOS (only what ble_uart uses).
#pragma once
#include <cstdint>
typedef int BaseType_t;
typedef uint32_t TickType_t;
#define pdTRUE 1
#define pdFALSE 0
