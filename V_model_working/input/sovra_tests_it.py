"""Integration Test scenarios for the SOVRA U-Boot V-model (IT-001..IT-020).

Execution model follows the BBSoC CI/CD platform: IT runs on the host through
`make it` (I1, harness with stubs) or on simulation and FPGA through
`make it-programs` (I2, one C program per test ID). I3 is reserved for a
physical interface that cannot be stubbed. No verdict is recorded here; every
case stays NOT RUN or BLOCKED until a run produces evidence.

Facts quoted below come from the baseline working tree
(board Environment, include/configs header, defconfig, Device Tree, env/sf.c).
Values that the design has not fixed are written TBD_HW or TBD_PRODUCT.
"""

ENVIRONMENTS = [
    ["I1", "Host integration harness",
     "Python hoặc C trên host; stub cho OpenSBI handoff, flash, console; kiểm giao tiếp giữa các khối "
     "logic U-Boot qua biến Environment, chuỗi lệnh và biến trạng thái. Chạy bằng `make it`."],
    ["I2", "Simulation hoặc FPGA theo CI",
     "Chương trình C trong tests/it nạp qua runner của nền tảng, có UART log. Chạy bằng `make it-programs`."],
    ["I3", "Board mục tiêu",
     "Chỉ dùng khi giao tiếp vật lý bắt buộc và không stub được; kết quả ghi tay kèm raw log."],
]

GROUPS = [
    ("Nhóm testcase khởi động và handoff", ["IT-001", "IT-020", "IT-019"]),
    ("Nhóm testcase boot policy và Environment", ["IT-002", "IT-017", "IT-018", "IT-021", "IT-022"]),
    ("Nhóm testcase driver và media", ["IT-003", "IT-004", "IT-005", "IT-006"]),
    ("Nhóm testcase loader và bộ nhớ", ["IT-007", "IT-008", "IT-015"]),
    ("Nhóm testcase Security Gate và CSU", ["IT-009", "IT-010", "IT-011", "IT-012", "IT-013", "IT-014", "IT-016"]),
]

_EVIDENCE_I1 = ("JUnit XML và log harness từ `make it`; hash fixture (DTB mẫu, Image giả, initramfs giả, "
                "bản Environment mẫu); commit U-Boot và trạng thái dirty; nội dung stub được dùng.")
_EVIDENCE_I2 = ("JUnit do runner sinh từ chương trình tests/it tương ứng; UART log thô; id simulation hoặc "
                "FPGA artifact; commit U-Boot, defconfig và hash artifact.")
_CSU_BLOCK = ("RoT và CSU ICD chưa được duyệt: chưa có register map, opcode, định dạng response, timeout "
              "và key policy; không có driver mailbox trong baseline.")

