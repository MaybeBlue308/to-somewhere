# Patch port U-Boot 2024.01 — viettel_sovra_rocket (bản nháp để review)

Base duy nhất đã kiểm tra: U-Boot DENX `v2024.01`, commit `866ca972d6c3cabeaf6dbac431e8e08bb30b3c8e`. Patch dùng path tương đối từ gốc source U-Boot. Không áp bộ này trực tiếp vào source 2026.10-rc5 hoặc U-Boot Xilinx 2023.01.

## Phạm vi từng patch

| Patch | Chức năng | Phụ thuộc / giới hạn |
| --- | --- | --- |
| `0001-riscv-add-Viettel-SOVRA-CVA6-board-target.patch` | Board target `TARGET_VIETTEL_SOVRA_ROCKET` riêng, Kconfig, DTS, config và raw QSPI policy ban đầu. | DTS CVA6 ban đầu được thay bằng DTS Rocket ở 0009. Patch ban đầu còn gộp nhiều nhóm; không phải các patch dưới độc lập với nó. |
| `0002-doc-describe-Viettel-SOVRA-CVA6-port-boundary.patch` | Tài liệu ban đầu. | Mô tả initial profile tại thời điểm patch 0001; các phát biểu board/environment/bootdelay/policy trong tài liệu này trở nên **lỗi thời** sau 0003–0009. Cần cập nhật ở patch tài liệu tiếp theo trước khi release. |
| `0003-boot-add-SOVRA-autoboot-interrupt-menu.patch` | Mặc định `bootdelay=1`; ngắt autoboot mở menu ASCII QSPI, eMMC chưa sẵn sàng, console. | Sửa code `common/autoboot.c` dùng chung, gate menu bằng `CONFIG_VIETTEL_SOVRA_ROCKET_MENU_ON_ABORT`; cần regression QEMU và test board. Không ép lại env đã lưu. |
| `0004-boot-use-QSPI-only-legacy-distro-policy.patch` | `CONFIG_DISTRO_DEFAULTS`, `distro_bootcmd`, target QSPI duy nhất gọi raw `boot_qspi`. | Không chứa `boot.scr`; macro distro upstream có policy chung, cần audit resolved env và security. |
| `0005-env-configure-redundant-external-SPI-NOR.patch` | DT SiFive SPI flash, bus 1/CS0; A/B offsets `0x700000`/`0x780000`, size `0x20000`; auto sector và Winbond. | Địa chỉ/clock/flash là contract Rocket kế thừa, cần đối chiếu bitstream thực; verify JEDEC, erase geometry và vùng xóa trước khi dùng `saveenv`. |
| `0006-env-verify-SOVRA-redundant-write-before-retirement.patch` | Geometry check và readback so khớp env mới trước khi retire env cũ; chỉ bật hành vi mới cho target SOVRA. | Thay đổi shared `env/sf.c`, cần review/regression và test mất nguồn. Phụ thuộc 0005. Không chứng minh A/B atomic trên mọi chip. |
| `0007-boot-add-development-JTAG-preloaded-image-policy.patch` | Lệnh env `run boot_jtag` dùng image/DTB/initrd đã preload và `jtag_initrd_size`. | **Chỉ debug, dùng raw `booti`, không xác thực.** Không dùng như profile secure. Cần kiểm bounds, địa chỉ hợp đồng và board test. |
| `0008-fit-add-development-signature-support-fragment.patch` | Config fragment bật code FIT signature/RSA/SHA256, tắt legacy image format. | Fragment không tự bật; từ 0010, cấu hình chính đã bật signature support. Chưa có key/`required` trong binary mặc định, chưa có signed FIT boot policy và 0007 vẫn là raw bypass. |
| `0009-riscv-use-Rocket-external-NOR-control-device-tree.patch` | Dùng DTS Rocket hai hart từ binary tham chiếu, cập nhật nhãn board. | Thay DTS CVA6 từ 0001; bỏ node binman build-only vì không tương thích config 2024.01. Phần hardware DT đã đối chiếu, chưa test board. |

| `0010-fit-enable-signature-support-and-add-host-signing-he.patch` | Bật FIT signature/RSA/SHA-256 trong default config và thêm tool host ký FIT/chèn key vào bản sao control DTB. | Chưa provision key, chưa bắt buộc signed boot; raw `booti`/JTAG vẫn tồn tại. Xem [FIT_SIGNATURE_TOOL.md](../../FIT_SIGNATURE_TOOL.md). |
| `0011-env-preserve-linux-initrd-property-names.patch` | Chặn macro `linux` trong environment riêng của Rocket để giữ tên thuộc tính initrd khi build. | Phụ thuộc 0001/0007; saved environment cũ cần xử lý riêng. Chưa test board sau sửa. |

Không có network/DHCP/TFTP hoặc Update Firmware trong profile. `bootdelay=1` chỉ là default: saved environment có thể chọn giá trị khác; không tự đặt lại mỗi lần boot.

