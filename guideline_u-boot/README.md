# Rocket external flash trên ZCU102

Gói này tập hợp binary đang dùng, nguồn sửa đổi để tạo bản port U-Boot 2024.01, và các script build/nạp/chạy. Các đường dẫn dưới đây lấy `guideline_u-boot/` làm thư mục làm việc:

```text
guideline_u-boot/
├── artifact/                    # Binary và metadata của bộ boot hiện tại
├── source-port/rocket-v2024.01.patch
├── fsbl_rocket_externel_flash/  # Nguồn RISC-V FSBL
├── tools/                       # Nguồn/helper A53 cho QSPI và DDR
└── script/                      # Build, ghi PS-QSPI, chạy Rocket
```

## 1. Thông tin bản U-boot hiện tại

Nguồn port  dựa trên tag upstream `v2024.01` tại commit `866ca972d6c3cabeaf6dbac431e8e08bb30b3c8e`. 

Cấu hình là `sovra_rocket_external_flash_defconfig` cho Rocket RV64 S-mode dưới OpenSBI, dùng control DTB `rocket-external-flash-zcu102` và UART SiFive. 

Các thay đổi so với upstream được đóng trong [rocket-v2024.01.patch](source-port/rocket-v2024.01.patch).

| Nhóm | Cơ chế trong source/config | Giới hạn hiện tại |
| --- | --- | --- |
| Boot | Menu QSPI, eMMC, Network Boot, Update Firmware, U-Boot console; `bootmode`/`boot_targets` và báo lỗi từng đích | QSPI đọc DTB, kernel Image và initramfs thô rồi `booti` |
| eMMC | Có lệnh MMC và kịch bản `load` từ phân vùng | Control DTB hiện không mô tả controller MMC, nên menu chưa chứng minh boot eMMC |
| Network | DHCP + TFTP; FIT dùng `bootm`, Image thô dùng `booti` cùng DTB/initramfs | Control DTB hiện không có Ethernet, nên chưa chứng minh boot mạng |
| FIT | `CONFIG_FIT`, chữ ký RSA và SHA-256 được biên dịch vào U-Boot | QSPI hiện boot Image thô; bật config chưa chứng minh FIT verified boot hoặc khóa tin cậy đã được provision |
| Environment | Lưu vào NOR ngoài qua SiFive SPI bus 1, CS0; A/B redundant, CRC và readback khi `saveenv` | ENVA `0x700000`, ENVB `0x780000`, mỗi vùng `0x20000`; tách khỏi PS-QSPI boot image |
| Update Firmware | TFTP vào RAM rồi `sf erase`/`sf write` trên NOR ngoài, chặn ghi đè vùng environment | Menu này **không** ghi PS-QSPI chứa FSBL/OpenSBI/U-Boot |

`CONFIG_ZYNQMP_GQSPI` đã tắt trong defconfig: U-Boot chạy trên Rocket không điều khiển PS-QSPI ZynqMP. Việc nạp PS-QSPI từ host dùng Vitis `program_flash` và FSBL programmer riêng.

## 2. Tái tạo lại src U-Boot porting

Các lệnh dưới đây chạy từ thư mục gốc `guideline_u-boot/` sau khi giải nén gói trên máy nhận. Patch được xuất từ working tree của checkout 2024.01, bao gồm DTS, `boot_policy.c`, defconfig. Nếu chưa có thư mục `u-boot/`, tạo checkout từ upstream:

```sh
git clone --branch v2024.01 https://source.denx.de/u-boot/u-boot.git u-boot
git -C u-boot apply --check "$PWD/source-port/rocket-v2024.01.patch"
git -C u-boot apply "$PWD/source-port/rocket-v2024.01.patch"
git -C u-boot status --short
```

Nếu `u-boot/` đã tồn tại, kiểm tra version và trạng thái Git trước; chỉ áp dụng patch khi checkout là `v2024.01` và `apply --check` thành công. Source mặc định của `script/build-uboot.sh` là `guideline_u-boot/u-boot/`. Có thể đặt `UBOOT_SOURCE_DIR` để dùng checkout tại vị trí khác.

Kiểm tra nhanh source port sau khi apply patch:

```sh
test -f u-boot/configs/sovra_rocket_external_flash_defconfig
grep -E 'CONFIG_(SOVRA_EXTERNAL_FLASH|ENV_REDUNDANT|SPI_FLASH_WINBOND|FIT_SIGNATURE)=y' \
  u-boot/configs/sovra_rocket_external_flash_defconfig
```

