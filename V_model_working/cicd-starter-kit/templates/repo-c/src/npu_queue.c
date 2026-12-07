/* @trace NPU_DD_0001 */
#include "npu_queue.h"
#include "hal.h"

#define NPU_REG_DOORBELL 0x0010u

void npu_queue_init(struct npu_queue *q)
{
    q->head = 0;
    q->count = 0;
}

int npu_queue_submit(struct npu_queue *q, uint32_t job)
{
    if (q == 0 || job == 0)
        return NPU_E_INVAL;
    if (q->count == NPU_QUEUE_DEPTH)
        return NPU_E_FULL;
    q->jobs[(q->head + q->count) % NPU_QUEUE_DEPTH] = job;
    q->count++;
    hal_write32(NPU_REG_DOORBELL, job);
    return NPU_OK;
}
