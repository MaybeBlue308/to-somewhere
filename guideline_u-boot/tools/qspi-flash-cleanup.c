/* SPDX-License-Identifier: BSD-3-Clause */
/* Restore PS-QSPI/NOR state after program_flash before Rocket BootROM runs. */
#include "sleep.h"
#include "xil_io.h"
#include "xparameters.h"
#include "xqspipsu.h"
#include "xstatus.h"

#define STATUS_ADDR 0xFFFE9FF0U
#define READBACK_ADDR 0xFFFE9FF4U
#define PASS 0x50415353U
#define FAIL 0xBAD00000U
static XQspiPsu qspi;

static int command(u8 value)
{
	XQspiPsu_Msg msg = {
		.TxBfrPtr = &value, .RxBfrPtr = NULL, .ByteCount = 1U,
		.BusWidth = XQSPIPSU_SELECT_MODE_SPI, .Flags = XQSPIPSU_MSG_FLAG_TX,
	};
	return XQspiPsu_PolledTransfer(&qspi, &msg, 1U);
}

static void finish(u32 value)
{
	Xil_Out32(STATUS_ADDR, value);
	for (;;) __asm__ volatile("wfe");
}

int main(void)
{
	XQspiPsu_Config *cfg;
	int ret;
	u32 lqspi;

	cfg = XQspiPsu_LookupConfig(XPAR_XQSPIPSU_0_DEVICE_ID);
	if (!cfg) finish(FAIL | 1U);
	ret = XQspiPsu_CfgInitialize(&qspi, cfg, cfg->BaseAddress);
	if (ret != XST_SUCCESS) finish(FAIL | 2U);
	ret = XQspiPsu_SetOptions(&qspi, XQSPIPSU_MANUAL_START_OPTION);
	if (ret != XST_SUCCESS) finish(FAIL | 3U);
	ret = XQspiPsu_SetClkPrescaler(&qspi, XQSPIPSU_CLK_PRESCALE_8);
	if (ret != XST_SUCCESS) finish(FAIL | 4U);
	XQspiPsu_SelectFlash(&qspi, XQSPIPSU_SELECT_FLASH_CS_LOWER,
			     XQSPIPSU_SELECT_FLASH_BUS_LOWER);

	/* Micron MT25QU512A: exit four-byte address mode, then reset volatile state. */
	if (command(0x06U) != XST_SUCCESS) finish(FAIL | 5U);
	if (command(0xE9U) != XST_SUCCESS) finish(FAIL | 6U);
	if (command(0x04U) != XST_SUCCESS) finish(FAIL | 7U);
	if (command(0x66U) != XST_SUCCESS) finish(FAIL | 8U);
	if (command(0x99U) != XST_SUCCESS) finish(FAIL | 9U);
	usleep(1000U);

	/* Restore the PS linear aperture which Rocket reads at 0xc0000000. */
	ret = XQspiPsu_SetOptions(&qspi, XQSPIPSU_LQSPI_MODE_OPTION |
					XQSPIPSU_CFG_WP_HOLD_MASK);
	if (ret != XST_SUCCESS) finish(FAIL | 10U);
	XQspiPsu_Select(&qspi, XQSPIPSU_SEL_LQSPI_MASK);
	lqspi = XQspiPsu_GetLqspiConfigReg(&qspi);
	Xil_Out32(READBACK_ADDR, lqspi);
	if (!(lqspi & XQSPIPSU_LQSPI_CR_LINEAR_MASK)) finish(FAIL | 11U);
	finish(PASS);
}
