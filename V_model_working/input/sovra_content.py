"""Reviewed wording for the SOVRA U-Boot V-model: requirement titles, acceptance criteria,
test environments, test groups and acceptance test scenarios.

IDs are internal (SR-BOOT-001, UT-SEC-003 ...); sovra_legacy.py publicizes them.
"""
from __future__ import annotations

# --------------------------------------------------------------------------- SR
# Tên yêu cầu: cụm danh từ ngắn, viết hoa chữ đầu, không ký hiệu.
SR_TITLES = {
    "SR-BOOT-001": "Nhận quyền điều khiển từ OpenSBI",
    "SR-BOOT-002": "Khởi tạo thành phần phục vụ khởi động",
    "SR-BOOT-003": "Đọc boot artifact raw từ PS QSPI trong profile phát triển",
    "SR-BOOT-004": "Đọc boot artifact từ eMMC",
    "SR-BOOT-005": "Tải dữ liệu qua Ethernet trong chế độ phát triển",
    "SR-BOOT-006": "Kiểm tra vùng nhớ đích của artifact",
    "SR-BOOT-007": "Bàn giao quyền điều khiển cho Linux",
    "SR-BOOT-008": "Khởi động FIT bằng bootm trong profile sản phẩm",
    "SR-ENV-001": "Chọn boot source và profile theo allowlist",
    "SR-ENV-002": "Giới hạn cập nhật biến Environment",
    "SR-ENV-003": "Lưu Environment đúng thiết bị và offset",
    "SR-ENV-004": "Kiểm tra Environment trước khi sử dụng",
    "SR-ENV-005": "Fallback chỉ theo boot policy",
    "SR-HW-001": "Boot log và lệnh tương tác qua UART",
    "SR-HW-002": "Giao tiếp PS QSPI và SPI NOR",
    "SR-HW-003": "Giao tiếp eMMC",
    "SR-HW-004": "Đọc MAC address từ EEPROM qua I2C",
    "SR-HW-005": "Giao tiếp CSU qua mailbox và MMIO",
    "SR-SEC-001": "Gửi yêu cầu xác thực image tới CSU",
    "SR-SEC-002": "Tiếp tục boot khi CSU xác thực thành công",
    "SR-SEC-003": "Chặn thực thi image bị CSU từ chối",
    "SR-SEC-004": "Xử lý timeout khi CSU không phản hồi",
    "SR-SEC-005": "Kiểm tra tính hợp lệ của response CSU",
    "SR-SEC-006": "Kiểm tra image và metadata trước khi gửi request",
    "SR-SEC-007": "Không fallback sang image chưa xác thực",
    "SR-SEC-008": "Báo cáo hoàn thành boot stage cho RoT",
    "SR-ERR-001": "Phát hiện lỗi truy cập boot source",
    "SR-ERR-002": "Phát hiện lỗi tải hoặc phân tích image",
    "SR-ERR-003": "Cung cấp thông tin lỗi qua UART console",
    "SR-ERR-004": "Ngăn Linux handoff khi điều kiện chưa đạt",
    "SR-ERR-005": "Xử lý timeout của giao tiếp quan trọng",
}

