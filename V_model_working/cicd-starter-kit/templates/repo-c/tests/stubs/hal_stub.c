/* Stub của hal cho UT trên host: không ghi phần cứng, chỉ kiểm giá trị test mong đợi (CMocka). */
#include <stdarg.h>
#include <stddef.h>
#include <setjmp.h>
#include <stdint.h>
#include <cmocka.h>

#include "hal.h"

void hal_write32(uint32_t offset, uint32_t value)
{
    check_expected(offset);
    check_expected(value);
}