## Áp dụng trên branch để có thể revert

Làm trên checkout riêng; trước tiên kiểm tra trạng thái. `git am` tạo commit mới, không nên chạy trên working tree có thay đổi chưa lưu.

```sh
UBOOT=/workspaces-ssd/khoand30/working/TE0823/src/cva6-u-boot-v2024.01
PATCHES=/workspaces-ssd/khoand30/working/TE0823/src/patch_file_porting

git -C "$UBOOT" rev-parse HEAD
git -C "$UBOOT" status --short
# Chỉ tiếp tục khi HEAD là base nêu trên và status sạch.
git -C "$UBOOT" switch -c viettel-sovra-feature-test
git -C "$UBOOT" am "$PATCHES"/00[0-1][0-9]-*.patch
```

Nếu `git am` dừng giữa chừng, kiểm tra lỗi rồi dùng `git -C "$UBOOT" am --abort` để hủy *phiên am đang chạy*. Không dùng lệnh này khi không có phiên am.

Sau khi test, có thể `git -C "$UBOOT" revert <commit>` để tạo commit hoàn tác; nếu muốn bỏ nhiều patch đã commit, revert theo thứ tự ngược và xử lý phụ thuộc. Ví dụ `git revert <commit-0008>` chỉ hoàn tác patch cuối; các patch sau/sửa cùng file có thể làm revert bị conflict. Không dùng `git reset --hard` trên source có dữ liệu cần giữ. Nếu chỉ dùng `git apply` mà **chưa commit**, dùng `git apply --reverse --check <patch-cuoi>` rồi `git apply --reverse <patch-cuoi>`, lặp ngược thứ tự; lệnh chỉ an toàn khi không làm mất sửa đổi khác cùng vùng. Bỏ 0005 thì 0006 không còn phù hợp.

## Build host

```sh
OUT=/tmp/viettel-sovra-feature-build
make -C "$UBOOT" O="$OUT" ARCH=riscv \
  KBUILD_DEFCONFIG=viettel_sovra_rocket_deconfig defconfig
make -C "$UBOOT" O="$OUT" ARCH=riscv \
  CROSS_COMPILE=riscv64-linux-gnu- -j"$(nproc)"
```

Để **chỉ thử build code crypto**, sau build profile trên:

```sh
"$UBOOT/scripts/kconfig/merge_config.sh" -m -O "$OUT" \
  "$OUT/.config" "$UBOOT/configs/viettel_sovra_rocket_fit_dev.config"
make -C "$UBOOT" O="$OUT" ARCH=riscv CROSS_COMPILE=riscv64-linux-gnu- olddefconfig
make -C "$UBOOT" O="$OUT" ARCH=riscv CROSS_COMPILE=riscv64-linux-gnu- -j"$(nproc)"
```

Không copy binary build thử vào artifact/flash. `CONFIG_FIT_SIGNATURE` chỉ là hỗ trợ, không có key trong control DT; raw QSPI/JTAG vẫn có thể chạy. Trước verified boot cần slot FIT, memory bounds, provisioning key, bắt buộc ký, xác thực U-Boot/control DT bởi prior stage và kiểm signed/unsigned/tampered/bypass, như `../../DETAIL_PORTING.md`.

## Kiểm tra hiện tại

- Áp 0001–0010 vào index tạm với `git apply --cached --whitespace=error`, sau đó reverse theo thứ tự ngược: tree khớp lại base; tree của series khớp source working tree tại thời điểm kiểm tra.
- Build target CVA6 host sau 0003, 0004, 0005 và series 0001–0008; build fragment FIT thử nghiệm thành công. `.config` thử nghiệm có `FIT_SIGNATURE`, `RSA_VERIFY`, `SHA256`, `SYS_REDUNDAND_ENVIRONMENT`; `NET` và `LEGACY_IMAGE_FORMAT` tắt.
- Build `qemu-riscv64_smode_defconfig` trên tree đã patch thành công; chưa chạy QEMU runtime hoặc so sánh binary/chức năng với baseline.
- `git diff --check` toàn series pass. `checkpatch.pl` cho 0003–0009 báo thiếu commit description và **Signed-off-by**, cùng warning Kconfig help/MAINTAINERS; đây là bản nháp, người có thẩm quyền cần review, viết commit message và sign-off thật, không thêm danh tính giả.
- Sau 0009, build host profile Rocket thành công. So sánh DTS decompile đã sắp xếp: phần ngoài `/binman` giống control DTB của binary gốc; `/binman` được bỏ do là metadata đóng gói và không build với cấu hình 2024.01 hiện tại. Binary/DTB không khẳng định giống byte.
- Chưa test menu/UART, lưu A/B/power-fail, Linux hoặc flash/board; tool 0010 chỉ đã test chữ ký với dữ liệu giả trên host. Chưa có `boot.scr`, key dev, FIT signed hoặc policy bắt buộc chữ ký. Cần xác nhận DTS, clock, geometry, layout FIT và trust chain trước triển khai.
