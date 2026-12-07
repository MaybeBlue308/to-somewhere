# Danh mục lỗi U-Boot SOVRA phục vụ implement error handling

Ngày lập: 2026-11-25; cập nhật cùng ngày theo `RoT_VerifyImage_Explaination.md`. Trạng thái: phân tích nháp, chưa được duyệt.

## 0. Phạm vi và nguồn

Nguồn đã đọc:

- Bộ spec `V_model_working/output/spec` (S1 đến S4, Draft V0.1, sinh lúc 2026-11-23 13:32), đọc qua YAML nguồn trong `V_model_working/yaml/`.
- Source baseline `working/SW_U-boot` tại `a34777a998`:
  - `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`;
  - `configs/viettel_sovra_rocket_deconfig`;
  - `boot/bootm.c`, `boot/image-fit.c`, `boot/image-fit-sig.c`, `boot/image-fdt.c`, `boot/image-board.c`;
  - `arch/riscv/lib/image.c`, `arch/riscv/lib/interrupts.c`, `env/`.
- Driver CSU đang phát triển, chưa commit: `working/rot_working/rot_driver_u-boot/u-boot`, branch `csu_mbox_driver`, gồm `drivers/misc/viettel_csu/`, `cmd/viettel_csu.c`, `include/viettel_csu.h` và các script `boot_fit_csu`, `boot_qspi_csu`.
- Hợp đồng RoT: `working/rot/docs/HDSD_RoT_BootService.md`, `include/rot/mbx/mbx_proto.h`, và `working/rot/docs/RoT_VerifyImage_Explaination.md` (nhận 2026-11-25).

Bootflow lấy làm chuẩn là profile sản phẩm secure boot:

1. OpenSBI bàn giao cho U-Boot.
2. U-Boot gửi REPORT_STAGE_COMPLETE(3).
3. GET_VERSION, GET_BOOT_STATE.
4. Nạp file FIT đã ký RoT tới `fit_addr - 0x80`.
5. VERIFY_IMAGE trên toàn bộ FIT.
6. `bootm fit_addr#conf`.

Đường raw QSPI (`cp.b` rồi `booti`) là profile phát triển. Lỗi của nó vẫn được liệt kê vì code đang tồn tại.

## 1. Phân tích tài liệu: phần error handling đang thiếu gì

| # | Phát hiện | Căn cứ | Ảnh hưởng khi implement |
|---|---|---|---|
| A1 | Chưa có danh mục mã lỗi. SR-ERR-001 đến 006 chỉ nói "phát hiện", "ghi mã lỗi", "token ổn định", không định nghĩa mã hay token nào. | SR-ERR-001..006; DD-ERR-001, 002 có algorithm "Chưa hoàn thiện" và return_value TBD | Mỗi người tự đặt token, test không assert được. Mục 3 dưới đây đề xuất bộ mã. |
| A2 | DD-ERR-004 nhắc "bảng quyết định lỗi" (stop, retry, fallback) nhưng bảng này không tồn tại trong S4. | DD-ERR-004 | Không biết lỗi nào được retry, lỗi nào được fallback. Mục 5 đề xuất bảng. |
| A3 | DD-ERR-003 chỉ mô tả baseline (`boot_errmsg` và `boot_fail`). Bản ghi lỗi gồm stage, source, operation, code mới là mục tiêu TBD. | DD-ERR-003 | Cần chốt format log. Mục 2.2 đề xuất format. |
| A4 | "Giao tiếp quan trọng" trong SR-ERR-005 không được liệt kê; không có giá trị timeout nào được chốt (mailbox, verify, abort, SPI flash, eMMC). | SR-ERR-005, SR-SEC-004 (TBD_PRODUCT) | Không có con số để code và test. |
| A5 | RoT trả 23 mã INFO và 14 nhóm ERR_CAT, nhưng tài liệu chỉ nói "PASS hoặc FAIL". Không có ánh xạ từ INFO sang token log và hành động. | DD-SEC-005, SR-SEC-003 | Log không phân biệt được chữ ký sai, rollback, range hay lỗi nội bộ RoT. Xem nhóm ROT ở mục 3.9. |
| A6 | Trap và exception (access fault khi đọc aperture QSPI hoặc mailbox thiếu quyền PMP) không có trong SR hay DD. Baseline in "Unhandled exception" rồi gọi `panic()`; defconfig không bật `CONFIG_PANIC_HANG` nên board tự reset. | `arch/riscv/lib/interrupts.c:122-136`; defconfig | Có thể gây vòng reset vô hạn mà không còn dấu vết. Cần yêu cầu riêng về panic và đếm số lần boot. |
| A7 | Production đang mâu thuẫn. `boot_fail` "giữ quyền ở console", trong khi AD-013 và SR-HW-001 nói console không mở tự do ở production. | DD-ERR-003, DD-ERR-004, AD-013 | Cần chốt: production lỗi thì vào recovery hay reset, không rơi về prompt. |
| A8 | SR-ERR-003 viết "khi có thể". Khi UART hỏng thì lỗi mất hoàn toàn; chưa có kênh lưu lỗi thứ hai (biến lưu qua reset, log ring, RoT log). | SR-ERR-003 | Cần một bản ghi lỗi tối thiểu tồn tại qua reset. |
| A9 | Không có yêu cầu đếm số lần boot hoặc watchdog. RoT có boot-progress watchdog (HDSD 6.7) nhưng U-Boot không có yêu cầu nào tương ứng. | S2, S3 không đề cập | Dễ treo hoặc reset lặp không giới hạn. |
| A10 | Secure path thiếu một kiểm tra bắt buộc: `load_address` trong RoT header phải bằng `fit_addr` mà `bootm` sẽ dùng. DD-SEC-004 chỉ nói "bootm phải chạy trên đúng fit_addr". | DD-SEC-004, SR-SEC-006 | Nếu header trỏ chỗ khác, RoT xác thực vùng khác với vùng được boot, tức là bỏ qua được xác thực. Xem mã GATE-01. |
| A11 | REPORT bị lỗi INTERNAL: theo HDSD 6.7, RoT chưa ghi nhận nên stage được gọi lại cùng step. Tài liệu chỉ nói "lỗi report chặn secure boot", chưa có quy tắc retry. | HDSD 6.7, DD-SEC-011 | Cần quy tắc retry hữu hạn riêng cho trường hợp này. |
| A12 | Fallback sau lỗi bảo mật có ba cách hiểu: không thử image khác (SR-SEC-003), fallback theo policy (SR-ENV-005), thử lần lượt các source (SR-ERR-006). Tài liệu giải thích VERIFY_IMAGE của RoT đã trả lời một phần: RoT từ chối thì không chạy image đó và không chuyển sang firmware dự phòng; được thử lại sau khi nạp lại, mọi lần thử đi qua RoT, số lần do sản phẩm quyết định. | SR-SEC-003, SR-ENV-005, SR-ERR-006; RoT_VerifyImage_Explaination mục 3, 5, 6 | Đã có căn cứ cho "không fallback image dự phòng". Còn chốt: có thử lại không, bao nhiêu lần. |
| A13 | Lỗi môi trường thường gặp nhưng không có SR: cả hai bản Environment hỏng thì U-Boot dùng default, `bootcmd` bị sửa, autoboot bị ngắt. | SR-ENV-004 mới nói chung chung | Cần token riêng và cấm tự lưu default. |
| A14 | Các giới hạn đã biết sẽ gây lỗi chắc chắn chưa được ghi thành lỗi dự kiến: RoT-FW giới hạn 64 KiB (`INVALID_IMAGE_SIZE`), `CONFIG_SYS_BOOTM_LEN=0x4000000` (64 MiB), `booti` dời Image vào vùng U-Boot bị khóa. | Kconfig RoT, defconfig, `arch/riscv/lib/image.c:54` | Nên có test âm cho từng giới hạn. |

