# Danh sách lỗi U-Boot SOVRA

## Phạm vi và cách đọc

62 mã `UBxx` là **tình huống lỗi cần xử lý hoặc kiểm thử**, không mặc nhiên là token lỗi U-Boot đã in. `BASELINE` chỉ đường raw QSPI/Environment đang có; `TARGET` là chức năng chưa đủ code, hợp đồng hoặc bằng chứng; `BOUNDARY` thuộc stage trước U-Boot hoặc sau Linux handoff. Một mục có thể thuộc nhiều phạm vi. Với phần chưa chốt, test giữ `BLOCKED/NOT RUN`, không ghi PASS.

Mỗi dòng tập trung vào điều kiện lỗi, dấu hiệu quan sát và hành động bắt buộc. Khi viết SR/DD/test mới chốt token, timeout, retry, fallback và bằng chứng. Treo, reset hoặc boot loop có thể là triệu chứng của cùng một lỗi gốc; không cộng dồn chúng thành coverage độc lập.

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB01. Treo sớm** | Trước boot policy, U-Boot gọi `hang()` do lỗi DTB/DDR/relocation, hoặc trap rồi `panic()`; có thể chưa có console. | Kiểm `a0/a1` sớm, giữ cause qua reset và giới hạn vòng reset bằng watchdog/bootcount. Chi tiết: UB26–UB31. | BASELINE/BOUNDARY |
| **UB02. Đọc PS QSPI thất bại** | `cp.b` đọc qua aperture `0xC0000000`; sai linear mode hoặc địa chỉ có thể trả dữ liệu rác/trap, không có mã lỗi driver. | Kiểm biên nguồn, kết quả đọc và header trước copy/handoff; ghi source/offset. Fallback chỉ theo allowlist. Xem UB32–UB33. | BASELINE |
| **UB03. Raw Image/DTB/initramfs hỏng** | DTB hoặc Image sai magic, thiếu `linux,initrd-start/end`, size bằng 0/tràn hoặc `boot_errmsg` rỗng. | Dừng trước `booti`; kiểm size và thứ tự địa chỉ initrd, ghi token cho từng nhánh lỗi. FIT sản phẩm thuộc UB38–UB42. | BASELINE |
| **UB04. `VERIFY_IMAGE` bị từ chối** | RoT trả lỗi, `ERR_CAT/INFO` khác 0 hoặc quá hạn; nguyên nhân chi tiết ở UB45–UB50. | Không gọi `bootm`; ghi opcode, mã lỗi, source/slot. Chỉ retry lỗi tạm thời theo policy; signature/rollback phải fail-closed. | TARGET |
| **UB05. Environment không hợp lệ** | Một/cả hai bản sai CRC, hoặc biến policy/địa chỉ ngoài miền cho phép; U-Boot có thể dùng bản dự phòng/default. | Ghi bản được chọn và cảnh báo; không tự `saveenv`. Kiểm giá trị trước khi dùng. Lỗi lưu ở UB21, sửa policy trái quyền ở UB52. | BASELINE/TARGET |
| **UB06. Prompt mở ở production** | `bootdelay=1` hoặc `boot_fail` đưa người dùng vào prompt, nơi có thể chạy raw `booti` hay sửa Environment. | Khóa autoboot/debug trong production; sau lỗi chỉ vào recovery/reset được duyệt, không trả prompt. | BASELINE/TARGET |
| **UB07. Watchdog quá hạn hoặc vắng mặt** | U-Boot treo khi board không có watchdog; RoT boot-progress watchdog có thể hết hạn khi chờ verify hoặc REPORT. | Chốt deadline từng stage; bật/feed watchdog phần cứng nếu có, không đứng ở prompt production. | BASELINE/TARGET |
| **UB08. Vùng nạp chồng nhau** | Raw script chưa kiểm range; Kernel quá 16 MiB có thể đè FDT `0x82000000`, còn `booti` có thể dời Image vào vùng U-Boot. | Trước copy/handoff, kiểm `[start, end)` không tràn, không ngoài DDR, không chồng code/stack/heap hoặc vùng đích khác. | BASELINE/TARGET |
| **UB09. Reset lặp hoặc chọn sai slot** | Baseline chưa có bootcount/A-B; trap, watchdog hoặc Linux không lên có thể gây boot loop. | Giới hạn số lần thử và chuyển recovery. Nếu có A/B, chỉ chọn slot hợp lệ đã xác thực; xác nhận boot-success sau Linux. | TARGET |
| **UB10. UART/baud sai** | Clock/baud DTS sai; `sifive_serial_setbrg` có thể nuốt lỗi lấy clock, làm mất log dù boot vẫn chạy. | Trả lỗi cấu hình thật và giữ nguyên nhân qua reset bằng kênh không phụ thuộc UART. | BASELINE |
| **UB11. Cache/MMU sai lúc handoff** | U-Boot nhảy vào kernel khi cache hoặc MMU chưa ở trạng thái ABI yêu cầu; kernel có thể lỗi trước khi in log. | Kiểm và chuyển trạng thái CPU ngay trước handoff; lỗi thì dừng. `a0/a1` xét ở UB44, dữ liệu RoT đọc ở UB51. | BASELINE/TARGET |
| **UB12. Giao thức RoT không tương thích** | `GET_VERSION` trả `PROTO_VER` khác 1 hoặc thiếu capability `VERIFY_IMAGE`. | Dừng trước VERIFY và ghi version/capability. Rollback ở UB47; Kernel–DTB không khớp ở UB43. | TARGET |
| **UB13. Boot từ nguồn không tin cậy** | Prompt/Environment cho chạy raw `booti`, JTAG hoặc network khi secure path thất bại. | Chỉ dùng nguồn trong allowlist, khóa biến policy và không fallback sang đường raw/debug ở production. | BASELINE/TARGET |
| **UB14. Thành phần FIT ngoài phạm vi xác thực** | Manifest hoặc policy không phủ đúng FIT/configuration được handoff. `VERIFY_IMAGE` có thể hash **toàn file FIT** như payload; `FIT_META` là cơ chế khác và hiện chưa hỗ trợ. | Đối chiếu phạm vi byte đã ký với đúng buffer, configuration và thành phần bắt buộc; thiếu phần nào thì dừng. Giới hạn RoT hiện tại xem UB20. | TARGET |
| **UB15. Giao dịch mailbox lỗi** | `BUSY` quá hạn, thiếu `RSP_READY`, `RSP_LEN` sai, `WR_REJECT=1` hoặc response sai giao dịch. Driver luồng này chưa có trong baseline. | Chốt timeout/ABORT/ACK; kiểm STATUS và độ dài theo opcode, ACK cả response lỗi, không cấp quyền boot. Xem UB48–UB50. | TARGET |
| **UB16. REPORT hoặc boot state sai** | Báo sai/trùng step, RoT không ở state cho phép hoặc REPORT thất bại; step phụ thuộc profile. | Lấy step từ profile đã duyệt, gửi REPORT đúng thứ tự và dừng secure boot nếu response lỗi. | TARGET |
| **UB17. Buffer thay đổi sau VERIFY PASS** | Manifest trỏ vùng khác vùng `bootm` dùng, hoặc FIT bị ghi lại sau xác thực; `KERNEL` hiện dùng `ROT_LOCK_NONE`. | Ràng buộc địa chỉ/size và chống TOCTOU bằng khóa hoặc cơ chế được chứng minh tương đương; không coi quy ước “không ghi nữa” là khóa phần cứng. | TARGET |
| **UB18. Ghi vào vùng RoT khóa** | Memguard có thể gây store/access fault; chính sách khóa khác nhau giữa OpenSBI, U-Boot và KERNEL. | Lập map vùng khóa theo image type, mode và boot step; tránh chồng vùng và ghi cause/TVAL nếu trap còn quan sát được. | TARGET |
| **UB19. PASS từ RoT-FW development** | RoT DEV có thể báo lỗi chữ ký/key/version nhưng vẫn cho chạy, nên PASS không chứng minh xác thực bảo mật. | Production kiểm lifecycle và từ chối DEV/TEST; kết quả DEV phải ghi rõ không phải bằng chứng bảo mật. | TARGET/BOUNDARY |
| **UB20. Giới hạn RoT-FW** | RoT hiện giới hạn image 64 KiB, execution window 128 KiB tại `0x10000000`; `FIT_META` bị từ chối và `WORK_BOUND` chưa có số đo. | Chốt giới hạn theo image type, vùng đọc/execute và worst-case verify time trước khi thử FIT sản phẩm. | TARGET |
| **UB21. `saveenv` thất bại** | Erase/write/readback lỗi, geometry sector sai hoặc mất nguồn giữa cập nhật hai bản Environment. | Trả lỗi, ghi bản còn hợp lệ; chỉ kết luận bản cũ sống sót sau các nhánh đã thử trên đúng chip NOR. | BASELINE |
| **UB22. Chuẩn bị Linux handoff lỗi** | FDT fixup, `/reserved-memory`, bootargs, giải nén hoặc `CONFIG_SYS_BOOTM_LEN` lỗi; `bootm/booti` có thể trả về. | Dừng và ghi token theo bước; không handoff khi FDT/reservation bắt buộc sai. Chi tiết FDT/ABI ở UB43–UB44. | BASELINE/TARGET |
| **UB23. Dung lượng DDR không khớp** | Device Tree khai 2 GiB tại `0x80000000` nhưng dữ liệu thiết kế khác ghi 256 MiB; vùng nạp có thể vượt RAM thật. | Chốt dung lượng board và kiểm mỗi vùng theo RAM khả dụng lúc chạy (`gd->ram_size`), không chỉ theo DTB. | BASELINE/TARGET |
| **UB24. Ctrl-C ngắt verify** | Nếu mailbox cho phép Ctrl-C khi chờ response, giao dịch có thể dở dang; baseline chưa có driver để khẳng định hành vi. | Chốt quyền ngắt theo profile; nếu hủy, hoàn tất ABORT/ACK và không handoff khi chưa có verdict PASS. | TARGET |

