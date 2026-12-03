// Host-test stand-in: a fixed "random" boot id.
#pragma once
#include <cstdint>
inline uint32_t esp_random() { return 0x3F2A91C0u; }