## 2. Mô hình xử lý lỗi đề xuất

### 2.1 Lớp hành động

| Lớp | Ý nghĩa | Ví dụ |
|---|---|---|
| STOP | Dừng nhánh boot hiện tại, không handoff, ghi lỗi; chuyển cho Error Handler. | Đọc artifact lỗi |
| STOP-SEC | Như STOP, thêm ba điều: không retry cùng image, không fallback sang image hoặc source chưa xác thực, ghi STATUS, ERR_CAT, INFO. | RoT từ chối chữ ký |
| RETRY(n) | Thử lại tối đa n lần cùng thao tác, chỉ với thao tác idempotent hoặc trước khi gửi CMD. | Chờ BUSY=0, GET_VERSION |
| FALLBACK | Thử source kế tiếp trong allowlist; chỉ dành cho lỗi media hoặc định dạng, không dành cho lỗi bảo mật. | QSPI đọc lỗi, chuyển sang eMMC nếu policy có |
| DEFAULT | Dùng giá trị mặc định đã duyệt, ghi cảnh báo, không tự lưu. | Cả hai bản Environment hỏng |
| DEGRADE | Tiếp tục boot, thiếu một chức năng không bắt buộc, ghi cảnh báo. | Không đọc được MAC từ EEPROM |
| PANIC | Không còn trạng thái an toàn; reset (hoặc treo, theo policy). | Trap không lường trước |
| RECOVERY | Hết source hợp lệ; vào recovery target đã duyệt. | SR-ERR-006 |

### 2.2 Bản ghi lỗi và format log

Mỗi lỗi nên tạo một bản ghi:

```text
struct boot_err {
    u16  code;        /* mã ở mục 3, ví dụ 0x0905 cho ROT-05 */
    u8   stage;       /* HANDOFF, INIT, ENV, POLICY, LOAD, VERIFY, HANDOFF_LINUX, UPDATE */
    u8   source;      /* QSPI, EMMC, NET, JTAG, NONE */
    u8   op;          /* PROBE, READ, PARSE, CHECK, MBX_CMD, MBX_WAIT, BOOTM ... */
    s32  errno_val;   /* mã âm từ driver, hoặc ERR_CAT khi RoT từ chối */
    u32  detail[3];   /* ví dụ STATUS, INFO, địa chỉ */
};
```

Dòng log giữ prefix baseline để không phá test hiện có:

```text
[VIETTEL SOVRA BOOT] ERROR: <TOKEN> stage=<s> src=<src> op=<op> code=<n> <chi tiết>
```

Token viết hoa, không rỗng, ổn định theo nguyên nhân (SR-ERR-003); ví dụ `E_ROT_SIGNATURE_INVALID`. Đồng thời đặt hai biến `boot_errmsg=<TOKEN>` và `boot_errcode=<n>` cho script, cùng một bản ghi lưu qua reset (vị trí TBD, xem A8).

## 3. Danh mục lỗi chi tiết

Quy ước cột:

- **Hiện trạng** cho biết baseline SOVRA (`SW_U-boot`) hoặc driver CSU (`viettel-csu`) đang xử lý thế nào: **Có**, **Một phần**, **Thiếu**, **N/A** (không áp dụng).
- **Trace** là ID SR/DD liên quan.

### 3.1 HO: nhận quyền từ OpenSBI và khởi động sớm

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| HO-01 | `a0` (hart ID) ngoài tập hart của DT | `start.S`, hart lottery | Không kiểm | PANIC trước khi dùng | SR-BOOT-001, DD-BOOT-001 | Thiếu |
| HO-02 | `a1` (FDT của OpenSBI) bằng 0 hoặc không căn 8 byte | `start.S` lưu vào `gd->arch.firmware_fdt_addr` | Không kiểm; chỉ dùng lúc handoff trong `riscv_board_reserved_mem_fixup` | STOP ở bước handoff; không copy `/reserved-memory` từ FDT hỏng | SR-BOOT-001 | Thiếu |
| HO-03 | FDT tại `a1` sai magic 0xd00dfeed hoặc `totalsize` vượt DDR | Lúc handoff, `arch_fixup_fdt` | Lỗi libfdt; có thể in "ERROR: arch-specific fdt fixup failed" | STOP; Linux không nhận reserved-memory của OpenSBI là lỗi an toàn bộ nhớ | SR-BOOT-001 | Một phần |
| HO-04 | Control DTB (`OF_SEPARATE`) thiếu hoặc hỏng | `fdtdec_setup` ở `board_init_f` | Initcall lỗi dẫn tới `hang()`: "### ERROR ### Please RESET the board ###" | PANIC; ghi bản ghi trước nếu được. Trong secure profile, control DTB còn chứa khóa FIT | DD-BOOT-001 | Có (treo) |
| HO-05 | Không xác định được kích thước DDR | `dram_init` | Initcall lỗi, treo | PANIC | SR-BOOT-001 | Có (treo) |
| HO-06 | Relocation hoặc cấp phát `malloc_f`/heap lỗi | `board_init_f`, `board_init_r` | Treo | PANIC | — | Có (treo) |
| HO-07 | Chạy sai privilege mode (không ở S-mode) | Startup | Không kiểm | PANIC | SR-BOOT-001 | Thiếu |
| HO-08 | Trap không lường trước: illegal instruction, load/store access fault, page fault | `handle_trap` | "Unhandled exception: ..." kèm EPC, RA, TVAL; `panic()`, reset vì không bật `PANIC_HANG` | PANIC có ghi bản ghi; tăng bộ đếm boot; quá N lần thì vào RECOVERY | (thiếu SR, A6) | Một phần |

