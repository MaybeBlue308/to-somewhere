# RISC-V FSBL cho Rocket trên ZCU102

Thư mục này chứa source **RISC-V First Stage Boot Loader (FSBL)** cho Rocket. Sau khi Rocket BootROM nạp FSBL từ PS-QSPI, FSBL chép OpenSBI và U-Boot vào DDR, kiểm tra CRC32 của dữ liệu đọc từ flash rồi chuyển quyền điều khiển sang OpenSBI.

FSBL này chạy trên core Rocket, khác với `zynqmp_fsbl.elf` chạy trên Cortex-A53 để khởi tạo phía ZynqMP. Công cụ ghi flash còn dùng `qspi-programmer-fsbl.elf` riêng. Hướng dẫn tổng thể cho board và các script nằm trong [README của gói](../README.md).

## 1. Chuỗi khởi động

```text
PS/DDR/QSPI được chuẩn bị; bitstream Rocket được nạp
    ↓
Rocket BootROM đọc riscv-fsbl.bin từ PS-QSPI
    ↓
RISC-V FSBL: copy + CRC OpenSBI, copy + CRC U-Boot
    ↓
OpenSBI tại DDR 0x80000000
    ↓
U-Boot tại DDR 0x80200000 → Linux theo boot policy của U-Boot
```

FSBL phụ thuộc vào DDR đã sẵn sàng và PS-QSPI ở chế độ linear read trước khi Rocket đọc dữ liệu. Nó không tự khởi tạo PS/DDR. NOR ngoài qua SiFive SPI được U-Boot dùng cho environment; FSBL này không đọc hay ghi NOR đó.

Trong flow BootROM, `a1` trỏ tới cấu trúc thông tin BootROM; FSBL lấy `dtb_address` từ cấu trúc này và truyền tiếp cho OpenSBI. Với build đặc biệt `FSBL_DIRECT_JTAG=1`, `a1` được hiểu trực tiếp là địa chỉ FDT. Hai cách truyền tham số phải phù hợp với stage nạp FSBL.

## 2. Các file trong thư mục

| File | Vai trò |
| --- | --- |
| `start.S` | Điểm vào `_fsbl_start`: đọc hart ID, tắt interrupt, tạo stack riêng cho từng hart và xóa BSS trên hart 0. |
| `main.c` | In log UART; đọc PS-QSPI, chép OpenSBI/U-Boot vào DDR, tính CRC32, đồng bộ các hart và handoff sang OpenSBI. |
| `fsbl_config.h` | Các giá trị mặc định cho địa chỉ, kích thước, CRC, UART, số hart và stack. Build script có thể ghi đè các giá trị này. |
| `fsbl_bootrom_abi.h` | Cấu trúc `bootrom_info_t` mô tả thông tin BootROM truyền qua `a1`, gồm địa chỉ DTB. |
| `linker.ld.S` | Link code/data trong execution SRAM, xác định vùng BSS và stack; kiểm tra image không đè lên stack. |
| `build_fsbl.sh` | Biên dịch payload và tạo `riscv-fsbl.bin` có manifest BootROM v2. Đây là builder mức thấp, được wrapper của gói gọi. |

## 3. Địa chỉ và dữ liệu boot

Các offset là offset trong **PS-QSPI**. Rocket nhìn thấy vùng linear read tại `0xc0000000`, nên địa chỉ Rocket đọc OpenSBI là `0xc0100000`, U-Boot là `0xc0300000`.

| Thành phần | Offset PS-QSPI | Địa chỉ thực thi/nạp | Kích thước và CRC hiện trong metadata của gói |
| --- | ---: | ---: | --- |
| FSBL `riscv-fsbl.bin` | `0x00000000` | Payload từ `0x08002040` trong SRAM | 1236 byte, gồm manifest 64 byte |
| OpenSBI `fw_jump.bin` | `0x00100000` | DDR `0x80000000` | 273352 byte; CRC32 `0x8b5697ec` |
| U-Boot `u-boot.bin` | `0x00300000` | DDR `0x80200000` | 512048 byte; CRC32 `0x75cffc95` |

Các giá trị OpenSBI/U-Boot được lấy từ [fsbl-build.json](../artifact/fsbl-build.json) và [qspi-layout.json](../artifact/qspi-layout.json) của bộ artifact đã đóng gói. Sau khi build lại, xem metadata và output `--dry-run` để biết giá trị mới.

Builder tạo manifest BootROM v2 dài 64 byte, gồm thông tin load/entry, kích thước payload và CRC cho manifest/payload. SRAM thực thi của Rocket là `0x08000000`–`0x0807ffff`; script đặt payload tại `0x08002040` và stack top tại cuối SRAM. Manifest trong `riscv-fsbl.bin` đứng trước payload; `riscv-fsbl.elf` phục vụ kiểm tra/debug mã đã link.

## 4. FSBL thực hiện những bước nào?

