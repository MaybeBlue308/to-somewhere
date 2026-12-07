// @trace NPU_DD_0201
#include "ring.h"

namespace npu {
bool Ring::push(int v)
{
    if (count_ == kDepth)
        return false;
    buf_[(head_ + count_) % kDepth] = v;
    ++count_;
    return true;
}

std::optional<int> Ring::pop()
{
    if (count_ == 0)
        return std::nullopt;
    int v = buf_[head_];
    head_ = (head_ + 1) % kDepth;
    --count_;
    return v;
}
}  // namespace npu