### 3.2 INI: khởi tạo console và driver

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| INI-01 | UART probe lỗi, không có console | `serial_init` | Im lặng | Ghi bản ghi qua reset; vẫn được boot nếu profile cho (log là chức năng không bắt buộc của sản phẩm) | SR-HW-001, SR-ERR-003 | Thiếu |
| INI-02 | `sifive_serial_setbrg` không lấy được clock | `serial_sifive.c` | Trả 0, lỗi bị nuốt | Trả lỗi; DEGRADE hoặc STOP theo profile | DD-DRV-001 | Thiếu (đã biết) |
| INI-03 | Driver mailbox CSU không probe được: thiếu node DT, `reg` sai | `viettel_csu_of_to_plat`, `uclass_get_device_by_driver` | `-EINVAL`, `-ENODEV`; lệnh `csu` in "no viettel-csu device" | Secure profile: STOP-SEC (không có RoT thì không boot). Dev: cảnh báo | SR-HW-005 | Có |
| INI-04 | CSU không trả lời khi probe (RoT chưa sẵn sàng) | `viettel_csu_probe` sync | `log_warning`, probe vẫn trả 0 | Cho qua lúc probe; request đầu tiên sync lại; nếu vẫn lỗi thì xử lý như MBX-02 | SR-HW-005 | Có |
| INI-05 | PS QSPI controller chưa ở linear mode, nên aperture `0xC0000000` đọc rác hoặc gây access fault | Lần đọc aperture đầu tiên | Không có mã lỗi: rác dẫn tới RAW-01, 02 hoặc FIT-01; fault dẫn tới HO-08 | Kiểm magic hoặc header ngay lần đọc đầu; coi rác là lỗi source | SR-HW-002, DD-DRV-002 | Một phần |
| INI-06 | SPI NOR (Environment) probe lỗi: sai bus 1/CS 0, JEDEC ID lạ | `env/sf.c` `setup_flash_device` | Env load lỗi, dùng default | DEFAULT kèm token; cấm `saveenv` | SR-HW-002, SR-ENV-003 | Một phần |
| INI-07 | eMMC controller probe lỗi | `mmc_init` | Profile hiện tắt MMC; menu in "eMMC controller unavailable" | FALLBACK hoặc STOP theo policy | SR-BOOT-004, SR-HW-003 | N/A (tắt) |
| INI-08 | I2C hoặc EEPROM không đọc được MAC, CRC MAC sai | Board hook | Chưa có code | DEGRADE: MAC dự phòng, ghi cảnh báo | SR-HW-004, DD-DRV-005 | Thiếu |
| INI-09 | Ethernet MAC/PHY probe lỗi, không có link (profile dev) | `eth_init` | Profile tắt NET | STOP cho lệnh network | SR-BOOT-005 | N/A (tắt) |

### 3.3 ENV: Environment trên SPI NOR

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| ENV-01 | Một bản hỏng CRC, bản còn lại tốt | `env_import_redund` | Dùng bản tốt, không báo | Dùng bản tốt; ghi cảnh báo `W_ENV_ONE_COPY_BAD` | SR-ENV-004 | Một phần |
| ENV-02 | Cả hai bản hỏng CRC | `env_import_redund`, `env_set_default` | "... using default environment" (`env/common.c:262`) | DEFAULT; token `E_ENV_BOTH_BAD`; không tự `saveenv` | SR-ENV-004, DD-ENV-003 | Một phần |
| ENV-03 | Cả hai bản đều có CRC tốt nhưng cờ hoặc generation mâu thuẫn | `env_import_redund` | U-Boot tự chọn một bản | Ghi cảnh báo bản được chọn | DD-ENV-003 | Một phần |
| ENV-04 | Đọc SPI NOR lỗi | `env_sf_load` | Default | Như ENV-02 | SR-ENV-003 | Một phần |
| ENV-05 | `saveenv`: erase lỗi | `env_sf_save` | Trả mã âm, giữ bản cũ | STOP lệnh; báo lỗi; bản cũ còn hiệu lực | DD-ENV-002 | Có |
| ENV-06 | `saveenv`: write lỗi | `env_sf_save` | Trả mã âm | Như ENV-05 | DD-ENV-002 | Có |
| ENV-07 | `saveenv`: readback khác dữ liệu ghi | `env_sf_save` (memcmp đã thêm) | Trả mã âm, không retire bản cũ | Như ENV-05 | DD-ENV-002 | Có |
| ENV-08 | Geometry sector hoặc offset không khớp chip | `env_sf_save` | Trả lỗi | STOP lệnh | DD-ENV-002 | Có |
| ENV-09 | Mất nguồn giữa erase và write | Lần boot sau | Một bản hỏng, quay về ENV-01 | Như ENV-01; cần test mất nguồn | SR-ENV-003 | Chưa chứng minh |
| ENV-10 | Biến điều khiển nằm ngoài miền hợp lệ: `boot_targets` ngoài allowlist, địa chỉ `*_addr_r` ngoài DDR, `fit_addr` lệch | Lúc Boot Policy đọc biến | Không kiểm | STOP với `E_ENV_VALUE_INVALID`, hoặc DEFAULT cho biến đó; không chạy giá trị lạ | SR-ENV-001, 002, 004 | Thiếu |
| ENV-11 | `bootcmd` hoặc `boot_targets` bị sửa để chạy `booti` raw hay `boot_jtag` trong production | Boot Policy | Chạy bình thường | Production: bỏ qua Environment cho các biến policy (dùng giá trị compile-in), hoặc STOP-SEC | SR-ENV-001, SR-SEC-007 | Thiếu |
| ENV-12 | `setenv`/`saveenv` trên biến cấm trong production | Lệnh env | Cho phép | Từ chối, ghi log | SR-ENV-002, DD-ENV-004 | Thiếu |
| ENV-13 | Kích thước Environment vượt `ENV_SIZE` | `env_export` (`hexport_r` giới hạn `ENV_SIZE`) | "Cannot export environment: errno = ..." | STOP lệnh | — | Có |

### 3.4 POL: Boot Policy và autoboot

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| POL-01 | Autoboot bị ngắt bằng phím trong production | `autoboot_command` | Vào prompt | Production: `bootdelay` âm hoặc khóa phím, không mở prompt | SR-HW-001, AD-013 | Thiếu |
| POL-02 | `bootcmd` rỗng hoặc không tồn tại | `autoboot_command` | Vào prompt | STOP với `E_POL_NO_BOOTCMD`, rồi RECOVERY | DD-BOOT-002 | Thiếu |
| POL-03 | Chọn source không khả dụng (eMMC, network bị tắt) | Menu, `boot_targets` | "eMMC controller unavailable"; false | FALLBACK theo allowlist | DD-BOOT-002 | Một phần |
| POL-04 | Source không thuộc allowlist được yêu cầu | Boot Policy | Không có allowlist | STOP-SEC | SR-ENV-001 | Thiếu |
| POL-05 | Một nhánh boot trả về (script false) và `distro_bootcmd` chạy tiếp target khác chưa xác thực | `distro_bootcmd` | Có thể chạy target kế | Nhánh secure lỗi thì không gọi target raw; xem ENV-11 và GATE-05 | SR-SEC-007, SR-ENV-005 | Thiếu |
| POL-06 | Hết source trong allowlist | Error Handler | `boot_fail` rồi prompt | RECOVERY với bản tóm tắt nguyên nhân theo từng source | SR-ERR-006, DD-ERR-005 | Thiếu |
| POL-07 | Recovery target chưa định nghĩa | Error Handler | — | Lỗi thiết kế: PANIC (reset) chứ không boot image chưa xác thực | DD-ERR-005 | Thiếu (TBD) |

