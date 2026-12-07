/* NPU_ST_0001: trên board, firmware gửi đủ NPU_QUEUE_DEPTH job cho NPU thật, job tiếp theo bị từ chối
 * (kiểm chứng NPU_SR_0001). In kết quả qua UART và trả 0 khi đạt.
 * UART_BASE lấy từ memory map trong SAD của repo phần cứng; giá trị dưới đây là UART0 của PS trên ZCU102. */
#include <stdint.h>
#include "npu_queue.h"

#ifndef UART_BASE
#define UART_BASE 0xFF000000u
#endif
#define UART_SR   (*(volatile uint32_t *)(uintptr_t)(UART_BASE + 0x2Cu))
#define UART_FIFO (*(volatile uint32_t *)(uintptr_t)(UART_BASE + 0x30u))
#define UART_TXFULL 0x10u

static void put(const char *s)
{
    for (; *s; s++) {
        while (UART_SR & UART_TXFULL)
            ;
        UART_FIFO = (uint32_t)(unsigned char)*s;
    }
}

int main(void)
{
    struct npu_queue q;
    int ok = 1;
    npu_queue_init(&q);
    for (unsigned i = 1; i <= NPU_QUEUE_DEPTH; i++)
        if (npu_queue_submit(&q, i) != NPU_OK)
            ok = 0;
    if (npu_queue_submit(&q, 99u) != NPU_E_FULL)
        ok = 0;
    put(ok ? "NPU_ST_0001 PASS\r\nALL PASS\r\n" : "NPU_ST_0001 FAIL: queue không đúng NPU_SR_0001\r\n");
    return ok ? 0 : 1;
}
