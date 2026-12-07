"""Read-only host contract tests for the reviewed SOVRA U-Boot baseline.

These tests validate source/configuration facts mapped by BASELINE_MAPPED DDs.
They do not program hardware and do not prove runtime boot or persistence.
"""
from __future__ import annotations

import os
import re
import unittest
from pathlib import Path


DEFAULT_SOURCE_ROOT = Path(__file__).resolve().parents[3] / "u-boot_working"


def source_root() -> Path:
    return Path(os.environ.get("UBOOT_SOURCE_ROOT", DEFAULT_SOURCE_ROOT)).expanduser().resolve()


def parse_assignments(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def parse_config(text: str) -> dict[str, str]:
    values = parse_assignments(text)
    for name in re.findall(r"^# (CONFIG_[A-Z0-9_]+) is not set$", text, re.MULTILINE):
        values[name] = "n"
    return values


class UBootBaselineContracts(unittest.TestCase):
    """One executable source contract for each reviewed BASELINE_MAPPED DD."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = source_root()
        cls.paths = {
            "env": cls.root / "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env",
            "board": cls.root / "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c",
            "header": cls.root / "include/configs/viettel_sovra_rocket.h",
            "config": cls.root / "configs/viettel_sovra_rocket_deconfig",
            "dts": cls.root / "arch/riscv/dts/viettel-sovra-rocket.dts",
            "env_sf": cls.root / "env/sf.c",
            "autoboot": cls.root / "common/autoboot.c",
        }
        missing = [str(path) for path in cls.paths.values() if not path.is_file()]
        if missing:
            raise AssertionError("Missing U-Boot baseline files: " + ", ".join(missing))
        cls.text = {key: path.read_text(encoding="utf-8") for key, path in cls.paths.items()}
        cls.env = parse_assignments(cls.text["env"])
        cls.config = parse_config(cls.text["config"])

    def assertContainsAll(self, text: str, *needles: str) -> None:  # noqa: N802 - unittest style
        for needle in needles:
            self.assertIn(needle, text, f"missing source contract: {needle}")

    def test_UBOOT_UT_BOOT_002(self) -> None:
        """UBOOT-SDD-BOOT-002: boot menu and autoboot source policy."""
        self.assertEqual(self.env["bootmenu_0"], "Boot from QSPI=run boot_qspi")
        self.assertTrue(self.env["bootmenu_1"].endswith("eMMC controller unavailable; false"))
        self.assertEqual(self.env["bootmenu_2"], "U-boot console=echo U-Boot console")
        self.assertIn('"bootcmd_qspi=run boot_qspi\\0"', self.text["header"])
        self.assertContainsAll(self.text["autoboot"], 'env_get("bootcmd")', "autoboot_command")

    def test_UBOOT_UT_BOOT_003(self) -> None:
        """UBOOT-SDD-BOOT-003: raw-QSPI validation, copy and handoff order."""
        self.assertEqual(self.env["qspi_dtb_addr"], "0xc0500000")
        self.assertEqual(self.env["qspi_kernel_addr"], "0xc0600000")
        self.assertEqual(self.env["qspi_rootfs_addr"], "0xc1a00000")
        command = self.env["boot_qspi"]
        self.assertContainsAll(command, "run check_dtb", "run check_kernel", "run get_rootfs_size")
        self.assertContainsAll(command, "cp.b ${qspi_dtb_addr}", "cp.b ${qspi_kernel_addr}", "cp.b ${qspi_rootfs_addr}")
        self.assertLess(command.index("run check_dtb"), command.index("cp.b ${qspi_dtb_addr}"))
        self.assertLess(command.index("cp.b ${qspi_rootfs_addr}"), command.index("booti "))
        self.assertTrue(command.endswith("run boot_fail"))

    def test_UBOOT_UT_ENV_002(self) -> None:
        """UBOOT-SDD-ENV-002: redundant SPI-NOR Environment configuration and source flow."""
        expected = {
            "CONFIG_ENV_SIZE": "0x20000",
            "CONFIG_ENV_OFFSET": "0x00700000",
            "CONFIG_ENV_OFFSET_REDUND": "0x00780000",
            "CONFIG_ENV_SECT_SIZE": "0x10000",
            "CONFIG_ENV_SPI_BUS": "1",
            "CONFIG_ENV_SPI_CS": "0",
        }
        for key, value in expected.items():
            self.assertEqual(self.config.get(key), value, key)
        source = self.text["env_sf"]
        self.assertContainsAll(
            source,
            "static int env_sf_load(void)",
            "static int env_sf_save(void)",
            "spi_flash_read(env_flash, CONFIG_ENV_OFFSET",
            "spi_flash_read(env_flash, CONFIG_ENV_OFFSET_REDUND",
            "spi_flash_write(env_flash, env_new_offset",
            "spi_flash_read(env_flash, env_new_offset, CONFIG_ENV_SIZE",
            ".load\t\t= env_sf_load",
            ".save\t\t= ENV_SAVE_PTR(env_sf_save)",
        )

    def test_UBOOT_UT_DRV_001(self) -> None:
        """UBOOT-SDD-DRV-001: UART console binding and board identification hook."""
        dts = self.text["dts"]
        self.assertContainsAll(
            dts,
            "stdout-path = &uart0;",
            "uart0: serial@10020000",
            'compatible = "sifive,uart0";',
            "current-speed = <115200>;",
        )
        self.assertContainsAll(self.text["board"], "int checkboard(void)", "Board: Viettel SOVRA Rocket ZCU102")

    def test_UBOOT_UT_DRV_002(self) -> None:
        """UBOOT-SDD-DRV-002: separate PS-QSPI and external-SPI controller contracts."""
        dts = self.text["dts"]
        self.assertContainsAll(
            dts,
            "qspi: spi@ff0f0000",
            'compatible = "xlnx,zynqmp-qspi-1.0";',
            "external_spi: spi@10030000",
            'compatible = "sifive,spi0";',
        )
        self.assertGreaterEqual(dts.count('compatible = "jedec,spi-nor";'), 2)
        for key in ("CONFIG_SPI", "CONFIG_DM_SPI", "CONFIG_SPI_MEM", "CONFIG_SPI_SIFIVE", "CONFIG_SPI_FLASH", "CONFIG_DM_SPI_FLASH"):
            self.assertEqual(self.config.get(key), "y", key)

    def test_UBOOT_UT_MEM_001(self) -> None:
        """UBOOT-SDD-MEM-001: runtime destinations are ordered, aligned and within DDR."""
        dts = self.text["dts"]
        match = re.search(r"memory@80000000\s*\{.*?reg = <0x0 (0x[0-9a-f]+) 0x0 (0x[0-9a-f]+)>;", dts, re.DOTALL)
        self.assertIsNotNone(match, "DDR range not found in Device Tree")
        base, size = (int(value, 16) for value in match.groups())
        addresses = [int(self.env[name], 16) for name in ("kernel_addr_r", "fdt_addr_r", "ramdisk_addr_r")]
        self.assertEqual(addresses, sorted(addresses))
        for address in addresses:
            self.assertGreaterEqual(address, base)
            self.assertLess(address, base + size)
            self.assertEqual(address % 0x1000, 0)

    def test_UBOOT_UT_MEM_002(self) -> None:
        """UBOOT-SDD-MEM-002: artifact and Environment storage domains remain separate."""
        dts = self.text["dts"]
        self.assertContainsAll(dts, "<0x0 0xc0000000 0x0 0x8000000>", "external_spi: spi@10030000")
        artifact_addresses = [int(self.env[name], 16) for name in ("qspi_dtb_addr", "qspi_kernel_addr", "qspi_rootfs_addr")]
        for address in artifact_addresses:
            self.assertTrue(0xC0000000 <= address < 0xC8000000, hex(address))
        self.assertEqual(self.config["CONFIG_ENV_SPI_BUS"], "1")
        self.assertEqual(self.config["CONFIG_ENV_SPI_CS"], "0")
        for key in ("CONFIG_ENV_OFFSET", "CONFIG_ENV_OFFSET_REDUND"):
            self.assertLess(int(self.config[key], 16), 0x00800000, key)
        self.assertNotIn(self.config["CONFIG_ENV_OFFSET"].lower(), {"0x03fc0000", "0x03fe0000"})

    def test_UBOOT_UT_ERR_003(self) -> None:
        """UBOOT-SDD-ERR-003: stable diagnostic tokens flow to fail output."""
        env_text = self.text["env"]
        self.assertContainsAll(
            env_text,
            "no_valid_dtb_at_${qspi_dtb_addr}",
            "no_riscv_image_at_${qspi_kernel_addr}",
            "initrd_size_missing_in_source_dtb",
            "booti_returned",
        )
        self.assertEqual(self.env["boot_fail"], "echo [VIETTEL SOVRA BOOT] ERROR: ${boot_errmsg}; false")
        self.assertNotRegex(self.env["boot_fail"], r"(?i)(private|secret|key)=")

    def test_UBOOT_UT_ERR_004(self) -> None:
        """UBOOT-SDD-ERR-004: raw-QSPI failures are fail-closed without implicit fallback."""
        command = self.env["boot_qspi"]
        self.assertRegex(command, r"^setenv boot_errmsg; if run check_dtb && run check_kernel && run get_rootfs_size;")
        self.assertIn("setenv boot_errmsg booti_returned", command)
        self.assertTrue(command.endswith("run boot_fail"))
        self.assertNotRegex(command, r"\b(run boot_mmc|dhcp|tftpboot)\b")
        self.assertTrue(self.env["boot_fail"].endswith("; false"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