### 3.5 SRC: truy cập boot source

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| SRC-01 | `cp.b` từ aperture gây access fault (vùng ngoài 128 MiB, PMP chặn) | Copy | Trap, quay về HO-08 | Kiểm địa chỉ nguồn nằm trong aperture trước khi copy | SR-ERR-001 | Thiếu |
| SRC-02 | Đọc aperture trả dữ liệu sai (controller lỗi, chip sai) mà không có lỗi bus | Copy | Không phát hiện được ở bước copy | Phát hiện ở bước kiểm magic hoặc verify; ghi source là nguyên nhân | SR-ERR-001 | Một phần |
| SRC-03 | `sf probe` hoặc `sf read` lỗi (nếu sau này đọc qua driver) | `spi_flash_read` | Mã âm | FALLBACK hoặc STOP | DD-DRV-002 | N/A |
| SRC-04 | eMMC: không có device, partition sai, file không tồn tại, đọc block lỗi, đọc thiếu | `mmc dev`, `load`, `blk_read` | Profile tắt | FALLBACK hoặc STOP | SR-BOOT-004 | N/A |
| SRC-05 | Network (dev): không có interface, DHCP lỗi, TFTP timeout, file không có, file vượt vùng | `dhcp`, `tftpboot` | Profile tắt | STOP cho lệnh dev | SR-BOOT-005 | N/A |
| SRC-06 | JTAG (dev): `jtag_initrd_size` chưa đặt, sai magic | `boot_jtag` | Lỗi chung "JTAG boot failed or returned" | Token riêng theo nguyên nhân; chỉ cho trong profile dev | — | Một phần |

### 3.6 RAW: loader raw QSPI (profile phát triển)

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| RAW-01 | DTB nguồn tại `0xc0500000` không hợp lệ | `check_dtb` | `no_valid_dtb_at_0xc0500000` | STOP | SR-BOOT-003 | Có |
| RAW-02 | Image magic sai tại `0xc0600038` | `check_kernel` | `no_riscv_image_at_0xc0600000` | STOP | DD-BOOT-008 | Có |
| RAW-03 | Thiếu `linux,initrd-start` hoặc `-end` trong `/chosen` | `get_rootfs_size` | `initrd_size_missing_in_source_dtb` | STOP | SR-BOOT-003 | Có |
| RAW-04 | `initrd-end` nhỏ hơn `initrd-start`, nên `setexpr` cho kích thước âm hoặc rất lớn | `get_rootfs_size` | Không kiểm; `cp.b` có thể chép gần toàn bộ bộ nhớ | STOP `E_RAW_INITRD_SIZE` | SR-BOOT-006 | Thiếu |
| RAW-05 | `fdt header get fdt_size totalsize` lỗi | `boot_qspi` | `boot_errmsg` rỗng | STOP với token riêng | SR-ERR-003, DD-ERR-003 | Thiếu (token rỗng) |
| RAW-06 | `image_size` của Kernel (offset 0x10) bằng 0 hoặc quá lớn | `boot_qspi` | Không kiểm | STOP `E_RAW_KERNEL_SIZE` | DD-BOOT-008 | Thiếu |
| RAW-07 | `cp.b` trả lỗi | `boot_qspi` | `boot_errmsg` rỗng | STOP với token riêng | SR-ERR-003 | Thiếu (token rỗng) |
| RAW-08 | Tràn số khi tính `start + size` | Trước copy | Không kiểm | STOP `E_MEM_OVERFLOW` | SR-BOOT-006, DD-MEM-003 | Thiếu |
| RAW-09 | Vùng đích vượt DDR | Trước copy | Không kiểm | STOP `E_MEM_OUT_OF_DDR` | SR-BOOT-006 | Thiếu |
| RAW-10 | Vùng đích chồng nhau; ví dụ Kernel trên 16 MiB đè lên FDT tại `0x82000000` (Kernel mẫu đã kết thúc ở `0x81EB9C00`) | Trước copy | Không kiểm | STOP `E_MEM_OVERLAP` | SR-BOOT-006 | Thiếu |
| RAW-11 | Vùng đích chồng U-Boot đã relocate, stack, heap hoặc vùng `lmb` đã reserve | Trước copy | Không kiểm | STOP `E_MEM_OVERLAP` | SR-BOOT-006 | Thiếu |
| RAW-12 | `booti`: "Bad Linux RISCV Image magic!" | `booti_setup` | In thông điệp; script gán `booti_returned` | STOP | SR-BOOT-007 | Có |
| RAW-13 | `booti` dời Image về `ram_base + text_offset` (`0x80200000`), đè vùng U-Boot (bị RoT khóa trong secure profile) | `booti_setup` | Có thể gây fault hoặc hỏng | Không dùng `booti` trong secure profile; với dev, kiểm `text_offset` | DD-SEC-008 | Thiếu |
| RAW-14 | Relocate FDT hoặc initrd lỗi ("ERROR: reserving fdt memory region failed", "device tree - allocation error", "ramdisk - allocation error") | `image-fdt.c`, `image-board.c` | Có thông điệp | STOP | SR-BOOT-007 | Có |
| RAW-15 | `booti` trả về | `boot_qspi` | `booti_returned` | STOP | SR-BOOT-007 | Có |