SCENARIOS = {
    "IT-001": {
        "title": "Kiểm tra giao tiếp handoff từ OpenSBI sang U-Boot qua a0, a1 và chế độ S-mode",
        "objective": "Kiểm tra ranh giới AD-001 và AD-009: U-Boot nhận hart ID trong a0 và con trỏ FDT trong a1 "
                     "từ OpenSBI, kiểm tra FDT trước khi dùng và chỉ chuyển sang boot policy khi handoff hợp lệ.",
        "env": "I2",
        "status": "BLOCKED",
        "blocked_by": "Startup path nhận a0 và a1 chưa có source mapping trong baseline (DD-BOOT-001 còn TBD); "
                      "chưa có hook để chương trình test quan sát giá trị handoff trước board init.",
        "precond": "Simulation hoặc FPGA có OpenSBI fw_jump tại 0x80000000 và U-Boot tại 0x80200000 theo đặc tả "
                   "đầu vào; chương trình `tests/it/IT_001.c` được runner nạp cùng FDT mẫu hợp lệ và một FDT mẫu "
                   "có header sai magic; commit U-Boot và hash hai FDT được ghi trước khi chạy.",
        "steps": [
            "Runner reset hệ thống và để OpenSBI bàn giao cho U-Boot với FDT hợp lệ; chương trình test ghi a0 và a1 "
            "tại điểm vào U-Boot qua hook được duyệt.",
            "Đối chiếu a0 với hart ID mà OpenSBI báo trong log và a1 với địa chỉ FDT runtime đã nạp.",
            "Xác nhận U-Boot chạy ở S-mode: đọc trạng thái privilege qua hook hoặc qua dòng log nhận diện của board.",
            "Lặp lại với FDT sai magic: xác nhận U-Boot dừng hoặc báo lỗi trước khi đọc bất kỳ thuộc tính nào "
            "của FDT và không gọi `distro_bootcmd`.",
            "Thu UART log, giá trị a0, a1 và mã trạng thái của mỗi lần chạy.",
        ],
        "expected": "Với FDT hợp lệ: a0 bằng hart ID của OpenSBI, a1 bằng địa chỉ FDT runtime, log nhận diện board "
                    "xuất hiện trước countdown autoboot. Với FDT sai magic: không có dòng countdown và không có lệnh "
                    "`boot_qspi` trong log; chương trình kết thúc với mã lỗi khác 0 ghi rõ nguyên nhân.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-002": {
        "title": "Kiểm tra Boot Policy đọc Environment Manager để chọn nguồn boot trong allowlist",
        "objective": "Kiểm tra giao tiếp AD-003, AD-004 và AD-015: Boot Policy chỉ dùng `bootcmd`, `boot_targets` và "
                     "menu lấy từ Environment đã kiểm tra, và chỉ chọn nguồn thuộc allowlist của baseline.",
        "env": "I1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Harness I1 nạp board Environment từ checkout U-Boot, bản Environment mẫu A hợp lệ và bản mẫu B có "
                   "`bootcmd` trỏ tới nguồn ngoài allowlist; stub `env_sf_load` trả về bản được chọn; stub thực thi "
                   "lệnh ghi lại thứ tự lệnh được gọi; commit U-Boot ghi trước khi chạy.",
        "steps": [
            "Nạp bản mẫu A; chạy `autoboot_command` giả lập với countdown hết hạn và ghi chuỗi lệnh.",
            "Xác nhận chuỗi là `distro_bootcmd`, `bootcmd_qspi`, `boot_qspi` và `boot_targets` chỉ chứa qspi.",
            "Chọn `bootmenu_1` (eMMC): xác nhận lệnh in \"eMMC controller unavailable\" rồi trả false, không gọi loader.",
            "Nạp bản mẫu B với `bootcmd` trỏ tới nguồn ngoài allowlist: xác nhận harness ghi nhận giá trị bị từ chối "
            "và chuỗi lệnh không chứa lệnh ngoài allowlist.",
            "Nạp bản có CRC sai: xác nhận Boot Policy nhận Environment mặc định trong binary, không nhận giá trị hỏng.",
        ],
        "expected": "Chuỗi lệnh với bản A đúng thứ tự `distro_bootcmd`, `bootcmd_qspi`, `boot_qspi`; menu eMMC trả false "
                    "và không có lệnh đọc media; với bản B hoặc CRC sai, `bootcmd` hiệu lực là giá trị mặc định của "
                    "baseline và harness ghi một token từ chối cho giá trị ngoài allowlist.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-003": {
        "title": "Kiểm tra console U-Boot gửi và nhận dữ liệu qua UART driver sifive",
        "objective": "Kiểm tra giao tiếp AD-005 và AD-013: console dùng đúng `uart0` tại 0x10020000 theo "
                     "`stdout-path`, phát log nhận diện board và nhận lệnh trong profile phát triển.",
        "env": "I2",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Simulation hoặc FPGA có UART sifive tại 0x10020000 nối với runner; U-Boot build từ "
                   "`viettel_sovra_rocket_deconfig`; chương trình `tests/it/IT_003.c` đọc và ghi qua runner; "
                   "tốc độ UART theo cấu hình baseline.",
        "steps": [
            "Reset và thu toàn bộ boot log; xác nhận dòng nhận diện board xuất hiện trước countdown.",
            "Gửi phím ngắt countdown trong thời gian `bootdelay` một giây; xác nhận prompt U-Boot xuất hiện.",
            "Gửi lệnh `printenv kernel_addr_r`; xác nhận phản hồi là 0x81000000.",
            "Gửi lệnh không tồn tại; xác nhận thông báo lệnh không hợp lệ và prompt tiếp tục nhận lệnh.",
            "Gửi lệnh `run boot_fail` với `boot_errmsg` đặt sẵn; xác nhận chuỗi \"[VIETTEL SOVRA BOOT] ERROR:\" "
            "kèm đúng token.",
        ],
        "expected": "Log nhận diện board, prompt sau khi ngắt countdown, phản hồi 0x81000000 cho `printenv`, thông báo "
                    "lệnh không hợp lệ không làm mất prompt, và chuỗi lỗi in đúng token; không có byte lỗi khung "
                    "trong log UART.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-004": {
        "title": "Kiểm tra loader đọc artifact từ PS QSPI qua controller và vùng aperture đã cấu hình",
        "objective": "Kiểm tra giao tiếp AD-005 và AD-011: loader đọc DTB, Image và initramfs tại các offset trong "
                     "aperture PS QSPI 0xc0000000 qua controller `spi@ff0f0000`, tách biệt với external SPI NOR.",
        "env": "I2",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Simulation hoặc FPGA có model PS QSPI tại 0xff0f0000 với aperture 0xc0000000 nạp sẵn DTB mẫu "
                   "tại 0xc0500000, Image giả tại 0xc0600000 (magic 0x05435352 tại offset 0x38, image_size tại 0x10) "
                   "và initramfs giả tại 0xc1a00000; hash ba fixture được ghi trước khi chạy.",
        "steps": [
            "Chương trình test gọi `run check_dtb` và ghi mã trả về.",
            "Gọi `run check_kernel`; đọc 4 byte tại 0xc0600038 bằng lệnh đọc bộ nhớ và so với 0x05435352.",
            "Gọi `run get_rootfs_size`; so `rootfs_size` với hiệu `linux,initrd-end` trừ `linux,initrd-start` của DTB mẫu.",
            "Thay Image giả bằng dữ liệu magic sai; gọi lại `run check_kernel` và ghi `boot_errmsg`.",
            "Xác nhận không có truy cập nào tới external SPI tại 0x10030000 trong suốt bài thử (qua log model).",
        ],
        "expected": "Ba lệnh kiểm tra trả 0 với fixture hợp lệ; `rootfs_size` đúng bằng hiệu hai thuộc tính; với magic "
                    "sai `check_kernel` trả false và `boot_errmsg` bằng no_riscv_image_at_0xc0600000; model external "
                    "SPI không ghi nhận giao dịch.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-005": {
        "title": "Kiểm tra loader đọc boot image từ eMMC qua controller driver và partition được cấu hình",
        "objective": "Kiểm tra giao tiếp AD-005 cho nhánh eMMC: Boot Policy gọi driver eMMC, chọn đúng partition và "
                     "đọc artifact; lỗi controller hoặc partition dừng nhánh với mã lỗi.",
        "env": "I2",
        "status": "BLOCKED",
        "blocked_by": "Profile baseline tắt CONFIG_MMC; chưa có controller eMMC trong Device Tree, chưa có driver và "
                      "chưa có layout partition được duyệt (DD-BOOT-004, DD-DRV-003 TARGET_BLOCKED).",
        "precond": "Khi mở khóa: Device Tree có node eMMC được duyệt, defconfig bật MMC, layout partition và artifact "
                   "mẫu trên model eMMC của simulation; chương trình `tests/it/IT_005.c` với lệnh đọc block.",
        "steps": [
            "Reset, xác nhận driver eMMC probe thành công qua log và lệnh liệt kê thiết bị MMC.",
            "Đọc block đầu của partition được duyệt vào DDR; so hash với artifact mẫu.",
            "Gọi nhánh eMMC của Boot Policy; xác nhận chuỗi lệnh đọc đúng partition rồi chuyển sang kiểm tra image.",
            "Cố ý cấu hình partition sai: xác nhận nhánh dừng với mã lỗi và không copy sang vùng Kernel.",
            "Cố ý gây lỗi probe controller (model trả lỗi): xác nhận menu eMMC trả false và Boot Policy giữ console.",
        ],
        "expected": "Probe thành công khi mở khóa; hash block đọc được khớp fixture; partition sai hoặc probe lỗi cho mã "
                    "lỗi riêng và không có `cp.b` tới 0x81000000. Tới khi mở khóa, kết quả giữ BLOCKED.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-006": {
        "title": "Kiểm tra nạp firmware qua network chỉ trong chế độ debug và không thành nguồn boot",
        "objective": "Kiểm tra giao tiếp AD-005 cho nhánh network debug: driver MAC và PHY nạp firmware khi được phép, "
                     "còn `boot_targets` và `distro_bootcmd` không bao giờ chứa nguồn network.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": "Profile baseline tắt CONFIG_NET; chưa có driver MAC, PHY, node Device Tree và chính sách "
                      "quyền debug được duyệt (DD-BOOT-005, DD-DRV-004 TARGET_BLOCKED).",
        "precond": "Phần có thể chạy ngay trên I1: harness đọc board Environment, header include/configs và defconfig. "
                   "Phần còn lại cần profile debug có NET bật, stub TFTP và DHCP trong harness.",
        "steps": [
            "Harness phân tích `BOOT_TARGET_DEVICES` và `boot_targets`; xác nhận không có mục network.",
            "Phân tích ba mục `bootmenu_0`, `bootmenu_1`, `bootmenu_2`; xác nhận không mục nào gọi lệnh tải mạng.",
            "Khi profile debug tồn tại: stub DHCP và TFTP trả image mẫu; gọi lệnh nạp firmware debug và ghi địa chỉ đích.",
            "Stub link down và DHCP timeout: xác nhận lệnh trả lỗi, không có `booti` theo sau.",
            "Xác nhận sau khi nạp xong, Boot Policy vẫn yêu cầu nguồn trong allowlist để boot.",
        ],
        "expected": "Phần I1 với baseline: không có mục network trong `boot_targets` và menu. Phần profile debug: lệnh nạp "
                    "mạng đặt dữ liệu đúng địa chỉ đích, link down hoặc timeout trả mã lỗi, và không có lệnh handoff "
                    "xuất phát từ dữ liệu mạng.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-007": {
        "title": "Kiểm tra Boot Policy gọi Driver Layer và Image Loader để tải artifact raw QSPI",
        "objective": "Kiểm tra giao tiếp AD-002, AD-003 và AD-006: lệnh `boot_qspi` gọi các bước kiểm tra, đọc kích "
                     "thước và copy theo đúng thứ tự, mỗi bước chỉ chạy khi bước trước trả 0.",
        "env": "I1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Harness I1 thực thi chuỗi lệnh `boot_qspi` trên bộ thông dịch lệnh giả lập: stub `fdt`, `itest`, "
                   "`setexpr`, `cp.b` và `booti` ghi lại tham số và trả mã do kịch bản định sẵn; fixture DTB mẫu và "
                   "Image giả đặt tại địa chỉ 0xc0500000 và 0xc0600000 của bộ nhớ giả.",
        "steps": [
            "Chạy kịch bản mọi stub trả 0; ghi chuỗi lệnh.",
            "Xác nhận thứ tự: `check_dtb`, `check_kernel`, `get_rootfs_size`, đọc totalsize, `cp.b` DTB tới 0x82000000, "
            "đọc kernel_size tại 0xc0600010, `cp.b` Kernel tới 0x81000000, `cp.b` initramfs tới 0x84000000, `booti`.",
            "Kịch bản `check_dtb` trả false: xác nhận không có lệnh nào sau nó ngoài `boot_fail`.",
            "Kịch bản `cp.b` Kernel trả false: xác nhận không có `cp.b` initramfs và không có `booti`.",
            "Kịch bản `booti` trả về: xác nhận `boot_errmsg` bằng booti_returned và `boot_fail` được gọi cuối cùng.",
        ],
        "expected": "Chuỗi lệnh khớp thứ tự nêu ở bước 2 với đúng tham số địa chỉ; mỗi kịch bản lỗi dừng ngay sau bước "
                    "lỗi, kết thúc bằng `boot_fail` trả false và không có `booti` nào được gọi với dữ liệu chưa copy đủ.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-008": {
        "title": "Kiểm tra Image Loader cung cấp Kernel, DTB và initramfs đúng vùng DDR cho Linux handoff",
        "objective": "Kiểm tra giao tiếp AD-006, AD-010 và AD-014: ba artifact được đặt tại 0x81000000, 0x82000000 và "
                     "0x84000000 với kích thước lấy từ header và DTB nguồn, không chồng lấn, rồi truyền cho `booti`.",
        "env": "I1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Harness I1 như IT-007 với stub `cp.b` ghi lại nguồn, đích và độ dài; fixture DTB mẫu có totalsize "
                   "4567 byte và `/chosen` ghi initrd-start, initrd-end; Image giả có image_size 15440896 byte tại 0x10.",
        "steps": [
            "Chạy `boot_qspi` với fixture hợp lệ; thu ba bộ tham số `cp.b`.",
            "Xác nhận `cp.b` DTB dùng nguồn 0xc0500000, đích 0x82000000, độ dài 4567.",
            "Xác nhận `cp.b` Kernel dùng nguồn 0xc0600000, đích 0x81000000, độ dài 15440896.",
            "Xác nhận `cp.b` initramfs dùng nguồn 0xc1a00000, đích 0x84000000, độ dài bằng initrd-end trừ initrd-start.",
            "Tính khoảng đích của ba artifact; xác nhận không khoảng nào giao nhau và Kernel kết thúc trước 0x82000000.",
            "Thử Image giả có image_size 17000000 byte: ghi nhận khoảng Kernel vượt 0x82000000; harness báo vi phạm "
            "vì baseline chưa có kiểm tra overlap (DD-BOOT-006 PARTIAL_TBD).",
        ],
        "expected": "Ba bộ tham số `cp.b` đúng như bước 2 đến 4; `booti` nhận 0x81000000, 0x84000000 kèm kích thước "
                    "initramfs và 0x82000000; trường hợp image_size 17000000 byte cho thấy khoảng Kernel đè DTB và harness "
                    "ghi finding, không ghi đạt.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-009": {
        "title": "Kiểm tra giao tiếp giữa Mailbox Client của U-Boot và CSU qua thanh ghi MMIO",
        "objective": "Kiểm tra giao tiếp AD-008 và AD-016: Mailbox Client kiểm tra trạng thái idle, ghi tham số và địa "
                     "chỉ trước, ghi thanh ghi CMD cuối cùng và chỉ đọc response khi CSU báo sẵn sàng.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK,
        "precond": "Khi có ICD: harness I1 có stub thanh ghi mailbox theo register map TBD_HW, ghi lại thứ tự và giá "
                   "trị mọi lần ghi; driver Mailbox Client build cho host; request mẫu theo opcode TBD_PRODUCT.",
        "steps": [
            "Stub trạng thái mailbox idle; gọi hàm gửi request và thu chuỗi ghi thanh ghi.",
            "Xác nhận các thanh ghi tham số và hai nửa địa chỉ 64 bit được ghi trước thanh ghi CMD.",
            "Stub trạng thái BUSY trước khi gửi: xác nhận driver không ghi CMD và trả mã lỗi bận.",
            "Stub response sẵn sàng với độ dài đúng: xác nhận driver đọc đủ trường STATUS, ERROR và dữ liệu.",
            "Stub response với độ dài ngoài giới hạn ICD: xác nhận driver từ chối và không trả verdict hợp lệ.",
        ],
        "expected": "Thứ tự ghi kết thúc bằng CMD; BUSY không sinh lần ghi CMD; response hợp lệ được đọc đủ trường; "
                    "response sai độ dài trả mã lỗi và không có verdict hợp lệ. Giá trị thanh ghi cụ thể giữ TBD_HW.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-010": {
        "title": "Kiểm tra U-Boot gửi lệnh VERIFY_IMAGE tới CSU và xử lý response trước handoff",
        "objective": "Kiểm tra giao tiếp AD-007, AD-008 và AD-016: Security Gate chuẩn bị địa chỉ, kích thước và thuật "
                     "toán của image, gửi VERIFY_IMAGE và chỉ cấp quyền handoff khi response ràng buộc đúng request.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK,
        "precond": "Khi có ICD: harness I1 với stub mailbox như IT-009, FIT mẫu đã ký và manifest 0x40 byte theo "
                   "đặc tả đầu vào; key policy và thuật toán TBD_PRODUCT; U-Boot build profile FIT.",
        "steps": [
            "Nạp FIT mẫu và manifest vào bộ nhớ giả; gọi Security Gate cho image đó.",
            "Xác nhận request chứa địa chỉ bắt đầu, kích thước, thuật toán khớp manifest và một định danh request.",
            "Stub response verdict hợp lệ gắn đúng định danh: xác nhận Security Gate trả quyền handoff.",
            "Stub response verdict FAIL: xác nhận quyền handoff bị từ chối và Error Handler nhận lỗi bảo mật.",
            "Stub response hợp lệ nhưng định danh khác request: xác nhận bị coi là không hợp lệ.",
        ],
        "expected": "Request đúng nội dung image; chỉ response hợp lệ và đúng định danh mới cấp quyền; FAIL hoặc sai "
                    "định danh đều không cấp quyền và sinh lỗi bảo mật. Opcode và định dạng response giữ TBD_HW.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-011": {
        "title": "Kiểm tra U-Boot nhận trạng thái hoàn thành từ CSU bằng polling hoặc interrupt",
        "objective": "Kiểm tra giao tiếp AD-008: Mailbox Client chờ CSU bằng polling có nghỉ hoặc bằng WFI và "
                     "interrupt, chỉ đọc response sau khi cờ RSP_READY được đặt và xóa cờ sau khi đọc.",
        "env": "I2",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK + " Cần model CSU trong simulation phát interrupt theo ICD.",
        "precond": "Khi có ICD và model CSU: simulation có PLIC nối interrupt CSU; chương trình `tests/it/IT_011.c` "
                   "cấu hình chế độ chờ (polling hoặc interrupt) và ghi thời điểm các sự kiện.",
        "steps": [
            "Chế độ polling: gửi request, model CSU đặt RSP_READY sau độ trễ định sẵn; ghi số lần đọc trạng thái.",
            "Xác nhận response chỉ được đọc sau khi RSP_READY bằng 1 và cờ được xóa sau khi đọc.",
            "Chế độ interrupt: gửi request, core vào WFI; xác nhận interrupt đánh thức và handler đọc trạng thái.",
            "Model đặt RSP_READY sẵn từ trước khi gửi request (stale): xác nhận driver xóa cờ cũ trước khi gửi.",
            "Ghi thời gian từ gửi request tới đọc response ở cả hai chế độ.",
        ],
        "expected": "Không có lần đọc response trước RSP_READY; cờ cũ bị xóa trước request mới; interrupt đánh thức core "
                    "khỏi WFI và handler đọc đúng trạng thái. Thời gian chờ chỉ ghi nhận, không so với giới hạn vì "
                    "timeout TBD_PRODUCT.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-012": {
        "title": "Kiểm tra timeout, abort và acknowledgement giữa U-Boot và CSU qua Error Handler",
        "objective": "Kiểm tra giao tiếp AD-008 và AD-012: request không có response trong timeout được abort, lỗi "
                     "timeout chuyển cho Error Handler và handoff bị chặn; response hợp lệ được acknowledgement.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK + " Giá trị timeout chưa được duyệt.",
        "precond": "Khi có ICD: harness I1 với stub mailbox và bộ đếm thời gian giả; timeout đặt theo giá trị "
                   "TBD_PRODUCT trong cấu hình harness.",
        "steps": [
            "Gửi request; stub không bao giờ đặt RSP_READY; tiến thời gian giả vượt timeout.",
            "Xác nhận driver trả mã lỗi timeout, ghi lệnh abort theo ICD và không đọc response.",
            "Xác nhận Error Handler nhận mã lỗi timeout và Boot Policy không gọi handoff.",
            "Gửi request mới sau abort; stub trả response hợp lệ; xác nhận driver ghi acknowledgement sau khi đọc.",
            "Stub trả response đúng lúc chưa quá timeout: xác nhận không có abort nhầm.",
        ],
        "expected": "Quá timeout cho mã lỗi timeout kèm abort và không có handoff; response hợp lệ được acknowledgement "
                    "đúng một lần; response trước timeout không bị abort. Độ dài timeout giữ TBD_PRODUCT.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-013": {
        "title": "Kiểm tra dữ liệu image trong DDR được đồng bộ cache trước khi CSU truy cập",
        "objective": "Kiểm tra giao tiếp AD-008 và AD-010: trước khi gửi VERIFY_IMAGE, U-Boot clean và flush cache "
                     "cho đúng khoảng image để CSU đọc DDR thấy dữ liệu đã ghi.",
        "env": "I2",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK + " Cần model CSU đọc DDR trực tiếp trong simulation.",
        "precond": "Khi có ICD và model CSU: simulation có cache data của core và model CSU đọc DDR không qua cache; "
                   "image mẫu nạp vào 0x81000000 với hash biết trước; chương trình `tests/it/IT_013.c`.",
        "steps": [
            "Ghi image mẫu vào DDR qua core, cố ý để một phần còn trong cache (không flush).",
            "Gọi Security Gate; thu khoảng địa chỉ mà driver thực hiện clean và flush trước khi ghi CMD.",
            "Model CSU đọc khoảng image và tính hash; so với hash biết trước.",
            "Lặp lại với bước flush bị invalidate trong harness: xác nhận hash của model CSU khác hash biết trước.",
            "Xác nhận khoảng flush bao trùm toàn bộ image, kể cả byte cuối không thẳng hàng dòng cache.",
        ],
        "expected": "Với flush đúng, hash model CSU bằng hash biết trước; không flush cho hash khác; khoảng flush "
                    "phủ từ 0x81000000 tới hết image_size. Thuật toán hash giữ TBD_PRODUCT.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-014": {
        "title": "Kiểm tra U-Boot gửi REPORT_STAGE_COMPLETE và RoT cập nhật trạng thái boot stage",
        "objective": "Kiểm tra giao tiếp AD-016: REPORT_STAGE_COMPLETE chỉ được gửi sau khi mọi điều kiện của stage "
                     "U-Boot đạt, RoT ghi nhận stage và response được kiểm tra trước khi tiếp tục.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": _CSU_BLOCK + " Opcode và payload của REPORT_STAGE_COMPLETE là TBD_PRODUCT.",
        "precond": "Khi có ICD: harness I1 với stub mailbox ghi lại request; kịch bản stage đạt và stage chưa đạt "
                   "(verdict image thiếu) do harness đặt.",
        "steps": [
            "Kịch bản stage đạt: gọi điểm kết thúc stage; xác nhận một request REPORT_STAGE_COMPLETE được ghi.",
            "Xác nhận payload mang mã stage U-Boot và trạng thái theo ICD.",
            "Stub response hợp lệ: xác nhận U-Boot tiếp tục bước tiếp theo của profile.",
            "Kịch bản stage chưa đạt: xác nhận không có request REPORT_STAGE_COMPLETE nào được ghi.",
            "Stub response lỗi: xác nhận Error Handler nhận lỗi và Boot Policy dừng theo policy.",
        ],
        "expected": "Đúng một request khi stage đạt, không request khi chưa đạt; response lỗi dừng boot theo policy. "
                    "Giá trị opcode và payload giữ TBD_PRODUCT.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-015": {
        "title": "Kiểm tra Image Loader chuyển file FIT đã ký RoT cho Security Gate",
        "objective": "Kiểm tra giao tiếp AD-006 và AD-007: Image Loader nạp file FIT đã ký RoT tới `fit_addr - region_len`, kiểm range, overlap và load_address bằng fit_addr rồi chuyển ADDR1, fit_addr, image_size cho Security Gate; FIT chỉ được parse cho `bootm` sau PASS.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": "Boot policy baseline gọi `booti` raw; U-Boot chưa có Image Loader cho file FIT đã ký RoT và "
                      "Security Gate (DD-SEC-004, DD-IMG-001, DD-IMG-002 TARGET_BLOCKED).",
        "precond": "Khi có profile secure: FIT mẫu gồm Kernel, DTB, initramfs được ký RoT bằng `tools/make_manifest.py` rồi "
                   "`tools/sign_image.py` (image_type KERNEL, load = entry = fit_addr); bản khóa trong efuse "
                   "(region_len 0x80) và bản đính kèm khóa (0xA0); stub Security Gate ghi lại dữ liệu nhận được.",
        "steps": [
            "Nạp bản region_len 0x80: xác nhận file được copy tới fit_addr - 0x80, ADDR1 căn 8 byte, FIT bắt đầu đúng fit_addr.",
            "Lặp với bản đính kèm khóa: xác nhận region_len tính từ header là 0xA0 và ADDR1 bằng fit_addr - 0xA0.",
            "Xác nhận Security Gate nhận ADDR1, fit_addr và image_size; Image Loader không parse FIT và không gọi `bootm` trước verdict.",
            "Dùng header có load_address khác fit_addr: xác nhận loader trả lỗi, không gửi VERIFY_IMAGE và không có `bootm`.",
            "Dùng image_size làm region_len + image_size tràn số, vượt vùng fit_addr đã duyệt hoặc chồng U-Boot, đích Kernel, FDT, initramfs: xác nhận lỗi range hoặc overlap trước khi copy.",
            "Sau verdict PASS giả lập: gọi parser với configuration mẫu và configuration không tồn tại; xác nhận chỉ configuration hợp lệ được chuyển cho `bootm`.",
        ],
        "expected": "Security Gate nhận đúng ADDR1, fit_addr, image_size cho cả hai region_len; load_address sai, tràn số, "
                    "ngoài vùng hoặc chồng lấn bị chặn trước VERIFY_IMAGE; FIT chỉ được parse sau PASS và configuration "
                    "sai cho lỗi parser.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-016": {
        "title": "Kiểm tra Boot Policy chỉ cho phép Linux handoff khi Security Gate trả verdict hợp lệ",
        "objective": "Kiểm tra giao tiếp AD-007 và AD-012: Boot Policy gọi handoff duy nhất khi Security Gate trả "
                     "verdict hợp lệ; FAIL, timeout hoặc thiếu verdict đi qua Error Handler và không có fallback "
                     "sang image chưa xác thực.",
        "env": "I1",
        "status": "BLOCKED",
        "blocked_by": "Security Gate và profile secure boot chưa có implementation; policy fallback chưa duyệt "
                      "(DD-SEC-009, DD-SEC-010 TARGET_BLOCKED).",
        "precond": "Khi có implementation: harness I1 với stub Security Gate trả verdict theo kịch bản, stub `bootm` "
                   "và `booti` ghi lại lần gọi, policy mẫu yêu cầu xác thực.",
        "steps": [
            "Kịch bản verdict hợp lệ: xác nhận `bootm` được gọi đúng một lần với địa chỉ FIT và configuration.",
            "Kịch bản verdict FAIL: xác nhận không có `bootm`, không có `booti`, Error Handler nhận lỗi bảo mật.",
            "Kịch bản timeout: xác nhận giống FAIL và có mã lỗi timeout.",
            "Kịch bản thiếu verdict (Security Gate không được gọi): xác nhận Boot Policy từ chối handoff.",
            "Xác nhận trong mọi kịch bản lỗi không có lệnh `booti` với Image raw như fallback.",
        ],
        "expected": "Chỉ kịch bản verdict hợp lệ sinh một lần `bootm`; ba kịch bản còn lại không sinh lệnh handoff nào "
                    "và mỗi kịch bản có mã lỗi riêng tại Error Handler.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-017": {
        "title": "Kiểm tra Environment Manager đọc và lưu redundant Environment trên external SPI NOR",
        "objective": "Kiểm tra giao tiếp AD-004: `env_sf_load` chọn bản hợp lệ trong hai bản tại 0x00700000 và "
                     "0x00780000 trên bus 1 CS 0, `env_sf_save` ghi bản đối diện và đọc lại trước khi đổi cờ.",
        "env": "I1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Harness I1 build `env/sf.c` cho host với stub SPI flash 16 MiB mô phỏng sector 0x10000; hai bản "
                   "Environment mẫu ENV_SIZE 0x20000 có CRC đúng, cờ generation khác nhau; defconfig đọc từ checkout.",
        "steps": [
            "Nạp hai bản hợp lệ với bản tại 0x00780000 mới hơn; gọi `env_sf_load`; xác nhận bản mới hơn được chọn.",
            "Làm hỏng CRC bản mới hơn; gọi lại; xác nhận bản tại 0x00700000 được chọn.",
            "Làm hỏng CRC cả hai bản; xác nhận hàm trả lỗi và Environment mặc định trong binary được dùng.",
            "Gọi `env_sf_save` sau khi load bản A: xác nhận stub ghi nhận erase và write tại offset của bản đối diện, "
            "đọc lại khớp dữ liệu, rồi mới cập nhật cờ.",
            "Stub trả lỗi ở bước write: xác nhận hàm trả mã lỗi và cờ của bản cũ không bị thay đổi.",
            "Xác nhận mọi giao dịch stub dùng bus 1 CS 0 và không chạm offset ngoài hai vùng 0x20000 byte.",
        ],
        "expected": "Bản có cờ mới hơn và CRC đúng được chọn; hỏng CRC chuyển sang bản còn lại; hỏng cả hai dùng mặc "
                    "định; save ghi bản đối diện, đọc lại khớp, lỗi write giữ nguyên bản cũ; không giao dịch ngoài "
                    "bus 1 CS 0 và hai offset đã cấu hình.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-018": {
        "title": "Kiểm tra Error Handler trả lỗi cho Boot Policy để dừng, retry hoặc fallback theo policy",
        "objective": "Kiểm tra giao tiếp AD-003, AD-012 và AD-015: lỗi từ loader đi qua `boot_errmsg` và `boot_fail`, "
                     "Boot Policy giữ console và không tự chuyển sang nguồn ngoài allowlist.",
        "env": "I1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Harness I1 như IT-007 với stub lệnh và bộ nhớ giả; `boot_targets` của baseline chỉ có qspi; stub "
                   "console ghi mọi dòng in ra.",
        "steps": [
            "Kịch bản DTB sai: chạy `distro_bootcmd`; thu `boot_errmsg` và dòng console.",
            "Xác nhận `boot_errmsg` bằng no_valid_dtb_at_0xc0500000 và console in dòng bắt đầu bằng "
            "\"[VIETTEL SOVRA BOOT] ERROR:\".",
            "Xác nhận sau `boot_fail`, `distro_bootcmd` không gọi thêm nguồn nào và quyền về console.",
            "Kịch bản initrd thiếu thuộc tính: xác nhận token initrd_size_missing_in_source_dtb.",
            "Kịch bản `booti` trả về: xác nhận token booti_returned và không có lần `booti` thứ hai.",
            "Ghi nhận rằng baseline không có retry; harness kiểm số lần gọi `boot_qspi` bằng 1 cho mỗi kịch bản.",
        ],
        "expected": "Mỗi kịch bản cho đúng token lỗi của nó, đúng một lần `boot_qspi`, một dòng ERROR trên console và "
                    "kết thúc bằng false; không có lệnh nào gọi nguồn ngoài qspi.",
        "evidence": _EVIDENCE_I1,
        "automation": "make it",
    },
    "IT-019": {
        "title": "Kiểm tra bàn giao Kernel, initramfs và FDT từ U-Boot sang Linux qua lệnh booti",
        "objective": "Kiểm tra giao tiếp AD-014: `booti` nhận Kernel tại 0x81000000, initramfs tại 0x84000000 kèm kích "
                     "thước và FDT tại 0x82000000, cập nhật thuộc tính initrd trong FDT cuối rồi nhảy với a0 là hart ID "
                     "và a1 là FDT.",
        "env": "I2",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Simulation hoặc FPGA với fixture như IT-004; kernel mẫu là chương trình nhỏ có header Image hợp lệ, "
                   "khi được nhảy tới sẽ in a0, a1 và hai thuộc tính initrd đọc từ FDT tại a1 ra UART rồi dừng.",
        "steps": [
            "Chạy `run boot_qspi`; thu UART log tới khi chương trình kernel mẫu in xong.",
            "Xác nhận a1 in ra bằng 0x82000000 hoặc địa chỉ FDT đã relocate mà `booti` thông báo trong log.",
            "Xác nhận a0 bằng hart ID OpenSBI đã bàn giao cho U-Boot.",
            "Xác nhận `linux,initrd-start` trong FDT cuối bằng 0x84000000 và `linux,initrd-end` bằng 0x84000000 cộng "
            "kích thước initramfs.",
            "Dừng chương trình mẫu sau khi in giá trị; chỉ kiểm nhánh booti_returned bằng harness trước handoff có hợp đồng trả về rõ, không cho payload tùy ý return vào ngữ cảnh U-Boot.",
        ],
        "expected": "Kernel mẫu in a0 đúng hart ID, a1 trỏ FDT cuối hợp lệ và hai thuộc tính initrd đúng địa chỉ/kích thước; chương trình dừng sau khi in. Nhánh booti_returned chưa có phép thử runtime an toàn được duyệt, giữ NOT RUN riêng.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
    "IT-020": {
        "title": "Kiểm tra luồng điều khiển từ handoff OpenSBI qua các khối U-Boot tới lệnh handoff",
        "objective": "Kiểm tra giao tiếp AD-001, AD-002 và AD-009 trên toàn chuỗi: Entry, Boot Policy, Environment, "
                     "Loader và Linux Handoff được gọi đúng thứ tự, mọi nhánh lỗi đi về Error Handler và console.",
        "env": "I2",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Simulation hoặc FPGA với OpenSBI, U-Boot baseline, fixture QSPI như IT-004 và kernel mẫu như IT-019; "
                   "Environment mặc định trong binary (không có bản lưu hợp lệ trên external SPI NOR).",
        "steps": [
            "Reset; thu UART log từ OpenSBI tới khi kernel mẫu in.",
            "Xác nhận thứ tự các mốc trong log: banner OpenSBI, dòng nhận diện board, cảnh báo dùng Environment mặc "
            "định, countdown autoboot, chuỗi `boot_qspi`, thông báo `booti`, dòng in của kernel mẫu.",
            "Lặp lại với Image giả sai magic: xác nhận các mốc dừng ở ERROR no_riscv_image_at_0xc0600000 và prompt.",
            "Lặp lại với countdown bị ngắt: xác nhận không có `boot_qspi` và prompt xuất hiện trong bootdelay 1 giây.",
            "So thời gian từ banner OpenSBI tới dòng in của kernel mẫu giữa hai lần chạy hợp lệ; ghi nhận giá trị.",
        ],
        "expected": "Thứ tự mốc đúng như bước 2 trong lần chạy hợp lệ; lần sai magic dừng với token đúng và không có "
                    "`booti`; ngắt countdown đưa về prompt; thời gian chỉ ghi nhận, không có giới hạn được duyệt.",
        "evidence": _EVIDENCE_I2,
        "automation": "make it-programs",
    },
}

SCENARIOS.update({
 "IT-021": {"title":"Tích hợp updater, driver storage và readback", "objective":"Kiểm Boot Policy cấp quyền updater, storage driver ghi vùng inactive và hash reader chỉ xác nhận bản mới sau readback; lỗi giữa chừng không đổi active slot.", "env":"I1", "status":"BLOCKED", "blocked_by":"Updater, layout vùng inactive và marker atomicity chưa hiện thực/chốt.", "precond":"Mock boot policy, flash driver và hash reader; fixture hai slot active/inactive.", "steps":["Cho phép update và ghi image hợp lệ; kiểm trình tự quyền, erase, write, readback, hash, commit.","Gây lỗi tại từng bước và kiểm marker active không đổi.","Thử địa chỉ ngoài layout; xác nhận không có lệnh erase."], "expected":"Chỉ đọc lại đúng hash mới chọn bản mới; mọi lỗi giữ bản cũ và mã nguyên nhân.", "evidence":"Mock call trace, log, hash fixture, JUnit khi có code.", "automation":"make it"},
 "IT-022": {"title":"Tích hợp boot source, Error Handler và recovery", "objective":"Kiểm Boot Policy truyền nguyên nhân từng nguồn cho Error Handler; hết allowlist phải gọi recovery target đã duyệt và không handoff image lỗi.", "env":"I1", "status":"BLOCKED", "blocked_by":"Recovery target, retry budget và symbol chưa chốt.", "precond":"Mock danh sách boot source theo thứ tự policy và recovery callback.", "steps":["Cho từng nguồn lỗi khác nhau; kiểm Error Handler nhận source/cause chính xác.","Sau nguồn cuối kiểm recovery callback gọi một lần, không booti/bootm.","Thử nguồn ngoài allowlist; xác nhận không thử."], "expected":"Danh sách nguyên nhân đủ, recovery đúng target, không handoff sai.", "evidence":"Mock call trace, log, JUnit khi có code.", "automation":"make it"},
})
