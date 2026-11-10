# Danh sách patch U-Boot viettel_sovra_rocket

Base: U-Boot DENX `v2024.01`, commit `866ca972d6c3cabeaf6dbac431e8e08bb30b3c8e`. Đường dẫn ở cột cuối tính từ **gốc source U-Boot**, không phải thư mục patch. Áp patch theo thứ tự; xem [README.md](README.md) để biết phụ thuộc, cách build và revert.

| Patch | Bổ sung feature gì | Sửa hoặc thêm file source nào |
| --- | --- | --- |
| [0001 — Board CVA6](0001-riscv-add-Viettel-SOVRA-CVA6-board-target.patch) | Thêm board target `TARGET_VIETTEL_SOVRA_ROCKET`, control DTS, defconfig và policy raw QSPI ban đầu. | `arch/riscv/Kconfig`<br>`arch/riscv/dts/Makefile`<br>`arch/riscv/dts/viettel-sovra-rocket.dts`<br>`board/viettel/viettel_sovra_rocket/Kconfig`<br>`board/viettel/viettel_sovra_rocket/Makefile`<br>`board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c`<br>`board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`<br>`configs/viettel_sovra_rocket_deconfig`<br>`include/configs/viettel_sovra_rocket.h` |
| [0002 — Tài liệu board](0002-doc-describe-Viettel-SOVRA-CVA6-port-boundary.patch) | Thêm hướng dẫn build và giới hạn của profile ban đầu. **Nội dung environment và policy cần cập nhật sau các patch sau.** | `doc/board/viettel/viettel_sovra_rocket.rst` |
| [0003 — Menu ngắt autoboot](0003-boot-add-SOVRA-autoboot-interrupt-menu.patch) | Đặt `bootdelay=1` mặc định; ngắt autoboot để mở menu ASCII: QSPI, eMMC chưa sẵn sàng và console. | `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`<br>`boot/Kconfig`<br>`common/autoboot.c`<br>`configs/viettel_sovra_rocket_deconfig` |
| [0004 — Distro boot QSPI](0004-boot-use-QSPI-only-legacy-distro-policy.patch) | Bật legacy distro boot với target mặc định chỉ `qspi`, gọi policy raw QSPI. Patch này **chưa thêm `boot.scr`**. | `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`<br>`configs/viettel_sovra_rocket_deconfig`<br>`include/configs/viettel_sovra_rocket.h` |
| [0005 — Environment NOR A/B](0005-env-configure-redundant-external-SPI-NOR.patch) | Cấu hình SPI NOR ngoài SiFive bus 1/CS0, Winbond và environment redundant A/B. Địa chỉ, clock và erase geometry cần kiểm chứng trên phần cứng. | `arch/riscv/dts/viettel-sovra-rocket.dts`<br>`configs/viettel_sovra_rocket_deconfig` |
| [0006 — Kiểm tra env sau ghi](0006-env-verify-SOVRA-redundant-write-before-retirement.patch) | Với target SOVRA, kiểm tra erase geometry và đọc đối chiếu bản env mới trước khi đánh dấu bản cũ obsolete. Cần test mất nguồn; phụ thuộc 0005. | `env/sf.c` |
| [0007 — Boot JTAG debug](0007-boot-add-development-JTAG-preloaded-image-policy.patch) | Thêm `boot_jtag` cho kernel, DTB và initramfs đã được nạp vào RAM. Đây là đường raw `booti` **chỉ dành cho debug**, chưa xác thực chữ ký. | `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env` |
| [0008 — FIT signature fragment](0008-fit-add-development-signature-support-fragment.patch) | Thêm config fragment để thử build hỗ trợ FIT signature, RSA và SHA-256; fragment không tự bật. **Chưa có public key, policy bắt buộc chữ ký hoặc verified boot hoàn chỉnh.** | `configs/viettel_sovra_rocket_fit_dev.config` |
| [0009 — Control DTS Rocket](0009-riscv-use-Rocket-external-NOR-control-device-tree.patch) | Thay DTS CVA6 ban đầu bằng mô tả hardware Rocket hai hart theo control DTB trong binary tham chiếu; cập nhật nhãn board. Bỏ node `/binman` chỉ phục vụ packaging. | `arch/riscv/dts/viettel-sovra-rocket.dts`<br>`arch/riscv/Kconfig`<br>`board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c` |
| [0010 — FIT signing tool](0010-fit-enable-signature-support-and-add-host-signing-he.patch) | Bật cấu hình FIT signature, RSA/SHA-256 và thêm tool host ký FIT, thêm public key `required=conf` vào bản sao control DTB. Positive signed FIT đã PASS trên board; raw `booti`/JTAG vẫn là bypass development nên chưa phải production fail-closed. | `configs/viettel_sovra_rocket_deconfig`<br>`tools/sovra-sign-fit.py` |
| [0011 — Sửa tên thuộc tính initrd](0011-env-preserve-linux-initrd-property-names.patch) | Giữ `linux,initrd-start` và `linux,initrd-end` nguyên vẹn khi tiền xử lý default environment, khắc phục lỗi boot QSPI. | `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env` |
| [0012 — Cập nhật tài liệu source](0012-doc-update-Viettel-SOVRA-Rocket-operating-boundary.patch) | Đồng bộ tài liệu board trong source với QSPI policy, FIT/RSA và environment A/B đã triển khai. | `doc/board/viettel/viettel_sovra_rocket.rst` |

Áp đủ đến **0009** để có DTS Rocket; 0001 riêng lẻ còn là DTS CVA6 ban đầu.
Ngày 2026-11-09, 0001–0011 tạo đúng tree của source HEAD
`0f26e8f24bd05efee1a9eeea577eb71c11ade0d5`; áp tiếp patch tài liệu 0012 tạo
tree `1d6e1bed806137f489d543c12cb6f468eadafda9`. Positive signed FIT đã PASS
trên board; negative board tests, saveenv A/B mất nguồn và production trust
chain vẫn chưa hoàn tất. `checkpatch` còn các cảnh báo nêu trong README chính.