### 3.7 FIT: nạp và parse FIT (profile sản phẩm)

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| FIT-01 | RoT header trên QSPI sai magic, hoặc `signature_algorithm` không phải Ed25519 (độ dài vùng header bằng 0) | Trước copy: đọc header, `viettel_csu_manifest_region_len` | `csu hdr` trả lỗi; script boot không gọi | STOP `E_FIT_HDR_INVALID` | SR-SEC-006 | Thiếu ở script |
| FIT-02 | `image_size` trong header (chưa xác thực) vượt kích thước partition, vùng `fit_addr` hoặc `CONFIG_SYS_BOOTM_LEN` | Trước copy | Script KV260 copy kích thước cứng | STOP `E_FIT_SIZE` | SR-SEC-006, SR-BOOT-006 | Thiếu |
| FIT-03 | `fit_addr - region_len` không căn 8 byte; `region_len` là 0x80 khi khóa nằm trong efuse, 0xA0 khi đính kèm | Trước VERIFY | Không kiểm; script KV260 ghi cứng `csu_hdr_len=0x80` | STOP `E_FIT_ALIGN`; tính `region_len` từ header thay vì ghi cứng | SR-SEC-006 | Thiếu |
| FIT-04 | Vùng `[fit_addr - 0x80, fit_addr + image_size)` chồng U-Boot, stack, heap, hoặc đích `load` của Kernel, FDT, initramfs | Trước copy | Không kiểm | STOP `E_MEM_OVERLAP` | SR-BOOT-006 | Thiếu |
| FIT-05 | `load_address` trong header khác `fit_addr` mà `bootm` sẽ dùng | Trước VERIFY | Không kiểm (xem GATE-01) | STOP-SEC `E_FIT_LOAD_MISMATCH` | SR-SEC-002, DD-SEC-004 | Thiếu |
| FIT-06 | FIT sai format: "Bad FIT kernel image format!", "Bad FIT image format" | `fit_image_load`, `bootm start` | Thông điệp; `bootm` trả lỗi | STOP | SR-ERR-002, DD-IMG-001 | Có |
| FIT-07 | Không có configuration được yêu cầu: "Could not find configuration node" | `fit_conf_get_node` | Thông điệp | STOP | DD-IMG-002 | Có |
| FIT-08 | Configuration thiếu subimage: "Could not find subimage node type '...'", "Could not find ... subimage data!" | `fit_image_load` | Thông điệp | STOP | DD-IMG-002 | Có |
| FIT-09 | Sai arch, os hoặc type: "Unsupported Architecture", "booting os ... is not supported" | `fit_image_load`, `bootm` | Thông điệp | STOP | DD-IMG-001 | Có |
| FIT-10 | Hash subimage sai: "Bad Data Hash" | `fit_image_verify` | Thông điệp | STOP-SEC | DD-IMG-001 | Có |
| FIT-11 | Chữ ký FIT của U-Boot sai (nếu giữ lớp này): "Failed to verify required signature '...'" | `fit_config_verify` | Thông điệp | STOP-SEC | SR-BOOT-008 | Có |
| FIT-12 | Control DTB không có khóa `required` | `fit_config_verify` | Với `required=conf` thì lỗi; nếu thiếu node `/signature` thì có thể bỏ qua kiểm | Kiểm khóa có mặt khi build; runtime STOP-SEC | SR-BOOT-008 | Một phần |
| FIT-13 | Không lấy được địa chỉ `load` của subimage: "Can't get ... subimage load address!" | `fit_image_load` | Thông điệp | STOP | DD-IMG-002 | Có |
| FIT-14 | Subimage bị đè: "Error: ... overwritten" | `fit_image_load` | Thông điệp | STOP | SR-BOOT-006 | Có |
| FIT-15 | Giải nén lỗi hoặc vượt `CONFIG_SYS_BOOTM_LEN`: "Error decompressing", "Image too large: increase CONFIG_SYS_BOOTM_LEN" | `bootm_load_os` | Thông điệp | STOP | — | Có |
| FIT-16 | Ramdisk hoặc FDT chồng OS: "ERROR: RD image overlaps OS image", "ERROR: FDT image overlaps OS image" | `bootm_find_other` | Thông điệp | STOP | SR-BOOT-006 | Có |
| FIT-17 | Kernel load đè chính vùng FIT đang dùng: "ERROR: new format image overwritten - must RESET the board to recover" | `bootm_load_os` | Thông điệp | PANIC (U-Boot yêu cầu reset) | SR-BOOT-006 | Có |
| FIT-18 | Fixup FDT lỗi: "ERROR: /chosen node create failed", "ERROR: arch-specific fdt fixup failed", thiếu chỗ (`FDT_ERR_NOSPACE`) | `image_setup_libfdt` | Thông điệp | STOP | SR-BOOT-007 | Có |
| FIT-19 | Xử lý bootargs lỗi: "Cmdline setup failed" | `bootm_process_cmdline_env` | Thông điệp | STOP | SR-BOOT-007 | Có |
| FIT-20 | `bootm` trả về | Script | KV260: "KV260 FIT boot failed after CSU verify" | STOP `E_BOOTM_RETURNED` | SR-BOOT-008 | Một phần |

### 3.8 MBX: giao dịch mailbox với RoT

Mã âm trả về theo `include/viettel_csu.h`.

| Mã | Lỗi | Điểm phát hiện | Dấu hiệu hiện tại | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|---|
| MBX-01 | Không có device CSU | `viettel_csu_get` | `-ENODEV` | Secure: STOP-SEC | SR-HW-005 | Có |
| MBX-02 | Link chưa sync, CSU không trả lời | `csu_ready` | Mã âm từ sync | RETRY(n) có giới hạn (trước CMD), rồi STOP-SEC | SR-SEC-004 | Có (chưa có n) |
| MBX-03 | Kênh bị tắt (`CHAN_DIS`, bit đề xuất) | `csu_exchange` bước 1 | `-ENODEV` | STOP-SEC | SR-HW-005 | Có |
| MBX-04 | `BUSY=1` quá hạn trước khi ghi CMD | `poll_status` bước 1 | `-ETIMEDOUT`, chưa gửi request | RETRY(n), rồi STOP-SEC | SR-SEC-004, DD-SEC-007 | Có |
| MBX-05 | Ghi hoặc đọc thanh ghi lỗi: link xmbox, bus error | `ops->write/read` | `-EIO`, tăng bộ đếm, resync | STOP-SEC | SR-SEC-005 | Có |
| MBX-06 | Truy cập MMIO mailbox bị PMP chặn | Lần truy cập đầu | Trap, quay về HO-08 | Cấu hình PMP đúng; coi là lỗi tích hợp | SR-HW-005 (base/PMP TBD_HW) | Thiếu |
| MBX-20 | U-Boot ghi vào vùng RoT đang khóa: header hoặc FIT trong lúc RoT kiểm tra, vùng nạp ban đầu của U-Boot (khóa until handoff), vùng OpenSBI (khóa đến reset) | Phần cứng chặn ghi; trên RISC-V là store access fault | Trap, quay về HO-08 | Lỗi thiết kế U-Boot: không ghi các vùng này. Khi gặp, ghi `E_MEM_LOCKED_WRITE` kèm TVAL; trong vùng FIT thì coi như STOP-SEC | DD-SEC-008; RoT_VerifyImage_Explaination mục 3, 6 | Thiếu |
| MBX-07 | Không có `RSP_READY` trong thời gian chờ | `poll_status` bước 4 | `-ETIMEDOUT`; gọi `csu_abort` | STOP-SEC; không retry VERIFY | SR-SEC-004 | Có |
| MBX-08 | ABORT không về IDLE trong `CSU_ABORT_TIMEOUT_MS` | `csu_abort` | Nếu `RSP_READY` thì ACK; nếu không, kênh có thể còn BUSY | STOP-SEC; lần sau sẽ rơi vào MBX-04 | DD-SEC-007 | Có |
| MBX-09 | Response tới cùng lúc ABORT | `csu_abort` | ACK response, vẫn trả timeout | STOP-SEC (timeout luôn là FAIL, kể cả info 0) | SR-SEC-004 (OP-01, OP-07) | Có |
| MBX-10 | Người dùng nhấn Ctrl-C khi chờ | `poll_status` | `-EINTR` | Production: tắt (`ctrlc_ok` = false); dev: STOP | SR-HW-001 | Một phần |
| MBX-11 | `RSP_LEN` nhỏ hơn 4, không chia hết 4 hoặc vượt 64 byte | Bước 5 | `-EIO`, vẫn ACK | STOP-SEC | SR-SEC-005 | Có |
| MBX-12 | `RSP_LEN` hợp lệ nhưng khác độ dài của opcode (VERIFY và REPORT là 4, GET_* là 20) | Bước 5 | Không kiểm | STOP-SEC `E_MBX_RSP_LEN` | SR-SEC-005 | Thiếu |
| MBX-13 | `WR_REJECT=1` | Sau ACK | Chỉ `log_warning` | STOP-SEC: request có thể không đúng như U-Boot đã ghi | SR-SEC-005 | Thiếu (chỉ cảnh báo) |
| MBX-14 | `ERROR=1` nhưng `ERR_CAT=0` và info 0 (mâu thuẫn) | Bước 7 | Trả `CSU_CAT_INTERNAL` | STOP-SEC | SR-SEC-005 | Có |
| MBX-15 | `ERR_CAT=0` nhưng info khác 0, hoặc ERR_CAT không khớp `rot_mbx_info_cat(info)` | Bước 7 | Trả lỗi | STOP-SEC; ghi cả hai giá trị | SR-SEC-005 | Có (phần đầu) |
| MBX-16 | Info ngoài bảng (lớn hơn 22, hoặc 15 reserved) | Lúc log | `viettel_csu_info_name` | STOP-SEC; in số thô | SR-SEC-005 | Có |
| MBX-17 | Response thuộc giao dịch cũ: thiếu ACK lần trước nên kênh kẹt BUSY | Bước 1 | Rơi vào MBX-04 | Driver luôn ACK; khi khởi tạo, nếu `RSP_READY=1` thì ACK để làm sạch, ghi cảnh báo | SR-SEC-005, DD-SEC-009 | Một phần |
| MBX-18 | Tràn inbox (`IN_OVF`, bit đề xuất) | STATUS | Không xử lý | STOP-SEC | — | Thiếu |
| MBX-19 | Cache chưa đẩy ra DDR (RoT đọc byte cũ) | Không phát hiện trực tiếp; RoT trả SIGNATURE_INVALID hoặc HASH_ERROR | KV260: evict 8 KiB; SOVRA: `flush_dcache_range` rỗng | Thiết kế: flush thật, hoặc chứng minh coherent | DD-SEC-008 | Một phần (chỉ KV260) |

