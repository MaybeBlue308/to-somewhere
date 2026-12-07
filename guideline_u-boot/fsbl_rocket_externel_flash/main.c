/* SPDX-License-Identifier: BSD-3-Clause */
/* Boot stages stay in PS-QSPI; SiFive SPI NOR is environment-only. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "fsbl_bootrom_abi.h"
#include "fsbl_config.h"

#define FSBL_READY_MAGIC UINT32_C(0x4653424c)
#define FSBL_WAIT_MAGIC UINT32_C(0x57414954)

typedef void (*next_stage_entry_t)(uint64_t hart_id, uint64_t fdt_address);

/* .data, rather than BSS: a secondary cannot observe a stale READY value. */
static volatile uint32_t g_fsbl_ready = FSBL_WAIT_MAGIC;

static inline uint32_t read32(uintptr_t addr) { return *(volatile uint32_t *)addr; }
static inline void write32(uintptr_t addr, uint32_t value) { *(volatile uint32_t *)addr = value; }

static bool uart_putc(char value)
{
	uint32_t i;
	for (i = 0; i < FSBL_POLL_LIMIT; ++i) {
		if ((read32(SOC_UART_BASE) & (1U << 31)) == 0U) {
			write32(SOC_UART_BASE, (uint32_t)(uint8_t)value);
			return true;
		}
	}
	return false;
}

static void uart_puts(const char *text)
{
	while (text && *text) {
		if (*text == '\n')
			(void)uart_putc('\r');
		if (!uart_putc(*text++))
			return;
	}
}

static void uart_put_hex32(uint32_t value)
{
	static const char digits[] = "0123456789abcdef";
	uint32_t shift;

	for (shift = 28U;; shift -= 4U) {
		(void)uart_putc(digits[(value >> shift) & 0xfU]);
		if (shift == 0U)
			break;
	}
}

static uint32_t crc32_byte(uint32_t crc, uint8_t byte)
{
	uint32_t bit;

	crc ^= (uint32_t)byte;
	for (bit = 0U; bit < 8U; ++bit)
		crc = (crc & 1U) ? ((crc >> 1U) ^ UINT32_C(0xedb88320)) : (crc >> 1U);
	return crc;
}

static bool copy_qspi_image(const char *name, uint32_t flash_offset,
			    uint64_t load_address, uint32_t image_size,
			    uint32_t expected_crc)
{
	volatile uint64_t *out = (volatile uint64_t *)(uintptr_t)load_address;
	const volatile uint8_t *in;
	uint32_t crc = UINT32_MAX;
	uint32_t i;

	if (image_size == 0U || flash_offset > FSBL_INTERNAL_QSPI_LINEAR_SIZE ||
	    image_size > FSBL_INTERNAL_QSPI_LINEAR_SIZE - flash_offset ||
	    (load_address & UINT64_C(7)) != 0U)
		return false;
	in = (const volatile uint8_t *)(uintptr_t)(FSBL_INTERNAL_QSPI_LINEAR_BASE +
						  flash_offset);
	uart_puts("FSBL copy ");
	uart_puts(name);
	uart_puts(" from PS-QSPI\n");
	/*
	 * Keep byte reads for the PS-QSPI linear aperture, but issue only aligned
	 * 64-bit stores to the remapped PS-DDR path.  Some AXI bridges do not
	 * accept the one-byte write transaction emitted by a byte-copy loop.
	 * The last store is zero padded; the slot layout leaves ample separation
	 * after each payload and CRC covers only the real image bytes.
	 */
	for (i = 0; i < image_size;) {
		uint64_t word = 0U;
		uint32_t lane;

		for (lane = 0U; lane < 8U && i < image_size; ++lane, ++i) {
			const uint8_t byte = in[i];

			word |= (uint64_t)byte << (lane * 8U);
			crc = crc32_byte(crc, byte);
		}
		*out++ = word;
		if (i <= 8U) {
			__asm__ volatile("fence iorw, iorw" ::: "memory");
			uart_puts("FSBL first DDR 64-bit store completed\n");
		}
	}
	crc ^= UINT32_MAX;
	uart_puts("FSBL verify ");
	uart_puts(name);
	uart_puts(": crc32=0x");
	uart_put_hex32(crc);
	uart_puts(" expected=0x");
	uart_put_hex32(expected_crc);
	if (crc != expected_crc) {
		uart_puts(" FAIL\n");
		return false;
	}
	uart_puts(" OK\n");
	return true;
}

static uint64_t fdt_argument(const bootrom_info_t *info)
{
#ifdef FSBL_DIRECT_JTAG
	return (uint64_t)(uintptr_t)info;
#else
	return info ? info->dtb_address : 0U;
#endif
}

static void handoff(uint64_t hart_id, uint64_t fdt) __attribute__((noreturn));
static void handoff(uint64_t hart_id, uint64_t fdt)
{
	__asm__ volatile("csrw mie, zero\n csrci mstatus, 8\n"
			 "fence iorw, iorw\n fence.i" ::: "memory");
	((next_stage_entry_t)(uintptr_t)SOC_DRAM_BASE)(hart_id, fdt);
	for (;;) __asm__ volatile("wfi");
}

void fsbl_main(uint64_t hart_id, const bootrom_info_t *info) __attribute__((noreturn));
void fsbl_main(uint64_t hart_id, const bootrom_info_t *info)
{
	const uint64_t fdt = fdt_argument(info);
	if (hart_id != 0U) {
		while (g_fsbl_ready != FSBL_READY_MAGIC)
			__asm__ volatile("" ::: "memory");
		__asm__ volatile("fence r, rw" ::: "memory");
		handoff(hart_id, fdt);
	}

	uart_puts("FSBL boot stages from PS-QSPI; external NOR is env-only\n");
	if (!copy_qspi_image("OpenSBI", FSBL_OPENSBI_FLASH_OFFSET,
			     SOC_DRAM_BASE, FSBL_OPENSBI_SIZE, FSBL_OPENSBI_CRC32) ||
	    !copy_qspi_image("U-Boot", FSBL_UBOOT_FLASH_OFFSET,
			     FSBL_UBOOT_LOAD_ADDRESS, FSBL_UBOOT_SIZE,
			     FSBL_UBOOT_CRC32)) {
		uart_puts("FSBL FAIL: next-stage load/verify; handoff blocked\n");
		for (;;) __asm__ volatile("wfi");
	}
	__asm__ volatile("fence rw, rw\n fence.i" ::: "memory");
	g_fsbl_ready = FSBL_READY_MAGIC;
	__asm__ volatile("fence rw, rw" ::: "memory");
	uart_puts("FSBL handoff -> OpenSBI\n");
	handoff(hart_id, fdt);
}