## Lỗi bổ sung theo từng giai đoạn boot

UB25–UB62 cụ thể hóa các lỗi theo giai đoạn. Khi chuyển thành test, liên kết về SR/DD và lấy bằng chứng từ stage quan sát được lỗi.

### 1. Trước và trong khi khởi tạo U-Boot

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB25. Stage trước không nạp được U-Boot** | FSBL/OpenSBI không tìm thấy payload, checksum/size sai, nạp ngoài RAM hoặc không nhảy vào entry; U-Boot không có cơ hội in log. | Stage trước ghi nguyên nhân và chặn handoff; không gán đây là lỗi do U-Boot tự phát hiện. | BOUNDARY |
| **UB26. ABI entry sai** | Hart ID `a0`, con trỏ control DTB `a1`, entry address hoặc ABI privilege không đúng; U-Boot có thể trap trước console. | Chốt hợp đồng FSBL/OpenSBI→U-Boot, kiểm giá trị đầu vào sớm; phép thử cần stage trước hoặc harness. | BASELINE/BOUNDARY |
| **UB27. Quyền truy cập hoặc interrupt sai** | PMP/CSR chặn DDR, QSPI hoặc mailbox; interrupt chưa cấu hình, trap vector sai, CPU vào privilege mode ngoài hợp đồng. | Ghi cause, EPC và TVAL nếu trap handler còn hoạt động; dừng boot và không suy luận thành “image hỏng”. | BASELINE/TARGET |
| **UB28. Control DTB sai cấu trúc** | FDT header hỏng, thiếu `/memory`, `/chosen`, CPU node, clock hoặc device node; driver probe dùng sai `reg`/IRQ. | Kiểm DTB trước khi dùng, ghi node/property lỗi; không tiếp tục bằng địa chỉ mặc định chưa được phê duyệt. | BASELINE |
| **UB29. Clock, reset hoặc pinmux sai** | Controller UART/QSPI/SPI NOR/eMMC không nhận clock, còn reset, hoặc chân bị mux sai; probe timeout hoặc dữ liệu đọc sai. | Phân biệt lỗi clock/reset/pinmux với lỗi image; dừng hoặc thử nguồn khác theo policy. | BASELINE/TARGET |
| **UB30. DDR lỗi vật lý** | Training thất bại, dung lượng khả dụng thấp hơn khai báo, bit lỗi/ECC hoặc vùng RAM bị hỏng; copy hoặc verify tạo kết quả không ổn định. | Dùng thông tin RAM thực tế và kiểm vùng nạp; thu lỗi DDR/ECC từ stage sở hữu, tránh kết luận ngay là FIT sai chữ ký. | TARGET/BOUNDARY |
| **UB31. Relocation, stack hoặc heap lỗi** | U-Boot tự ghi đè vùng code/stack, cấp phát không đủ cho FIT/FDT/driver, hoặc relocation vào vùng reserved. Đây là chi tiết của UB01/UB08. | Kiểm layout các vùng trước khi cấp phát/copy; ghi điểm lỗi sớm nhất còn quan sát được, không thử boot tiếp sau lỗi bộ nhớ. | BASELINE/TARGET |