# Tiêu chí đạt: mỗi SR một tiêu chí riêng, quan sát hoặc đo được; giá trị chưa chốt ghi TBD.
SR_CRITERIA = {
    "SR-BOOT-001": "Với `a0` là hart ID hợp lệ (0 hoặc 1 theo Device Tree hai hart) và `a1` trỏ tới FDT có magic 0xd00dfeed, U-Boot tới được bước khởi tạo console; FDT pointer null, sai magic hoặc totalsize vượt vùng DDR phải bị phát hiện trước khi dereference và trước khi chạy boot policy, có thông báo trên console.",
    "SR-BOOT-002": "Trước lần đọc artifact đầu tiên, console, Environment và mọi driver bắt buộc của profile đều báo khởi tạo thành công; nếu một thành phần bắt buộc lỗi thì không được thực hiện bước đọc artifact và phải có mã lỗi trong log.",
    "SR-BOOT-003": "Với profile phát triển raw QSPI, DTB tại 0xc0500000, Linux Image tại 0xc0600000 và initramfs tại 0xc1a00000 được đọc đúng byte so với file nguồn; FDT sai magic, Image sai magic 0x05435352 tại offset 0x38 hoặc thiếu thuộc tính initrd trong DTB nguồn phải dừng trước handoff với token lỗi tương ứng.",
    "SR-BOOT-004": "Khi profile bật eMMC, controller được probe, partition được duyệt được mở và ba artifact được đọc với kích thước khớp metadata; lỗi probe, partition sai hoặc đọc block lỗi phải trả mã lỗi và không handoff. Profile hiện hành tắt MMC nên verdict là BLOCKED.",
    "SR-BOOT-005": "Chỉ trong chế độ phát triển có quyền debug, lệnh tải qua Ethernet nạp được file vào địa chỉ DDR chỉ định với kích thước đúng; `boot_targets` của sản phẩm không chứa network và không có lệnh network trong `distro_bootcmd`. Profile hiện hành tắt NET nên verdict là BLOCKED.",
    "SR-BOOT-006": "Với mỗi artifact, khoảng đích được tính theo [start, start + size); phép kiểm phải từ chối overflow, ngoài vùng DDR hoặc giao với vùng đã chiếm dụng trước khi thực hiện copy, đồng thời ghi rõ lỗi kiểm tra.",
    "SR-BOOT-007": "Khi Kernel tại 0x81000000, initramfs tại 0x84000000 với kích thước đã tính và FDT tại 0x82000000 đều hợp lệ, lệnh `booti` được gọi đúng tham số và không trả về; nếu thiếu một thành phần hoặc `booti` trả về, log ghi token lỗi và console ở trạng thái U-Boot, không có dòng log Linux.",
    "SR-BOOT-008": "Trong profile sản phẩm, bootm chỉ được gọi trên FIT tại fit_addr sau VERIFY_IMAGE PASS, và configuration cùng subimage lấy từ chính vùng đã xác thực. Raw Image chỉ được chuyển tới booti trong profile phát triển khi magic và metadata hợp lệ. Profile chưa có runtime evidence giữ trạng thái NOT RUN.",
    "SR-ENV-001": "Chỉ source/profile thuộc allowlist đã duyệt được phép đi tới loader; thay boot_targets hoặc bootcmd bằng giá trị ngoài danh sách phải bị từ chối trước khi handoff. Baseline mới giới hạn cấu hình mặc định, chưa có kiểm whitelist cho giá trị Environment do người dùng sửa tại prompt; không kết luận PASS từ việc thiếu lệnh cho source khác.",
    "SR-ENV-002": "Với từng biến trong danh sách được phép, setenv chỉ nhận giá trị đúng kiểu và miền trong chế độ có quyền; biến ngoài danh sách, giá trị sai hoặc chế độ không đủ quyền phải bị từ chối trước saveenv. Baseline hiện chưa có lớp kiểm quyền/allowlist này: test phải báo chưa đạt hoặc BLOCKED, không lấy việc saveenv thành công làm PASS cho yêu cầu.",
    "SR-ENV-003": "Trên external SPI NOR bus 1/CS 0, saveenv ghi bản redundant tại 0x00700000 hoặc 0x00780000 (mỗi bản 0x20000 byte), đọc lại khớp trước khi retire bản cũ; sau reset, printenv phải đọc đúng giá trị vừa lưu. Lỗi erase/write/readback phải giữ bản cũ hợp lệ và trả lỗi; chỉ kết luận persistence khi có log reset/readback trên board.",
    "SR-ENV-004": "Khi cả hai bản Environment không hợp lệ, U-Boot phải chọn default đã duyệt và ghi trạng thái recovery; không được dùng dữ liệu CRC sai như bản hợp lệ.",
    "SR-ENV-005": "Chỉ profile/artifact nằm trong allowlist boot policy mới được chọn. Khi nguồn hiện tại lỗi, chỉ chuyển sang fallback nếu có mục fallback tương ứng trong policy; nếu không có thì giữ quyền tại U-Boot và ghi một trạng thái lỗi xác định.",
    "SR-HW-001": "UART console phải dùng node/alias được chọn trong Device Tree và phát được log nhận diện board trước boot command; lỗi console phải được ghi nhận, không gán nhầm sang driver khác.",
    "SR-HW-002": "Probe và thao tác đọc phải dùng đúng controller, bus và chip-select được khai báo trong Device Tree/config. Đọc boot artifact từ PS QSPI và read/write Environment trên SPI NOR phải trả dữ liệu đúng hoặc mã lỗi; không được âm thầm dùng bus/CS khác.",
    "SR-HW-003": "eMMC chỉ được coi là khả dụng khi controller, partition và thao tác đọc trả thành công; profile hiện tại không có implementation nên verdict phải là BLOCKED/NOT RUN.",
    "SR-HW-004": "Giao tiếp I2C phải dùng đúng bus, địa chỉ slave và offset đã cấu hình; MAC chỉ được chấp nhận khi đọc đủ trường dữ liệu và hợp lệ, còn lỗi bus/slave/offset phải trả mã lỗi và không sử dụng MAC chưa xác nhận.",
    "SR-HW-005": "Khi secure boot bật, U-Boot truy cập CSU mailbox đúng base address và register map của ICD được duyệt (TBD_HW); thanh ghi command chỉ được ghi khi mailbox báo idle và sau khi mọi thanh ghi địa chỉ, kích thước, tham số đã ghi xong; lỗi truy cập MMIO hoặc trạng thái mailbox không hợp lệ phải trả mã lỗi và không được coi là đã gửi request.",
    "SR-SEC-001": "Trước Linux handoff của profile secure boot, U-Boot gửi đúng một request VERIFY_IMAGE chứa địa chỉ bắt đầu, kích thước và thuật toán của image đã nạp trong DDR; log ghi request ID và thời điểm gửi; `bootm` hoặc `booti` không được gọi trước khi request được CSU xác nhận đã nhận.",
    "SR-SEC-002": "U-Boot chỉ tiếp tục bước tiếp theo của boot policy khi response có trạng thái READY, mã kết quả PASS, request ID khớp request vừa gửi và độ dài đúng ICD; log ghi verdict PASS kèm request ID.",
    "SR-SEC-003": "Khi response có kết quả FAIL, U-Boot không gọi `bootm` hoặc `booti` cho image đó, ghi mã lỗi và ERR_CAT từ CSU vào log, giữ quyền tại U-Boot hoặc đi nhánh lỗi đã duyệt; không thử lại cùng image khi policy không cho phép.",
    "SR-SEC-004": "Mỗi request có timeout theo profile (TBD_PRODUCT); khi hết timeout mà chưa có response, U-Boot ghi trạng thái timeout kèm request ID, huỷ hoặc abort request theo ICD, coi image là chưa xác thực và không handoff.",
    "SR-SEC-005": "U-Boot từ chối response khi request ID không khớp, độ dài khác giá trị ICD, trường reserved khác 0 hoặc mã trạng thái ngoài tập giá trị hợp lệ; response bị từ chối được xử lý như FAIL và ghi log kèm lý do từ chối.",
    "SR-SEC-006": "Trước khi gửi request, U-Boot kiểm tra manifest header 0x40 byte (magic, version, header_size bằng 0x40, image_size khác 0, header_crc32) và kiểm tra khoảng [load_address, load_address + image_size) nằm trong DDR được phép, không chồng lên vùng U-Boot hoặc mailbox; một kiểm tra lỗi thì không gửi request và ghi lý do.",
    "SR-SEC-007": "Trong profile secure boot, sau verdict FAIL, timeout hoặc response không hợp lệ, U-Boot không chuyển sang raw Image, image khác chưa xác thực hoặc nguồn ngoài allowlist; console ghi rõ lý do dừng và trạng thái boot là thất bại.",
    "SR-SEC-008": "Khi profile yêu cầu, sau khi mọi điều kiện của U-Boot stage đạt và trước handoff, U-Boot gửi REPORT_STAGE_COMPLETE với stage ID và trạng thái theo ICD; response NACK, lỗi hoặc timeout được ghi log và xử lý theo security policy, không bị bỏ qua.",
    "SR-ERR-001": "Khi boot source không probe được, đọc lỗi hoặc trả dữ liệu không hợp lệ, U-Boot phải ghi mã lỗi gắn với source/bước thao tác và không chuyển sang handoff bằng dữ liệu đó.",
    "SR-ERR-002": "Khi image không tải được hoặc metadata/header không hợp lệ, U-Boot phải dừng trước handoff, ghi nguyên nhân phân tích được (source hoặc loại metadata lỗi), và không báo trạng thái boot thành công.",
    "SR-ERR-003": "Mỗi nhánh lỗi, kể cả lỗi đọc kích thước và cp.b, phải in token không rỗng, ổn định theo nguyên nhân; cùng lỗi trên cùng cấu hình cho cùng token. Baseline mới gán token riêng cho FDT, Image, initrd metadata và booti_returned; nhánh lệnh trung gian lỗi có thể để boot_errmsg rỗng nên chưa đạt toàn bộ yêu cầu.",
    "SR-ERR-004": "Sau lỗi source, loader hoặc security, U-Boot chỉ được stop/retry/fallback theo policy đã khai báo; không được tự chuyển sang source ngoài allowlist hoặc tiếp tục handoff.",
    "SR-ERR-005": "Mỗi giao tiếp có timeout được cấu hình trong profile phải kết thúc trong đúng khoảng timeout đó; khi hết hạn, U-Boot ghi trạng thái timeout của giao tiếp, thực hiện nhánh lỗi đã duyệt và không chờ vô hạn hoặc handoff bằng dữ liệu chưa hoàn tất.",
}

