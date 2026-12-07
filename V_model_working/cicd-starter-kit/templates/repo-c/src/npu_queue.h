/* npu_queue - job queue gửi job xuống NPU qua thanh ghi doorbell (module ví dụ của template). */
#ifndef NPU_QUEUE_H
#define NPU_QUEUE_H

#include <stdint.h>

#define NPU_QUEUE_DEPTH 4u

enum npu_status { NPU_OK = 0, NPU_E_INVAL = -1, NPU_E_FULL = -2 };

struct npu_queue {
    uint32_t jobs[NPU_QUEUE_DEPTH];
    uint32_t head;
    uint32_t count;
};

void npu_queue_init(struct npu_queue *q);
int npu_queue_submit(struct npu_queue *q, uint32_t job);

#endif