### 2. Nguồn boot, thiết bị lưu trữ và tải qua mạng

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB32. Layout QSPI không khớp release** | Offset DTB/kernel/initramfs/FIT khác nội dung flash; image đúng nhưng đọc nhầm partition hoặc bản build cũ. | Xác nhận layout, size và hash của release trước boot; ghi source, offset và artifact lỗi. | BASELINE/TARGET |
| **UB33. Kích thước copy từ QSPI không hợp lệ** | Header cho size bằng 0, quá aperture, tràn `start + size`, hoặc `cp.b` cắt image; hiện `boot_qspi` lấy kernel size từ Image rồi copy. | Kiểm giới hạn và cộng tràn trước copy; kiểm kết quả lệnh và nội dung sau copy, không chỉ kiểm magic. | BASELINE |
| **UB34. eMMC không khởi tạo được** | Controller/clock/pinmux/voltage không đúng, không có thẻ, reset/tuning/CRC thất bại; U-Boot không có block device. | Báo lỗi thiết bị riêng với lỗi image; chỉ fallback theo policy. Hiện `CONFIG_MMC` tắt. | TARGET |
| **UB35. eMMC đọc sai vùng boot** | Chọn nhầm hardware partition, partition table hỏng, block offset ngoài vùng, filesystem không mount hoặc file thiếu/cụt. | Ghi partition, LBA/file và lỗi I/O; từ chối image không đủ dữ liệu. | TARGET |
| **UB36. Ethernet không hoạt động** | MAC/PHY chưa probe, link down, sai clock/reset, sai MAC address, không có DHCP/static IP hợp lệ. | Chẩn đoán ở tầng driver/link/IP; không coi đây là lỗi FIT hoặc nguồn QSPI. Hiện `CONFIG_NET` tắt. | TARGET |
| **UB37. TFTP tải lỗi** | Server/file không tồn tại, timeout, gói trùng/mất, transfer chưa đủ, `filesize` bằng 0/vượt RAM; file từ mạng bị thay đổi. | Chỉ cho đường debug được cấp quyền; kiểm kích thước, vùng đích và integrity trước sử dụng; không tự fallback sang TFTP khi secure boot lỗi. | TARGET |

