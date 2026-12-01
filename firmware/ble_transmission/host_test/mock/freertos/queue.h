// Host-test stand-in for a FreeRTOS queue: fixed length, items copied in and out.
#pragma once
#include <cstring>
#include <deque>
#include <mutex>
#include <vector>

#include "FreeRTOS.h"

struct MockQueue {  // thread-safe, like a FreeRTOS queue
  size_t length, item_size;
  std::deque<std::vector<char>> items;
  std::mutex lock;
};
typedef MockQueue* QueueHandle_t;

inline QueueHandle_t xQueueCreate(size_t length, size_t item_size) {
  MockQueue* q = new MockQueue;
  q->length = length;
  q->item_size = item_size;
  return q;
}
inline BaseType_t xQueueSend(QueueHandle_t q, const void* item, TickType_t) {
  if (q == nullptr) return pdFALSE;
  std::lock_guard<std::mutex> hold(q->lock);
  if (q->items.size() >= q->length) return pdFALSE;
  const char* p = static_cast<const char*>(item);
  q->items.emplace_back(p, p + q->item_size);
  return pdTRUE;
}
inline BaseType_t xQueueReceive(QueueHandle_t q, void* item, TickType_t) {
  if (q == nullptr) return pdFALSE;
  std::lock_guard<std::mutex> hold(q->lock);
  if (q->items.empty()) return pdFALSE;
  memcpy(item, q->items.front().data(), q->item_size);
  q->items.pop_front();
  return pdTRUE;
}
