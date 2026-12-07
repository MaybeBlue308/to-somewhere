/* Khởi động bare-metal theo ABI của simulation: entry = _start, kết thúc qua tohost (0 = đạt). */
    .section .text.init
    .globl _start
_start:
    la   sp, _stack_top
    call main
    slli a0, a0, 1
    ori  a0, a0, 1
    la   t0, tohost
1:  sd   a0, 0(t0)
    j    1b

    .section .tohost, "aw", @progbits
    .align 6
    .globl tohost
tohost: .dword 0
    .align 6
    .globl fromhost
fromhost: .dword 0