### 3. Artifact, FIT và chuyển giao Linux

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB38. FIT sai cấu trúc** | FDT header/totalsize FIT sai, thiếu `/images` hoặc `/configurations`, node bắt buộc thiếu hoặc chuỗi thuộc tính không hợp lệ. | Parser trả lỗi cụ thể; dừng trước khi sử dụng bất kỳ subimage nào. | TARGET |
| **UB39. Chọn sai FIT configuration** | Default configuration trỏ sai board, thiếu kernel/FDT/initramfs hoặc tên subimage không tồn tại; image được ký nhưng cấu hình không đúng target. | Ràng buộc board ID, compatible, configuration và các thành phần bắt buộc; sai thì dừng. | TARGET |
| **UB40. FIT external data sai vùng** | `data-offset`, `data-position` hoặc size trỏ ngoài file, chồng manifest/buffer hay vượt vùng DDR được phép. | Kiểm cộng tràn, file bounds và RAM bounds trước hash/copy; không đọc theo offset chưa kiểm. | TARGET |
| **UB41. Lỗi giải nén hoặc nạp subimage** | Thuật toán nén không hỗ trợ, dữ liệu nén hỏng, kích thước giải nén vượt vùng đích, địa chỉ load/entry sai. | Không handoff; ghi component và phép toán lỗi. Kiểm vùng đích sau khi giải nén, không dựa chỉ vào kích thước file FIT. | TARGET |
| **UB42. Chính sách chữ ký FIT không đạt** | Thiếu `required` key/configuration, khóa không khớp, thuật toán không hỗ trợ, chữ ký thiếu/sai hoặc chỉ một subimage được xác thực. | Chốt trust anchor và phạm vi ký; dừng khi thành phần bắt buộc không được xác thực. `CONFIG_FIT_SIGNATURE=y` riêng nó chưa chứng minh policy sản phẩm. | TARGET |
| **UB43. FDT runtime sai với Linux** | Kernel/FDT không cùng release, `compatible` sai, `/memory` hoặc `/reserved-memory` sai, initrd range hoặc bootargs sai. Đây là nhánh cụ thể của UB22/UB23. | Kiểm DTB được chọn và fixup trước handoff; không nhảy kernel nếu thiếu memory reservation bắt buộc. | BASELINE/TARGET |
| **UB44. Handoff RISC-V sai** | `a0/a1`, hart ID hoặc địa chỉ entry không đúng; `booti`/`bootm` trả về hoặc kernel không bắt đầu. | Ghi giá trị trước khi nhảy; nếu lệnh trả về thì coi là FAIL, không rơi vào prompt production. Cần log/heartbeat Linux để chứng minh handoff; cache/MMU xét ở UB11. | BASELINE/TARGET |

