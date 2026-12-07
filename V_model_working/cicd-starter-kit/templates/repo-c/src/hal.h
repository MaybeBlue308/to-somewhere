/* hal - truy cập thanh ghi. Trên chip: MMIO. Trong UT: tests/stubs/hal_stub.c thay thế. */
#ifndef HAL_H
#define HAL_H

#include <stdint.h>

void hal_write32(uint32_t offset, uint32_t value);

#endif