### 3.9 ROT: verdict của RoT theo từng lệnh

Hành động mặc định cho mọi mục trong nhóm này là STOP-SEC; cột Xử lý chỉ ghi phần khác hoặc bổ sung.

Tài liệu giải thích VERIFY_IMAGE của RoT chia ERR_CAT thành ba loại; U-Boot dùng phân loại này để quyết định ghi chẩn đoán gì:

| Loại | ERR_CAT | U-Boot làm gì thêm ngoài STOP-SEC |
|---|---|---|
| Firmware có vấn đề | MANIFEST, SIGNATURE, ROLLBACK | Ghi ERR_CAT, INFO; thông báo cần build và ký lại |
| Cách gọi có vấn đề | RANGE, STATE, DENIED, REQUEST, UNSUPPORTED, LIFECYCLE | Gọi GET_BOOT_STATE, GET_VERSION và ghi boot state, profile, next_step, lifecycle vào log |
| Phía RoT có vấn đề | WORK_BOUND, INTERNAL, CORE_START | Ghi log, báo nhóm RoT |

Mã lỗi của RoT cố ý thô; chi tiết chỉ có trong log UART của RoT-FW bản development, nên bằng chứng test ở dev cần chụp cả log đó.

#### REPORT_STAGE_COMPLETE(3)

| Mã | INFO hoặc tình huống | Nguyên nhân thường gặp | Xử lý | Trace | Hiện trạng driver |
|---|---|---|---|---|---|
| ROT-R1 | `INVALID_STATE` (9) | Boot state không phải `STEP_3_OK`: FIT_META ở step 3 bị từ chối, sai step, đã báo rồi | STOP-SEC; in GET_BOOT_STATE để chẩn đoán | SR-SEC-008 | Chỉ cảnh báo (G1) |
| ROT-R2 | `INTERNAL` (20) | RoT mở khóa vùng thất bại; chưa ghi nhận report | RETRY(1 hoặc 2) cùng step theo HDSD 6.7, rồi STOP-SEC | DD-SEC-011 | Thiếu |
| ROT-R3 | `LIFECYCLE` (16), `INVALID_REQUEST` (17), `UNSUPPORTED_*` (12, 13) | Lifecycle chặn; PARAM sai; sai protocol | STOP-SEC | SR-SEC-008 | Chỉ cảnh báo |
| ROT-R4 | Timeout hoặc lỗi link (MBX-*) | — | STOP-SEC | SR-SEC-004 | Chỉ cảnh báo |
| ROT-R5 | Report đã gửi trước đó trong cùng lần boot (`reported=true`) mà U-Boot không biết kết quả | Gọi lại lệnh `csu` thủ công | Lưu kết quả report đầu tiên; Security Gate đọc lại | DD-SEC-009 | Thiếu |

#### GET_VERSION và GET_BOOT_STATE

| Mã | Tình huống | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|
| ROT-V1 | `PROTO_VER` khác 1 | STOP-SEC `E_ROT_PROTO` | DD-SEC-011 | Thiếu ở script |
| ROT-V2 | Capability thiếu bit VERIFY_IMAGE | STOP-SEC `E_ROT_CAP` | DD-SEC-011 | Thiếu |
| ROT-V3 | Boot state khác `STEP_3_OK`, hoặc `next_step` khác 4 | STOP-SEC `E_ROT_STATE`; in state, profile, next_step | DD-SEC-011 | Thiếu |
| ROT-V4 | `profile_id` khác giá trị cấu hình board (3) | STOP-SEC `E_ROT_PROFILE` | DD-SEC-011 | Thiếu |
| ROT-V5 | Lifecycle là `DEV` hoặc `TEST` trong build production | Production: STOP-SEC, vì RoT-FW dev bỏ qua lỗi chữ ký. Dev: cảnh báo nổi bật | DD-SEC-010 | Thiếu |
| ROT-V6 | Lifecycle là `RMA` hoặc `SCRAP` | STOP-SEC | — | Thiếu |

#### VERIFY_IMAGE: từng mã INFO

