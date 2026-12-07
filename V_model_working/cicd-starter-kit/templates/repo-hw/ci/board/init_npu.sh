#!/bin/sh
# Bước đặc biệt của module trên board (action run_script trong trang BoardSteps của docs/BBSOC_EVT_NPU_HW-CI-Data_V0.1.xlsx).
# Chạy trên máy lab. Nền tảng đặt sẵn các biến:
#   BOARD         board đang giữ, ví dụ zcu102-2
#   JTAG_SERIAL   serial cáp JTAG của board đó
#   UART_HOST, UART_PORT   cổng telnet của UART đã khai báo
#   PROGRAM       ELF của test đang chạy (rỗng nếu bước không cần)
#   ARTIFACT_DIR  thư mục chứa các artifact đã kiểm SHA-256
# Trả 0 khi bước thành công; khác 0 thì CI dừng test và báo bước này lỗi.
set -eu
: "${BOARD:?}" "${JTAG_SERIAL:?}" "${ARTIFACT_DIR:?}"

# Ví dụ: bật clock của khối NPU qua JTAG trước khi nạp chương trình (thay bằng thao tác thật của module).
xsdb -eval "
  connect -url tcp:127.0.0.1:3121
  targets -set -filter {jtag_cable_serial =~ \"*${JTAG_SERIAL}*\" && name =~ \"PSU\"}
  mwr 0xFF5E0040 0x01000002
"
