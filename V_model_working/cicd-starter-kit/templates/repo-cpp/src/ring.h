// npu::Ring - ring buffer cố định kích thước (module ví dụ của template).
#pragma once
#include <array>
#include <cstddef>
#include <optional>

namespace npu {
class Ring {
public:
    static constexpr std::size_t kDepth = 4;
    bool push(int v);
    std::optional<int> pop();
    std::size_t size() const { return count_; }
private:
    std::array<int, kDepth> buf_{};
    std::size_t head_ = 0, count_ = 0;
};
}  // namespace npu
