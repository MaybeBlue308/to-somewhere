/* SPDX-License-Identifier: BSD-3-Clause */
#ifndef ROCKET_EXTERNAL_FLASH_BOOTROM_ABI_H
#define ROCKET_EXTERNAL_FLASH_BOOTROM_ABI_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
	uint32_t magic;
	uint16_t abi_major;
	uint16_t abi_minor;
	uint32_t struct_size;
	uint32_t bootrom_version;
	uint32_t flags;
	uint32_t selected_slot;
	uint32_t reset_reason;
	uint32_t last_error;
	uint32_t slot_error[2];
	uint32_t image_flags;
	uint32_t image_version;
	uint32_t platform_id;
	uint32_t image_size;
	uint64_t image_load_address;
	uint64_t image_entry_address;
	uint64_t dtb_address;
	uint64_t platform_data;
	uint64_t trap_cause;
	uint64_t trap_epc;
	uint64_t trap_tval;
	uint32_t boot_stage;
	uint32_t attempted_slots;
	uint32_t manifest_version;
	uint32_t payload_crc32;
} bootrom_info_t;

_Static_assert(sizeof(bootrom_info_t) == 128u, "bootrom_info_t size");
_Static_assert(offsetof(bootrom_info_t, dtb_address) == 72u,
	       "bootrom_info_t dtb_address offset");
#endif