SR_CRITERIA.update({
    "SR-HW-005": "MMIO 32-bit tại offset 0x00/0x04/0x08..0x14/0x18/0x1C/0x24; CMD ghi cuối với protocol 1 và IRQ_EN=0; BUSY trước gửi không ghi CMD; RSP_READY mới đọc RDATA; ACK cả khi response lỗi. Base/PMP còn TBD_HW, không kết luận board PASS.",
    "SR-SEC-001": "Sau report stage thành công và trước bootm, CMD VERIFY_IMAGE=0x0101 có ADDR1 trỏ header+signature căn 8 byte, ADDR2=0, START=0, core_id=0xFF; payload là toàn bộ FIT Linux tại signed load_address. Size/algorithm lấy từ signed header; không có request ID.",
    "SR-SEC-002": "Chỉ STATUS.RSP_READY=1, ERROR=0, ERR_CAT=0, WR_REJECT=0, RSP_LEN=4, info=0 và buffer không đổi mới cho Linux handoff; ACK sau khi đọc response.",
    "SR-SEC-003": "Mỗi lỗi RoT về manifest, chữ ký, rollback, state hoặc internal dừng booti/bootm; log giữ STATUS/ERR_CAT/info, không dùng lại verdict cũ.",
    "SR-SEC-004": "Timeout trước CMD không gửi; timeout sau CMD gửi ABORT, chờ IDLE hoặc xử lý response đến đồng thời rồi ACK; trong cả hai trường hợp không handoff. Timeout số mili giây còn TBD_PRODUCT.",
    "SR-SEC-005": "RSP_LEN dưới 4, không chia hết 4, vượt buffer, khác độ dài opcode hoặc STATUS/ERR_CAT/WR_REJECT/info lỗi đều bị từ chối; response lỗi vẫn ACK; RSP_LEN khác 0 không phải dấu hoàn tất.",
    "SR-SEC-006": "U-Boot kiểm ADDR1 căn 8 byte, phạm vi header+key+signature/payload trong DDR và cache visibility trước CMD; RoT kiểm manifest 0x40 byte, CRC header, chữ ký và rollback. image_crc32 không phải điều kiện RoT PASS.",
    "SR-SEC-008": "Giao dịch mailbox đầu tiên của U-Boot là REPORT_STAGE_COMPLETE opcode 0x0105 với PARAM=step của U-Boot trong profile (3 với profile SOVRA), ADDR1=ADDR2=0; report phải PASS trước GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE. Step không được hardcode từ profile ví dụ.",
})

