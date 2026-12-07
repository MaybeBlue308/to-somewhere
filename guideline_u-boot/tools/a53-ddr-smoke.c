/* SPDX-License-Identifier: BSD-3-Clause */
/* One-shot A53 test proving that PS DDR is initialized and writable. */
#include "xil_io.h"
#include "xil_types.h"

#define TEST_ADDRESS UINT64_C(0x10000000)
#define STATUS_ADDR  0xFFFE9FE0U
#define VALUE_LO_ADDR 0xFFFE9FE4U
#define VALUE_HI_ADDR 0xFFFE9FE8U
#define PASS UINT32_C(0x50415353)
#define FAIL UINT32_C(0xBAD00001)
#define PATTERN UINT64_C(0x4452445041535331)

static void finish(u32 status, u64 value)
{
	Xil_Out32(VALUE_LO_ADDR, (u32)value);
	Xil_Out32(VALUE_HI_ADDR, (u32)(value >> 32));
	Xil_Out32(STATUS_ADDR, status);
	/* Make all three OCM result words visible to the debug AP before WFE. */
	__asm__ volatile("dsb sy" ::: "memory");
	for (;;) __asm__ volatile("wfe");
}

int main(void)
{
	volatile u64 *const ddr = (volatile u64 *)(UINTPTR)TEST_ADDRESS;
	const u64 saved = *ddr;
	u64 value;

	*ddr = PATTERN;
	__asm__ volatile("dsb sy" ::: "memory");
	value = *ddr;
	*ddr = saved;
	__asm__ volatile("dsb sy" ::: "memory");
	finish(value == PATTERN ? PASS : FAIL, value);
}
