/* NPU_IT_0001: queue và hal thật ghép với nhau trên simulation. Trả 0 khi đạt. */
#include "npu_queue.h"

int main(void)
{
    struct npu_queue q;
    npu_queue_init(&q);
    for (unsigned i = 1; i <= NPU_QUEUE_DEPTH; i++)
        if (npu_queue_submit(&q, i) != NPU_OK)
            return 1;
    if (npu_queue_submit(&q, 99u) != NPU_E_FULL)
        return 2;
    return 0;
}