# Nhóm yêu cầu hệ thống (mục con của S2) theo tiền tố ID.
SR_GROUPS = [
    ("BOOT", "Yêu cầu quá trình khởi động"),
    ("ENV", "Yêu cầu Environment"),
    ("HW", "Yêu cầu giao tiếp phần cứng"),
    ("SEC", "Yêu cầu bảo mật"),
    ("ERR", "Yêu cầu xử lý lỗi"),
]

# Nhóm thiết kế chi tiết (mục con của S4) theo tiền tố ID.
DD_GROUPS = [
    ("BOOT", "Thiết kế chi tiết quá trình khởi động"),
    ("ENV", "Thiết kế chi tiết Environment"),
    ("DRV", "Thiết kế chi tiết driver"),
    ("MEM", "Thiết kế chi tiết bộ nhớ và layout"),
    ("IMG", "Thiết kế chi tiết image và FIT"),
    ("SEC", "Thiết kế chi tiết bảo mật và giao tiếp RoT"),
    ("ERR", "Thiết kế chi tiết xử lý lỗi"),
]

# Nhóm testcase theo tiền tố ID (ST, UT) hoặc danh sách rõ (IT).
ST_GROUPS = [
    ("BOOT", "Nhóm testcase quá trình khởi động"),
    ("ENV", "Nhóm testcase Environment"),
    ("HW", "Nhóm testcase giao tiếp phần cứng"),
    ("SEC", "Nhóm testcase bảo mật"),
    ("ERR", "Nhóm testcase xử lý lỗi"),
]
UT_GROUPS = [
    ("BOOT", "Nhóm testcase quá trình khởi động"),
    ("ENV", "Nhóm testcase Environment"),
    ("DRV", "Nhóm testcase driver"),
    ("MEM", "Nhóm testcase bộ nhớ và layout"),
    ("IMG", "Nhóm testcase image và FIT"),
    ("SEC", "Nhóm testcase bảo mật và giao tiếp RoT"),
    ("ERR", "Nhóm testcase xử lý lỗi"),
]

