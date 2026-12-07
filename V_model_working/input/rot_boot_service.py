"""Reviewed RoT Boot Service contract for the U-Boot V-model draft.

These are target designs and test specifications, not baseline implementation
or execution results. Product values and disputed RoT-FW behavior remain TBD.
"""

from __future__ import annotations


def _dd(declaration: str, parameters: str, context: str, algorithm: str,
        result: str) -> dict[str, str]:
    return {
        "source_location": "TBD: U-Boot RoT client chưa hiện thực trong baseline.",
        "declaration": declaration,
        "parameters": parameters,
        "call_context": context,
        "algorithm": algorithm,
        "return_value": result,
    }


DD_FIELDS = {
    "DD-SEC-001": _dd(
        "rot_prepare_image(header_addr, payload_range) — API mục tiêu, symbol TBD",
        "Header 0x40 byte + optional public key + signature tại ADDR1; payload tại load_address trong header; địa chỉ ADDR1 căn 8 byte",
        "Sau khi loader nạp dữ liệu, trước VERIFY_IMAGE",
        "U-Boot kiểm vùng DDR, căn chỉnh, độ dài buffer và overlap để tránh truy cập sai; không tự kết luận chữ ký, anti-rollback hoặc CRC payload. RoT kiểm 0x40 byte header: magic, version, header_size, header_crc32 của byte 0x00..0x2F, image_size, platform_id, image_type, key mode, signature và rollback. image_crc32 ở 0x0C chỉ mang thông tin, RoT không kiểm. Độ dài vùng ADDR1 = 0x40 + optional public_key_size + signature length; Ed25519 là 0x80 hoặc 0xA0 byte. Không đồng nhất manifest RoT với header FIT của U-Boot.",
        "0 khi tiền điều kiện địa chỉ/buffer hợp lệ; lỗi tham số thì không gửi CMD. Verdict mật mã chỉ từ RoT."),
    "DD-SEC-002": _dd(
        "rot_mbox_read32()/rot_mbox_write32() — API mục tiêu, symbol TBD",
        "CMD 0x00; PARAM 0x04; ADDR1_LO/HI 0x08/0x0C; ADDR2_LO/HI 0x10/0x14; CTRL 0x18; STATUS 0x1C; RDATA 0x24; base TBD_HW",
        "Mọi giao dịch Boot Service của U-Boot S-mode",
        "Chỉ MMIO 32-bit đơn; CMD[19:16]=protocol version 1, IRQ_EN=0; STATUS có BUSY bit0, RSP_READY bit1, ERROR bit2, ABORT_PEND bit3, WR_REJECT bit4, ERR_CAT[11:8], RSP_LEN[31:16] tính theo byte. CTRL.ABORT bit0 và RSP_ACK bit1 là W1S. OpenSBI phải cấp quyền PMP cho S-mode; địa chỉ base và quyền truy cập còn TBD_HW.",
        "Giá trị thanh ghi hoặc lỗi truy cập MMIO; lỗi không được biến thành PASS."),
    "DD-SEC-003": _dd(
        "rot_submit(opcode, param, addr1, addr2, response) — API mục tiêu, symbol TBD",
        "opcode 16-bit; PARAM 32-bit; ADDR1/ADDR2 64-bit; timeout TBD_PRODUCT",
        "Một giao dịch đồng bộ, không chồng lấn giao dịch khác",
        "Chờ BUSY=0 có timeout; ghi PARAM, ADDR1_LO/HI, ADDR2_LO/HI (kể cả các trường không dùng bằng 0); memory barrier; ghi CMD cuối cùng với protocol=1 và IRQ_EN=0. Không ghi request regs khi BUSY. Sau khi response được ACK, chờ kênh IDLE trước giao dịch tiếp.",
        "0 khi response hợp lệ; lỗi bận/timeout/protocol riêng, không có request ID trên wire."),
    "DD-SEC-004": _dd(
        "rot_verify_image(header_addr, core_id=0xFF, start=false) — API mục tiêu, symbol TBD",
        "OPCODE 0x0101; PARAM[0]=0; PARAM[15:8]=0xFF; ADDR1=fit_addr - region_len, căn 8 byte; region_len = 0x40 + public_key_size nếu đính kèm + 0x40 chữ ký Ed25519, tức 0x80 khi khóa nằm trong efuse và 0xA0 khi đính kèm; ADDR2=0",
        "Sau REPORT(3), GET_VERSION, GET_BOOT_STATE, nạp file FIT đã ký RoT và clean cache; trước bootm",
        "RoT đọc signed load_address và image_size từ header tại ADDR1, hash payload ở DDR, kiểm chữ ký và policy. Request không mang trực tiếp kích thước, thuật toán hoặc request ID. Payload là toàn bộ file FIT Linux (Kernel, DTB, initramfs, metadata), được ký bằng công cụ của RoT (`tools/make_manifest.py` tạo header, `tools/sign_image.py` ký và ghép; `tools/release/rot_image_sign.py` gộp hai bước) với image_type KERNEL (0x07), load_address=entry_address=fit_addr; file ký có dạng header 0x40, public key nếu đính kèm, chữ ký 0x40, rồi FIT. U-Boot đọc header ở đầu file trên QSPI, tính region_len, rồi copy cả file tới fit_addr - region_len để FIT nằm đúng fit_addr. RoT không phân tích FIT, chỉ hash byte. Không dùng FIT_META: RoT-FW đang từ chối FIT_META và KERNEL, INITRD không phải member bundle. Cần nhóm RoT chấp nhận payload KERNEL là FIT và nâng giới hạn image/window cho DDR.",
        "Response VERIFY_IMAGE chỉ có info 4 byte, không trả địa chỉ image. PASS chỉ khi toàn bộ STATUS hợp lệ; bootm phải chạy trên đúng fit_addr là load_address đã ký. Nếu ICD đổi độ dài thì cần chốt lại trước triển khai."),
    "DD-SEC-005": _dd(
        "rot_read_response(expected_len) — API mục tiêu, symbol TBD",
        "STATUS snapshot; RDATA FIFO; RSP_LEN byte; expected_len theo opcode",
        "Chỉ sau STATUS.RSP_READY=1",
        "Đọc STATUS một snapshot; kiểm RSP_LEN >=4, chia hết cho 4, không vượt buffer và đúng opcode; đọc đủ RDATA, kể cả ERROR=1; ghi CTRL.RSP_ACK cả khi ERROR hoặc length sai để trả kênh về IDLE. PASS đòi ERROR=0, ERR_CAT=0, WR_REJECT=0, info word=0 và RSP_LEN đúng. ABI không có request ID.",
        "PASS hoặc mã lỗi tương ứng; response lỗi không cấp quyền handoff."),
    "DD-SEC-006": _dd(
        "rot_wait_ready(timeout_ms) — API mục tiêu, symbol TBD",
        "STATUS.RSP_READY bit1; IRQ_EN=0; timeout TBD_PRODUCT",
        "Sau ghi CMD, trước đọc STATUS/RDATA",
        "U-Boot S-mode dùng polling có giới hạn; RSP_READY là dấu hoàn tất, không dùng RSP_LEN!=0, WFI hay interrupt. BUSY giữ 1 khi response chờ ACK; không xóa response cũ bằng ghi CMD mới.",
        "READY hoặc timeout; không đọc RDATA trước READY."),
    "DD-SEC-007": _dd(
        "rot_abort_after_timeout() — API mục tiêu, symbol TBD",
        "CTRL.ABORT bit0; STATUS.BUSY, RSP_READY, ABORT_PEND; timeout TBD_PRODUCT",
        "Khi chờ BUSY=0 hoặc RSP_READY=1 quá hạn",
        "Nếu kênh BUSY trước CMD quá hạn thì không gửi. Nếu quá hạn sau CMD, ghi ABORT; nếu response đến cùng lúc, đọc/bỏ response và ACK, chờ IDLE nhưng vẫn trả timeout. Không tái dùng header/payload khi kênh còn BUSY. Nhánh race là đề xuất cần RoT/HW chốt (OP-01/07).",
        "Timeout hoặc abort-failed; cả hai đều chặn handoff."),
    "DD-SEC-008": _dd(
        "rot_prepare_dma_buffers(header_range, payload_range) — API mục tiêu, symbol TBD",
        "Header+key+signature và toàn bộ payload tại signed load_address",
        "Trước memory barrier và ghi CMD VERIFY_IMAGE",
        "Đưa cả hai vùng ra DDR để RoT DMA đọc đúng byte; barrier trước CMD. Baseline RISC-V flush_dcache_range là weak no-op; chỉ dùng khi đã chứng minh đường DMA coherent hoặc có cache clean thật. Sau PASS không ghi vào vùng FIT cho tới khi bootm copy xong Kernel, DTB, initramfs; policy KERNEL của RoT không khóa vùng này. Không dùng booti vì booti dời Image vào vùng U-Boot bị khóa. Theo tài liệu giải thích VERIFY_IMAGE của RoT, vùng đang được kiểm tra bị khóa ghi từ lúc RoT bắt đầu kiểm tra; ghi vào vùng bị khóa gây lỗi bus (trên RISC-V là store access fault), nên U-Boot không ghi vào header và FIT trong lúc chờ response, và không ghi vào vùng nạp ban đầu của chính U-Boot (bị khóa until handoff). RoT báo PASS nhưng code chạy khác thì nguyên nhân gần như chắc chắn là cache chưa được flush trước khi gọi.",
        "0 chỉ khi cache/DMA contract đã được xác minh; hiện TBD_HW, không suy PASS từ lời gọi flush."),
    "DD-SEC-009": _dd(
        "rot_security_gate(transaction_result, boot_artifact) — API mục tiêu, symbol TBD",
        "Kết quả cùng giao dịch mailbox đã chờ IDLE; artifact và vùng đã verify",
        "Ngay trước booti/bootm",
        "Chỉ cấp handoff khi REPORT_STAGE_COMPLETE bắt buộc đã thành công, VERIFY_IMAGE trả STATUS/RDATA sạch, buffer không đổi và artifact được boot là artifact đã verify. Không dùng request ID giả; tuần tự kênh IDLE, BUSY, RSP_READY, ACK, IDLE ràng buộc response với giao dịch.",
        "ALLOW hoặc DENY; mặc định DENY."),
    "DD-SEC-010": _dd(
        "rot_fail_closed(error) — API mục tiêu, symbol TBD",
        "Lỗi MMIO, status, timeout, manifest, chữ ký, rollback hoặc profile",
        "Mọi nhánh lỗi secure boot",
        "Ghi ERR_CAT và INFO, không lộ bí mật; không gọi booti/bootm, không fallback sang image dự phòng hay raw booti. Phân loại theo tài liệu RoT: lỗi firmware (MANIFEST, SIGNATURE, ROLLBACK) cần build và ký lại; lỗi cách gọi (RANGE, STATE, DENIED, REQUEST, UNSUPPORTED, LIFECYCLE) thì U-Boot gọi GET_BOOT_STATE và GET_VERSION để ghi chẩn đoán; lỗi phía RoT (WORK_BOUND, INTERNAL, CORE_START) báo nhóm RoT. Sau FAIL, boot state không đổi và RoT đã mở khóa, nên có thể thử lại; việc thử lại do policy sản phẩm quyết định (mặc định không, số lần TBD_PRODUCT) và mỗi lần phải nạp lại cùng image rồi gửi lại VERIFY_IMAGE qua RoT. RoT-FW bản development báo lỗi chữ ký, khóa, phiên bản qua UART rồi vẫn cho chạy; kết quả này không là bằng chứng production PASS.",
        "Trả lỗi và giữ quyền tại U-Boot; không phát hành handoff."),
    "DD-SEC-011": _dd(
        "rot_report_stage_complete(step) — API mục tiêu, symbol TBD",
        "OPCODE 0x0105; PARAM[7:0]=step của stage báo; ADDR1=ADDR2=0; RSP_LEN=4",
        "Giao dịch mailbox đầu tiên của U-Boot sau handoff, trước GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE",
        "U-Boot là bên báo step 3 (chốt 2026-11-23), OpenSBI không dùng mailbox. Theo hướng dẫn RoT mục 6.7, REPORT là giao dịch đầu tiên: gửi ngay sau khởi tạo driver mailbox, PARAM[7:0] là step của U-Boot lấy từ cấu hình board (3 với profile SOVRA ID 3: SPL step2, FIT_META step3, KERNEL step4). Sau REPORT PASS mới gửi GET_VERSION (0x0501, RSP_LEN=20) kiểm protocol=1 và capability VERIFY_IMAGE bit0, rồi GET_BOOT_STATE (0x0102, RSP_LEN=20) kiểm boot_state STEP_3_OK, profile_id và next_step 4. Lỗi report chặn secure boot.",
        "Info 0 và STATUS sạch là thành công; INVALID_STATE, timeout hoặc malformed response đều chặn handoff."),
}