## 3. Artifact và địa chỉ

`artifact/qspi-layout.json` là nguồn offset/giới hạn mà script flash đọc. PS-QSPI là chip boot 64 MiB; cột “PS-QSPI” dưới đây là offset từ đầu chip. `bitstream.bit` được nạp **tạm vào PL qua JTAG**, không phải payload trong sáu vùng QSPI.

| Tệp nạp | Vai trò | PS-QSPI | Địa chỉ Rocket |
| --- | --- | ---: | ---: |
| `riscv-fsbl.bin` | BootROM v2 → kiểm CRC/copy OpenSBI và U-Boot | `0x00000000` | SRAM thực thi từ `0x08002040` |
| `fw_jump.bin` | OpenSBI M-mode | `0x00100000` | DDR `0x80000000` |
| `u-boot.bin` | U-Boot S-mode, có control DTB | `0x00300000` | DDR `0x80200000` |
| `dtb.dtb` | Linux runtime DTB, có initrd range | `0x00500000` | DDR `0x82000000` |
| `kernel.bin` | Linux RISC-V Image | `0x00600000` | DDR `0x81000000` |
| `rootfs.bin` | Gzip initramfs | `0x01a00000` | DDR `0x84000000` |

Các file hỗ trợ nạp flash và chạy board:

| File | Tác dụng trong flow hiện tại |
| --- | --- |
| `qspi-programmer-fsbl.elf` | FSBL cho **Cortex-A53**, được `write_qspi_flash.sh` truyền cho Vitis qua `program_flash -fsbl`. Nó giúp Vitis khởi tạo phần cứng ZynqMP để ghi/verify PS-QSPI. Đây là FSBL phục vụ nạp flash, khác `riscv-fsbl.bin` mà Rocket BootROM chạy sau đó. |
| `psu_init.tcl` | Tập lệnh khởi tạo PS phù hợp thiết kế ZCU102/XSA, gồm cấu hình clock, DDR và các thành phần PS/PL. `run_rocket.sh` source file này và gọi `psu_init` trước khi chạy A53 FSBL và release Rocket. Mặc định dùng file trong `artifact/`; có thể chọn file khác bằng `--psu-init` hoặc trích từ XSA bằng `--xsa`. |
| `qspi-flash-cleanup.elf` | Chương trình nhỏ chạy trên **Cortex-A53**. Sau mỗi payload được ghi, `write_qspi_flash.sh` chạy helper này để đưa flash NOR/PS-QSPI về linear-read mode; Rocket BootROM dùng cửa sổ này để đọc boot image. Script kiểm tra mã trạng thái và bit linear mode trước khi tiếp tục. |
| `a53-ddr-smoke.elf` | Chương trình kiểm tra DDR từ **Cortex-A53**: lưu giá trị cũ tại `0x10000000`, ghi và đọc lại mẫu thử, khôi phục giá trị cũ rồi ghi trạng thái vào OCM. Runner hiện kiểm tra helper tồn tại và tạo Tcl có bước kiểm tra này, nhưng luồng runner đang gọi `a53-fsbl-boot.tcl` **không chạy** bài smoke test đó. |
| `zynqmp_fsbl.elf` | A53 FSBL được runner nạp/chạy sau bước PS init; nó tiếp tục thiết lập PS/DDR/QSPI và release Rocket. |
| `rocket-zcu102.cfg` | Cấu hình OpenOCD cho đường JTAG Rocket. |

`run_rocket.sh` cũng kiểm tra `qspi-flash-cleanup.elf` tồn tại và tạo Tcl có thể chạy helper, nhưng Tcl đó không được gọi trong luồng runner hiện tại. Trong flow thực thi, việc chạy cleanup được thực hiện bởi script flash sau mỗi payload; runner dùng `psu_init.tcl` và `zynqmp_fsbl.elf` để chuẩn bị lại board.
  
`finalize_wrapper.xsa` chứa mô tả phần cứng có thể dùng với tùy chọn `--xsa`; script mặc định dùng `bitstream.bit`. Layout còn ghi metadata của `qspi-flash.bin` nhưng gói hiện **không có** full-flash image đó; dùng sáu payload riêng.