# --------------------------------------------------------------------------- môi trường test
# Mã môi trường dùng thống nhất trong bảng môi trường, trường env của từng test và danh mục.
TEST_ENVIRONMENTS = {
    "AT": [
        ["A1", "Board mục tiêu", "Thiết bị hoàn chỉnh với firmware nền tảng, U-Boot image, boot artifact theo cấu hình nghiệm thu và UART logger; kết quả quan sát end-to-end."],
    ],
    "ST": [
        ["S1", "Board mục tiêu, artifact chuẩn", "Firmware nền tảng, U-Boot image, boot artifact đúng layout và UART log có timestamp; không sửa artifact."],
        ["S2", "Board mục tiêu, cố ý gây lỗi", "Như S1, có thêm artifact bị sửa, offset sai, nạp qua JTAG hoặc ngắt nguồn để tạo trường hợp lỗi; khôi phục bằng reset không `saveenv`."],
        ["S3", "Host dry-run", "Công cụ kiểm artifact, FIT, log và trace trên host; không thay thế bằng chứng trên board."],
    ],
    "IT": [
        ["I1", "Host integration harness", "Python hoặc C trên host, stub cho OpenSBI handoff, flash và console; kiểm giao tiếp giữa các khối logic U-Boot qua biến Environment, chuỗi lệnh và biến trạng thái. CI chạy bằng `make it`."],
        ["I2", "Simulation hoặc FPGA theo CI", "Chương trình C trong `tests/it` nạp qua runner của nền tảng, có UART log. CI chạy bằng `make it-programs`."],
        ["I3", "Board mục tiêu", "Chỉ dùng khi giao tiếp vật lý bắt buộc và không stub được; kết quả ghi tay kèm raw log."],
    ],
    "UT": [
        ["U1", "Host harness mock và stub", "Hàm hoặc logic script được tách khỏi U-Boot và chạy trên host bằng C hoặc Python với mock, stub và fixture; CI chạy bằng `make ut`."],
        ["U2", "Source contract", "Đọc source, config và Device Tree của checkout U-Boot bằng Python, không build; hiện thực trong `tests/unit`."],
        ["U3", "Artifact build", "Build tạm để kiểm symbol, map và kích thước; không coi là bằng chứng board boot."],
    ],
}
ENV_NAMES = {kind: {row[0]: row[1] for row in rows} for kind, rows in TEST_ENVIRONMENTS.items()}

