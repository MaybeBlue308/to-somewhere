Ghi chú lịch sử của yêu cầu ban đầu; các đường dẫn và mặc định bên dưới có thể đã cũ. Hướng dẫn hiện tại nằm tại `../QUICK_START.md` và `../README.md`.

Chỉ hoạt động ở trong đường dẫn sau /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash
Kiểm tra nếu artifact nào thiếu thì báo tôi, và cái nào không dùng tới thì có thể xóa nó

Đây là flow hướng dẫn cho mục tiêu sắp tới.

Tôi cần 3 script - không hard code - nó hoạt động bằng cách xác định thư mục đang làm việc và sẽ tìm được các thành phần cần thiết để làm việc

Script 1: write_qspi_flash.sh
sẽ phục vụ cho việc ghi vào qspi flash trên zcu102 của xillinx (trước hết cần chạy /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/zynqmp_fsbl.elf để init được flash) 
- về layout ghi flash thì theo file json ở đường dẫn sau
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/qspi-layout.json
- Sau khi ghi xong thực hiện reset trạng thái board các thứ về lại bình thường để chuẩn bị cho bước thứ 2

script này sẽ có các option chọn để khi flash 
  1                      Program riscv-fsbl.bin.
  2                      Program fw_jump.bin.
  3                      Program u-boot.bin.
  4                      Program dtb.dtb.
  5                      Program kernel.bin.
  6                      Program rootfs.bin.
  7                      Program both riscv-fsbl.bin and u-boot.bin   
  8                      Program all six binaries in flash-offset order.


Script 2: Ngoài ra mục tiêu của tôi là phát triển chính là u-boot -> nên mỗi lần thay đổi u-boot là cũng cần thay đổi fsbl tương ứng với src ở đây
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/fsbl_rocket_externel_flash

nên vẫn cần thêm một script 2: build_fsbl.sh

Script 3: run_rocket.sh
 Sẽ thực hiện các bước sau để chạy full flow boot của Rocket theo những artifact trước đó đã được nạp vào flash
- Thực hiện việc nạp bitstream: Trong đây là một file bitstream có chứa core Rocket (đã tích hợp cả bootrom tương ứng) có đường đọc được qspi flash trên zcu102 theo linear mode, và đồng thời cũng đã kết nối với flash ngoại với driver ở đường dẫn sau /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/spi   
mục tiêu là khi nạp xong, rocket chạy xong bootrom load RISC-V FSBL vào OCM
 handoff cho rocket-fsbl đang nằm trên qspi flash, nó chạy fsbl này (đường dẫn build fsbl tương ứng với u-boot) /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/fsbl_rocket_externel_flash, 
sau đó fsbl verify OpenSBI và Uboot (pass CRC) -> khi pass thì nó coppy OpenSBI và Uboot từ PS-QSPI lên DRAM, sau đó nó handoff cho OpenSBI
- Đây là đường dẫn Open SBI của tôi
, sau khi chạy OpenSBi và nó cung cấp các service tương ứng ở file binary sau thì nó sẽ chuyển tới địa chỉ của U-boot và handoff cho U-boot
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/fw_jump.bin
- U-boot nằm ở đường dẫn sau/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/u-boot.bin
Đây sẽ là phần tôi cần phát triển chính, nên sẽ thay đổi file này liên tục ứng với mỗi lần build mới

- Các thành phần kernel :/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/rootfs.bin
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/kernel.bin
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/Image

- Optional: khi cần debug thì có thể dùng config openocd ở đây /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/artifact/rocket-zcu102.cfg

Script chạy làm sao đủ được flow như trên cho tôi, ngoài ra nó sẽ ghi lại log vào đường dẫn /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/log
Gồm có uart.log, xsct.log, xsdb.log, ngoài ra trong đường dẫn này có thể có các file .tcl cần thiết /data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/log/cable-targets.tcl
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/log/fsbl.tcl
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/log/psu_init.tcl
/data/workspaces/khoand30/workspace/cva6_uboot/rocket_external_flash/log/release-fabric-pulse.tcl

Nếu cần thêm artifact gì có thể nói tôi

Yêu cầu ban đầu là tự mở UART. Runner trong guideline hiện yêu cầu người dùng chọn `--uart-device` hoặc `UART_DEVICE` để capture vào `uart.log`.

 Có thể dùng `--no-uart-capture` để mở UART thủ công. Runner vẫn cần `--cable-serial` hoặc `CABLE_SERIAL` trong terminal chạy script.

 Sau khi viết xong, tự verify chạy board kiểm chứng cho tôi
Sau khi mọi kiểm chứng hoàn tất , tạo một USER.md hướng dẫn nhanh cách sử dụng