Các đường dẫn tuyệt đối trong `artifact_manifest.json` và `fsbl-build.json` là thông tin nơi tạo artifact ban đầu; script sử dụng thư mục artifact được chọn và tên file trong layout. Khi rebuild FSBL, metadata được cập nhật theo vị trí mới.

**Phân biệt hai flash:** environment NOR ngoài (bus 1/CS0) có ENVA `0x700000`, ENVB `0x780000`. Là flash ngoại cắm thêm vào PL zcu102

 Offset PS-QSPI `0x300000` của U-Boot là flash trên PS của zcu102.

## 4. Build U-Boot → FSBL

Trên host cần `make`, Python 3, `riscv64-linux-gnu-gcc` (hoặc đặt `CROSS_COMPILE`), `fdtput`/`fdtget`, và một toolchain FSBL: `clang` + `ld.lld` + `llvm-objcopy` + `llvm-nm` hoặc `riscv64-unknown-elf-gcc` cùng `objcopy`/`nm`. Script U-Boot mặc định dùng `./u-boot`; thay bằng `UBOOT_SOURCE_DIR` nếu source ở nơi khác. Script ghi đè `artifact/u-boot.bin`, `dtb.dtb`, `riscv-fsbl.bin/.elf` và cập nhật layout/manifest; nên sao lưu gói trước khi rebuild.

Đặt source và thư mục build tại đường dẫn không chứa khoảng trắng: hệ thống `make` của U-Boot 2024.01 không xử lý được các đường dẫn đó.

```sh
CROSS_COMPILE=riscv64-linux-gnu- \
  ./script/build-uboot.sh "$PWD/build-uboot-external-flash"
./script/build_fsbl.sh --dry-run
./script/write_qspi_flash.sh --all --dry-run
```

`build-uboot.sh` chạy defconfig → `olddefconfig` → build → sửa clock control DTB, mặc định 50 MHz → ghép `u-boot-nodtb.bin` + control DTB → cập nhật Linux DTB/initrd range → copy U-Boot → gọi `build_fsbl.sh`. Có thể đặt `ROCKET_UART_CLOCK_HZ` khi phần cứng dùng clock khác; Linux runtime DTB phải mô tả cùng clock đó. Với port 2024.01 không có nguồn Linux runtime DTB trong cây U-Boot, script dùng `artifact/dtb.dtb` hiện có làm nền; cần cung cấp lại DTB đúng nếu thay phần cứng/kernel. `build_fsbl.sh` tính lại size/CRC32 của `fw_jump.bin` và `u-boot.bin`, đóng vào RISC-V FSBL, cập nhật `fsbl-build.json`, `qspi-layout.json` và `artifact_manifest.json`. Nếu thay OpenSBI hoặc U-Boot bằng cách khác, chạy lại `./script/build_fsbl.sh` trước khi flash.

**Giới hạn tái tạo:** bản artifact đang mang timestamp và hậu tố `-dirty`; build lại từ patch có thể ra size/hash khác do thời gian, toolchain và trạng thái source. Chỉ coi FSBL/U-Boot là cặp đồng bộ khi CRC/size sau rebuild khớp metadata mới; chưa có bằng chứng build bit-for-bit ra đúng SHA của bản đóng gói.

## 5. Nạp board zcu102 và chạy Rocket flow (FSBL -> OpenSBI -> U-boot -> Linux)

Yêu cầu: ZCU102, Vitis/Vivado 2024.2, JTAG và UART của board. Mặc định script dùng đường dẫn tool trên máy **HPCHCM**:

| Biến | Mặc định trên HPCHCM |
| --- | --- |
| `VITIS_SETTINGS` | `/ssd3/tools/Vitis/2024.2/settings64.sh` |
| `XSCT` | `/ssd3/tools/Vitis/2024.2/bin/xsct` trong runner; script flash dùng `xsct` từ `PATH` sau khi source settings |
| `HW_SERVER` | `/ssd3/tools/Vivado/2024.2/bin/hw_server` trong runner |
| `PROGRAM_FLASH` | `program_flash` từ `PATH` sau khi source settings |

Nếu chạy **ngoài HPCHCM**, đặt các biến này theo vị trí cài đặt trên máy nhận trước khi chạy; ví dụ `export VITIS_SETTINGS=/path/to/Vitis/settings64.sh`, `export XSCT=/path/to/Vitis/bin/xsct` và `export HW_SERVER=/path/to/Vivado/bin/hw_server`. Có thể đặt `PROGRAM_FLASH` nếu binary không nằm trong `PATH`. `hw_server` mặc định là `tcp:localhost:3121`; đặt `HW_SERVER_URL` hoặc `--hw-server-url` nếu dùng server khác. Server khác cần được khởi động trước; runner chỉ tự khởi động local mặc định khi không thấy tiến trình `hw_server`.