# --------------------------------------------------------------------------- AT
AT_SCENARIOS = {
    "AT-001": {
        "title": "Xác nhận thiết bị khởi động được hệ điều hành Linux sau khi bật nguồn hoặc reset",
        "objective": "Chứng minh UR-001 ở mức end-to-end: sau bật nguồn hoặc reset, thiết bị chạy tới Linux với bộ artifact của cấu hình nghiệm thu; trường hợp lỗi không được báo là thành công.",
        "env": "A1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Board revision, U-Boot image, DTB, Linux Image và initramfs của cấu hình nghiệm thu đã được nhận dạng bằng SHA-256; QSPI đã nạp theo layout được duyệt; UART logger ghi từ thời điểm cấp nguồn; một tình huống lỗi đã duyệt (ví dụ Image bị sửa magic) được chuẩn bị trên bản sao QSPI thứ hai.",
        "steps": [
            "Cấp nguồn thiết bị, không bấm phím; ghi toàn bộ UART log tới khi xuất hiện dấu mốc Linux (dòng `Starting kernel` rồi dòng đăng nhập hoặc dấu mốc runtime đã duyệt).",
            "Reset thiết bị bằng nút reset; lặp lại quan sát ở bước 1 ba lần liên tiếp.",
            "Trên Linux, chạy lệnh nhận dạng phiên bản (ví dụ `uname -a` và `cat /proc/device-tree/model`) và so với artifact đã nhận dạng.",
            "Nạp bản QSPI chứa tình huống lỗi đã duyệt, cấp nguồn và ghi log tới khi U-Boot dừng.",
            "Khôi phục bản QSPI chuẩn và cấp nguồn lại một lần để xác nhận thiết bị vẫn khởi động được.",
        ],
        "expected": "Ba lần cấp nguồn hoặc reset đều tới dấu mốc Linux và phiên bản trên Linux khớp artifact; ở tình huống lỗi, U-Boot in dòng `[VIETTEL SOVRA BOOT] ERROR:` kèm token lỗi và không có dòng log Linux; sau khôi phục, thiết bị khởi động lại bình thường. UR-001 chưa quy định thời gian tối đa, nên không dùng thời gian làm điều kiện PASS/FAIL của case này.",
        "evidence": "Raw UART log có timestamp của từng lần cấp nguồn và reset; board ID và revision; SHA-256 của U-Boot, DTB, Image, initramfs; ảnh hoặc log lệnh nhận dạng trên Linux; biên bản tình huống lỗi đã dùng.",
        "automation": "MANUAL",
    },
    "AT-002": {
        "title": "Xác nhận người vận hành nhận biết được trạng thái khởi động và nguyên nhân lỗi",
        "objective": "Chứng minh UR-002: qua kênh quan sát được duyệt (UART console), người vận hành phân biệt được khởi động thành công với thất bại và đọc được nguyên nhân lỗi theo danh mục token.",
        "env": "A1",
        "status": "NOT RUN",
        "blocked_by": "",
        "precond": "Thiết bị như AT-001; danh mục token lỗi của baseline (no_valid_dtb_at_, no_riscv_image_at_, initrd_size_missing_in_source_dtb, booti_returned) đã được duyệt làm danh mục nguyên nhân; ba tình huống lỗi có thể tái tạo được chuẩn bị trên bản sao QSPI: DTB hỏng, Image sai magic, DTB thiếu thuộc tính initrd.",
        "steps": [
            "Cấp nguồn với artifact chuẩn; ghi lại dấu mốc trạng thái mà người vận hành dùng để kết luận thành công.",
            "Lần lượt nạp ba bản QSPI lỗi, cấp nguồn và ghi dòng `[VIETTEL SOVRA BOOT] ERROR:` cùng token xuất hiện.",
            "Giao log cho một người vận hành không tham gia chuẩn bị; yêu cầu họ nêu kết luận thành công hay thất bại và nguyên nhân cho từng log.",
            "Đối chiếu kết luận của người vận hành với tình huống thực tế đã tạo.",
        ],
        "expected": "Người vận hành kết luận đúng thành công hay thất bại cho cả bốn log; với ba log lỗi, nguyên nhân nêu ra khớp tình huống đã tạo nhờ token lỗi; không log lỗi nào chứa dấu mốc thành công của Linux.",
        "evidence": "Bốn raw UART log, danh mục token đã duyệt, phiếu kết luận của người vận hành có chữ ký và thời gian, board ID và hash artifact.",
        "automation": "MANUAL",
    },
    "AT-003": {
        "title": "Xác nhận phần mềm không được phép bị từ chối khởi động khi áp dụng chính sách bảo mật",
        "objective": "Chứng minh UR-003: với secure boot bật, chỉ image hợp lệ theo chính sách được chuyển quyền thực thi; image không hợp lệ bị từ chối trước khi thực thi.",
        "env": "A1",
        "status": "BLOCKED",
        "blocked_by": "Chưa có profile FIT verified boot chạy trên board, chưa có key policy và ICD RoT/CSU được duyệt; baseline raw QSPI không xác thực image.",
        "precond": "Profile secure boot được duyệt (FIT với `bootm`, control DTB có public key, hoặc CSU verdict theo ICD); một FIT ký đúng và một FIT ký bằng key khác hoặc bị sửa payload; thiết bị cùng board revision cho cả hai lần thử.",
        "steps": [
            "Nạp FIT ký đúng, cấp nguồn và ghi log tới dấu mốc Linux.",
            "Nạp FIT ký sai, cấp nguồn và ghi log tới khi U-Boot dừng.",
            "Nạp FIT có payload bị sửa sau khi ký, cấp nguồn và ghi log tới khi U-Boot dừng.",
            "Ở hai trường hợp từ chối, xác nhận U-Boot không gọi `booti` hoặc `bootm` tới image đó và không fallback sang raw Image.",
        ],
        "expected": "FIT ký đúng khởi động tới Linux; FIT ký sai và FIT bị sửa đều bị dừng tại U-Boot với lý do từ chối trong log (chữ ký hoặc hash sai) và không có dòng log Linux; không có nhánh fallback sang image khác.",
        "evidence": "Ba raw UART log, hash ba FIT và control DTB, cấu hình profile secure boot, key ID được dùng, board ID.",
        "automation": "MANUAL",
    },
    "AT-004": {
        "title": "Xác nhận người phát triển cấu hình và chẩn đoán quá trình khởi động trong phạm vi quyền",
        "objective": "Chứng minh UR-004: trong cấu hình phát triển, kỹ sư chọn được nguồn khởi động qua boot menu, thay đổi được biến cho phép và dùng được thông tin chẩn đoán; thao tác ngoài quyền không có hiệu lực.",
        "env": "A1",
        "status": "BLOCKED",
        "blocked_by": "Chưa có danh sách quyền/biến được phép và cơ chế từ chối thao tác ngoài quyền (TBD_PRODUCT); menu eMMC unavailable không phải phép thử quyền.",
        "precond": "Khi chính sách được duyệt, thiết bị ở profile phát triển; có một biến được phép đổi và một biến bị khóa theo quyền, cùng cơ chế ghi nhận từ chối. Xác nhận chip và vùng lưu trước mọi saveenv.",
        "steps": [
            "Cấp nguồn, bấm phím trong countdown 1 giây để vào prompt U-Boot; chạy `bootmenu` và ghi ba mục hiển thị.",
            "Chọn mục `Boot from eMMC` và ghi phản hồi như phép thử tính khả dụng của menu, không dùng làm bằng chứng phân quyền.",
            "Ở chế độ đủ quyền, cập nhật biến được phép theo policy; nếu policy cho phép bootdelay thì setenv bootdelay 3 rồi saveenv, reset và đo countdown.",
            "Chạy `bdinfo`, `printenv kernel_addr_r fdt_addr_r ramdisk_addr_r` và `sf probe 1:0`; ghi kết quả làm thông tin chẩn đoán.",
            "Ở chế độ không đủ quyền, thử thay biến bị khóa; xác nhận bị từ chối trước saveenv và không có hiệu lực sau reset.",
            "Nếu đã thay bootdelay hợp lệ, khôi phục về 1 theo cùng quyền rồi reset để xác nhận.",
        ],
        "expected": "Menu và lệnh chẩn đoán hoạt động theo profile; biến được phép đổi/persist chỉ khi đủ quyền, biến bị khóa bị từ chối và không tồn tại sau reset. Baseline có thể xác nhận menu và chẩn đoán, nhưng chưa có policy quyền nên toàn bộ UR-004 vẫn BLOCKED, không ghi PASS.",
        "evidence": "Raw UART log của toàn bộ phiên, giá trị `printenv` trước và sau thay đổi, board ID, commit U-Boot và hash artifact.",
        "automation": "MANUAL",
    },
}