### 4. Xác thực RoT và mailbox

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB45. Manifest RoT sai định dạng** | Magic/version/header length/CRC/alignment hoặc trường bắt buộc sai; `load_address`/size không hợp lệ. | Ghi trường hoặc lớp lỗi; không quy thành lỗi chữ ký chung. | TARGET |
| **UB46. Key và provisioning không khớp** | Key slot chưa provision, key bị thu hồi, thuật toán/chính sách key sai, lifecycle không cho phép khóa development. | Phân biệt lỗi provisioning với dữ liệu image; production chỉ dùng trust anchor và lifecycle đã duyệt. | TARGET |
| **UB47. Anti-rollback không nhất quán** | Manifest thấp hơn monotonic counter, counter chưa provision, counter bị cập nhật không đồng bộ hoặc chọn nhầm slot/version. | Không boot bản cũ; ghi version image và ngưỡng được phép theo dữ liệu không nhạy cảm; chỉ cập nhật counter tại mốc release đã phê duyệt. | TARGET |
| **UB48. Response mailbox cũ hoặc sai giao dịch** | Response sau reset/timeout được nhận nhầm cho request mới, thứ tự ACK sai, opcode hoặc sequence không khớp (nếu ABI cung cấp). | Làm sạch trạng thái kênh và ràng buộc response với request hiện hành; verdict cũ không cấp quyền boot mới. | TARGET |
| **UB49. RoT reset hoặc mất trạng thái giữa boot** | RoT reset sau REPORT/VERIFY; `GET_BOOT_STATE` thay đổi, capability không còn hoặc khóa vùng mất trạng thái. | Dừng secure boot, tái lập toàn bộ phiên theo policy; không dùng verdict PASS của phiên cũ. | TARGET |
| **UB50. Verify vượt deadline** | Thời gian hash FIT lớn vượt timeout mailbox, `WORK_BOUND` của RoT hoặc watchdog boot-progress; kết quả đến sau khi requester đã timeout. | Chốt worst-case theo kích thước và xung clock; xử lý abort/ACK; response muộn không biến timeout thành PASS. | TARGET |
| **UB51. Dữ liệu RoT đọc không coherent** | Cache hoặc DMA khiến RoT hash byte khác byte U-Boot sẽ boot, dù địa chỉ buffer không đổi. | Chứng minh flush/coherency trên board và thử sửa dữ liệu sát lúc verify. Đọc thêm 8 KiB để “evict” không đủ chứng minh; ghi sau PASS thuộc UB17. | TARGET |