| Mã | INFO | ERR_CAT | Nguyên nhân phía U-Boot cần kiểm | Xử lý, token |
|---|---|---|---|---|
| ROT-01 | 1 `INVALID_MANIFEST` | MANIFEST | Header hỏng; sai magic hoặc platform_id; `image_type` không phải 0x07; CRC header; reserved khác 0 | `E_ROT_MANIFEST` |
| ROT-02 | 2 `UNTRUSTED_KEY` | SIGNATURE | Sai `key_slot`; khóa đính kèm không khớp digest OTP; ký bằng khóa dev trên máy prod | `E_ROT_UNTRUSTED_KEY` |
| ROT-03 | 3 `SIGNATURE_INVALID` | SIGNATURE | FIT bị sửa; cache chưa flush (MBX-19); copy thiếu byte; `region_len` tính sai nên FIT lệch khỏi `fit_addr` | `E_ROT_SIGNATURE_INVALID`; ghi hash FIT trong log dev |
| ROT-04 | 4 `ROLLBACK` | ROLLBACK | `monotonic_version` thấp hơn counter OTP | `E_ROT_ROLLBACK`; không fallback sang bản cũ |
| ROT-05 | 5 `INVALID_ADDRESS` | RANGE | `load_address` hoặc ADDR1 nằm ngoài window của RoT (SOVRA: 0x10000000, 128 KiB); chồng vùng bị khóa | `E_ROT_ADDRESS` |
| ROT-06 | 6 `INVALID_IMAGE_SIZE` | RANGE | `image_size` vượt `CONFIG_ROT_MAX_IMAGE_LEN` (hiện 64 KiB, chắc chắn xảy ra với FIT) | `E_ROT_IMAGE_SIZE` |
| ROT-07 | 7 `ALIGNMENT` | RANGE | ADDR1 hoặc `load_address` không căn 8 byte | `E_ROT_ALIGN`; lẽ ra U-Boot đã chặn ở FIT-03 |
| ROT-08 | 8 `SIZE_MISMATCH` | RANGE | Chỉ dùng cho STREAM, không áp dụng | `E_ROT_UNEXPECTED` |
| ROT-09 | 9 `INVALID_STATE` | STATE | Sai step: REPORT(3) chưa thành công, đã verify step 4 rồi, hoặc đã ở OS_RUNNING | `E_ROT_STATE` |
| ROT-10 | 10 `WORK_BOUND` | WORK_BOUND | FIT quá lớn so với thời gian xử lý cho phép của RoT | `E_ROT_WORK_BOUND` |
| ROT-11 | 11 `BUSY` | BUSY | RoT bận (ý nghĩa còn mở, OP-11) | Không retry VERIFY tự động; `E_ROT_BUSY` |
| ROT-12 | 12 `UNSUPPORTED_VERSION` | UNSUPPORTED | `PROTO_VER` trong CMD sai | `E_ROT_PROTO` |
| ROT-13 | 13 `UNSUPPORTED_COMMAND` | UNSUPPORTED | Opcode sai | `E_ROT_CMD` |
| ROT-14 | 14 `UNSUPPORTED_ALG` | UNSUPPORTED | Thuật toán chữ ký hoặc digest không hỗ trợ | `E_ROT_ALG` |
| ROT-15 | 16 `LIFECYCLE` | LIFECYCLE | Lifecycle chặn lệnh | `E_ROT_LIFECYCLE` |
| ROT-16 | 17 `INVALID_REQUEST` | REQUEST | Bit reserved trong PARAM hoặc CMD khác 0; ADDR2 khác 0 | `E_ROT_REQUEST`; lỗi code U-Boot |
| ROT-17 | 18 `POLICY_DENIED` | DENIED | `image_type` không khớp step; START=1 sai | `E_ROT_DENIED` |
| ROT-18 | 19 `DMA_FAILURE` | INTERNAL | RoT không đọc được DDR (địa chỉ ngoài bus RoT) | `E_ROT_DMA` |
| ROT-19 | 20 `INTERNAL` | INTERNAL | Lỗi nội bộ RoT | `E_ROT_INTERNAL` |
| ROT-20 | 21 `HASH_ERROR` | INTERNAL | Engine hash lỗi | `E_ROT_HASH` |
| ROT-21 | 22 `CORE_START_FAILED` | CORE_START | Không thể xảy ra với START=0 | `E_ROT_UNEXPECTED` |

### 3.10 GATE: Security Gate và tính toàn vẹn sau verify

| Mã | Lỗi | Điểm phát hiện | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|
| GATE-01 | `load_address` đã ký khác `fit_addr` mà `bootm` dùng, nên RoT xác thực vùng khác vùng được boot | Trước VERIFY: so header với `fit_addr` | STOP-SEC | SR-SEC-002, DD-SEC-004 | Thiếu: `boot_fit_csu` boot `${fit_addr_r}` mà không đọc header |
| GATE-02 | FIT bị ghi giữa lúc VERIFY PASS và lúc `bootm` copy xong (policy KERNEL không khóa vùng) | Thiết kế: không lệnh nào ghi vùng FIT giữa hai bước; tùy chọn hash lại trước `bootm` | STOP-SEC | DD-SEC-008, 009 | Thiếu |
| GATE-03 | Verdict của giao dịch hoặc lần boot trước bị dùng lại; `csu verify` chạy thủ công trước, rồi `bootm` sau | Gate chỉ nhận verdict từ chính luồng secure boot, ngay trước `bootm` | STOP-SEC | DD-SEC-009 | Thiếu |
| GATE-04 | REPORT thất bại nhưng VERIFY vẫn PASS và boot tiếp | Gate yêu cầu cả hai PASS | STOP-SEC | SR-SEC-008, DD-SEC-009 | Thiếu (G1) |
| GATE-05 | Secure path lỗi nhưng script rơi sang `booti` raw hoặc `boot_jtag` | Policy | STOP-SEC | SR-SEC-007 | Thiếu |
| GATE-06 | Kết quả PASS đến từ RoT-FW dev (bỏ qua chữ ký) | GET_BOOT_STATE lifecycle; `CONFIG_ROT_DEV_ENFORCE_AUTH` trên KV260 | Production STOP-SEC; dev đánh dấu "không phải bằng chứng" | DD-SEC-010 | Một phần |

### 3.11 HND: bàn giao cho Linux

| Mã | Lỗi | Điểm phát hiện | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|---|
| HND-01 | `bootm go` hoặc `booti` trả về | Script | STOP `E_HANDOFF_RETURNED` | SR-BOOT-007 | Có |
| HND-02 | `a0` khác boot hart, hoặc `a1` không trỏ FDT cuối | `boot_jump_linux` | Kiểm trong test; không có phát hiện runtime | SR-BOOT-007 | Chưa chứng minh |
| HND-03 | Linux không gửi REPORT(4), hệ thống không vào OS_RUNNING; RoT watchdog có thể reset | Ngoài U-Boot; U-Boot thấy ở lần boot sau (bộ đếm boot) | RECOVERY khi vượt ngưỡng bộ đếm | HDSD OP-02 | Thiếu |

### 3.12 UPD: cập nhật firmware (profile phát triển)

| Mã | Lỗi | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|
| UPD-01 | Không có quyền cập nhật trong profile hiện tại | STOP lệnh | SR-ENV-006, DD-ENV-005 | Thiếu |
| UPD-02 | Sai loại image, hash, hoặc kích thước | STOP | SR-ENV-006 | Thiếu |
| UPD-03 | Offset không căn 4 KiB hoặc vùng ghi đè Environment (`0x700000`) hay vùng boot-critical | STOP (KV260 có token) | SR-ENV-006 | Một phần (KV260) |
| UPD-04 | Erase hoặc write lỗi | STOP; giữ slot đang chạy | DD-ENV-005 | Một phần |
| UPD-05 | Readback hoặc hash sau ghi không khớp | STOP; không kích hoạt slot mới | DD-ENV-005 | Thiếu |
| UPD-06 | Mất nguồn giữa chừng | Lần boot sau vẫn dùng slot cũ | SR-ENV-006 | Thiếu |
| UPD-07 | Bản mới có `monotonic_version` thấp hơn counter của RoT | Từ chối trước khi ghi (tránh làm hỏng slot) | SR-ENV-006 | Thiếu |