Xác định **target name của program_flash và serial của cùng một cáp**, cùng UART Rocket thực tế. `program_flash -jtagtargets -url "$HW_SERVER_URL"` liệt kê target; `ls -l /dev/serial/by-id/` và `ls -l /dev/ttyUSB*` hỗ trợ tìm UART. Giá trị dưới đây là placeholder cần thay bằng kết quả trên máy nhận. UART dùng **216400 baud, 8N1, flow control off**; số `ttyUSB` có thể đổi khi cắm lại. Script dùng `flock` theo serial trên host hiện tại.

Trình tự thực tế của bộ script: chuẩn bị `artifact/bitstream.bit` → nạp các payload vào **PS-QSPI** bằng `write_qspi_flash.sh` (script tự nạp bitstream qua JTAG trong bước phục hồi QSPI sau mỗi payload) → `run_rocket.sh` reset/khởi tạo PS-DDR, **nạp lại bitstream**, chạy A53 FSBL và release Rocket. Vì vậy không cần nạp `.bit` riêng trước khi gọi script flash; nếu đã nạp thủ công, runner vẫn nạp lại đúng bản trong gói.

```sh
export HW_SERVER_URL=tcp:localhost:3121
export CABLE_SERIAL='<serial-cua-cap-JTAG>'
export ROCKET_QSPI_TARGET_NAME='<target-name-cua-cung-cap>'
export UART_DEVICE='<duong-dan-UART-Rocket>'

bash -n script/*.sh fsbl_rocket_externel_flash/build_fsbl.sh
./script/write_qspi_flash.sh --all --dry-run
./script/run_rocket.sh --dry-run

# Khi đã kiểm đúng board/target và muốn nạp thật:
./script/write_qspi_flash.sh --all
# Đợi flash và verify xong, rồi reset board trước khi chạy Rocket.
./script/run_rocket.sh --cable-serial "$CABLE_SERIAL" --uart-device "$UART_DEVICE"
```

Nạp riêng từng vùng: `1` FSBL, `2` OpenSBI, `3` U-Boot, `4` DTB, `5` kernel, `6` rootfs; `7` hoặc `--boot-pair` nạp U-Boot rồi FSBL; `8`/`--all` nạp cả sáu và **FSBL cuối cùng**. Script kiểm SHA-256 payload với layout trước khi chạm board, sau đó gọi `program_flash -verify` mặc định, chạy cleanup PS-QSPI và reset PS. `--no-verify` chỉ bỏ bước verify của Vitis, nên kết quả ghi chưa có bằng chứng đọc lại. Sau khi thay cặp U-Boot/FSBL, nên dùng `--boot-pair` thay vì chỉ nạp một tệp.

Nếu Vitis đã báo ghi thành công nhưng bị lỗi giữa bước verify, có thể kiểm tra lại **chỉ đọc** theo từng đoạn nhỏ mà không ghi lại payload:

```sh
./script/verify_qspi_readonly.sh --binary rootfs --dry-run
./script/verify_qspi_readonly.sh --binary rootfs
```

Helper dùng cùng `CABLE_SERIAL`, `ROCKET_QSPI_TARGET_NAME` và `HW_SERVER_URL` đã cấu hình; mặc định mỗi đoạn là 2 MiB và thử tối đa ba lần. Log từng lần nằm trong `log/qspi-readonly-*`. Vitis vẫn khởi tạo PS để đọc flash, vì vậy cần chạy lại `run_rocket.sh` sau kiểm tra. Nếu bước ghi trước đó chưa báo thành công, không coi việc verify một phần là đủ; xử lý vùng lỗi trước khi chạy board.

Chọn một trong hai cách chạy dưới đây. Lần kiểm tra board ở **HPCHCM** dùng UART `/dev/board/b2-uart2` và cáp JTAG serial `210308ABA281`. Với board hoặc cáp khác, kiểm tra và thay bằng UART và serial tương ứng.

**Cách 1 — Xem UART trực tiếp:** mở picocom trước khi chạy Rocket:

```sh
# Terminal 1: mở UART trước
picocom -b 216400 --flow n /dev/board/b2-uart2

# Terminal 2: từ thư mục guideline_u-boot/, sau khi reset board
./script/run_rocket.sh --no-uart-capture --cable-serial 210308ABA281
```

Biến `export` không tự chuyển sang terminal khác; có thể thay `--cable-serial` bằng `export CABLE_SERIAL=210308ABA281` ngay trong terminal chạy script, với serial phù hợp board. `--no-uart-capture` không ghi log UART và không tự kết luận Linux lên `login:`; quan sát FSBL → OpenSBI → U-Boot → Linux trên picocom. Thoát picocom bằng `Ctrl+A` rồi `Ctrl+X`.

**Cách 2 — Ghi UART vào log:** đóng picocom hoặc chương trình khác đang dùng UART, sau đó chạy và đọc log:

```sh
./script/run_rocket.sh --cable-serial 210308ABA281 \
  --uart-device /dev/board/b2-uart2
less log/uart.log
less log/xsct.log
```

Runner lưu UART, XSCT và các file Tcl trong `log/`, chờ `login:` tối đa 180 giây và báo `PASS: Linux login detected` nếu tìm thấy. `--stop-at-fsbl` chỉ chứng minh tới RISC-V FSBL. Mỗi lần chạy ghi đè `log/uart.log` và `log/xsct.log`; kể cả `--no-uart-capture` cũng làm rỗng `log/uart.log`. Sao lưu trước nếu cần giữ log cũ.

## 6. Triển khai và debug

1. Mang theo `artifact/`, `script/`, `fsbl_rocket_externel_flash/`, `tools/` và `source-port/`; để build U-Boot trên máy mới, clone upstream 2024.01 và apply patch như mục 2. Nếu cần build lại helper A53 thay vì dùng ELF trong gói, đặt `QSPIPSU_BSP_ROOT` trỏ tới BSP `zynqmp_fsbl_qspi` tương thích, có `lscript.ld` và `zynqmp_fsbl_bsp/`.
2. Trước khi nạp: `./script/write_qspi_flash.sh --all --dry-run`; kiểm serial JTAG, offset, size và SHA. `--dry-run` không chạm board. Xem kết quả flash/verify cho từng payload; nếu một payload lỗi, chỉ nạp lại payload đó sau khi tìm nguyên nhân và kiểm cặp U-Boot/FSBL.
3. Sau khi flash: chạy runner và đọc cả `log/xsct.log` lẫn `log/uart.log`. UART có `FSBL verify OpenSBI ... OK`, `FSBL verify U-Boot ... OK`, OpenSBI, U-Boot và Linux `login:` thì mới kết luận chuỗi boot hoàn chỉnh.

| Triệu chứng | Kiểm tra đầu tiên |
| --- | --- |
| `program_flash` lỗi trước khi ghi/verify hoặc XSCT `connect` treo | Đúng target serial/cáp, `hw_server`, boot mode, phiên JTAG đang dùng; xem nguyên log Vitis. Không suy ra flash đã ghi chỉ từ phần trăm tiến độ. |
| Flash báo ghi OK nhưng verify treo | Chưa có kết luận verify; kiểm trạng thái XSCT/hw_server và đọc lại đúng vùng trước khi coi là pass. |
| Runner báo `A53_FSBL_CHECK_FAILED` | Đọc `log/xsct.log`: sau cửa sổ A53 FSBL, DDR phải ở normal mode và GPIO reset Rocket phải được release. Không coi thời gian chờ 20 giây là bằng chứng boot. |
| Không có UART | `ls -l /dev/serial/by-id/`, `ls -l /dev/ttyUSB*`, `fuser -v "$UART_DEVICE"`; kiểm UART đúng board, baud 216400, bitstream và `log/xsct.log`. |
| `BOOTERR:FATAL` | Kiểm BootROM manifest/FSBL ở offset 0, PS-QSPI linear-read, bản `.bit` và dấu `QSPI_STATE_RESTORED`/A53 FSBL trong log. |
| FSBL báo CRC U-Boot/OpenSBI sai | So `fsbl-build.json` với CRC/size thật, rebuild FSBL rồi nạp lại cặp; U-Boot tại `0x300000`, OpenSBI tại `0x100000`. |
| `Loading Environment from SPIFlash...` lỗi | Kiểm NOR ngoài bus 1/CS0, JEDEC, ENVA/B và CRC; không đụng PS-QSPI boot offsets. |
| Menu eMMC/Network lỗi `No ethernet found`/không có MMC | Xem control DTB và khả năng phần cứng/driver, không coi lệnh được biên dịch là đã có controller. |