### 5. Environment, cập nhật firmware, boot policy và recovery

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB52. Biến boot policy bị sửa trái quyền** | `bootcmd`, `boot_targets`, địa chỉ nạp hoặc khóa debug bị sửa qua `setenv/saveenv` hay flash trực tiếp; CRC vẫn hợp lệ. | Kiểm quyền/chữ ký hoặc đưa policy bất biến vào build/trust anchor; CRC Environment không phải xác thực. | BASELINE/TARGET |
| **UB53. Script boot bỏ qua mã lỗi** | Lệnh `fdt`, `setexpr`, `cp.b`, probe hoặc verify thất bại nhưng câu lệnh kế tiếp vẫn chạy; `boot_errmsg` rỗng hoặc bị ghi đè. | Mỗi nhánh thất bại có token riêng; không gọi `booti/bootm` khi bất kỳ tiền điều kiện nào chưa PASS. | BASELINE/TARGET |
| **UB54. Cập nhật firmware không được phép** | Người dùng hoặc nguồn update không được cấp quyền, image chưa xác thực, target region ngoài allowlist hoặc ghi đè vùng đang chạy. | Từ chối trước erase; ghi operator, target, version và lý do theo chính sách log an toàn. | TARGET |
| **UB55. Erase/write firmware thất bại** | Flash locked, bad block, mất kết nối, verify/readback mismatch hoặc kích thước image vượt partition. Khác với UB21 chỉ áp dụng `saveenv`. | Chỉ công bố update thành công sau readback/hash; không đổi con trỏ boot sang image chưa hoàn chỉnh. | TARGET |
| **UB56. Mất điện giữa cập nhật** | Reset sau erase nhưng trước khi ghi xong image hoặc metadata, cả active và recovery có thể không còn boot được. | Thiết kế cập nhật atomic hoặc A/B với commit marker; test power-cut tại từng mốc ghi. | TARGET |
| **UB57. Metadata slot/bootcount sai** | Slot active trỏ tới bản chưa xác thực, bootcount không bền qua reset, cờ boot-success bị đặt quá sớm hoặc chọn lại slot hỏng vô hạn. | Chỉ chọn slot hợp lệ và đã verify; giới hạn retry và chuyển recovery được phép, có bằng chứng qua nhiều lần reset. | TARGET |
| **UB58. Hết mọi nguồn boot được phép** | Mỗi source bị lỗi khác nhau, nhưng policy chỉ còn nguồn chưa được phép hoặc không còn nguồn. Khác với một lần VERIFY FAIL ở UB04. | Lưu nguyên nhân theo từng source và nguyên nhân tổng hợp `SOURCE_EXHAUSTED`; vào recovery đã duyệt, không boot raw/TFTP mặc định. | TARGET |
| **UB59. Recovery cũng thất bại** | Recovery image thiếu/hỏng, recovery storage không đọc được, kênh tải recovery không được phép hoặc cứ quay lại vòng boot lỗi. | Dừng ở trạng thái an toàn, giữ bằng chứng lỗi qua reset và giới hạn vòng lặp; không tuyên bố recovery PASS khi mới vào menu. | TARGET |
| **UB60. Không lưu được bằng chứng lỗi** | UART mất, log RAM bị xóa khi reset, token không ghi được hoặc nhiều lỗi ghi đè lỗi đầu tiên. | Tách first-failure và subsequent-failure; dùng vùng lưu bền hoặc cơ chế thu log của stage giám sát, kiểm bằng reset có chủ đích. | TARGET |

### 6. Ranh giới sau khi U-Boot handoff

| ID / tình huống | Điều kiện lỗi và dấu hiệu | Hành động bắt buộc | Phạm vi |
|---|---|---|---|
| **UB61. Linux không báo boot thành công** | CPU đã rời U-Boot nhưng kernel treo/panic, không mount rootfs hoặc không gửi boot-success/REPORT trong hạn; U-Boot không trực tiếp thấy nguyên nhân. | Watchdog hoặc stage giám sát ghi timeout; lần boot sau đọc reset reason và bootcount, chọn recovery theo policy. Không tính đây là UT U-Boot thuần. | TARGET/BOUNDARY |
| **UB62. Secondary hart không vào Linux** | Primary hart boot được nhưng secondary hart không được nhả, vào sai entry hoặc firmware handoff không hợp SMP; Linux có thể chạy thiếu CPU. | Kiểm trạng thái hart và log Linux/OpenSBI; U-Boot chỉ chịu trách nhiệm phần handoff do nó cấu hình. | TARGET/BOUNDARY |

## Quy tắc khi chuyển danh sách lỗi thành test

1. `BASELINE`: tạo vector lỗi thật từ raw QSPI, Environment, DDR layout hoặc lệnh boot hiện có; expected phải đối chiếu với source và quan sát được trong log/exit status.
2. `TARGET`: trước khi viết assert cần chốt ICD, timeout, địa chỉ, key policy, source allowlist và recovery; khi thiếu thì giữ `TBD/NOT RUN`, không dùng stub FAIL hoặc phép so hằng số với chính hằng số.
3. `BOUNDARY`: ghi rõ stage tạo lỗi và stage quan sát. CI host, flash readback và U-Boot command return không thay thế bằng chứng Linux boot hoặc RoT verify trên board.
4. Test các cặp dễ nhầm riêng: source read FAIL với image format FAIL; RoT reject với mailbox timeout; một source FAIL với source exhaustion; verify PASS với Linux boot PASS; Environment CRC hợp lệ với policy được xác thực.