def _scenario(item: dict, objective: str, steps: list[str], expected: str,
              blocked_by: str) -> None:
    item.update(objective=objective, steps=steps, expected=expected,
                blocked_by=blocked_by, precond="Khi có U-Boot RoT client và mô hình mailbox: dùng đúng profile, hợp đồng RoT và vector lỗi đã duyệt; ghi cấu hình, commit, artifact hash và raw log.",
                status="BLOCKED")


def apply_test_scenarios(scenarios: dict) -> None:
    """Replace stale CSU/FIT cases while retaining IDs, trace and evidence fields."""
    st = scenarios["ST"]
    it = scenarios["IT"]
    ut = scenarios["UT"]
    block = ("U-Boot baseline chưa tích hợp RoT client (driver mailbox mới chạy cosim, chưa lên board); RoT-FW "
             "giới hạn image KERNEL 64 KiB và window DDR của profile SOVRA chưa chứa được FIT thật, còn từ chối "
             "FIT_META ở step 3; mailbox base/PMP, cache coherency, timeout, số lần thử lại chưa chốt; VERIFY_IMAGE "
             "length 4/32 còn mâu thuẫn OP-13. Chưa có board evidence.")

    _scenario(st["ST-HW-005"],
        "Kiểm trên board U-Boot dùng MMIO 32-bit, polling RSP_READY và ACK cho mỗi giao dịch RoT; không dùng WFI/IRQ.",
        ["Ghi trace 32-bit MMIO của REPORT_STAGE_COMPLETE và VERIFY_IMAGE; đối chiếu CMD cuối và protocol=1.",
         "Cho RoT trả pass, fail và response sai; xác nhận RSP_ACK xuất hiện cả khi lỗi.",
         "Mất response: xác nhận timeout/ABORT và không có Linux handoff."],
        "Chỉ STATUS sạch và info=0 mới cho tiếp; mọi lỗi, timeout hoặc malformed response đều dừng.", block)
    _scenario(st["ST-SEC-001"],
        "Chứng minh RoT xác thực toàn bộ FIT Linux bằng một VERIFY_IMAGE sau report stage hợp lệ, với RoT manifest bọc ngoài FIT.",
        ["Kiểm GET_BOOT_STATE trả STEP_3_OK và next_step 4 sau REPORT(3).",
         "Copy file FIT đã ký RoT tới fit_addr - region_len (0x80 khi khóa nằm trong efuse); ghi trace VERIFY_IMAGE 0x0101 với ADDR1 bằng địa chỉ đó.",
         "Xác nhận START=0, core_id=0xFF, ADDR2=0 và không gọi bootm trước response PASS.",
         "Sửa một byte lần lượt trong Kernel, DTB, initramfs của FIT; xác nhận mỗi lần RoT trả SIGNATURE_INVALID.",
         "Lặp với file ký kèm public key (region_len 0xA0); xác nhận ADDR1 bằng fit_addr - 0xA0 và RoT trả PASS."],
        "Một VERIFY_IMAGE phủ toàn bộ FIT với cả hai region_len; sửa bất kỳ subimage nào đều bị RoT từ chối và không handoff.", block)
    _scenario(st["ST-SEC-002"],
        "Chứng minh Linux handoff chỉ xảy ra khi cùng giao dịch VERIFY_IMAGE có RSP_READY=1, ERROR/ERR_CAT/WR_REJECT=0, RSP_LEN=4 và info=0.",
        ["Chạy vector FIT ký hợp lệ, ghi STATUS và info raw.",
         "Xác nhận ACK và kênh về IDLE trước handoff; ghi fit_addr đã verify và địa chỉ bootm dùng.",
         "Thay từng bit lỗi và info để xác nhận không handoff.",
         "Ký FIT với load_address khác fit_addr; xác nhận U-Boot từ chối trước VERIFY_IMAGE hoặc trước `bootm`, không boot vùng RoT không xác thực.",
         "Ghi trace bus từ PASS tới khi `bootm` copy xong; xác nhận không có lần ghi nào vào vùng FIT (policy KERNEL không khóa vùng)."],
        "Chỉ vector status/response sạch mới tới Linux; `bootm` dùng đúng vùng RoT đã xác thực; không có request ID trên wire.", block)
    _scenario(st["ST-SEC-003"],
        "Chứng minh chữ ký/rollback lỗi bị từ chối trong RoT-FW production và U-Boot không handoff sau response lỗi.",
        ["Xác nhận RoT-FW được build production; ghi hash firmware và lifecycle.",
         "Dùng FIT sai chữ ký, key không tin cậy và monotonic_version thấp hơn OTP; ghi STATUS/ERR_CAT/info.",
         "Xác nhận U-Boot không gọi booti/bootm và không fallback.",
         "Nếu thử development firmware, đánh dấu riêng kết quả vì development có thể bỏ qua ba verdict xác thực."],
        "Production từ chối ba vector và không handoff; mỗi lần console in một dòng lỗi có STATUS, ERR_CAT, info và nhóm lỗi (firmware, cách gọi, phía RoT) theo bảng phân loại của DD; development PASS không được dùng làm bằng chứng secure boot.", block)
    _scenario(st["ST-SEC-004"],
        "Chứng minh timeout hữu hạn của mailbox RoT dẫn tới ABORT và chặn Linux handoff.",
        ["Cho BUSY giữ 1 trước CMD; xác nhận không gửi CMD và trả timeout.",
         "Cho request đã gửi nhưng không có RSP_READY; xác nhận ghi CTRL.ABORT.",
         "Cho response đến đồng thời ABORT; xác nhận ACK response, chờ IDLE nhưng vẫn trả timeout."],
        "Không có booti/bootm sau timeout; thời gian cụ thể TBD_PRODUCT và race cần RoT/HW chốt.", block)
    _scenario(st["ST-SEC-005"],
        "Kiểm response sai độ dài, ERR_CAT, WR_REJECT hoặc info khác 0 bị từ chối.",
        ["Tạo response RSP_LEN 0/3/8, ERROR=1, ERR_CAT khác 0, WR_REJECT=1 và info khác 0.",
         "Xác nhận U-Boot ACK response và không gọi booti/bootm cho từng vector."],
        "Từng vector bị từ chối, được ACK và không handoff.", block)
    _scenario(st["ST-SEC-006"],
        "Phân biệt tiền kiểm buffer của U-Boot với kiểm header/chữ ký/rollback của RoT.",
        ["Đưa ADDR1 không căn 8 byte hoặc ngoài DDR; xác nhận U-Boot không gửi CMD.",
         "Gửi header 0x40 byte sai magic, header CRC, image_type, key slot hoặc chữ ký; quan sát RoT trả lỗi và U-Boot fail closed.",
         "Thay riêng image_crc32; ghi nhận đây là trường thông tin, không là điều kiện RoT PASS.",
         "Dùng FIT lớn hơn giới hạn image của RoT-FW (CONFIG_ROT_MAX_IMAGE_LEN, hiện 0x10000) hoặc fit_addr ngoài window của profile; xác nhận RoT trả lỗi nhóm cách gọi (RANGE), U-Boot ghi GET_BOOT_STATE vào log và không handoff."],
        "U-Boot chặn tham số/buffer sai; RoT chặn lỗi manifest/chữ ký theo cấu hình production; CRC payload không được dùng làm oracle bảo mật.", block)
    _scenario(st["ST-SEC-008"],
        "Xác nhận U-Boot gửi REPORT_STAGE_COMPLETE(3) như giao dịch mailbox đầu tiên, trước GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE.",
        ["Ghi trace mailbox từ lúc U-Boot nhận handoff; xác nhận giao dịch đầu tiên là opcode 0x0105, PARAM[7:0]=3, ADDR1=ADDR2=0.",
         "Xác nhận GET_VERSION và GET_BOOT_STATE chỉ xuất hiện sau report PASS; boot state trả STEP_3_OK, next_step 4.",
         "Thử report trùng hoặc sai step; xác nhận INVALID_STATE và không handoff."],
        "Report đúng step và là giao dịch đầu tiên; lỗi hoặc report trùng dừng đường secure boot.", block)

    _scenario(it["IT-009"],
        "Kiểm adapter U-Boot và RoT qua register map 0x00..0x24 và một giao dịch đồng bộ.",
        ["Stub BUSY=0; kiểm các lần ghi PARAM 0x04, ADDR1 0x08/0x0C, ADDR2 0x10/0x14, barrier rồi CMD 0x00.",
         "Stub BUSY=1; xác nhận không ghi CMD; tất cả MMIO là 32-bit đơn.",
         "Stub RSP_READY=1; đọc STATUS 0x1C, RDATA 0x24, ACK qua CTRL 0x18."],
        "CMD ghi cuối, không có ghi request khi BUSY, ACK đưa kênh về IDLE.", block)
    _scenario(it["IT-010"],
        "Kiểm Boot Service Client gửi VERIFY_IMAGE cho FIT Linux từ RoT header đặt ngay trước FIT, không gửi trực tiếp kích thước hay thuật toán trên wire.",
        ["Copy file FIT đã ký RoT tới fit_addr - region_len để header, khóa đính kèm nếu có và chữ ký nằm ngay trước FIT; clean cache cả vùng.",
         "Kiểm CMD opcode 0x0101/protocol1/IRQ0; PARAM core_id=0xFF, START=0; ADDR1 trỏ header, ADDR2=0.",
         "Response PASS và FAIL: chỉ PASS status sạch cho Security Gate cấp handoff."],
        "Request đúng ABI và chỉ PASS mới cấp handoff; ADDR1 căn 8 byte và payload bắt đầu đúng fit_addr.", block)
    _scenario(it["IT-011"],
        "Kiểm completion của U-Boot S-mode bằng polling STATUS.RSP_READY, không dùng interrupt/WFI.",
        ["Stub RSP_LEN khác 0 nhưng RSP_READY=0; xác nhận client tiếp tục chờ.",
         "Stub RSP_READY=1; xác nhận đọc một STATUS snapshot, RDATA rồi ACK.",
         "Giữ BUSY=1 đến ACK; xác nhận client không gửi giao dịch mới trước IDLE."],
        "RSP_READY là điều kiện hoàn tất duy nhất; không đọc FIFO sớm hoặc ghi đè response cũ.", block)
    _scenario(it["IT-012"],
        "Kiểm timeout/ABORT và response đến cùng lúc ABORT không thể mở đường handoff.",
        ["Timeout trước CMD: xác nhận không có CMD.",
         "Timeout sau CMD: ghi CTRL.ABORT và chờ BUSY=0.",
         "Đưa RSP_READY cùng lúc ABORT: đọc/bỏ response, ACK, chờ IDLE, vẫn trả timeout.",
         "Xác nhận buffer không tái dùng khi BUSY=1."],
        "Không kẹt kênh và không handoff sau timeout; race handling cần RoT/HW chốt OP-01/07.", block)
    _scenario(it["IT-013"],
        "Kiểm RoT DMA đọc đúng header và payload vừa nạp, gồm byte cuối của mỗi vùng.",
        ["Nạp dữ liệu vào DDR; clean header+key+signature và payload theo signed load_address.",
         "Sau barrier mới ghi CMD; mô hình DMA đọc hai vùng, so với golden bytes.",
         "Chạy negative không clean và kiểm dữ liệu RoT thấy khác khi hệ thống không coherent."],
        "Hai vùng RoT đọc khớp dữ liệu đã ký; lời gọi flush no-op không được coi là PASS.", block)
    _scenario(it["IT-014"],
        "Kiểm REPORT_STAGE_COMPLETE là giao dịch đầu tiên của U-Boot, rồi GET_VERSION, GET_BOOT_STATE, trước VERIFY_IMAGE.",
        ["Kiểm CMD đầu tiên là opcode 0x0105, PARAM là step của U-Boot, ADDR1/ADDR2=0; response dài 4 byte.",
         "Sau report PASS, đọc GET_VERSION (RSP_LEN=20) và GET_BOOT_STATE (RSP_LEN=20); kiểm protocol/capability, profile_id và next_step 4.",
         "Gửi report sau VERIFY_IMAGE hoặc gửi trùng; xác nhận INVALID_STATE."],
        "Report luôn đi trước mọi giao dịch khác; không hardcode step2 từ ví dụ; protocol/capability/profile sai thì DENY.", block)
    it["IT-011"]["title"] = "Kiểm U-Boot hoàn tất giao dịch RoT bằng polling RSP_READY"

    ut_specs = {
        "001": ("Tiền kiểm RoT header và buffer", "Kiểm ADDR1 căn 8 byte, header+key+signature nằm trong DDR, payload tại signed load_address; U-Boot không tự kết luận CRC/chữ ký/rollback.", "U-Boot chỉ trả lỗi tiền điều kiện; lỗi header CRC, chữ ký hoặc rollback thuộc response RoT."),
        "002": ("Register map RoT mailbox", "Đọc/ghi 32-bit tại CMD=0x00, PARAM=0x04, ADDR1=0x08/0x0C, ADDR2=0x10/0x14, CTRL=0x18, STATUS=0x1C, RDATA=0x24; base tham số.", "Mọi phép truy cập đúng offset/độ rộng; quyền S-mode và base còn TBD_HW."),
        "003": ("Trình tự submit", "BUSY=0; ghi PARAM và đủ bốn nửa ADDR, barrier, CMD cuối cùng; BUSY=1 không ghi request.", "CMD[19:16]=1 và IRQ_EN=0; không ghi request khi BUSY."),
        "004": ("Mã hóa VERIFY_IMAGE", "Gửi opcode 0x0101, START=0, core_id=0xFF, ADDR1=header+signature căn 8 byte, ADDR2=0.", "Không gửi size/algorithm/request ID trên wire; RoT tự đọc chúng từ header."),
        "005": ("Đọc response và ACK", "RSP_READY=1; kiểm STATUS snapshot và RSP_LEN=4; đọc info rồi ACK ngay cả khi lỗi/length sai.", "Chỉ ERROR/ERR_CAT/WR_REJECT/info đều 0 và length đúng mới PASS."),
        "006": ("Polling completion", "RSP_LEN>0 nhưng RSP_READY=0 phải chờ; RSP_READY=1 mới đọc RDATA; BUSY giữ đến ACK.", "Không dùng WFI/IRQ; không xóa response cũ bằng CMD mới."),
        "007": ("Timeout và tranh chấp abort", "Timeout trước CMD không gửi; sau CMD gửi ABORT; response cùng lúc được bỏ, ACK, chờ IDLE.", "Cả hai timeout đều DENY; race là đề xuất chờ RoT chốt."),
        "008": ("Cache và DMA visibility", "Clean cả header+signature và payload rồi barrier trước CMD; negative no-op flush không được nhận là pass.", "RoT DMA phải thấy đúng bytes; coherent path hoặc flush thật cần bằng chứng."),
        "009": ("Verdict cùng giao dịch", "Chỉ nhận response trong chu kỳ IDLE, BUSY, RSP_READY, ACK, IDLE; status sạch và buffer chưa đổi.", "Không có request ID; mọi kết quả khác đều DENY."),
        "010": ("Dừng sau lỗi bảo mật", "Lỗi chữ ký, rollback, length hoặc timeout đều không gọi booti/bootm và không fallback raw.", "Mọi lỗi security dừng boot, không dùng verdict cũ."),
        "011": ("Thứ tự report, version và boot state", "REPORT_STAGE_COMPLETE là giao dịch đầu tiên; sau đó GET_VERSION và GET_BOOT_STATE kiểm protocol=1, VERIFY_IMAGE bit0, RSP_LEN=20, profile_id và next_step trước verify.", "Report lỗi hoặc protocol/capability/profile không khớp chặn boot; FIT_BUNDLE bit4 hiện không được quảng bá."),
        "012": ("Mã hóa report stage", "Opcode 0x0105; PARAM[7:0]=step từ profile RoT-FW; ADDR1=ADDR2=0.", "Không có payload trạng thái; không hardcode step2 từ ví dụ profile khác."),
        "013": ("Response report stage", "RSP_READY=1, length=4, status sạch, info=0, ACK rồi mới cho phép giao dịch kế.", "INVALID_STATE/report trùng hoặc malformed response đều dừng."),
        "014": ("Timeout report stage", "Timeout trước/sau CMD, ABORT và response đến cùng lúc; không bỏ qua lỗi vì đang development.", "Timeout/busy dừng secure boot; giá trị timeout còn TBD_PRODUCT."),
        "015": ("Không fallback sau lỗi report và verify", "Stub booti/bootm đếm lời gọi khi report hoặc verify thất bại.", "Hai stub không được gọi sau lỗi; raw fallback bị cấm."),
    }
    # Bước bổ sung theo thiết kế secure boot đã chốt (load_address, region_len, thử lại, vùng FIT sau PASS, log).
    ut_extra = {
        "001": ["Header có load_address khác fit_addr, region_len + image_size tràn số hoặc chồng U-Boot, đích Kernel, FDT, initramfs: trả lỗi, không gửi CMD.",
                "region_len tính từ attach_public_key và public_key_size: 0x80 khi khóa trong efuse, 0xA0 khi đính kèm."],
        "005": ["Response lỗi: dòng log có STATUS, ERR_CAT, info và nhóm lỗi firmware, cách gọi hoặc phía RoT theo bảng phân loại của DD."],
        "008": ["Sau PASS tới khi `bootm` copy xong: harness ghi nhận mọi lần ghi vào vùng FIT; số lần ghi phải bằng 0."],
        "010": ["Policy thử lại N lần (mặc định 0): mỗi lần thử nạp lại cùng file từ QSPI và gửi VERIFY_IMAGE mới; hết N lần thì dừng, không chọn image khác hay raw `booti`."],
    }
    for number, (title, step, expected) in ut_specs.items():
        item = ut[f"UT-SEC-{number}"]
        item.update(title=title, objective=f"Kiểm tra DD-SEC-{number if int(number) <= 11 else '011'}: {step}",
                    precond="Harness MMIO/clock/cache giả và vector theo hợp đồng RoT; cần symbol U-Boot để thực thi.",
                    steps=[step, *ut_extra.get(number, []), "Ghi thứ tự MMIO, giá trị status/info và đường handoff trong log harness."],
                    expected=expected, status="BLOCKED", blocked_by=block)