Với adapter FT2232 dùng cho Rocket JTAG, xác định USB location bằng `lsusb -t` hoặc thông tin `/sys/bus/usb/devices/`; sau đó thay placeholder và chạy:

```sh
export ROCKET_JTAG_USB_LOCATION='<USB-location-cua-FT2232>'
openocd -f artifact/rocket-zcu102.cfg
```

File OpenOCD gọi `init` và `halt`, do đó sẽ dừng core. Tcl `artifact/psu-ddr-read.tcl` dùng `CABLE_SERIAL` và `HW_SERVER_URL`; Tcl `artifact/release-fabric-pulse.tcl` yêu cầu thêm `PSU_INIT_TCL` và `CABLE_TARGETS_TCL` trỏ tới các file phù hợp với board và phiên chạy. Runner tự tạo các Tcl cần cho flow của nó.

File README này mô tả và kiểm tra **host/source** của gói; lượt đóng gói không flash hoặc chạy board.


```

**UART thành công** khi quan sát được các mốc theo thứ tự dưới đây; số CRC cụ thể phụ thuộc bộ artifact:

```text
BootROM ...
FSBL verify OpenSBI: ... OK
FSBL verify U-Boot: ... OK
FSBL handoff -> OpenSBI
OpenSBI ...
U-Boot ...
Linux ...
cva6-zcu102 login:
```

Đây là ví dụ các mốc cần tìm, không phải bản sao nguyên văn một lượt capture. Script báo `PASS: Linux login detected` khi tìm thấy dòng `login:`; vẫn cần đọc các mốc và cảnh báo trước đó. Log hiện có đến `login:` nhưng bị rơi ký tự, đồng thời báo `CPU1: failed to come online` và environment A/B CRC không hợp lệ. Vì vậy lượt đó chứng minh Linux đến login qua runner/JTAG, chưa chứng minh hai core hoạt động, environment lưu bền hoặc boot tự động khi cấp nguồn.

### Đọc log

| Log | Nội dung và vấn đề cần kiểm tra |
| --- | --- |
| `log/uart.log` | Output từ Rocket: BootROM → RISC-V FSBL → OpenSBI → U-Boot → Linux. Dùng để tìm lỗi CRC, `BOOTERR:FATAL`, lỗi environment, kernel panic và xác nhận `login:`. Chỉ có nội dung khi chạy với UART capture. |
| `log/xsct.log` | Các bước XSCT: reset, nạp bitstream, khởi tạo PS/DDR và chạy A53 FSBL. Kiểm tra `PS_DDR_RECONDITIONED`, `A53_FSBL_CHECK` hoặc lỗi khi runner báo không release được Rocket. Log này chưa xác nhận Rocket đã boot. |
| `log/reset-debug-path.log` | Reset đường debug PS/DAP trước khi chạy. Xem khi XSCT không tìm thấy target, kết nối JTAG lỗi hoặc treo từ đầu. |
| `log/picocom.stderr`, `log/picocom.stdout` | Thông báo của chương trình capture UART. Xem khi không mở được cổng, bị chiếm cổng hoặc có cảnh báo tốc độ; `picocom.stdout` còn có output phiên picocom. |
| `log/hw_server.log` | Output của `hw_server` nếu runner tự khởi động server; có thể không có file mới khi server đã chạy sẵn. Xem khi server không khởi động hoặc JTAG không kết nối. |
| `log/qspi-readonly-*/<payload>-chunk-*-attempt-*.log` | Kết quả đọc và verify từng đoạn do `verify_qspi_readonly.sh` tạo. Xem đoạn và lần thử lỗi khi cần kiểm tra dữ liệu flash. |
| Output `write_qspi_flash.sh` | Tiến trình program/verify flash và cleanup. Script in ra terminal; nếu cần lưu, dùng lệnh bên dưới. `Program Operation successful` chỉ xác nhận bước ghi; cần `Verify Operation successful` cho bước đọc đối chiếu. |

Để lưu log nạp flash mà vẫn giữ mã lỗi của script khi dùng `tee`:

```sh
set -o pipefail
./script/write_qspi_flash.sh --all 2>&1 | tee log/flash.log