# Extension for the seven owner-approved User Requirements.
SR_TITLES.update({"SR-ENV-006": "Cập nhật firmware có kiểm tra và đọc lại", "SR-ERR-006": "Vào recovery sau khi hết boot source"})
SR_CRITERIA.update({
 "SR-ENV-006": "Chỉ profile phát triển có quyền mới ghi vào vùng firmware inactive được duyệt; hash đọc lại phải bằng hash image đầu vào trước khi đổi trạng thái chọn bản mới. Lỗi erase/write/readback hoặc ghi ngoài layout không được đổi bản active; vị trí, quyền và atomicity còn TBD_PRODUCT.",
 "SR-ERR-006": "Sau khi mọi nguồn trong allowlist lỗi, log có source và nguyên nhân riêng cho từng lần thử, không gọi booti/bootm với image lỗi, và vào recovery target đã duyệt. Recovery target, số lần retry và thứ tự nguồn còn TBD_PRODUCT.",
})

# Acceptance scenarios follow the seven URs; no test verdict is inferred from the specification.
_UR_ACCEPTANCE = {
 1: ("Boot Linux từ QSPI Flash", "Chọn PS QSPI, cấp nguồn/reset và đối chiếu hash artifact đọc từ QSPI với Linux đã chạy; image hỏng không được handoff."),
 2: ("Boot Linux từ eMMC", "Chọn eMMC, đối chiếu partition và hash artifact với Linux đã chạy; lỗi probe/read không được handoff."),
 3: ("TFTP phục vụ phát triển", "Trong profile debug có quyền, tải file từ TFTP vào RAM và đối chiếu hash; mất mạng hoặc file sai không được dùng làm image boot sản phẩm."),
 4: ("Cập nhật firmware", "Trong profile phát triển, ghi vùng inactive đã duyệt, đọc lại hash và chỉ đổi bản active sau xác nhận; lỗi ghi giữ bản cũ."),
 5: ("Thay đổi Environment", "Người đủ quyền đọc/sửa/lưu biến được phép và đọc lại sau reset; biến bị cấm hoặc CRC sai không có hiệu lực."),
 6: ("Bảo mật boot Linux", "RoT PASS trên toàn bộ FIT và chữ ký FIT của U-Boot nếu policy giữ mới được handoff; sai chữ ký, key hoặc monotonic_version phải dừng."),
 7: ("Xử lý lỗi và recovery", "Làm hỏng lần lượt mọi nguồn thuộc allowlist, ghi nguyên nhân từng nguồn và quan sát recovery đã duyệt; không handoff image lỗi."),
}
AT_SCENARIOS.clear()
for _n, (_title, _objective) in _UR_ACCEPTANCE.items():
    AT_SCENARIOS[f"AT-{_n:03}"] = {
      "title": _title, "objective": _objective, "env": "A1", "status": "BLOCKED" if _n in (2,3,4,5,6,7) else "NOT RUN",
      "blocked_by": "Thiếu driver/profile, quyền, layout, RoT client hoặc recovery target đã chốt." if _n != 1 else "",
      "precond": "Board, nguồn, profile và artifact đã nhận dạng bằng hash; chuẩn bị vector hợp lệ và lỗi theo policy được duyệt.",
      "steps": ["Ghi board ID, cấu hình và hash đầu vào.", _objective,
                "Ghi log từ reset đến kết quả; chạy vector lỗi và đối chiếu trạng thái cuối."],
      "expected": _objective + " Chưa có phép chạy board thì verdict là NOT RUN/BLOCKED.",
      "evidence": "Raw UART log, trạng thái boot/recovery, hash artifact, cấu hình, board ID và dấu mốc Linux nếu có.",
      "automation": "MANUAL",
    }

# Keep the owner-approved AT statement byte-for-byte with the README inventory.
from pathlib import Path as _Path
import re as _re
for _line in (_Path(__file__).parent / 'README.md').read_text().splitlines():
    _match = _re.match(r'^(AT-\d{3}): (.+)$', _line)
    if _match and _match.group(1) in AT_SCENARIOS:
        AT_SCENARIOS[_match.group(1)]['objective'] = _match.group(2)

