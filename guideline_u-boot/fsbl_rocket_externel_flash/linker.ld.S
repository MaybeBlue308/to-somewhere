/* SPDX-License-Identifier: BSD-3-Clause */
#include "fsbl_config.h"

OUTPUT_ARCH(riscv)
ENTRY(_fsbl_start)
MEMORY { EXEC (rwx) : ORIGIN = SOC_EXEC_RAM_BASE, LENGTH = SOC_EXEC_RAM_SIZE }
SECTIONS {
  . = ORIGIN(EXEC);
  .text : ALIGN(16) { KEEP(*(.text.init)) *(.text*) } > EXEC
  .rodata : ALIGN(16) { *(.rodata*) } > EXEC
  .data : ALIGN(16) { *(.data*) *(.sdata*) } > EXEC
  .bss (NOLOAD) : ALIGN(16) { __bss_start = .; *(.bss*) *(.sbss*) *(COMMON); . = ALIGN(8); __bss_end = .; } > EXEC
  __fsbl_image_end = .;
  __fsbl_stack_top = ORIGIN(EXEC) + LENGTH(EXEC);
  /DISCARD/ : { *(.eh_frame*) *(.gcc_except_table*) *(.note*) }
  ASSERT(__fsbl_image_end <= __fsbl_stack_top - FSBL_HART_COUNT * FSBL_STACK_STRIDE,
         "FSBL image overlaps per-hart stacks")
}