# Product-side update and recovery contracts. They remain targets until the
# storage layout, rollback/atomicity policy and recovery endpoint are approved.
DD_FIELDS.update({
    "DD-ENV-005": _dd(
        "update_firmware(source, inactive_slot, expected_hash) — target API, symbol TBD",
        "Source buffer, size, signed/approved metadata, target slot and expected SHA-256; exact offsets TBD_PRODUCT",
        "Development profile with update permission; never from default autoboot",
        "Check permission and image type, reject arithmetic overflow and overlap with active/boot-critical ranges, erase/write only inactive slot, read back every byte and hash, then atomically select new slot. On failure preserve active slot and record source, offset and cause. Anti-rollback/version policy must be checked before activation; exact flash layout and atomic marker are TBD_PRODUCT.",
        "SUCCESS only after readback and activation; DENY/IO_ERROR leaves active slot unchanged."),
    "DD-ERR-005": _dd(
        "recovery_dispatch(causes_by_source, boot_policy) — target API, symbol TBD",
        "Ordered allowlist of sources, per-source cause, retry budget and approved recovery target",
        "After every permitted source failed; before any handoff",
        "Append one stable cause per attempted source; do not try any source outside allowlist. When exhausted, print ordered summary and enter approved recovery endpoint. Missing recovery endpoint is a design blocker, not permission to boot an unverified raw image.",
        "RECOVERY_ENTERED or ERROR; no Linux handoff on exhausted sources."),
})