SR_CRITERIA["SR-SEC-002"] += " VERIFY_IMAGE chỉ có info word 4 byte, không trả địa chỉ image; địa chỉ dùng để boot phải lấy từ manifest đã ký và khớp buffer đã verify."

# Executable acceptance procedures, subject to the named product decisions.
_AT_DETAILS = {
 1: (["Chọn QSPI ở profile secure boot; ghi SHA-256 của `linux.itb.signed` trên PS QSPI, hash RoT-FW (bản production) và cấu hình U-Boot.",
        "Cấp nguồn và reset ba lần; trong UART log và trace mailbox xác nhận REPORT(3), VERIFY_IMAGE trả info 0, rồi `bootm` và dấu mốc Linux; kiểm phiên bản Linux khớp Kernel trong FIT.",
        "Nạp bản FIT bị sửa một byte sau khi ký; cấp nguồn, xác nhận RoT trả lỗi, U-Boot in lỗi bảo mật, không tới Linux và không rơi về `booti` raw.",
        "Chạy profile raw QSPI của baseline chỉ để ghi bằng chứng tham khảo; không dùng kết quả này để kết luận UR-001."],
       "Ba lần boot đều đi qua RoT PASS rồi `bootm` tới Linux từ đúng FIT đã ký; FIT bị sửa bị RoT từ chối và không handoff."),
 2: (["Chọn eMMC, ghi controller/partition và hash artifact.", "Cấp nguồn và ghi log probe, đọc partition, Linux handoff.", "Ngắt eMMC hoặc dùng partition/image lỗi; xác nhận không boot sai nguồn."], "Linux từ đúng partition eMMC; lỗi probe/read/image dừng hoặc fallback đúng policy."),
 3: (["Bật profile debug có quyền; xác định TFTP server, tên file, địa chỉ RAM và hash nguồn.", "Chạy tftpboot, đọc kích thước và hash vùng RAM đích.", "Tắt server hoặc dùng file sai; kiểm lỗi và không thay boot_targets sản phẩm."], "File RAM có đúng byte/hash; lỗi mạng/file không tạo handoff hoặc boot source sản phẩm."),
 4: (["Ghi layout active/inactive, hash bản đang chạy và quyền update.", "Cập nhật bản hợp lệ vào inactive, đọc lại hash rồi reset kiểm bản mới.", "Cố ý gây lỗi erase/write/readback và cắt nguồn trước commit; xác nhận bản cũ/recovery."], "Chỉ image readback đúng hash được chọn; lỗi giữ active cũ và nguyên nhân."),
 5: (["Ghi quyền người dùng và allowlist biến, sao lưu Environment.", "Đọc, sửa, saveenv rồi reset và đọc lại biến được phép.", "Thử biến bị cấm và bản Environment CRC lỗi."], "Biến được phép tồn tại sau reset; thao tác trái quyền và CRC lỗi không có hiệu lực."),
 6: (["Ghi RoT-FW production, lifecycle, key slot, monotonic_version trong OTP, manifest của FIT (image_type KERNEL, load = entry = fit_addr) và policy chữ ký FIT của U-Boot.",
        "Chạy FIT hợp lệ; ghi REPORT(3), GET_VERSION, GET_BOOT_STATE, VERIFY_IMAGE và verdict trong trace mailbox.",
        "Lần lượt dùng FIT sửa payload, ký bằng key không tin cậy và monotonic_version dưới OTP; xác nhận RoT trả SIGNATURE, UNTRUSTED_KEY hoặc ROLLBACK, U-Boot ghi ERR_CAT, info và không gọi `bootm` hay `booti`.",
        "Nếu policy giữ chữ ký FIT của U-Boot: dùng FIT RoT PASS nhưng chữ ký FIT sai; xác nhận `bootm` dừng trước Starting kernel."],
       "Chỉ FIT được RoT PASS (và chữ ký FIT của U-Boot nếu policy giữ) mới tới Linux; mọi negative vector bị chặn, không fallback. Bằng chứng từ RoT-FW development không được tính."),
 7: (["Chốt allowlist source, thứ tự, retry budget và recovery target.", "Gây lỗi từng source và ghi source/cause theo đúng thứ tự.", "Sau nguồn cuối kiểm recovery target, không có dấu mốc Linux từ image lỗi."], "Mỗi source có nguyên nhân riêng; hết nguồn vào đúng recovery, không báo boot thành công."),
}
AT_SCENARIOS["AT-001"].update(status="BLOCKED", blocked_by="Đường sản phẩm cần RoT client trong U-Boot và RoT-FW chấp nhận FIT cỡ thật (giới hạn image 64 KiB, window DDR); baseline raw QSPI không xác thực image nên không chứng minh được UR-001.")
for _n, (_steps, _expected) in _AT_DETAILS.items():
    _case = AT_SCENARIOS[f"AT-{_n:03}"]
    _case["steps"] = _steps
    _case["expected"] = _expected
