// UT của npu::Ring. Tên test (tham số thứ hai của TEST) là mã test trong docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx.
#include <gtest/gtest.h>
#include "ring.h"

// Đẩy rồi lấy ra đúng thứ tự FIFO.
TEST(npu_ring, NPU_UT_0201)
{
    npu::Ring r;
    ASSERT_TRUE(r.push(1));
    ASSERT_TRUE(r.push(2));
    EXPECT_EQ(r.pop(), 1);
    EXPECT_EQ(r.pop(), 2);
}

// Ring đầy: push thứ kDepth + 1 trả false; ring rỗng: pop trả nullopt.
TEST(npu_ring, NPU_UT_0202)
{
    npu::Ring r;
    for (int i = 0; i < static_cast<int>(npu::Ring::kDepth); ++i)
        ASSERT_TRUE(r.push(i));
    EXPECT_FALSE(r.push(99));
    npu::Ring e;
    EXPECT_FALSE(e.pop().has_value());
}
