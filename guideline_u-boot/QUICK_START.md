# Quick start — Rocket trên ZCU102

Chạy các lệnh dưới đây từ thư mục `guideline_u-boot/`. Source `u-boot/` cần có patch Rocket external flash. Host cần toolchain RISC-V, Python 3, `fdtput`/`fdtget`, toolchain FSBL, Vitis/Vivado, `picocom`, `fuser`, `flock` và `rg`; xem [README](README.md) để cài đặt và đổi đường dẫn tool ngoài HPCHCM.

## 1. Build U-Boot

Nếu gói chưa có `u-boot/`, tạo source từ upstream và áp patch trước:

```sh
cd /path/to/guideline_u-boot
git clone --branch v2024.01 https://source.denx.de/u-boot/u-boot.git u-boot
git -C u-boot apply --check "$PWD/source-port/rocket-v2024.01.patch"
git -C u-boot apply "$PWD/source-port/rocket-v2024.01.patch"
```

Nếu đã có checkout phù hợp ở vị trí khác, có thể đặt `UBOOT_SOURCE_DIR` khi chạy script; xem [README](README.md) để kiểm tra version và source.

Script dùng cấu hình `sovra_rocket_external_flash_defconfig`. Nó tự chạy bước chọn cấu hình trước khi build, tương đương:

```sh
make -C ./u-boot O="$PWD/build-uboot-external-flash" ARCH=riscv \
  CROSS_COMPILE=riscv64-linux-gnu- sovra_rocket_external_flash_defconfig
make -C ./u-boot O="$PWD/build-uboot-external-flash" ARCH=riscv \
  CROSS_COMPILE=riscv64-linux-gnu- olddefconfig
make -C ./u-boot O="$PWD/build-uboot-external-flash" ARCH=riscv \
  CROSS_COMPILE=riscv64-linux-gnu- -j"$(nproc)"
```

Chạy script sau để thực hiện các bước đó và xử lý artifact/FSBL đồng bộ:

```sh
cd /path/to/guideline_u-boot
CROSS_COMPILE=riscv64-linux-gnu- ./script/build-uboot.sh
```

Script ghi đè U-Boot, DTB và FSBL trong `artifact/`, đồng thời cập nhật metadata. Sao lưu `artifact/` trước nếu cần giữ bộ binary cũ. Script **tự build FSBL** theo binary mới.

## 2. Build riêng FSBL

Chạy khi thay U-Boot hoặc OpenSBI thủ công trong `artifact/`:

```sh
./script/build_fsbl.sh
```

## 3. Flash board

Thiết lập Vitis và xem target JTAG. Trên HPCHCM, đường dẫn mặc định như dưới; máy khác cần thay `VITIS_SETTINGS`, `XSCT` và `HW_SERVER` theo nơi cài đặt.

```sh
export VITIS_SETTINGS=${VITIS_SETTINGS:-/ssd3/tools/Vitis/2024.2/settings64.sh}
export HW_SERVER_URL=${HW_SERVER_URL:-tcp:localhost:3121}
source "$VITIS_SETTINGS"
program_flash -jtagtargets -url "$HW_SERVER_URL"
ls -l /dev/serial/by-id/ /dev/board/ 2>/dev/null
```

Thay các giá trị sau bằng serial và target **của cùng cáp**, cùng UART Rocket của board đang dùng:

```sh
export CABLE_SERIAL='<serial-JTAG>'
export ROCKET_QSPI_TARGET_NAME='<target-name-cua-cung-cap>'
export UART_DEVICE='<cong-UART-Rocket>'

./script/write_qspi_flash.sh --all --dry-run
./script/write_qspi_flash.sh --all
```

Chờ script báo **program/verify complete**, sau đó **reset board**. Nếu rootfs đã báo ghi thành công nhưng Vitis lỗi ở bước verify, dùng `./script/verify_qspi_readonly.sh --binary rootfs` để verify lại; nếu `--all` dừng trước FSBL, nạp tiếp `./script/write_qspi_flash.sh 1` và chờ verify thành công trước khi reset.

## 4. Chạy Rocket

Sau khi reset board, chọn **một trong hai cách** dưới đây. `210308ABA281` là serial cáp JTAG đã dùng với board ở **HPCHCM**; với board hoặc cáp khác, thay bằng serial tương ứng. Cổng UART ví dụ là `/dev/board/b2-uart2`; thay bằng cổng Rocket thực tế nếu khác.

### Cách 1 — Tự xem UART trực tiếp

Mở hai terminal:

**Terminal 1 — mở UART:** thay đường dẫn nếu cổng của board khác; lần kiểm tra gần nhất dùng `/dev/board/b2-uart2`.

```sh
picocom -b 216400 --flow n /dev/board/b2-uart2
```

**Terminal 2 — chạy Rocket:**

```sh
cd /path/to/guideline_u-boot
./script/run_rocket.sh --no-uart-capture --cable-serial 210308ABA281
```

Nếu đã `export CABLE_SERIAL` trong chính Terminal 2, có thể bỏ `--cable-serial`. Biến `export` trong một terminal không tự truyền sang terminal khác. Quan sát Terminal 1 để kiểm tra FSBL → OpenSBI → U-Boot → Linux và prompt `login:`. Chế độ `--no-uart-capture` không tự kiểm tra hoặc ghi log UART; để thoát picocom, nhấn `Ctrl+A` rồi `Ctrl+X`.

### Cách 2 — Ghi UART vào log để đọc sau

Đóng picocom hoặc chương trình khác đang dùng cổng UART, rồi chạy:

```sh
cd /path/to/guideline_u-boot
./script/run_rocket.sh --cable-serial 210308ABA281 \
  --uart-device /dev/board/b2-uart2
```

Script tự capture UART, chờ Linux `login:` tối đa 180 giây và báo `PASS` nếu tìm thấy. Sau khi lệnh kết thúc, đọc log:

```sh
less log/uart.log
less log/xsct.log
```

Mỗi lần chạy sẽ ghi đè `log/uart.log` và `log/xsct.log`; sao lưu trước nếu cần giữ log cũ. Lệnh chạy với `--no-uart-capture` cũng làm rỗng `log/uart.log`.

Nếu runner báo `A53_FSBL_CHECK_FAILED`, tắt nguồn board khoảng 10 giây, bật lại và chạy lại runner; xem `log/xsct.log` nếu vẫn lỗi.