### 3.13 REC: Error Handler, log, recovery

| Mã | Lỗi | Xử lý | Trace | Hiện trạng |
|---|---|---|---|---|
| REC-01 | `boot_errmsg` rỗng khi gọi `boot_fail` | Mọi nhánh phải gán token; nếu rỗng, in `E_UNKNOWN` kèm bước cuối | SR-ERR-003 | Thiếu |
| REC-02 | Không có kênh log (UART hỏng) | Bản ghi lưu qua reset | A8 | Thiếu |
| REC-03 | Reset lặp: panic, RoT watchdog, Linux không lên | Bộ đếm boot (`bootcount`), vượt ngưỡng thì vào RECOVERY | A9 | Thiếu |
| REC-04 | Recovery target lỗi hoặc không tồn tại | PANIC; không boot image chưa xác thực | DD-ERR-005 | Thiếu |
| REC-05 | Production rơi về prompt sau lỗi | Production: RECOVERY hoặc reset; prompt chỉ có ở dev | A7 | Thiếu |

## 4. Khoảng trống của driver `viettel-csu` so với spec

Driver nằm ở `rot_working/rot_driver_u-boot/u-boot`, branch `csu_mbox_driver`, chưa commit.

| # | Khoảng trống | Vị trí | Yêu cầu bị vi phạm | Đề xuất sửa |
|---|---|---|---|---|
| G1 | REPORT tự động lỗi chỉ `log_warning`; VERIFY và `bootm` vẫn chạy | `csu_auto_report` | SR-SEC-008, DD-SEC-009 | Lưu kết quả report; `viettel_csu_cmd` trả lỗi cho mọi lệnh sau nếu report chưa PASS (trừ GET_*); hoặc gate kiểm trước `bootm` |
| G2 | `WR_REJECT` chỉ cảnh báo | `csu_exchange` sau ACK | SR-SEC-005 | Coi là lỗi, trả `CSU_CAT_REQUEST` hoặc `-EIO` |
| G3 | Không kiểm `RSP_LEN` theo opcode | `csu_exchange` bước 5 | SR-SEC-005 | Thêm `expect_words` theo opcode: 1 cho VERIFY và REPORT, 5 cho GET_* |
| G4 | `csu verify` không tiền kiểm: magic, độ dài vùng header, căn 8 byte, `load_address == fit_addr`, range | `cmd/viettel_csu.c` verify; script `boot_fit_csu` | SR-SEC-006, DD-SEC-001, GATE-01 | Thêm `viettel_csu_verify_fit(addr1, fit_addr)` kiểm header trước khi gửi; script gọi bản này |
| G5 | Script không gọi GET_VERSION, GET_BOOT_STATE trước VERIFY | `boot_fit_csu` | DD-SEC-011 | Thêm bước kiểm PROTO, capability, state, `next_step` (ROT-V1 đến V4) |
| G6 | Ctrl-C được phép khi chờ verify | `poll_status(ctrlc_ok=true)` | SR-HW-001 (production) | Tắt theo Kconfig production |
| G7 | Lỗi chỉ in câu chung "CSU refused the FIT"; không đặt `boot_errmsg` hay token theo INFO | `boot_fit_csu`, `csu_result` | SR-ERR-003 | Lệnh `csu` đặt `csu_err_cat`, `csu_info` và `boot_errmsg=E_ROT_<INFO>` |
| G8 | Lỗi `bootm` sau verify không phân biệt nguyên nhân | `boot_fit_csu` | SR-ERR-002 | Chấp nhận (thông điệp U-Boot đã in), nhưng đặt token `E_BOOTM_FAILED` |
| G9 | Cách đẩy cache bằng đọc 8 KiB chỉ đúng với D$ 4 KiB direct-mapped của KV260 | `viettel_csu_dcache_evict` | DD-SEC-008 | SOVRA cần flush thật hoặc bằng chứng coherent |
| G10 | Hết source thì script trả false; không có RECOVERY | `boot_qspi_csu` | SR-ERR-006 | Theo POL-06 |

## 5. Bảng quyết định đề xuất (bổ sung cho DD-ERR-004)

| Nhóm lỗi | Retry | Fallback sang source khác | Kết thúc |
|---|---|---|---|
| HO, trap, khởi tạo bắt buộc | Không | Không | PANIC, bộ đếm boot |
| INI không bắt buộc (MAC, UART ở production) | Không | Không cần | DEGRADE |
| ENV hỏng | Không | Không cần | DEFAULT; không tự lưu |
| ENV giá trị policy lạ | Không | Không | STOP, hoặc DEFAULT cho biến đó |
| SRC, media | RETRY(1) đọc lại | Có, theo allowlist | STOP rồi RECOVERY khi hết source |
| RAW, FIT: định dạng hoặc range | Không | Có, nếu source kế tiếp cũng là FIT đã ký | STOP |
| MBX trước CMD (BUSY, sync) | RETRY(n), n TBD | Không | STOP-SEC |
| MBX sau CMD (timeout, response sai) | Không | Không | STOP-SEC |
| ROT REPORT `INTERNAL` | RETRY(1 hoặc 2) cùng step | Không | STOP-SEC |
| ROT VERIFY (mọi INFO khác 0) | Chỉ khi policy sản phẩm cho: nạp lại cùng image từ nguồn rồi gửi lại VERIFY_IMAGE (RoT cho phép vì boot state không đổi và vùng đã mở khóa) | Không chuyển sang image dự phòng (theo tài liệu RoT) | STOP-SEC |
| GATE | Không | Không | STOP-SEC |
| HND trả về | Không | Không | STOP |
| Hết source | — | — | RECOVERY; nếu không có recovery thì PANIC |

Production: mọi STOP và STOP-SEC kết thúc bằng RECOVERY hoặc reset có bộ đếm, không mở prompt. Dev: được giữ prompt.

## 6. Việc cần chốt trước khi implement

1. Bộ mã lỗi và token (mục 2.2, 3): đặt trong `include/viettel_boot_err.h`, dùng chung cho script và C.
2. Giá trị timeout:
   - lệnh mailbox;
   - verify, phụ thuộc kích thước FIT và tốc độ hash của RoT;
   - abort;
   - số lần retry.
3. Recovery target, cơ chế bộ đếm boot, vị trí lưu bản ghi lỗi qua reset.
4. Production có được vào prompt sau lỗi hay không (A7).
5. Lỗi bảo mật ở một source có cho thử source khác đã ký hay không (A12).
6. Phía RoT: `MAX_IMAGE_LEN` và window cho FIT; FIT_META ở step 3; ý nghĩa INFO `BUSY`; race giữa abort và response.
7. Sửa G1 đến G5 trong driver `viettel-csu` trước khi chạy trên board.