1. Hart 0 chuẩn bị BSS và chạy `fsbl_main`; các hart phụ đợi tín hiệu sẵn sàng. Code cấu hình tối đa hai hart, stack cách nhau `0x1000` byte.
2. Hart 0 đọc từng byte OpenSBI từ cửa sổ PS-QSPI, ghép thành các từ 64 bit và ghi vào DDR. Store cuối được padding bằng 0 nếu cần; CRC chỉ tính trên số byte thực của image.
3. FSBL so CRC32 tính trên **dữ liệu đọc từ PS-QSPI** với CRC được nhúng khi build. Sau đó thực hiện tương tự cho U-Boot. Đây không phải phép đọc lại nội dung DDR sau khi copy.
4. Nếu một image sai CRC hoặc thông số copy không hợp lệ, FSBL in `FSBL FAIL: next-stage load/verify; handoff blocked` và dừng trong vòng `wfi`.
5. Khi cả hai image hợp lệ, hart 0 phát tín hiệu cho hart phụ; mỗi hart chuyển tới entry OpenSBI tại `0x80000000`, với hart ID và địa chỉ FDT làm đối số.

CRC32 giúp phát hiện dữ liệu lỗi hoặc không khớp phiên bản, nhưng không xác thực nguồn gốc image và không phải chữ ký số.

## 5. Build và đồng bộ với OpenSBI/U-Boot

Trên host cần Python 3 và một trong hai bộ công cụ: `clang`, `ld.lld`, `llvm-objcopy`, `llvm-nm`; hoặc `riscv64-unknown-elf-gcc`, `riscv64-unknown-elf-objcopy`, `riscv64-unknown-elf-nm`. Script biên dịch cho `rv64imac_zicsr_zifencei`, ABI `lp64`.

Dùng wrapper của gói để lấy đúng offset, địa chỉ, size và CRC của artifact hiện tại:

```sh
# Chạy từ thư mục gốc guideline/ trên máy nhận.

# Chỉ tính và in thông số hiện tại; không build, không ghi flash.
./script/build_fsbl.sh --dry-run

# Build FSBL và cập nhật binary/metadata trong guideline/artifact.
./script/build_fsbl.sh

# Kiểm tra lại thông số và kế hoạch nạp cặp U-Boot/FSBL.
./script/build_fsbl.sh --dry-run
./script/write_qspi_flash.sh --boot-pair --dry-run
```

Wrapper đọc `artifact/fw_jump.bin`, `artifact/u-boot.bin` và `artifact/qspi-layout.json`; sau đó gọi builder trong thư mục này với các biến `FSBL_OPENSBI_*` và `FSBL_UBOOT_*`. Khi thành công, wrapper thay `artifact/riscv-fsbl.bin`, `artifact/riscv-fsbl.elf` và cập nhật `fsbl-build.json`, layout và manifest. Nếu thay đổi byte của U-Boot **hoặc OpenSBI**, build lại FSBL trước khi nạp các thành phần liên quan để size/CRC nhúng trong FSBL khớp binary mới. Nếu build thất bại, kiểm tra lại cặp binary và metadata trước khi nạp.

Không chạy trực tiếp `fsbl_rocket_externel_flash/build_fsbl.sh` để tạo bộ boot thông thường mà không truyền thông số: builder mức thấp có giá trị size mặc định và CRC mặc định bằng `0`, không tự tính theo artifact. Wrapper ở trên thực hiện bước đồng bộ đó.

## 6. Nạp và kiểm tra trên board

Sau khi xác nhận đúng board, JTAG và bộ artifact, nạp U-Boot rồi FSBL bằng script của gói:

```sh
# CABLE_SERIAL, ROCKET_QSPI_TARGET_NAME và UART_DEVICE được đặt theo board
# trong cùng terminal, như hướng dẫn trong README tổng.
./script/write_qspi_flash.sh --boot-pair
# Sau khi verify hoàn tất, reset board.
./script/run_rocket.sh --cable-serial "$CABLE_SERIAL" --uart-device "$UART_DEVICE"
```

Nếu mở UART thủ công ở terminal riêng, ví dụ chạy `./script/run_rocket.sh --no-uart-capture --cable-serial 210308ABA281`. Đây là serial cáp JTAG của board đã kiểm tra ở HPCHCM; với board hoặc cáp khác, thay bằng serial tương ứng.

`--boot-pair` chỉ nạp U-Boot và FSBL. Nếu OpenSBI cũng thay đổi, phải nạp OpenSBI mới vào offset của nó cùng với FSBL mới. Script flash mặc định dùng verify; xem [README tổng](../README.md) để biết các lựa chọn nạp từng artifact và toàn bộ. Chọn đúng UART hiện kết nối. Tốc độ capture mặc định trong runner là `216400` baud; code FSBL chỉ ghi UART MMIO `0x10020000` và không tự cấu hình baud.

Trong `log/uart.log`, tìm các dòng:

```text
FSBL boot stages from PS-QSPI; external NOR is env-only
FSBL copy OpenSBI from PS-QSPI
FSBL verify OpenSBI: crc32=0x........ expected=0x........ OK
FSBL copy U-Boot from PS-QSPI
FSBL verify U-Boot: crc32=0x........ expected=0x........ OK
FSBL handoff -> OpenSBI
```

Nếu CRC báo `FAIL`, đối chiếu binary, size/CRC trong `fsbl-build.json`, layout và nội dung thực sự đã nạp; xem cả log ghi/verify flash. Nếu không có log FSBL, kiểm tra UART/baud, bitstream, BootROM manifest, trạng thái DDR và PS-QSPI linear read trước khi kết luận FSBL chạy lỗi. Log handoff xác nhận FSBL đã chuyển điều khiển; để xác nhận cả chuỗi cần quan sát tiếp OpenSBI, U-Boot và Linux.
