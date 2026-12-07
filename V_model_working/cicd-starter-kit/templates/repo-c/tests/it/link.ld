/* dram_base và entry lấy từ sheet ABI của repo HW (ví dụ 0x40000000). */
OUTPUT_ARCH(riscv)
ENTRY(_start)
SECTIONS
{
    . = 0x40000000;
    .text : { *(.text.init) *(.text*) }
    .tohost : { *(.tohost) }
    .rodata : { *(.rodata*) }
    .data : { *(.data*) *(.sdata*) }
    .bss : { *(.bss*) *(.sbss*) *(COMMON) }
    . = ALIGN(16);
    . += 0x4000;
    _stack_top = .;
}
