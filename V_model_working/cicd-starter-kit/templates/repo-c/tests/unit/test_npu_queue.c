/* UT của npu_queue. Tên mỗi hàm test là mã test trong docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx (trang Tests, cột case). */
#include <stdarg.h>
#include <stddef.h>
#include <setjmp.h>
#include <stdint.h>
#include <cmocka.h>

#include "npu_queue.h"

/* Gửi job hợp lệ: job vào queue và doorbell được ghi đúng một lần với mã job. */
static void NPU_UT_0001(void **state)
{
    struct npu_queue q;
    (void)state;
    npu_queue_init(&q);
    expect_value(hal_write32, offset, 0x0010u);
    expect_value(hal_write32, value, 0x42u);
    assert_int_equal(npu_queue_submit(&q, 0x42u), NPU_OK);
    assert_int_equal(q.count, 1);
}

/* Job 0 hoặc queue NULL: trả NPU_E_INVAL, không ghi doorbell. */
static void NPU_UT_0002(void **state)
{
    struct npu_queue q;
    (void)state;
    npu_queue_init(&q);
    assert_int_equal(npu_queue_submit(&q, 0), NPU_E_INVAL);
    assert_int_equal(npu_queue_submit(NULL, 1), NPU_E_INVAL);
    assert_int_equal(q.count, 0);
}

/* Queue đầy: lần gửi thứ NPU_QUEUE_DEPTH + 1 trả NPU_E_FULL. */
static void NPU_UT_0003(void **state)
{
    struct npu_queue q;
    (void)state;
    npu_queue_init(&q);
    for (uint32_t i = 1; i <= NPU_QUEUE_DEPTH; i++) {
        expect_value(hal_write32, offset, 0x0010u);
        expect_value(hal_write32, value, i);
        assert_int_equal(npu_queue_submit(&q, i), NPU_OK);
    }
    assert_int_equal(npu_queue_submit(&q, 99u), NPU_E_FULL);
}

int main(void)
{
    const struct CMUnitTest tests[] = {
        cmocka_unit_test(NPU_UT_0001),
        cmocka_unit_test(NPU_UT_0002),
        cmocka_unit_test(NPU_UT_0003),
    };
    return cmocka_run_group_tests_name("npu_queue", tests, NULL, NULL);
}
