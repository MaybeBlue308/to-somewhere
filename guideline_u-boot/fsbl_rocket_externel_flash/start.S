/* SPDX-License-Identifier: BSD-3-Clause */
#include "fsbl_config.h"

.section .text.init,"ax",@progbits
.balign 4
.globl _fsbl_start
_fsbl_start:
  csrr a0, mhartid
  csrw mie, zero
  csrci mstatus, 8
  li t0, FSBL_HART_COUNT
  bgeu a0, t0, .Lwait
  la sp, __fsbl_stack_top
  li t1, FSBL_STACK_STRIDE
  mul t2, a0, t1
  sub sp, sp, t2
  andi sp, sp, -16
  /* Only hart 0 owns BSS and the external SPI transaction. */
  bnez a0, .Lenter_c
  la t0, __bss_start
  la t1, __bss_end
.Lclear_bss:
  bgeu t0, t1, .Lenter_c
  sd zero, 0(t0)
  addi t0, t0, 8
  j .Lclear_bss
.Lenter_c:
  /* a1 is BootROM info by default, or an FDT pointer with FSBL_DIRECT_JTAG. */
  call fsbl_main
.Lwait:
  wfi
  j .Lwait

.section .note.GNU-stack,"",@progbits
