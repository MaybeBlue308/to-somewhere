/* hal trên chip: ghi thanh ghi qua MMIO. NPU_BASE lấy từ memory map trong SAD của repo HW. */
#include "hal.h"

#ifndef NPU_BASE
#define NPU_BASE 0x40100000u   /* ví dụ: vùng DRAM dùng thay khối NPU khi chạy simulation mẫu */
#endif

void hal_write32(uint32_t offset, uint32_t value)
{
    *(volatile uint32_t *)(uintptr_t)(NPU_BASE + offset) = value;
}
