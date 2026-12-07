#!/usr/bin/env python3
"""Build the eight controlled YAML sources from the reviewed README inventory.

The README owns item IDs and wording. The maps below are proposed decomposition
links and must be reviewed when the inventory changes. No test result is inferred.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from input.sovra_content import (SR_TITLES, SR_CRITERIA, SR_GROUPS, DD_GROUPS, ST_GROUPS, UT_GROUPS,
                                 TEST_ENVIRONMENTS, ENV_NAMES, AT_SCENARIOS as AT_FULL)
from input.sovra_tests_st import SCENARIOS as ST_SCENARIOS
from input.sovra_tests_it import SCENARIOS as IT_SCENARIOS, GROUPS as IT_GROUPS
from input.sovra_tests_ut import SCENARIOS as UT_SCENARIOS
from input.rot_boot_service import DD_FIELDS as ROT_DD_FIELDS, apply_test_scenarios

TEST_SCENARIOS = {"AT": AT_FULL, "ST": ST_SCENARIOS, "IT": IT_SCENARIOS, "UT": UT_SCENARIOS}
apply_test_scenarios(TEST_SCENARIOS)
OUT = ROOT / "yaml"
ID_LINE = re.compile(r"^((?:UR|AD|AT|IT)-\d{3}|(?:SR|DD|ST|UT)-(?:BOOT|ENV|HW|SEC|ERR|DRV|MEM|IMG)-\d{3}): (.+)$")
PUBLIC_ID = re.compile(r"\b(UR|SR|AD|DD|AT|ST|IT|UT)(-[A-Z]+)?-(\d{3})\b")
TYPE = {"UR": "URS", "SR": "SRS", "AD": "SAD", "DD": "DDS", "AT": "ATS", "ST": "STS", "IT": "ITS", "UT": "UTS"}
# V0.1 is frozen in output/release_doc. A later edit needs a new revision.
DRAFT_VERSION = "V0.1"
CREATION_NOTE = "Tạo mới tài liệu thiết kế U-boot theo chuẩn V-model"
EXPECTED_COUNTS = {"UR": 7, "SR": 33, "AD": 16, "DD": 39,
                   "AT": 7, "ST": 33, "IT": 22, "UT": 45}
FILES = {
    "UR": ("urs_user_requirements.yaml", "User-Requirements", "ĐẶC TẢ YÊU CẦU NGƯỜI DÙNG U-BOOT"),
    "SR": ("srs_system_requirements.yaml", "System-Requirements", "ĐẶC TẢ YÊU CẦU HỆ THỐNG U-BOOT"),
    "AD": ("sad_sw_architecture.yaml", "SW-Software-Spec", "ĐẶC TẢ PHẦN MỀM U-BOOT"),
    "DD": ("dds_sw_detailed_design.yaml", "SW-Software-Detailed-Design", "THIẾT KẾ CHI TIẾT PHẦN MỀM U-BOOT"),
    "AT": ("ats_acceptance_test_specification.yaml", "Acceptance-Test-Specification", "ĐẶC TẢ KIỂM THỬ NGHIỆM THU U-BOOT"),
    "ST": ("sts_system_test_specification.yaml", "System-Test-Specification", "ĐẶC TẢ KIỂM THỬ HỆ THỐNG U-BOOT"),
    "IT": ("its_integration_test_specification.yaml", "Integration-Test-Specification", "ĐẶC TẢ KIỂM THỬ TÍCH HỢP U-BOOT"),
    "UT": ("uts_unit_test_specification.yaml", "Unit-Test-Specification", "ĐẶC TẢ KIỂM THỬ ĐƠN VỊ U-BOOT"),
}


def draft_created_on(path: Path) -> str:
    """Keep the first draft's creation date across document regeneration."""
    if not path.is_file():
        return str(date.today())
    previous = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(previous, dict) or previous.get("status") != "Draft" or previous.get("version") != DRAFT_VERSION:
        raise ValueError(f"Refusing to overwrite a non-{DRAFT_VERSION} draft: {path}")
    history = previous.get("history")
    if not isinstance(history, list) or len(history) != 1 or history[0].get("version") != DRAFT_VERSION:
        raise ValueError(f"Draft must have one creation-history entry: {path}")
    created_on = str(history[0].get("date", ""))
    date.fromisoformat(created_on)
    return created_on


def public_id(value: str) -> str:
    """Convert internal stage IDs to the public U-Boot namespace."""
    def replace(match: re.Match[str]) -> str:
        stage, qualifier, number = match.groups()
        public_stage = {"AD": "SWS", "DD": "SDD"}.get(stage, stage)
        return f"UBOOT-{public_stage}{qualifier or ''}-{number}"
    return PUBLIC_ID.sub(replace, value)


def publicize(value):
    if isinstance(value, str):
        return public_id(value)
    if isinstance(value, list):
        return [publicize(item) for item in value]
    if isinstance(value, dict):
        return {key: publicize(item) for key, item in value.items()}
    return value


def codes(value: str) -> list[str]:
    """Expand compact hand-reviewed mappings, e.g. SR-BOOT-001..003."""
    found = []
    for word in value.split():
        if ".." in word:
            left, right = word.split("..")
            stem, start = left.rsplit("-", 1)
            end = int(right)
            found.extend(f"{stem}-{i:03}" for i in range(int(start), end + 1))
        else:
            found.append(word)
    return found


# Child to parent. An item may serve several parents when the design genuinely
# contributes to each. The mapping is intentionally explicit and checked below.
UR_SR = {
    "UR-001": "SR-BOOT-001..003 SR-BOOT-006..008 SR-HW-001..002 SR-ENV-001 SR-ERR-001..002",
    "UR-002": "SR-BOOT-004 SR-HW-003 SR-BOOT-006..008 SR-ERR-001..002",
    "UR-003": "SR-BOOT-005 SR-HW-004 SR-ENV-001 SR-ERR-002",
    "UR-004": "SR-ENV-006 SR-HW-002..003 SR-ERR-001..002",
    "UR-005": "SR-ENV-001..004 SR-HW-002 SR-ERR-003",
    "UR-006": "SR-HW-005 SR-SEC-001..008 SR-BOOT-008 SR-ERR-004..005",
    "UR-007": "SR-ENV-005 SR-ERR-001..005 SR-ERR-006",
}

AD_SR = {
    "AD-001": "SR-BOOT-001 SR-HW-005",
    "AD-002": "SR-BOOT-002",
    "AD-003": "SR-BOOT-003..005 SR-ENV-001 SR-ENV-005",
    "AD-004": "SR-ENV-001..004 SR-ENV-006",
    "AD-005": "SR-HW-001..004 SR-BOOT-003..005",
    "AD-006": "SR-BOOT-003..008 SR-ERR-002",
    "AD-007": "SR-SEC-001..007 SR-ERR-004",
    "AD-008": "SR-HW-005 SR-SEC-001..006 SR-SEC-008 SR-ERR-005",
    "AD-009": "SR-BOOT-001..008",
    "AD-010": "SR-BOOT-006 SR-SEC-006",
    "AD-011": "SR-BOOT-003 SR-HW-002",
    "AD-012": "SR-ERR-001..006 SR-ENV-005 SR-SEC-003..004 SR-SEC-007",
    "AD-013": "SR-HW-001 SR-ERR-003",
    "AD-014": "SR-BOOT-007 SR-ERR-004",
    "AD-015": "SR-ENV-001 SR-ENV-005 SR-BOOT-003..005",
    "AD-016": "SR-HW-005 SR-SEC-001..008",
}
DD_AD = {
    "DD-BOOT-001": "AD-001 AD-009",
    "DD-BOOT-002": "AD-003 AD-015",
    "DD-BOOT-003": "AD-003 AD-005 AD-006 AD-011",
    "DD-BOOT-004": "AD-003 AD-005 AD-006",
    "DD-BOOT-005": "AD-003 AD-005 AD-006",
    "DD-BOOT-006": "AD-006 AD-010",
    "DD-BOOT-007": "AD-009 AD-014",
    "DD-BOOT-008": "AD-006 AD-007",
    "DD-ENV-001": "AD-004 AD-015",
    "DD-ENV-002": "AD-004",
    "DD-ENV-003": "AD-004",
    "DD-ENV-004": "AD-004 AD-015",
    "DD-ENV-005": "AD-004 AD-005",
    "DD-DRV-001": "AD-005 AD-013",
    "DD-DRV-002": "AD-005 AD-011",
    "DD-DRV-003": "AD-005",
    "DD-DRV-004": "AD-005",
    "DD-DRV-005": "AD-002 AD-005",
    "DD-MEM-001": "AD-010",
    "DD-MEM-002": "AD-011",
    "DD-MEM-003": "AD-006 AD-010",
    "DD-IMG-001": "AD-006 AD-007",
    "DD-IMG-002": "AD-006 AD-007",
    "DD-SEC-001": "AD-007",
    "DD-SEC-002": "AD-008",
    "DD-SEC-003": "AD-008 AD-016",
    "DD-SEC-004": "AD-008 AD-016",
    "DD-SEC-005": "AD-008 AD-007",
    "DD-SEC-006": "AD-008",
    "DD-SEC-007": "AD-008 AD-012",
    "DD-SEC-008": "AD-008 AD-010",
    "DD-SEC-009": "AD-007",
    "DD-SEC-010": "AD-007 AD-012 AD-014",
    "DD-SEC-011": "AD-008 AD-016",
    "DD-ERR-001": "AD-012 AD-003",
    "DD-ERR-002": "AD-012 AD-006",
    "DD-ERR-003": "AD-012 AD-013",
    "DD-ERR-004": "AD-012 AD-015",
    "DD-ERR-005": "AD-012",
}

# Direct Detail Design -> System Requirement allocation.  This relation must
# not be inferred as the union of every SR satisfied by a parent AD: an AD is
# intentionally broad, while one DD implements a narrow behavior.
DD_SR = {
    "DD-BOOT-001": "SR-BOOT-001 SR-BOOT-002",
    "DD-BOOT-002": "SR-ENV-001 SR-ENV-005",
    "DD-BOOT-003": "SR-BOOT-003 SR-HW-002 SR-ERR-002",
    "DD-BOOT-004": "SR-BOOT-004 SR-HW-003 SR-ERR-001",
    "DD-BOOT-005": "SR-BOOT-005 SR-ERR-001",
    "DD-BOOT-006": "SR-BOOT-006",
    "DD-BOOT-007": "SR-BOOT-007 SR-ERR-004",
    "DD-BOOT-008": "SR-BOOT-008",
    "DD-ENV-001": "SR-ENV-001 SR-ENV-002",
    "DD-ENV-002": "SR-ENV-003",
    "DD-ENV-003": "SR-ENV-004",
    "DD-ENV-004": "SR-ENV-002 SR-ENV-005",
    "DD-ENV-005": "SR-ENV-006",
    "DD-DRV-001": "SR-HW-001 SR-ERR-003",
    "DD-DRV-002": "SR-HW-002 SR-ERR-001",
    "DD-DRV-003": "SR-HW-003 SR-ERR-001",
    "DD-DRV-004": "SR-BOOT-005 SR-ERR-001",
    "DD-DRV-005": "SR-HW-004",
    "DD-MEM-001": "SR-BOOT-006",
    "DD-MEM-002": "SR-BOOT-003 SR-HW-002 SR-ENV-003",
    "DD-MEM-003": "SR-BOOT-006 SR-SEC-006",
    "DD-IMG-001": "SR-BOOT-008 SR-SEC-005 SR-SEC-006",
    "DD-IMG-002": "SR-BOOT-008 SR-SEC-005 SR-SEC-007",
    "DD-SEC-001": "SR-SEC-006",
    "DD-SEC-002": "SR-HW-005",
    "DD-SEC-003": "SR-SEC-001 SR-SEC-005",
    "DD-SEC-004": "SR-SEC-001 SR-SEC-006",
    "DD-SEC-005": "SR-SEC-002 SR-SEC-003 SR-SEC-005",
    "DD-SEC-006": "SR-SEC-004 SR-ERR-005",
    "DD-SEC-007": "SR-SEC-004 SR-ERR-005",
    "DD-SEC-008": "SR-SEC-006",
    "DD-SEC-009": "SR-SEC-002 SR-SEC-003 SR-SEC-005",
    "DD-SEC-010": "SR-SEC-003 SR-SEC-007 SR-ERR-004",
    "DD-SEC-011": "SR-SEC-008",
    "DD-ERR-001": "SR-ERR-001 SR-ENV-005",
    "DD-ERR-002": "SR-ERR-002 SR-ERR-004",
    "DD-ERR-003": "SR-ERR-003",
    "DD-ERR-004": "SR-ENV-005 SR-ERR-004 SR-ERR-005",
    "DD-ERR-005": "SR-ERR-006",
}

DD_BASELINE_MAPPED = {
    "DD-BOOT-002", "DD-BOOT-003", "DD-ENV-002", "DD-DRV-001",
    "DD-DRV-002", "DD-MEM-001", "DD-MEM-002", "DD-ERR-003", "DD-ERR-004",
}
DD_TARGET_BLOCKED = {
    "DD-BOOT-004", "DD-BOOT-005", "DD-DRV-003", "DD-DRV-004",
    "DD-DRV-005", "DD-IMG-001", "DD-IMG-002",
    *{f"DD-SEC-{i:03}" for i in range(1, 12)},
}


def dd_status(item_id: str) -> tuple[str, str]:
    if item_id in DD_BASELINE_MAPPED:
        return ("BASELINE_MAPPED",
                "Có vị trí mã/cấu hình trong baseline; được phép soạn test nhưng verdict vẫn cần evidence thực thi.")
    if item_id in DD_TARGET_BLOCKED:
        return ("TARGET_BLOCKED",
                "Thiết kế mục tiêu chưa có implementation hoặc hợp đồng đã duyệt; không sinh test tự động cho baseline hiện hành.")
    return ("PARTIAL_TBD",
            "Thiết kế mới hoàn thiện một phần hoặc còn thiếu symbol/giá trị biên; chỉ giữ trace, chưa sinh test tự động.")
IT_AD = {
    "IT-001": "AD-001 AD-009", "IT-002": "AD-003 AD-004 AD-015",
    "IT-003": "AD-005 AD-013", "IT-004": "AD-005 AD-011",
    "IT-005": "AD-005", "IT-006": "AD-005",
    "IT-007": "AD-002 AD-003 AD-006", "IT-008": "AD-006 AD-010 AD-014",
    "IT-009": "AD-008 AD-016", "IT-010": "AD-007 AD-008 AD-016",
    "IT-011": "AD-008", "IT-012": "AD-008 AD-012",
    "IT-013": "AD-008 AD-010", "IT-014": "AD-016",
    "IT-015": "AD-006 AD-007", "IT-016": "AD-007 AD-012",
    "IT-017": "AD-004", "IT-018": "AD-003 AD-012 AD-015",
    "IT-019": "AD-014", "IT-020": "AD-001 AD-002 AD-009",
    "IT-021": "AD-004 AD-005", "IT-022": "AD-003 AD-012 AD-015",
}


def parse_readme() -> dict[str, dict[str, str]]:
    items: dict[str, dict[str, str]] = defaultdict(dict)
    for line in (ROOT / "input/README.md").read_text(encoding="utf-8").splitlines():
        match = ID_LINE.match(line)
        if match:
            item_id, text = match.groups()
            items[item_id.split("-")[0]][item_id] = text
    return items


def reverse_map(raw: dict[str, str], inventory: dict[str, dict[str, str]], child: str, parent: str) -> dict[str, list[str]]:
    result: dict[str, list[str]] = defaultdict(list)
    assert set(raw) == set(inventory[child]), (child, "unmapped child", set(inventory[child]) - set(raw))
    for child_id, value in raw.items():
        for parent_id in codes(value):
            assert parent_id in inventory[parent], (child_id, parent_id)
            result[child_id].append(parent_id)
    assert set(inventory[parent]) <= {p for parents in result.values() for p in parents}, (parent, "no child")
    return result


def test_links(items: dict[str, dict[str, str]]) -> dict[str, dict[str, list[str]]]:
    links = {kind: {} for kind in TYPE}
    for i in range(1, len(items["UR"]) + 1):
        links["AT"][f"AT-{i:03}"] = [f"UR-{i:03}"]
    for test_id in items["ST"]:
        links["ST"][test_id] = [test_id.replace("ST-", "SR-", 1)]
    links["IT"] = reverse_map(IT_AD, items, "IT", "AD")
    for test_id in items["UT"]:
        parent = test_id.replace("UT-", "DD-", 1)
        if parent in items["DD"]:
            links["UT"][test_id] = [parent]
        elif test_id == "UT-DRV-006":
            links["UT"][test_id] = ["DD-DRV-004"]
        elif test_id.startswith("UT-SEC-"):
            n = int(test_id[-3:])
            links["UT"][test_id] = [f"DD-SEC-{min(n, 11):03}"]
        elif test_id == "UT-ERR-006":
            links["UT"][test_id] = ["DD-ERR-005"]
        elif test_id == "UT-ERR-005":
            links["UT"][test_id] = ["DD-ERR-004"]
        else:
            raise ValueError(f"Unmapped test: {test_id}")
    for test, parent in (("AT", "UR"), ("ST", "SR"), ("IT", "AD"), ("UT", "DD")):
        assert set(links[test]) == set(items[test])
        assert all(p in items[parent] for parents in links[test].values() for p in parents)
        covered = {p for parents in links[test].values() for p in parents}
        # Only DD with a verified baseline implementation require executable UT.
        # TARGET_BLOCKED/PARTIAL_TBD DD remain visible in the catalogue but must
        # not be represented as runnable PASS evidence.
        required = set(items[parent])
        if test == "UT":
            required = DD_BASELINE_MAPPED & required
        assert required <= covered, (parent, "no test", required - covered)
    return links


def readiness(item_id: str, wording: str) -> str:
    if item_id in {"ST-ENV-003", "ST-ENV-004", "IT-017"}:
        return "NOT RUN: baseline Environment đã chốt external SPI NOR bus 1/CS 0 tại 0x00700000 và 0x00780000; chỉ thử ghi/persistence sau khi xác nhận đúng board, chip và quyền thao tác."
    if item_id == "AT-003" or any(x in item_id for x in ("-SEC-",)) or re.search(r"RoT|CSU|Secure Boot|xác thực bảo mật|mailbox", wording, re.I):
        return "BLOCKED: Boot Service đã có opcode và register map; còn thiếu U-Boot client, profile RoT-FW chạy được, base/PMP, cache/DMA, timeout, key policy và test vector được duyệt."
    if re.search(r"eMMC|MAC/PHY|TFTP/DHCP", wording, re.I):
        return "BLOCKED: cần controller, Device Tree, driver, cấu hình profile và phần cứng tương ứng được xác nhận."
    if re.search(r"network.*debug|debug.*network|nạp firmware qua network", wording, re.I):
        return "BLOCKED: cần bật quyền debug, cấu hình network load và test image; không được dùng network làm boot source sản phẩm."
    return "NOT RUN: đặc tả dự thảo; cần bằng chứng trên đúng cấu hình trước khi kết luận đạt."


def detail(item_id: str) -> str:
    if item_id == "DD-MEM-002":
        return "BASELINE_CONFIG: PS QSPI chứa boot artifact; Environment của baseline này dùng external SPI NOR bus 1/CS 0 tại 0x00700000 và 0x00780000. Cặp 0x03fc0000/0x03fe0000 thuộc layout QSPI khác và không được dùng để test Environment của baseline hiện hành. Mọi phép ghi vẫn cần xác nhận đúng board/chip trước khi chạy."
    if item_id == "DD-ENV-002":
        return "BASELINE_CONFIG: dùng external SPI NOR bus 1/CS 0, primary offset 0x00700000, redundant offset 0x00780000, ENV_SIZE 0x20000 và sector 0x10000 theo cấu hình hiện hành. Cặp 0x03fc0000/0x03fe0000 không áp dụng cho backend Environment này. Chưa coi persistence là PASS nếu chưa có reset/readback evidence trên đúng board."
    if item_id.startswith(("DD-BOOT-003", "DD-DRV-002")):
        return "Boot artifact nằm trên QSPI; offset, kích thước và vùng DDR phải đối chiếu với board revision trước khi đóng thiết kế. Đường raw QSPI được mô tả riêng với các profile khác."
    if item_id.startswith(("DD-ENV-",)):
        return "Baseline dùng Environment trên SPI NOR. Quy tắc slot, CRC, readback và recovery phải được kiểm chứng khi ghi trên thiết bị thử nghiệm được phép."
    if item_id.startswith(("DD-SEC-",)):
        return "Register map và opcode Boot Service đã được mô tả; base/PMP, timeout, cache coherence và giới hạn image của RoT-FW còn TBD. U-Boot chưa có RoT client trong baseline; không kết luận PASS runtime từ đặc tả này."
    if item_id.startswith(("DD-DRV-003", "DD-DRV-004", "DD-BOOT-004", "DD-BOOT-005")):
        return "Đây là thiết kế mục tiêu có điều kiện; profile hiện hành tắt MMC và network. Cần bổ sung controller, Device Tree, driver và bằng chứng trên board."
    if item_id.startswith(("DD-IMG-", "DD-BOOT-008")):
        return "Baseline bật FIT/FIT_SIGNATURE trong cấu hình nhưng đường QSPI mặc định gọi booti cho Linux Image raw; chưa thể tuyên bố verified boot của đường này."
    return "Giá trị triển khai cụ thể và tiêu chí biên phải được đối chiếu với spec đầu vào, cấu hình U-Boot và revision phần cứng trước khi phê duyệt."


def vectors_for(wording: str) -> tuple[str, str]:
    """Select concrete positive/negative vectors without inventing hardware values."""
    w = wording.casefold()
    if "opensbi" in w or "thông tin handoff" in w or "u-boot startup" in w:
        return ("Chuẩn bị boot hart ID, FDT pointer và privilege mode hợp lệ tại ranh giới từ OpenSBI sang U-Boot.",
                "Thử FDT pointer null/sai header và thông tin handoff ngoài hợp đồng; xác nhận U-Boot phát hiện trước khi sử dụng.")
    if "khởi tạo" in w and any(x in w for x in ("phần cứng", "trạng thái u-boot", "môi trường thực thi")):
        return ("Chuẩn bị board/profile hợp lệ và ghi log trạng thái console, Environment cùng từng driver bắt buộc.",
                "Gây lỗi khởi tạo một thành phần bắt buộc; xác nhận nhánh boot phụ thuộc bị chặn và lỗi được giữ nguyên.")
    if any(x in w for x in ("rot", "csu", "mailbox", "verify_image", "secure boot", "xác thực")):
        return ("Chuẩn bị image hợp lệ và verdict PASS theo ICD đã duyệt.",
                "Thử verdict FAIL, response sai độ dài, BUSY và timeout; ghi register trace và xác nhận handoff bị chặn.")
    if "emmc" in w:
        return ("Chuẩn bị eMMC có partition và image hợp lệ theo layout đã duyệt.",
                "Thử thiếu controller, partition sai và lỗi đọc block; ghi mã lỗi và xác nhận không handoff.")
    if any(x in w for x in ("ethernet", "network", "tftp", "dhcp")):
        return ("Chuẩn bị MAC/PHY, DHCP/TFTP và image hợp lệ theo boot policy đã duyệt.",
                "Thử link down, DHCP timeout và tải image lỗi; đối chiếu fallback được phép.")
    if "environment" in w or "biến môi trường" in w:
        return ("Chuẩn bị Environment hợp lệ và lưu snapshot các biến trước khi thay đổi.",
                "Thử CRC sai, giá trị ngoài allowlist và reset; kiểm tra lựa chọn bản hợp lệ và recovery.")
    if "qspi" in w or "spi nor" in w:
        return ("Chuẩn bị image và offset QSPI hợp lệ theo layout đã duyệt.",
                "Thử offset ngoài vùng, đọc lỗi và image hỏng trên test media; xác nhận không handoff sai.")
    if "uart" in w or "console" in w:
        return ("Kết nối UART logger và ghi toàn bộ boot log hoặc thao tác console.",
                "Thử lệnh không hợp lệ hoặc lỗi truyền nhận; kiểm tra thông báo và khả năng tiếp tục tương tác.")
    if any(x in w for x in ("handoff", "kernel", "dtb", "initramfs", "linux")):
        return ("Chuẩn bị Kernel, DTB, initramfs và bootargs hợp lệ; ghi địa chỉ và kích thước.",
                "Thử thiếu DTB, image hỏng hoặc vùng nhớ chồng lấn; kiểm tra điều kiện chặn trước handoff.")
    return ("Chuẩn bị input hợp lệ và cấu hình kiểm thử theo mục tiêu của test case.",
            "Thử input lỗi và điều kiện biên tương ứng; ghi trạng thái và mã lỗi.")


def expected_for(wording: str) -> str:
    w = wording.casefold()
    if "opensbi" in w or "thông tin handoff" in w or "u-boot startup" in w:
        return "U-Boot nhận đúng a0/a1 và bắt đầu ở S-mode với FDT hợp lệ; input handoff sai bị phát hiện trước khi dereference hoặc chuyển sang boot policy."
    if "khởi tạo" in w and any(x in w for x in ("phần cứng", "trạng thái u-boot", "môi trường thực thi")):
        return "Console, Environment và driver bắt buộc của profile đạt trạng thái sẵn sàng trước khi đọc artifact; lỗi init chặn đúng nhánh phụ thuộc."
    if any(x in w for x in ("rot", "csu", "mailbox", "verify_image", "secure boot", "xác thực")):
        return "Verdict hợp lệ cho phép tiếp tục đúng policy; FAIL, response sai hoặc timeout bị phát hiện và chặn handoff/fallback không được phép."
    if "emmc" in w:
        return "Image từ eMMC được đọc và boot khi controller, partition và image hợp lệ; lỗi đọc hoặc thiếu thiết bị được báo và không handoff sai."
    if any(x in w for x in ("ethernet", "network", "tftp", "dhcp")):
        return "Đường network tải image hợp lệ khi link và dịch vụ sẵn sàng; link down, timeout hoặc image lỗi không dẫn tới handoff sai."
    if "environment" in w or "biến môi trường" in w:
        return "Giá trị được phép được dùng đúng boot policy và tồn tại sau reset khi yêu cầu; CRC sai hoặc giá trị cấm không được chọn."
    if "qspi" in w or "spi nor" in w:
        return "Đọc đúng image tại vùng QSPI được duyệt; lỗi đọc, offset ngoài vùng hoặc image hỏng dừng trước handoff."
    if "uart" in w or "console" in w:
        return "Console ghi đúng trạng thái và lỗi, nhận lệnh hợp lệ trong profile phát triển; thao tác sai được báo rõ."
    if any(x in w for x in ("handoff", "kernel", "dtb", "initramfs", "linux")):
        return "Kernel nhận đúng DTB, bootargs và image hợp lệ khi handoff; thiếu thành phần hoặc vùng nhớ sai bị chặn trước handoff."
    return "Output và trạng thái đúng theo mục tiêu test; input lỗi được phát hiện và xử lý theo thiết kế được duyệt."


UR_ACCEPTANCE = {
    "UR-001": "Khi cấp nguồn hoặc reset, Linux được đưa vào hoạt động; lỗi khởi động không được báo là thành công.",
    "UR-002": "Có thể theo dõi tiến trình, phân biệt thành công/thất bại và nhận thông tin lỗi phục vụ chẩn đoán.",
    "UR-003": "Phần mềm không hợp lệ bị từ chối trước khi thực thi và không được chuyển quyền điều khiển.",
    "UR-004": "Kỹ sư có thể chọn cấu hình, theo dõi và chẩn đoán trong phạm vi quyền được cấp; thao tác ngoài quyền bị từ chối.",
}
AT_SCENARIOS = {
    "AT-001": (
        ["Chuẩn bị thiết bị và bộ boot artifact thuộc cấu hình thử đã được nhận dạng; ghi mã phiên bản và hash phần mềm.",
         "Bật nguồn hoặc reset thiết bị và quan sát quá trình khởi động của hệ điều hành Linux.",
         "Thử một tình huống khởi động thất bại đã được duyệt; xác nhận không báo thành công sai."],
        "Sau khi bật nguồn hoặc reset, thiết bị khởi động được hệ điều hành Linux; tình huống lỗi không được báo là thành công."),
    "AT-002": (
        ["Chuẩn bị một lần khởi động thành công và một tình huống lỗi có thể tái tạo.",
         "Quan sát thông tin trạng thái qua kênh dành cho người vận hành đã được duyệt.",
         "Đối chiếu thông tin lỗi với tình huống đã tạo và ghi lại bằng chứng."],
        "Người vận hành phân biệt được thành công và thất bại, đồng thời xác định được nguyên nhân lỗi theo danh mục được duyệt."),
    "AT-003": (
        ["Chuẩn bị phần mềm được phép và phần mềm không được phép theo chính sách bảo mật đã duyệt.",
         "Thử khởi động cả hai trường hợp trên cùng board revision và boot profile.",
         "Ghi trạng thái từ chối và xác nhận không chuyển quyền thực thi cho phần mềm không được phép."],
        "Phần mềm được phép tiếp tục theo chính sách; phần mềm không được phép bị từ chối trước khi thực thi."),
    "AT-004": (
        ["Chuẩn bị cấu hình phát triển và quyền thao tác đã được duyệt.",
         "Thay đổi một tùy chọn được phép và dùng thông tin chẩn đoán để nhận biết kết quả.",
         "Thử một thao tác ngoài quyền và xác nhận thao tác bị từ chối."],
        "Người phát triển cấu hình và chẩn đoán được trong phạm vi quyền; thao tác ngoài quyền không có hiệu lực."),
}

UR_ACCEPTANCE.update({
    "UR-001": "QSPI được chọn, artifact QSPI đã nhận dạng đưa hệ thống tới dấu mốc Linux; image lỗi không được handoff.",
    "UR-002": "eMMC được chọn, artifact eMMC đã nhận dạng đưa hệ thống tới dấu mốc Linux; lỗi đọc hoặc image lỗi phải dừng.",
    "UR-003": "Trong profile debug, tải file TFTP vào vùng RAM đã duyệt và đọc lại đúng hash; không tự boot file tải.",
    "UR-004": "Chỉ ghi vùng firmware được duyệt; đọc lại đúng hash hoặc trả lỗi và thực hiện phục hồi đã duyệt.",
    "UR-005": "Người đủ quyền đọc, sửa, lưu và đọc lại Environment sau reset; quyền không đủ bị từ chối.",
    "UR-006": "Các thành phần trong phạm vi policy được xác thực đúng key, version và hash; thành phần lỗi không được thực thi.",
    "UR-007": "Từng nguồn lỗi có nguyên nhân riêng; hết nguồn được phép thì vào recovery, không báo boot thành công.",
})

UR_TITLES_NEW = {
 "UR-001": "Boot Linux từ QSPI Flash", "UR-002": "Boot Linux từ eMMC",
 "UR-003": "Hỗ trợ tftpboot trong quá trình phát triển", "UR-004": "Cập nhật firmware trong quá trình phát triển",
 "UR-005": "Thay đổi biến môi trường U-Boot", "UR-006": "Bảo mật quá trình boot từ U-boot lên Linux",
 "UR-007": "Xử lý lỗi và recovery khi boot thất bại",
}
AT_SCENARIOS.clear()
for number in range(1, 8):
    ur = f"UR-{number:03}"
    AT_SCENARIOS[f"AT-{number:03}"] = ([f"Chuẩn bị profile, nguồn và artifact phục vụ {UR_TITLES_NEW[ur]}; lưu hash và cấu hình.",
        "Chạy tình huống hợp lệ trên board; ghi UART, trạng thái lưu trữ và dấu mốc Linux nếu có.",
        "Chạy tình huống lỗi hoặc thiếu quyền; xác nhận không handoff sai và lưu nguyên nhân."],
        UR_ACCEPTANCE[ur])


# Host source-contract tests that can execute without modifying or programming
# U-Boot. They prove reviewed source/configuration facts, not board runtime.
UT_BASELINE_SCENARIOS = {
    "UT-BOOT-002": {
        "objective": "Kiểm tra cấu hình boot menu chỉ chọn các nguồn được baseline cho phép.",
        "steps": [
            "Đọc board Environment, board header và autoboot source từ checkout U-Boot được chỉ định.",
            "Xác nhận QSPI gọi `boot_qspi`, eMMC trả unavailable/false và console là lựa chọn phát triển.",
            "Xác nhận autoboot lấy `bootcmd` từ Environment thay vì hard-code nguồn ngoài policy.",
        ],
        "expected": "Cấu hình mặc định chỉ chọn QSPI; eMMC menu trả false. Test tĩnh này không chứng minh bootcmd/boot_targets bị từ chối khi người dùng sửa, nên không dùng làm PASS cho runtime allowlist.",
    },
    "UT-BOOT-003": {
        "objective": "Kiểm tra hợp đồng source và cấu hình của nhánh raw QSPI trước Linux handoff.",
        "steps": [
            "Đọc các biến địa chỉ QSPI và định nghĩa `check_dtb`, `check_kernel`, `get_rootfs_size`, `boot_qspi`.",
            "Xác nhận DTB/Image/initramfs được kiểm tra trước các lệnh copy sang DDR.",
            "Xác nhận `booti` chỉ nằm sau chuỗi điều kiện và mọi đường trả về gọi `boot_fail`.",
        ],
        "expected": "Địa chỉ nguồn và thứ tự check-copy-handoff đúng baseline; nhánh trả về gọi boot_fail. Test tĩnh không chứng minh kích thước hợp lệ, không chứng minh kiểm overflow/range/overlap hoặc Linux boot thành công.",
    },
    "UT-ENV-002": {
        "objective": "Kiểm tra cấu hình và logic source của redundant Environment trên external SPI NOR.",
        "steps": [
            "Đọc defconfig và xác nhận bus 1/CS 0, ENV_SIZE, sector, primary/redundant offset.",
            "Đọc `env/sf.c`; xác nhận load đọc hai copy, save ghi copy mới và có readback.",
            "Xác nhận backend đăng ký cả callback load và save.",
        ],
        "expected": "Source/config dùng 0x00700000 và 0x00780000 trên bus 1/CS 0, có redundant selection và readback source path.",
    },
    "UT-DRV-001": {
        "objective": "Kiểm tra hợp đồng cấu hình UART console của board baseline.",
        "steps": [
            "Đọc Device Tree và board hook của checkout U-Boot.",
            "Xác nhận `chosen/stdout-path` trỏ `uart0`, UART dùng SiFive binding và tốc độ 115200.",
            "Xác nhận board hook phát thông tin nhận dạng board qua console.",
        ],
        "expected": "Device Tree và board hook giữ cấu hình console UART baseline; phép kiểm host chưa thực thi putc/getc/setbrg trong serial_sifive.c và không chứng minh truyền nhận hay xử lý lỗi clock trên board.",
    },
    "UT-DRV-002": {
        "objective": "Kiểm tra hợp đồng cấu hình hai SPI controller và SPI-NOR driver của baseline.",
        "steps": [
            "Đọc Device Tree và defconfig của checkout U-Boot.",
            "Xác nhận PS QSPI chứa artifact, external SiFive SPI chứa Environment và mỗi controller có flash node riêng.",
            "Xác nhận SPI, SPI-mem, SPI-NOR và các driver cần thiết được bật.",
        ],
        "expected": "Hai controller và hai vai trò lưu trữ không bị đồng nhất; các option driver bắt buộc đều bật. Test tĩnh chưa gọi zynqmp_qspi_exec_op hoặc sifive_spi_exec_op để đo truyền dữ liệu/lỗi.",
    },
    "UT-MEM-001": {
        "objective": "Kiểm tra các địa chỉ đích runtime nằm trong DDR và có thứ tự hợp lệ.",
        "steps": [
            "Đọc DDR range từ Device Tree và địa chỉ Kernel/FDT/initramfs từ board Environment.",
            "Chuyển giá trị sang số nguyên và kiểm tra tất cả nằm trong DDR.",
            "Xác nhận thứ tự Kernel < FDT < initramfs và mỗi địa chỉ page-aligned.",
        ],
        "expected": "0x81000000, 0x82000000 và 0x84000000 nằm trong DDR 0x80000000..0xffffffff, tăng dần và page-aligned.",
    },
    "UT-MEM-002": {
        "objective": "Kiểm tra PS QSPI artifact layout tách biệt external SPI-NOR Environment layout.",
        "steps": [
            "Đọc PS QSPI aperture và external SPI node từ Device Tree.",
            "Đối chiếu ba địa chỉ artifact với PS QSPI aperture.",
            "Đối chiếu hai Environment offset với external SPI-NOR bus 1/CS 0.",
        ],
        "expected": "Artifact thuộc PS QSPI aperture; Environment dùng offset dưới 8 MiB trên external SPI bus 1/CS 0.",
    },
    "UT-ERR-003": {
        "objective": "Kiểm tra source path ghi lý do lỗi ổn định trước khi in console.",
        "steps": [
            "Đọc các nhánh lỗi trong board Environment.",
            "Xác nhận DTB/Image/initramfs/booti failure đặt `boot_errmsg` riêng biệt.",
            "Xác nhận `boot_fail` in prefix lỗi cùng `boot_errmsg` và trả false.",
        ],
        "expected": "Chỉ bốn nhánh FDT, Image magic, initrd metadata và booti_returned có token riêng được kiểm tĩnh; boot_fail in biến boot_errmsg rồi trả false. Lỗi lệnh trung gian còn có thể in token rỗng, nên test này không chứng minh mọi lỗi đều chẩn đoán được.",
    },
    "UT-ERR-004": {
        "objective": "Kiểm tra nhánh raw QSPI fail-closed khi điều kiện bắt buộc không đạt.",
        "steps": [
            "Phân tích chuỗi điều kiện trong `boot_qspi`.",
            "Xác nhận chỉ gọi `booti` sau mọi check/copy và khi `booti` trả về thì ghi lỗi.",
            "Xác nhận cuối nhánh luôn gọi `boot_fail` trả false, không tự chuyển nguồn ngoài policy.",
        ],
        "expected": "Lỗi check/copy/handoff giữ quyền ở U-Boot và kết thúc false; không có fallback ngầm trong `boot_qspi`.",
    },
}


# Chỉ điền Input/Output khi nội dung đã được rà soát theo một lát V-model cụ thể.
# Các mục còn lại giữ TBD_REVIEW để người đọc phân biệt rõ nội dung thật với placeholder.
SPEC_IO_REVIEWED = {
    "UR-001": (
        "Thiết bị được cấp nguồn hoặc reset; board revision và bộ boot artifact của phép thử được nhận dạng.",
        "Hệ điều hành Linux khởi động thành công; trường hợp lỗi không được báo thành công.",
    ),
    "UR-002": (
        "Một lần khởi động thành công hoặc một lỗi khởi động có thể nhận biết.",
        "Người vận hành nhận được trạng thái và nguyên nhân lỗi qua kênh thông tin được phê duyệt.",
    ),
    "UR-003": (
        "Boot artifact và chính sách xác định phần mềm được phép khởi động.",
        "Chỉ phần mềm thỏa chính sách được chuyển quyền thực thi; phần mềm không thỏa chính sách bị chặn.",
    ),
    "UR-004": (
        "Cấu hình phát triển, quyền thao tác và thiết bị ở trạng thái cho phép chẩn đoán.",
        "Người phát triển thay đổi được cấu hình cho phép và thu được thông tin chẩn đoán tương ứng.",
    ),
    "SR-BOOT-001": (
        "Hart ID trong `a0`, con trỏ FDT trong `a1` và quyền điều khiển S-mode từ OpenSBI.",
        "U-Boot bắt đầu thực thi với thông tin handoff hợp lệ hoặc dừng với lỗi xác định.",
    ),
    "SR-BOOT-002": (
        "Thông tin handoff hợp lệ, cấu hình board và Device Tree điều khiển U-Boot.",
        "Console, Environment và phần cứng tối thiểu cho đường boot được chọn ở trạng thái sẵn sàng.",
    ),
    "SR-BOOT-003": (
        "Địa chỉ DTB, Linux Image và initramfs trong PS QSPI theo layout được duyệt.",
        "Ba artifact có thể được đọc và kiểm tra metadata tối thiểu; lỗi truy cập dừng trước handoff.",
    ),
    "SR-BOOT-006": (
        "Artifact nguồn hợp lệ, kích thước đã kiểm tra và bản đồ DDR được duyệt.",
        "Kernel, DTB và initramfs nằm trong các vùng DDR hợp lệ, không overflow hoặc chồng lấn.",
    ),
    "SR-BOOT-007": (
        "Kernel, initramfs và FDT cuối cùng đã sẵn sàng trong DDR; boot hart ID hợp lệ.",
        "Quyền điều khiển được chuyển theo quy ước RISC-V hoặc U-Boot giữ quyền điều khiển và báo lỗi.",
    ),
    "AD-001": (
        "Bootflow sản phẩm, hợp đồng OpenSBI/U-Boot/Linux và phạm vi RoT/CSU.",
        "Sơ đồ ranh giới hệ thống, privilege mode và quyền sở hữu từng boot stage.",
    ),
    "AD-002": (
        "System Requirement và baseline U-Boot đang được đối chiếu.",
        "Phân rã các khối boot policy, Environment, loader, driver, handoff, security và console.",
    ),
    "AD-003": (
        "Environment runtime, boot policy và trạng thái các nguồn boot.",
        "Một nguồn boot hoặc console được chọn; nguồn không khả dụng không được dùng ngoài policy.",
    ),
    "AD-005": (
        "Yêu cầu truy cập UART, QSPI và các controller mục tiêu.",
        "Ranh giới command/subsystem/driver/controller và trạng thái tích hợp của từng driver.",
    ),
    "AD-006": (
        "Boot source đã chọn cùng artifact và metadata tương ứng.",
        "Kernel, DTB, initramfs hoặc FIT được chuẩn bị cho bước xác thực/handoff.",
    ),
    "AD-009": (
        "Handoff từ OpenSBI, boot policy và artifact của nguồn đã chọn.",
        "Trình tự từ U-Boot entry đến Linux handoff, bao gồm mọi nhánh dừng lỗi.",
    ),
    "AD-010": (
        "Dung lượng DDR, vùng U-Boot runtime và kích thước tối đa của artifact.",
        "Memory map không overflow, không chồng lấn và dành đủ vùng cho từng artifact.",
    ),
    "AD-011": (
        "Dung lượng flash, danh sách artifact và yêu cầu Environment persistence.",
        "Một flash layout được duyệt, phân biệt boot artifact với Environment backend.",
    ),
    "AD-014": (
        "Kernel, FDT cuối cùng, initramfs và boot hart ID đã được kiểm tra.",
        "Hợp đồng bàn giao sang Linux và hành vi khi lệnh handoff trả về.",
    ),
    "DD-BOOT-001": (
        "`a0`, `a1`, privilege mode và Device Tree điều khiển từ boot stage trước.",
        "Trạng thái U-Boot, console và Environment được khởi tạo cho boot policy.",
    ),
    "DD-BOOT-002": (
        "Boot policy, Environment hợp lệ và trạng thái khả dụng của từng nguồn.",
        "Lệnh boot cho đúng nguồn hoặc console; không tự fallback ngoài policy.",
    ),
    "DD-BOOT-003": (
        "Các địa chỉ `qspi_*_addr`, header/metadata artifact và vùng DDR đích.",
        "Ba artifact được kiểm tra và copy sang DDR hoặc `boot_errmsg` xác định lý do dừng.",
    ),
    "DD-BOOT-006": (
        "Địa chỉ nguồn, kích thước DTB/Image/initramfs và ba địa chỉ đích runtime.",
        "Kernel, DTB và initramfs nằm đúng vùng DDR sau khi kiểm tra range và overlap.",
    ),
    "DD-BOOT-007": (
        "Kernel, initramfs, FDT cuối cùng, bootargs và boot hart ID.",
        "Lệnh `booti` được gọi với tham số hợp lệ; nếu trả về thì báo `booti_returned`.",
    ),
    "DD-DRV-002": (
        "Device Tree, clock/pinmux và cấu hình PS QSPI/SPI NOR của đúng board revision.",
        "Controller và flash được probe; thao tác đọc trả dữ liệu hoặc lỗi có thể chẩn đoán.",
    ),
    "DD-MEM-001": (
        "DDR từ 0x80000000 (Device Tree khai báo 2 GiB; giới hạn sử dụng thực tế phải chốt), vùng firmware/U-Boot runtime và kích thước tối đa của artifact.",
        "Bảng vùng DDR cùng giới hạn start/end, alignment và vùng cấm.",
    ),
    "DD-MEM-002": (
        "Dung lượng flash, offset artifact và cấu hình Environment backend.",
        "Bảng flash layout duy nhất; mọi khác biệt cấu hình được giải quyết hoặc giữ blocker rõ ràng.",
    ),
    "DD-MEM-003": (
        "Địa chỉ, kích thước, alignment và danh sách vùng đã được chiếm dụng.",
        "Kết quả hợp lệ hoặc mã lỗi cho overflow, ngoài phạm vi, sai alignment và chồng lấn.",
    ),
    "DD-ERR-001": (
        "Kết quả probe/read của boot source được chọn.",
        "Lỗi nguồn được ghi nhận; không tiếp tục dùng dữ liệu chưa đọc hợp lệ.",
    ),
    "DD-ERR-002": (
        "Kết quả kiểm tra FDT, Image header và metadata initramfs.",
        "Image hợp lệ được chuyển sang bước copy; image lỗi bị dừng với nguyên nhân xác định.",
    ),
    "DD-ERR-003": (
        "Mã lỗi nội bộ và ngữ cảnh bước boot thất bại.",
        "Thông điệp ổn định qua UART, đủ để đối chiếu bước lỗi và test case.",
    ),
    "DD-ERR-004": (
        "Loại lỗi, boot policy và security policy đã được phê duyệt.",
        "Quyết định dừng, retry hoặc fallback duy nhất, không làm yếu security policy.",
    ),
}


def short_item_title(wording: str) -> str:
    title = wording.rstrip(".").replace("/", " và ").replace("+", " cộng ")
    for prefix in (
        "U-Boot phải ", "Thiết bị phải ", "Người vận hành phải ",
        "Trong giai đoạn phát triển, người phát triển phải ",
        "Thiết kế kiến trúc ", "Thiết kế chi tiết ",
    ):
        if title.startswith(prefix):
            title = title[len(prefix):]
            break
    # Commas are part of many technical names ([start,end), CRC/status, ...).
    # Cutting at the first comma created ambiguous or broken test titles.
    title = title.split(";", 1)[0]
    title = re.sub(r"\s+", " ", title).strip()
    return title if title else wording.rstrip(".")


REQUIREMENT_TITLES = {
    "UR-001": "Boot Linux từ QSPI Flash",
    "UR-002": "Boot Linux từ eMMC",
    "UR-003": "Hỗ trợ tftpboot trong quá trình phát triển",
    "UR-004": "Cập nhật firmware trong quá trình phát triển",
    "SR-BOOT-001": "Nhận quyền điều khiển từ OpenSBI",
    "SR-BOOT-002": "Khởi tạo các thành phần phục vụ khởi động",
    "SR-BOOT-003": "Đọc dữ liệu khởi động từ QSPI Flash",
    "SR-BOOT-004": "Đọc dữ liệu khởi động từ eMMC",
    "SR-BOOT-005": "Tải dữ liệu qua mạng",
    "SR-BOOT-006": "Kiểm tra vùng nhớ khởi động",
    "SR-BOOT-007": "Bàn giao quyền điều khiển cho Linux",
    "SR-BOOT-008": "Hỗ trợ định dạng Linux Image",
}
REQUIREMENT_TITLES.update(UR_TITLES_NEW)
REQUIREMENT_TITLES.update(SR_TITLES)


def spec_io(item_id: str) -> tuple[str, str]:
    if item_id in SPEC_IO_REVIEWED:
        return SPEC_IO_REVIEWED[item_id]
    marker = "Chưa hoàn thiện — sẽ cập nhật khi rà soát cụm tương ứng."
    return marker, marker


SR_BOOT_PASS = {
    "SR-BOOT-001": "Với `a0`/`a1` hợp lệ, U-Boot tới được bước khởi tạo tiếp theo; FDT hoặc handoff không hợp lệ phải bị phát hiện trước khi sử dụng.",
    "SR-BOOT-002": "Các thành phần tối thiểu của đường boot được chọn ở trạng thái sẵn sàng trước khi đọc image; lỗi khởi tạo phải chặn bước tải Linux.",
    "SR-BOOT-003": "Đọc đúng byte tại các offset QSPI được duyệt; lỗi truy cập, offset ngoài vùng hoặc metadata sai phải dừng trước Linux handoff.",
    "SR-BOOT-006": "Ba khoảng đích nằm trong DDR khả dụng, không overflow hoặc chồng lấn; mọi bộ địa chỉ/kích thước sai phải bị từ chối trước `cp.b`.",
    "SR-BOOT-007": "Với đủ Kernel, initramfs và FDT hợp lệ, U-Boot thực hiện handoff đúng quy ước RISC-V; thiếu điều kiện hoặc `booti` trả về phải ghi lỗi và không báo boot thành công.",
}

# Acceptance criteria must describe an observable result for the requirement;
# do not reuse the Environment/CRC criterion for unrelated interfaces.
SR_PASS = {
    "SR-BOOT-002": "Trước lần đọc artifact đầu tiên, console, Environment và mọi driver bắt buộc của profile đều báo khởi tạo thành công; nếu một thành phần bắt buộc lỗi thì không được thực hiện bước đọc artifact và phải có mã lỗi trong log.",
    "SR-BOOT-006": "Với mỗi artifact, khoảng đích được tính theo [start, start + size); phép kiểm phải từ chối overflow, ngoài vùng DDR hoặc giao với vùng đã chiếm dụng trước khi thực hiện copy, đồng thời ghi rõ lỗi kiểm tra.",
    "SR-BOOT-008": "Raw Image chỉ được chuyển tới booti khi magic và metadata hợp lệ; FIT chỉ được chuyển tới bootm khi configuration, hash và chữ ký bắt buộc hợp lệ, còn profile chưa có runtime evidence phải giữ trạng thái NOT RUN.",
    "SR-ENV-001": "Giá trị Environment chỉ được áp dụng khi thuộc allowlist và được đọc từ bản hợp lệ; giá trị ngoài miền hoặc CRC lỗi phải bị từ chối trước khi ảnh hưởng boot policy.",
    "SR-ENV-002": "Mỗi thay đổi Environment phải ghi đúng backend, offset và bus/chip-select của profile; readback sau ghi phải khớp dữ liệu đã lưu hoặc trả mã lỗi, không retire bản cũ khi ghi thất bại.",
    "SR-ENV-003": "Backend Environment phải dùng primary offset 0x00700000 và redundant offset 0x00780000 trên SPI NOR bus 1/CS 0 của baseline; đọc sai geometry hoặc bản không hợp lệ phải bị từ chối.",
    "SR-ENV-004": "Khi cả hai bản Environment không hợp lệ, U-Boot phải chọn default đã duyệt và ghi trạng thái recovery; không được dùng dữ liệu CRC sai như bản hợp lệ.",
    "SR-HW-001": "UART console phải dùng node/alias được chọn trong Device Tree và phát được log nhận diện board trước boot command; lỗi console phải được ghi nhận, không gán nhầm sang driver khác.",
    "SR-HW-003": "eMMC chỉ được coi là khả dụng khi controller, partition và thao tác đọc trả thành công; profile hiện tại không có implementation nên verdict phải là BLOCKED/NOT RUN.",
    "SR-ERR-003": "Mỗi lỗi boot phải có token ổn định gắn với stage/source/operation trong console log; cùng một lỗi phải cho cùng token trên các lần chạy cùng cấu hình.",
    "SR-ERR-004": "Sau lỗi source, loader hoặc security, U-Boot chỉ được stop/retry/fallback theo policy đã khai báo; không được tự chuyển sang source ngoài allowlist hoặc tiếp tục handoff.",
    "SR-ENV-005": "Chỉ profile/artifact nằm trong allowlist boot policy mới được chọn. Khi nguồn hiện tại lỗi, chỉ chuyển sang fallback nếu có mục fallback tương ứng trong policy; nếu không có thì giữ quyền tại U-Boot và ghi một trạng thái lỗi xác định.",
    "SR-HW-002": "Probe và thao tác đọc phải dùng đúng controller, bus và chip-select được khai báo trong Device Tree/config. Đọc boot artifact từ PS QSPI và read/write Environment trên SPI NOR phải trả dữ liệu đúng hoặc mã lỗi; không được âm thầm dùng bus/CS khác.",
    "SR-HW-004": "Giao tiếp I2C phải dùng đúng bus, địa chỉ slave và offset đã cấu hình; MAC chỉ được chấp nhận khi đọc đủ trường dữ liệu và hợp lệ, còn lỗi bus/slave/offset phải trả mã lỗi và không sử dụng MAC chưa xác nhận.",
    "SR-ERR-001": "Khi boot source không probe được, đọc lỗi hoặc trả dữ liệu không hợp lệ, U-Boot phải ghi mã lỗi gắn với source/bước thao tác và không chuyển sang handoff bằng dữ liệu đó.",
    "SR-ERR-002": "Khi image không tải được hoặc metadata/header không hợp lệ, U-Boot phải dừng trước handoff, ghi nguyên nhân phân tích được (source hoặc loại metadata lỗi), và không báo trạng thái boot thành công.",
    "SR-ERR-005": "Mỗi giao tiếp có timeout được cấu hình trong profile phải kết thúc trong đúng khoảng timeout đó; khi hết hạn, U-Boot ghi trạng thái timeout của giao tiếp, thực hiện nhánh lỗi đã duyệt và không chờ vô hạn hoặc handoff bằng dữ liệu chưa hoàn tất.",
}
SR_PASS.update(SR_CRITERIA)


def spec_pass(kind: str, item_id: str, output: str) -> str:
    if kind == "SR" and item_id in SR_PASS:
        return SR_PASS[item_id]
    if item_id not in SPEC_IO_REVIEWED:
        return "Chưa hoàn thiện — sẽ cập nhật khi rà soát cụm tương ứng."
    if kind == "UR":
        return UR_ACCEPTANCE[item_id]
    if item_id in SR_PASS:
        return SR_PASS[item_id]
    if kind == "AD":
        return f"Đầu ra được mô tả nhất quán: {output.rstrip('.').lower()}; mọi ranh giới được phân bổ xuống Detail Design và test tương ứng."
    if kind == "DD":
        return f"Thiết kế tạo được đầu ra sau: {output.rstrip('.').lower()}; trường hợp hợp lệ, biên và lỗi được kiểm tra bằng Unit Test tương ứng."
    return "Đầu ra đạt giá trị đã mô tả và nhánh lỗi không được tạo kết quả thành công sai."


# ID-detail tables are intentionally different per V-model layer.  These are
# document fields, not the catalog/trace matrix columns.
TEST_ITEM_FIELDS = [["objective", "Mục tiêu"], ["verifies", "Kiểm chứng"], ["env", "Môi trường"],
                    ["precond", "Điều kiện trước"], ["steps", "Các bước"], ["expected", "Kết quả mong đợi"],
                    ["automation", "Cách chạy"], ["evidence_required", "Bằng chứng cần thu"]]
ITEM_FIELDS_BY_KIND = {
    "AT": TEST_ITEM_FIELDS, "ST": TEST_ITEM_FIELDS, "IT": TEST_ITEM_FIELDS, "UT": TEST_ITEM_FIELDS,
    "UR": [["category", "Loại"], ["description", "Phát biểu"], ["priority", "Ưu tiên"]],
    "SR": [["description", "Phát biểu"], ["derives", "Dẫn xuất từ"],
           ["verification_method", "Phương pháp kiểm"], ["acceptance_criteria", "Tiêu chí đạt"]],
    "AD": [["sd_type", "Loại thiết kế"], ["provided_interface", "Giao diện cung cấp"], ["satisfies", "Đáp ứng"]],
    "DD": [
        ["source_location", "Vị trí mã"], ["declaration", "Khai báo"],
        ["parameters", "Tham số"], ["description", "Phát biểu"],
        ["return_value", "Giá trị trả về"], ["call_context", "Ngữ cảnh gọi"],
        ["algorithm", "Thuật toán"], ["figure", "Hình vẽ (nếu có)"],
        ["refines", "Chi tiết hóa"], ["implements", "Hiện thực"],
        ["design_status", "Trạng thái thiết kế"], ["note", "Ghi chú"],
    ],
}

SWS_INTERFACES = {
    "AD-001": "OpenSBI handoff với a0/a1/FDT và ranh giới U-Boot/Linux.",
    "AD-002": "Ranh giới giữa Boot Policy, Environment, Driver, Loader, Security Gate, Error Handler và Linux Handoff.",
    "AD-003": "Environment/boot menu sang Boot Policy rồi đến loader được policy cho phép.",
    "AD-004": "Boot Policy đọc biến runtime và bản Environment redundant đã kiểm tra.",
    "AD-005": "UART, QSPI, eMMC, I2C/EEPROM và Ethernet debug theo từng profile.",
    "AD-006": "Raw Image/FIT metadata sang Image Loader rồi đến Kernel, DTB và initramfs.",
    "AD-007": "Security verdict quyết định quyền Linux handoff; lỗi và timeout fail-closed.",
    "AD-008": "CSU mailbox request/response, acknowledgement, ordering và timeout.",
    "AD-009": "OpenSBI handoff đến init, profile, loader, Security Gate rồi Linux handoff.",
    "AD-010": "Nguồn/đích artifact và vùng DDR không overflow hoặc overlap.",
    "AD-011": "PS QSPI cho artifact và external SPI NOR cho Environment redundant.",
    "AD-012": "Source/format/range/security error đến Error Handler rồi policy stop/retry/fallback.",
    "AD-013": "UART log, trạng thái lỗi và quyền nhận lệnh debug.",
    "AD-014": "FDT/bootargs/initramfs và quy ước thanh ghi cuối trước Linux handoff.",
    "AD-015": "Boot profile, thứ tự source, retry/fallback và debug network policy.",
    "AD-016": "VERIFY_IMAGE và REPORT_STAGE_COMPLETE qua adapter RoT/CSU mailbox.",
}

SWS_RATIONALE = {
    "AD-001": "Tách firmware nền tảng khỏi trách nhiệm U-Boot để kiểm riêng a0/a1, privilege mode và điểm bàn giao Linux.",
    "AD-002": "Phân quyền sở hữu policy, dữ liệu Environment, loader và lỗi để mỗi giao diện có đầu vào và verdict riêng.",
    "AD-003": "Nguồn boot do policy chọn trước khi loader đọc artifact; không cho loader tự quyết định fallback.",
    "AD-004": "Environment redundant là dữ liệu cấu hình có thể hỏng; Boot Policy chỉ được dùng bản được backend chấp nhận.",
    "AD-005": "Tách driver media/console khỏi loader để lỗi controller, bus và chip-select được trả về đúng lớp gọi.",
    "AD-006": "Kiểm cấu trúc image và vùng nguồn/đích trước copy, tách đường raw booti khỏi FIT bootm.",
    "AD-007": "Handoff cần một verdict bảo mật gắn với đúng image; thiếu verdict hoặc lỗi phải chặn thực thi.",
    "AD-008": "Adapter mailbox giữ thứ tự MMIO và một giao dịch tại một thời điểm, polling RSP_READY, timeout/abort và acknowledgement độc lập với Boot Policy; ABI không có request ID.",
    "AD-009": "Trình tự init, chọn profile, đọc artifact và handoff tạo các điểm dừng kiểm được ở mỗi bước.",
    "AD-010": "Vùng DDR của Kernel, FDT, initramfs và U-Boot phải được tính theo kích thước thực, không chỉ địa chỉ bắt đầu.",
    "AD-011": "PS QSPI chứa artifact còn SPI NOR bus 1/CS 0 chứa Environment; tách layout để tránh đọc hoặc ghi sai chip.",
    "AD-012": "Mỗi lỗi cần giữ nguyên nhân và giao cho policy quyết định stop/retry/fallback; baseline mới có token cho một số nhánh.",
    "AD-013": "Console là kênh bằng chứng cho trình tự boot và lỗi; quyền lệnh tương tác thuộc debug policy riêng.",
    "AD-014": "FDT cuối và thông tin initramfs là hợp đồng đầu vào của Linux; địa chỉ có thể đổi sau relocation.",
    "AD-015": "Thứ tự source và fallback là dữ liệu policy có quyền sửa, phải tách khỏi khả năng probe của driver.",
    "AD-016": "VERIFY_IMAGE và REPORT_STAGE_COMPLETE có thời điểm và kết quả khác nhau, cần hợp đồng RoT riêng cho từng dịch vụ.",
}

SWS_BASELINE_NOTES = {
    "AD-003": "Baseline chỉ cấu hình QSPI mặc định; không có hàm runtime từ chối bootcmd/boot_targets ngoài allowlist.",
    "AD-006": "Baseline raw QSPI mới kiểm FDT/Image magic và initrd metadata; kiểm range/overlap trước copy còn TBD.",
    "AD-010": "Ba địa chỉ đích được cấu hình, nhưng phép kiểm kích thước, overflow và overlap lúc chạy chưa có trong boot_qspi.",
    "AD-012": "Baseline có token lỗi cho vài nhánh; chưa có error record cấu trúc và nhánh lệnh trung gian có thể in token rỗng.",
    "AD-007": "Security Gate phụ thuộc profile FIT/RoT và policy chưa được tích hợp vào đường raw QSPI mặc định.",
    "AD-008": "Register map và opcode có trong hợp đồng RoT; base MMIO, quyền PMP, timeout và driver U-Boot còn TBD; chưa có symbol trong baseline.",
    "AD-016": "RoT-FW hiện từ chối FIT_META; profile SOVRA trong source có SPL step2, bundle step3, Kernel step4. Quyền report stage và runtime evidence còn TBD.",
}


def dd_fields(item_id: str, wording: str) -> dict[str, str]:
    """Return source-grounded DD fields; unresolved contracts stay explicit TBD."""
    marker = "Chưa hoàn thiện — sẽ cập nhật khi rà soát cụm tương ứng."
    fields = {
        "source_location": "TBD: source/symbol chưa được xác định trong baseline.",
        "declaration": marker,
        "parameters": marker,
        "return_value": "TBD: chưa có symbol hoặc hợp đồng trả về được chốt; không sinh assertion/PASS từ trường này.",
        "call_context": marker,
        "algorithm": marker,
    }
    known = {
        "DD-BOOT-001": ("TBD: arch/riscv startup/OpenSBI handoff", "a0=hart ID; a1=FDT pointer", "hart ID, FDT pointer", "Trước board init", "Validate handoff values before FDT dereference."),
        "DD-BOOT-002": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env; include/configs/viettel_sovra_rocket.h; common/autoboot.c", "bootcmd, boot_targets, BOOT_TARGET_DEVICES(), autoboot_command()", "Environment, boot menu and countdown", "Before selected boot command", "Default boot_targets chỉ có qspi và menu hiển thị ba lựa chọn; chưa có kiểm whitelist cho bootcmd/boot_targets bị sửa tại prompt."),
        "DD-BOOT-003": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: check_dtb, check_kernel, get_rootfs_size, boot_qspi", "qspi_dtb_addr, qspi_kernel_addr, qspi_rootfs_addr", "QSPI artifact addresses and metadata", "raw QSPI boot path", "check_dtb và check_kernel kiểm cấu trúc tối thiểu; get_rootfs_size tính hiệu initrd-end/start; cp.b ba artifact mà chưa kiểm range/overlap."),
        "DD-BOOT-006": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: boot_qspi", "start, size and end for each artifact", "source/destination ranges", "Before cp.b", "Calculate [start,end); reject overflow, out-of-range and overlap before copy."),
        "DD-BOOT-007": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: boot_qspi; cmd/booti.c", "a0=hart ID; a1=final FDT pointer (relocation possible); kernel_addr_r=0x81000000; fdt_addr_r=0x82000000; ramdisk_addr_r=0x84000000", "Raw-QSPI Linux handoff inputs", "After artifact copy and before booti", "Copy artifacts to configured DDR addresses; boot_qspi does not edit /chosen; booti prepares final FDT and handoff; boot_fail handles return."),
        "DD-BOOT-008": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: check_kernel, boot_qspi; cmd/booti.c", "qspi_kernel_addr=0xc0600000; kernel magic at 0xc0600038 is 0x05435352", "Raw Image validation and booti selection", "Before raw-QSPI copy and handoff", "check_kernel chỉ so Image magic; boot_qspi đọc image_size tại offset +0x10 nhưng chưa kiểm size/range; FIT bootm là profile mục tiêu riêng."),
        "DD-ENV-002": ("env/sf.c: env_sf_load(), env_sf_save(); configs/viettel_sovra_rocket_deconfig", "CONFIG_ENV_IS_IN_SPI_FLASH, offsets, bus 1/CS 0", "Environment copy, size and flash geometry", "Environment load/save", "Select valid copy, erase/write new copy, then read back before retiring old copy."),
        "DD-DRV-001": ("arch/riscv/dts/viettel-sovra-rocket.dts: chosen/stdout-path, serial@10020000; drivers/serial/serial_sifive.c: sifive_serial_setbrg(), sifive_serial_probe(), sifive_serial_putc(), sifive_serial_getc(); board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c: checkboard()", "stdout-path=&uart0, compatible=sifive,uart0, current-speed=115200; serial_sifive_ops; checkboard()", "UART clock, baudrate, TX/RX FIFO", "Before boot log/commands", "DTS chọn SiFive uart0; probe bật TX/RX; putc/getc đợi FIFO hết FULL/EMPTY; checkboard in nhận diện. setbrg có nhánh xử lý lỗi clock trả 0, cần sửa trước khi coi lỗi init được truyền lên."),
        "DD-DRV-002": ("arch/riscv/dts/viettel-sovra-rocket.dts: qspi/external_spi; drivers/spi/zynqmp_gqspi.c: zynqmp_qspi_probe(), zynqmp_qspi_exec_op(); drivers/spi/spi-sifive.c: sifive_spi_probe(), sifive_spi_exec_op(); env/sf.c: setup_flash_device()", "U_BOOT_DRIVER(zynqmp_qspi), U_BOOT_DRIVER(sifive_spi), SPI-mem exec_op, bus 1/CS 0 Environment", "controller, bus, CS, SPI-mem operation", "QSPI artifact/Environment access", "DTS chọn hai controller khác nhau; zynqmp_qspi_exec_op xử lý PS QSPI, sifive_spi_exec_op xử lý external SPI, env/sf.c chọn bus 1/CS 0. Không suy từ cấu hình rằng mọi lỗi media đã có token boot."),
        "DD-MEM-001": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env; arch/riscv/dts/viettel-sovra-rocket.dts", "kernel_addr_r, fdt_addr_r, ramdisk_addr_r", "DDR destination addresses", "Before copy/handoff", "Ba địa chỉ cấu hình có thứ tự và nằm trong DDR khai báo; boot_qspi chưa kiểm size, vùng khả dụng hoặc overlap. Phần runtime thuộc DD-MEM-003."),
        "DD-MEM-002": ("configs/viettel_sovra_rocket_deconfig; board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env", "PS QSPI artifact layout and SPI NOR Environment offsets", "flash layout", "Before media access or write", "Keep artifact and Environment devices/layouts separate; require approved layout."),
        "DD-ERR-003": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: boot_errmsg, boot_fail", "boot_errmsg; boot_fail=echo ERROR: ${boot_errmsg}; false", "single reason token; no structured record", "On boot failure", "Một số check gán boot_errmsg; boot_fail in token rồi trả false. Lỗi lệnh trung gian có thể không gán token; stage/source/operation/code còn TBD."),
        "DD-ERR-004": ("board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: boot_fail; common/autoboot.c", "boot policy and error branch", "stop/retry/fallback decision", "After source, loader or security error", "Apply policy; security and mandatory-condition failures stop handoff."),
    }
    if item_id in ROT_DD_FIELDS:
        fields.update(ROT_DD_FIELDS[item_id])
        return fields
    if item_id in known:
        source, declaration, parameters, context, algorithm = known[item_id]
        fields.update(source_location=source, declaration=declaration, parameters=parameters,
                      call_context=context, algorithm=algorithm)
    observed_results = {
        "DD-BOOT-002": "Các mục menu là chuỗi Environment; chọn eMMC in unavailable rồi trả false. Chưa có mã trả về riêng cho whitelist runtime.",
        "DD-BOOT-003": "check_dtb/check_kernel/get_rootfs_size trả true/false; boot_qspi đi tới booti khi các lệnh điều kiện thành công, còn đường trả về kết thúc bằng boot_fail=false.",
        "DD-BOOT-006": "Chưa có hàm kiểm range/overlap để trả verdict; cp.b có thể được gọi với kích thước chưa kiểm. Giữ NOT RUN cho test mục tiêu.",
        "DD-BOOT-007": "booti thành công không trả về; nếu trả về, script gán booti_returned rồi boot_fail=false. a0 và con trỏ FDT cuối cần bằng chứng từ handoff thực.",
        "DD-BOOT-008": "check_kernel trả true khi magic khớp, false và token no_riscv_image_at_ khi sai; không kiểm image_size/range trong check_kernel. FIT bootm không thuộc nhánh mặc định.",
        "DD-ENV-002": "env_sf_load()/env_sf_save() trả 0 khi thành công hoặc mã lỗi âm; chỉ xác nhận persistence bằng reset và đọc lại trên board.",
        "DD-DRV-001": "checkboard() và sifive_serial_probe() trả 0; _sifive_serial_putc() trả 0 hoặc -EAGAIN, _sifive_serial_getc() trả byte hoặc -EAGAIN, wrapper putc/getc đợi FIFO. sifive_serial_setbrg() có nhánh lỗi clock vẫn trả 0: chưa đạt yêu cầu báo lỗi init.",
        "DD-DRV-002": "probe/exec_op của hai controller trả 0 hoặc mã lỗi theo SPI API; cần test riêng từng nhánh lỗi và đường truyền lỗi lên loader, không suy từ Device Tree.",
        "DD-MEM-001": "Ba hằng địa chỉ được khai báo; không có giá trị trả về hay verdict runtime về kích thước/overlap trong baseline.",
        "DD-MEM-002": "Config và Environment xác định hai layout; không có hàm validation layout hoặc verdict runtime ở DD này.",
        "DD-ERR-003": "boot_fail in boot_errmsg và trả false; token có thể rỗng khi lệnh trung gian lỗi.",
        "DD-ERR-004": "boot_fail trả false và giữ đường chạy ở U-Boot nếu handoff không xảy ra; không có retry/fallback tự động được chứng minh ở baseline.",
    }
    if item_id in observed_results:
        fields["return_value"] = observed_results[item_id]
    if item_id.startswith("DD-SEC-"):
        fields.update(source_location="TBD: CSU/RoT mailbox driver and ICD",
                      declaration="VERIFY_IMAGE/REPORT_STAGE_COMPLETE ABI — TBD_HW/TBD_PRODUCT",
                      parameters="opcode, address/range, metadata, timeout — TBD_HW/TBD_PRODUCT",
                      call_context="Before Linux handoff when secure-boot profile requires it",
                      algorithm=wording + " Giá trị thanh ghi/opcode, timeout và mã trả về còn TBD_HW/TBD_PRODUCT; chưa có symbol để hiện thực hoặc chạy test.",
                      return_value="TBD_HW/TBD_PRODUCT: chưa có mã trả về và verdict của interface được duyệt.")
    fields["figure"] = None
    return fields


def make_item(kind: str, item_id: str, wording: str, parents: list[str]) -> dict:
    title = REQUIREMENT_TITLES.get(item_id, short_item_title(wording))
    title = {
        "DD-BOOT-007": "Chuẩn bị FDT và Linux handoff",
        "DD-DRV-001": "Cấu hình console UART và đường driver SiFive",
        "UR-001": "Boot Linux từ QSPI Flash",
        "UR-002": "Boot Linux từ eMMC",
        "UR-003": "Hỗ trợ tftpboot trong quá trình phát triển",
        "UR-004": "Cập nhật firmware trong quá trình phát triển",
    }.get(item_id, title)
    item = {"id": item_id, "title": title}
    if kind == "UR":
        item["description"] = wording
        item["category"] = "F"
        item["priority"] = "P1 — bắt buộc"
    elif kind == "SR":
        item["name"] = title
        item["description"] = wording
        item["category"] = "F"
        item["derives"] = parents
        test_id = item_id.replace("SR-", "ST-", 1)
        item["verification_method"] = (
            f"Thực hiện {test_id} theo STS; lưu cấu hình, commit, artifact hash, board identity và raw log. "
            "Nếu test còn BLOCKED thì chỉ review tài liệu, không ghi verdict PASS."
        )
        item["acceptance_criteria"] = SR_PASS.get(item_id, expected_for(wording))
    elif kind == "AD":
        item["description"] = wording
        item["sd_type"] = "architecture decision"
        item["rationale"] = SWS_RATIONALE[item_id]
        item["provided_interface"] = SWS_INTERFACES.get(item_id, "TBD — giao diện cung cấp cần được chốt trong thiết kế.")
        item["satisfies"] = parents
        if item_id in SWS_BASELINE_NOTES:
            item["description"] += " " + SWS_BASELINE_NOTES[item_id]
        if item_id == "AD-011":
            item["description"] += " Baseline hiện hành phân biệt PS QSPI chứa boot artifact với external SPI NOR bus 1/CS 0 chứa Environment tại 0x00700000 và 0x00780000. Cặp offset 0x03fc0000/0x03fe0000 thuộc layout QSPI khác, không dùng cho backend Environment này."
    elif kind == "DD":
        item["refines"] = parents
        item["description"] = f"{wording} {detail(item_id)}"
        item.update(dd_fields(item_id, wording))
        status, note = dd_status(item_id)
        item["design_status"] = status
        item["note"] = note
    else:
        item["objective"] = wording
        item["verifies"] = parents
        item["env"] = {"AT": "Board mục tiêu và boot artifact theo cấu hình nghiệm thu.", "ST": "Board mục tiêu, firmware nền tảng, boot artifact và UART log.", "IT": "Board mục tiêu hoặc mô hình kiểm thử có interface tương đương.", "UT": "Harness độc lập với mock/stub hoặc module trên target."}[kind]
        item["precond"] = readiness(item_id, wording) + " Ghi revision board, cấu hình, commit và hash artifact trước khi thử."
        if kind == "UT" and item_id in UT_BASELINE_SCENARIOS:
            scenario = UT_BASELINE_SCENARIOS[item_id]
            item["title"] = scenario["objective"].rstrip(".")
            item["objective"] = f"{wording} Phạm vi tự động hóa host: {scenario['objective']}"
            item["env"] = "U2: Source contract; Python host harness, checkout U-Boot chỉ đọc."
            item["status"] = "AUTOMATED_HOST"
            item["precond"] = (
                "AUTOMATED_HOST: đặt UBOOT_SOURCE_ROOT tới đúng checkout U-Boot; ghi commit và dirty state. "
                "PASS không thay thế build, board runtime, flash persistence hoặc Linux boot evidence."
            )
            item["steps"] = scenario["steps"]
            item["expected"] = scenario["expected"] + f" Đối chiếu với {', '.join(parents)}."
            item["automation"] = "tests/run_unit_tests.py; CI chạy qua make ut"
            item["evidence_required"] = (
                "JUnit XML và JSON summary từ `python3 tests/run_unit_tests.py`; source root, commit, dirty state, "
                "thời gian chạy và assertion failure nếu có."
            )
        elif kind in TEST_SCENARIOS and item_id in TEST_SCENARIOS[kind]:
            sc = TEST_SCENARIOS[kind][item_id]
            item["title"] = sc["title"]
            item["objective"] = sc["objective"]
            item["env"] = f"{sc['env']}: {ENV_NAMES[kind][sc['env']]}"
            if sc["status"] == "BLOCKED":
                item["precond"] = f"BLOCKED: {sc['blocked_by']} {sc['precond']}".strip()
            else:
                item["precond"] = f"NOT RUN: chưa có kết quả thực thi. {sc['precond']}"
            item["steps"] = list(sc["steps"])
            item["expected"] = sc["expected"].rstrip() + f" Đối chiếu với {', '.join(parents)}."
            item["automation"] = sc["automation"]
            item["evidence_required"] = sc["evidence"]
            item["status"] = sc["status"]
            if kind == "UT" and item["status"] != "AUTOMATED_HOST":
                item["automation"] = "MANUAL / " + item["status"] + ": chưa có runner thực thi case này trong make ut"
                item["evidence_required"] = sc["evidence"] + " JUnit chỉ được yêu cầu sau khi có test body và runner thực thi case này."
            elif kind == "IT":
                item["automation"] = "CHƯA CÓ RUNNER IT; phương pháp dự kiến: " + sc["automation"]
        elif kind == "UT" and item_id == "UT-BOOT-007":
            item["precond"] = "HOST_DESIGN_REVIEW: dùng các giá trị đã có trong baseline env: kernel_addr_r=0x81000000, fdt_addr_r=0x82000000, ramdisk_addr_r=0x84000000; a0 là hart ID từ OpenSBI và a1 là FDT pointer runtime."
            item["steps"] = [
                "Đối chiếu ba địa chỉ đích trong env với DD-BOOT-007.",
                "Xác nhận a1 trỏ tới FDT sau copy ở 0x82000000 và a0 được giữ là hart ID từ handoff OpenSBI.",
                "Xác nhận source không tự tuyên bố sửa /chosen; booti nhận đúng ba địa chỉ và lỗi trả về đi vào boot_fail.",
            ]
            item["expected"] = "PASS khi ba địa chỉ đúng 0x81000000/0x82000000/0x84000000, a1 trỏ FDT runtime và nhánh booti_returned gọi boot_fail; FAIL nếu source ghi nhận /chosen rewrite hoặc dùng địa chỉ khác. Đối chiếu với DD-BOOT-007."
            item["automation"] = "Review/source-contract; board handoff evidence required"
            item["evidence_required"] = "env source excerpt, U-Boot commit, FDT pointer/hart handoff log or approved host trace."
        elif kind == "UT" and item_id == "UT-BOOT-008":
            item["precond"] = "HOST_SOURCE_REVIEW: raw baseline dùng qspi_kernel_addr=0xc0600000 và kiểm Image magic 0x05435352 tại 0xc0600038; FIT bootm là target profile riêng."
            item["steps"] = [
                "Đối chiếu check_kernel với qspi_kernel_addr + 0x38 và magic 0x05435352.",
                "Xác nhận boot_qspi gọi booti cho raw Image và không được mô tả raw path như verified FIT boot.",
                "Kiểm tra FIT capability/configuration được ghi là target riêng, chưa có runtime evidence.",
            ]
            item["expected"] = "PASS cho phần host contract khi magic/offset và lựa chọn booti khớp source; FIT verified boot chỉ được ghi DESIGN_TARGET/NOT RUN cho tới khi có bootm/keyed-DTB evidence. Đối chiếu với DD-BOOT-008."
            item["automation"] = "Host source-contract; FIT runtime evidence required for verified verdict"
            item["evidence_required"] = "env source excerpt, config fragment, U-Boot commit, and separate FIT signing/boot evidence when available."
        elif kind == "AT":
            item["steps"], expected = AT_SCENARIOS[item_id]
            item["expected"] = expected + f" Đối chiếu với {', '.join(parents)}."
        else:
            positive, negative = vectors_for(wording)
            item["steps"] = [positive, wording.rstrip(".") + "; ghi nhận output, trạng thái và raw log.", negative]
            item["expected"] = expected_for(wording) + f" Đối chiếu với {', '.join(parents)}."
        if kind == "UT" and item_id not in UT_BASELINE_SCENARIOS and item_id not in UT_SCENARIOS:
            item["automation"] = "MANUAL/BLOCKED — not run until DD baseline and measurable expected value are approved"
            if not item["precond"].startswith(("BLOCKED:", "HOST_DESIGN_REVIEW:", "HOST_SOURCE_REVIEW:")):
                item["precond"] = "NOT RUN: DD chưa có baseline implementation hoặc expected value đo được; giữ trace nhưng không sinh PASS tự động. " + item["precond"]
        if "evidence_required" not in item:
            item["evidence_required"] = "Cấu hình, test vector, log gốc, kết quả thực tế, verdict và mã định danh board/artifact; chưa có kết quả thực thi trong tài liệu này."
    return item


def id_catalog(kind: str, entries: list[dict]) -> dict:
    """Return the reference-style ID index table for one controlled document."""
    if kind == "UR":
        return {
            "id": "ur_id_catalog", "caption": "Yêu cầu chức năng",
            "cols": ["ID", "Tên yêu cầu", "Phát biểu tóm tắt", "Loại", "Ưu tiên"],
            "widths": [2.4, 3.6, 6.2, 2.2, 2.1],
            "rows": [[e["id"], e["title"], e["description"], "F — Functional" if e.get("category") == "F" else e.get("category", ""), e.get("priority", "")] for e in entries],
        }
    if kind == "SR":
        return {
            "id": "sr_id_catalog", "caption": "Danh mục yêu cầu hệ thống",
            "cols": ["Mã", "Tên yêu cầu", "Phát biểu", "Dẫn xuất từ"],
            "widths": [2.8, 3.8, 7.0, 2.9],
            "rows": [[e["id"], e["title"], e["description"], ", ".join(e.get("derives", []))] for e in entries],
        }
    if kind == "AD":
        return {
            "id": "ad_id_catalog", "caption": "Quyết định thiết kế phần mềm chính",
            "cols": ["Quyết định", "Nội dung", "Lý do"],
            "widths": [2.7, 8.4, 5.4],
            "rows": [[e["id"], e["description"], e.get("rationale", "")] for e in entries],
        }
    if kind == "DD":
        return {
            "id": "dd_id_catalog", "caption": "Danh mục thiết kế chi tiết",
            "cols": ["DD", "Tên thiết kế", "Vị trí mã / cấu hình", "Chi tiết hóa"],
            "widths": [2.8, 5.0, 5.0, 3.7],
            "rows": [[e["id"], e["title"], "Xem bảng source-map và symbol theo nhóm", ", ".join(e.get("refines", []))] for e in entries],
        }
    return {
        "id": f"{kind.lower()}_id_catalog", "caption": f"Danh mục test case {kind}",
        "cols": ["Mã", "Tên test case", "Kiểm chứng", "Môi trường", "Trạng thái"],
        "widths": [2.9, 6.6, 3.2, 1.5, 2.3],
        "rows": [[e["id"], e["title"], ", ".join(e.get("verifies", [])), str(e.get("env", "")).split(":")[0].split(" ")[0],
                  e.get("status") or ("BLOCKED" if e.get("precond", "").startswith("BLOCKED") else "NOT RUN")]
                 for e in entries],
    }


def test_environment_table(kind: str) -> dict:
    rows = TEST_ENVIRONMENTS[kind]
    _unused = {
        "AT": [
            ["A1", "Board mục tiêu", "U-Boot image, boot artifact và UART logger theo cấu hình nghiệm thu."],
        ],
        "ST": [
            ["S1", "Board mục tiêu", "Firmware nền tảng, U-Boot image, boot artifact và UART log."],
            ["S2", "Host / dry-run", "Công cụ kiểm tra artifact, FIT và trace; không thay thế board evidence."],
        ],
        "IT": [
            ["R1", "Board hoặc mô hình interface", "OpenSBI handoff, Environment, media và console interface."],
            ["R2", "Host interface harness", "Mock/stub cho nhánh chưa có controller hoặc CSU implementation."],
        ],
        "UT": [
            ["U1", "Host C/Python harness", "Mock/stub cho logic parser, policy, Environment và error handling."],
            ["U2", "Source/static review", "Kiểm tra symbol, config, Device Tree và source mapping."],
            ["U3", "Artifact build", "Build tạm, symbol/map/hash; không coi là board boot evidence."],
        ],
    }
    return {"id": f"{kind.lower()}_environment", "caption": "Môi trường kiểm thử", "cols": ["Mã", "Môi trường", "Thành phần"], "widths": [2.0, 4.5, 10.0], "rows": rows}


def grouped(entries: list[dict], groups, role: str, kind: str) -> list[dict]:
    """Level-2 sections holding the items of each group; groups are (prefix, heading) or (heading, [ids])."""
    out = []
    for key, value in groups:
        if isinstance(value, list):
            heading, ids = key, value
            items = [e for e in entries if e["id"] in ids]
        else:
            heading = value
            items = [e for e in entries if e["id"].startswith(f"{kind}-{key}-")]
        if items:
            out.append({"heading": heading, "level": 2, "role": role, "items": items})
    return out


def sections(kind: str, entries: list[dict]) -> list[dict]:
    ref = "Các liên kết phân rã và tiêu chí kiểm chứng thuộc bản dự thảo và cần được review trước khi phát hành."
    intro = [{"heading": "Giới thiệu", "role": "introduction", "body": [{"p": ref}, {"p": "Phiên bản thiết kế đang xét là U-Boot v2024.01 cho nền tảng SOVRA. Tài liệu này mô tả yêu cầu, thiết kế và cách kiểm chứng; không coi các test case là kết quả đã thực thi."}]}]
    if kind == "UR":
        return intro + [
            {"heading": "Bối cảnh sử dụng", "role": "context", "body": [
                {"p": "Người dùng cần thiết bị khởi động được hệ điều hành Linux, biết kết quả và lỗi, sử dụng phần mềm được cho phép. Người phát triển cần lựa chọn cấu hình khởi động và chẩn đoán trong phạm vi quyền được cấp. Boot source và giao diện thực hiện được xác định ở các tầng bên dưới."},
                {"note": "UR-001 và AT-001 mô tả kết quả end-to-end quan sát trên thiết bị. Trách nhiệm riêng của U-Boot kết thúc ở việc chuẩn bị artifact/FDT/bootargs và bàn giao hợp lệ cho Linux; U-Boot không cấu hình các dịch vụ hay chức năng runtime của Linux. Phần trách nhiệm này được kiểm bằng SR/ST ở tầng dưới."},
            ]},
            {"heading": "Quy ước", "role": "conventions", "body": [
                {"table": {"id": "ur_conventions", "caption": "Quy ước mã, mức ưu tiên và trạng thái trong bộ tài liệu", "cols": ["Quy ước", "Giá trị", "Ý nghĩa"], "widths": [3.6, 5.2, 7.7], "rows": [
                    ["Mã yêu cầu và thiết kế", "UBOOT-UR-nnn, UBOOT-SR-<nhóm>-nnn, UBOOT-SWS-nnn, UBOOT-SDD-<nhóm>-nnn", "Nhóm BOOT, ENV, HW, SEC, ERR cho yêu cầu hệ thống; BOOT, ENV, DRV, MEM, IMG, SEC, ERR cho thiết kế chi tiết"],
                    ["Mã test", "UBOOT-AT-nnn, UBOOT-ST-<nhóm>-nnn, UBOOT-IT-nnn, UBOOT-UT-<nhóm>-nnn", "Mỗi test kiểm chứng ít nhất một mục cùng tầng: AT với UR, ST với SR, IT với SWS, UT với SDD"],
                    ["Ưu tiên", "P1 bắt buộc, P2 nên có, P3 tuỳ chọn", "Bản V0.1 chỉ có yêu cầu P1"],
                    ["Trạng thái thiết kế", "BASELINE_MAPPED, PARTIAL_TBD, TARGET_BLOCKED", "Có vị trí mã trong baseline; có một phần; chưa có implementation hoặc hợp đồng"],
                    ["Trạng thái test", "AUTOMATED_HOST, NOT RUN, BLOCKED", "Đã có code chạy trên host; đặc tả xong nhưng chưa có kết quả; thiếu điều kiện để chạy"],
                    ["Giá trị chưa chốt", "TBD_HW, TBD_PRODUCT", "Phụ thuộc phần cứng hoặc quyết định sản phẩm; không được suy đoán"],
                ]}},
            ]},
            {"heading": "Nhu cầu người dùng", "role": "requirements", "body": [{"table": id_catalog("UR", entries)}], "items": entries},
            {"heading": "Phân rã xuống yêu cầu hệ thống", "role": "allocation", "body": [{"allocation": {"of": "UR", "by": "SR", "field": "derives", "caption": "Liên kết User Requirement đến System Requirement", "cols": ["UBOOT-UR", "Tên yêu cầu", "UBOOT-SR"], "widths": [4.0, 6.2, 6.3], "all": True}}]},
            {"heading": "Giới hạn bản dự thảo", "role": "out_of_scope", "body": [{"p": "Các giá trị địa chỉ, boot profile, key và mailbox cần được xác nhận từ baseline phần cứng và hợp đồng sản phẩm."}]},
        ] + ending()
    if kind == "SR":
        return intro + [
            {"heading": "Bối cảnh hệ thống", "role": "context", "body": [
                {"figure": {"id": "system_context", "src": "s2_1.png", "caption": "U-Boot trong hệ thống SOVRA theo thiết kế secure boot", "width": 16.0}},
                {"p": "U-Boot là bootloader S-mode nằm giữa OpenSBI và Linux trên board Viettel SOVRA Rocket. OpenSBI chuyển quyền điều khiển cùng hart ID và con trỏ FDT. Theo thiết kế secure boot, U-Boot khởi tạo console, Environment và driver mailbox, gửi REPORT_STAGE_COMPLETE(3) cho RoT-FW trước mọi giao dịch khác, nạp file FIT đã ký RoT từ PS QSPI vào DDR, yêu cầu RoT xác thực toàn bộ file rồi mới gọi `bootm`. Khi RoT không trả PASS, U-Boot dừng boot và báo lỗi, không fallback sang image khác."},
                {"table": {"id": "system_context_boundary", "caption": "Ranh giới và đầu vào đầu ra của U-Boot trong hệ thống SOVRA", "cols": ["Thành phần", "Vai trò đối với U-Boot", "Bằng chứng/giới hạn"], "widths": [4.0, 7.0, 5.0], "rows": [
                    ["OpenSBI", "Cung cấp hart ID, FDT pointer và quyền điều khiển ban đầu ở step 3.", "Hợp đồng handoff a0, a1 đã có trong baseline."],
                    ["RoT-FW", "Nhận REPORT(3), trả boot state, xác thực file FIT đã ký qua VERIFY_IMAGE và khóa vùng nhớ theo policy.", "Chưa tích hợp vào baseline; RoT-FW hiện còn giới hạn image 64 KiB và window DDR."],
                    ["U-Boot", "Khởi tạo profile, chọn boot policy, gọi RoT, nạp FIT và thực hiện handoff bằng `bootm`.", "Đường raw QSPI có baseline, xem hình baseline ngay sau bảng; RoT client, FIT runtime, eMMC, network vẫn BLOCKED/TBD."],
                    ["PS QSPI, SPI NOR", "PS QSPI chứa `linux.itb.signed`; SPI NOR chứa Environment redundant.", "Vị trí file FIT trên QSPI là TBD_PRODUCT; bus/CS đối chiếu config và Device Tree đúng board revision."],
                    ["DDR", "Chứa file FIT tại `fit_addr - region_len`; RoT đọc qua DMA khi xác thực.", "U-Boot phải đẩy D-cache ra DDR trước VERIFY_IMAGE và không ghi vùng FIT tới khi `bootm` copy xong."],
                    ["Linux", "Nhận Kernel, DTB, initramfs từ FIT đã xác thực và boot hart ID sau handoff.", "Linux boot thành công chỉ được kết luận bằng bằng chứng runtime trên đúng board."],
                ]}},
                {"figure": {"id": "system_baseline", "src": "s2_2.png", "caption": "Baseline hiện tại của U-Boot: boot raw QSPI bằng cp.b và booti", "width": 16.0}},
                {"p": "Baseline hiện tại trong SW_U-boot chỉ có đường raw QSPI: `bootcmd_qspi` chạy `boot_qspi`, kiểm DTB, magic của Linux Image và kích thước initramfs ngay trên aperture PS QSPI, copy ba artifact vào DDR bằng `cp.b` rồi gọi `booti`. Đường này không gọi RoT, không dùng FIT và không kiểm chữ ký; khi thiếu nguồn hoặc `booti` trả về, `boot_fail` in lỗi và giữ quyền ở console. Baseline là điểm xuất phát để phát triển, không phải profile sản phẩm."},
            ]},
            {"heading": "Yêu cầu hệ thống", "role": "requirements", "body": [
                {"p": "Mỗi yêu cầu có tên, phát biểu, nguồn dẫn xuất, phương pháp kiểm và tiêu chí đạt riêng. Tiêu chí đạt nêu giá trị hoặc điều kiện quan sát được; giá trị phụ thuộc phần cứng hoặc sản phẩm chưa chốt được ghi TBD_HW hoặc TBD_PRODUCT."},
                {"table": id_catalog("SR", entries)},
            ]},
            *grouped(entries, SR_GROUPS, "requirements", "SR"),
            {"heading": "Liên kết nguồn", "role": "allocation", "body": [{"allocation": {"of": "UR", "by": "SR", "field": "derives", "caption": "Yêu cầu hệ thống phân rã từ nhu cầu người dùng", "cols": ["UBOOT-UR", "Tên yêu cầu", "UBOOT-SR"], "widths": [4.0, 6.2, 6.3], "all": True}}]},
        ] + ending()
    if kind == "AD":
        return [
            {"heading": "Tóm tắt điều hành", "role": "introduction", "body": [
                {"p": "Tài liệu này mô tả U-Boot của SOVRA từ khi nhận quyền điều khiển từ OpenSBI đến khi bàn giao cho Linux. Mục tiêu của bản Draft V0.1 là thống nhất ranh giới khối, đường dữ liệu, trạng thái triển khai và các quyết định còn mở; tài liệu chưa phải bằng chứng Linux đã boot trên board."},
                {"table": id_catalog("AD", entries)},
                {"table": {"id": "ad_executive_status", "caption": "Trạng thái thiết kế tại thời điểm rà soát", "cols": ["Phạm vi", "Kết luận ngắn", "Trạng thái"], "widths": [4.2, 8.3, 4.0], "rows": [
                    ["Đường boot hiện hành", "OpenSBI bàn giao cho U-Boot; U-Boot đọc DTB, Linux Image và initramfs từ PS QSPI, copy vào DDR rồi gọi `booti`", "Có trong mã baseline"],
                    ["Quan sát và cấu hình", "UART console và Environment phục vụ lựa chọn, địa chỉ runtime và thông báo lỗi", "Baseline external SPI NOR đã xác định; chờ bằng chứng persistence trên board"],
                    ["Khởi động an toàn", "FIT, chữ ký và kết quả CSU phải nằm trước Linux handoff", "Thiết kế theo secure boot policy"],
                    ["Giao tiếp bổ sung", "eMMC và I2C phục vụ profile phần cứng; network chỉ dành cho debug load firmware", "Cần xác nhận cấu hình và phần cứng"],
                ]}},
                {"warning": "Chưa đủ điều kiện phê duyệt cho sản phẩm: cần bằng chứng persistence Environment trên đúng board, chốt địa chỉ FDT runtime, profile raw/FIT, tích hợp RoT client, quyền PMP, cache/DMA và key policy."},
                {"note": "Quy ước hình theo STD-FLOWCHART-01 v1.2: nền xanh dương nét liền là thành phần hoặc bước có căn cứ trong baseline; nền vàng nét đứt là mục tiêu, giao tiếp chưa tích hợp hoặc TBD; nền xanh lá là kết quả thành công; nền cam là nhánh dừng lỗi. Viền và mũi tên màu đen; nhãn trên mũi tên ghi điều kiện hoặc dữ liệu."},
            ]},
            {"heading": "Quyết định cần phê duyệt", "role": "context", "body": [
                {"p": "Các quyết định dưới đây ảnh hưởng trực tiếp tới source, test plan và tiêu chí nghiệm thu. Chúng cần một giá trị duy nhất từ chủ thiết kế; tool sinh tài liệu không tự chọn thay."},
                {"table": {"id": "ad_open_decisions", "caption": "Các quyết định còn mở", "cols": ["Quyết định", "Thông tin hiện có", "Cần chốt"], "widths": [4.3, 6.4, 5.8], "rows": [
                    ["Profile sản phẩm", "Đã chốt 2026-11-23: secure boot với FIT và `bootm`; RoT xác thực toàn bộ file FIT. Raw QSPI bằng `cp.b` và `booti` chỉ là baseline phát triển", "Nhóm RoT chấp nhận payload KERNEL là FIT, nâng giới hạn image và window DDR; vị trí file FIT trên QSPI; SOVRA có SPL hay không"],
                    ["Boot profile SOVRA", "`configs/sovra/sovra.dts` của RoT là profile 3: FSBL, SPL, bundle {OpenSBI, U-Boot, DTB}, KERNEL. Tài liệu giải thích VERIFY_IMAGE của RoT lấy ví dụ FSBL, U-Boot, OpenSBI, kernel", "Profile thật của SOVRA: có SPL không, OpenSBI đứng trước hay sau U-Boot, step của U-Boot"],
                    ["Thử lại sau VERIFY_IMAGE FAIL", "RoT cho phép: boot state không đổi, vùng nhớ đã mở khóa; mọi lần thử phải nạp lại image và đi qua RoT, không chuyển sang image dự phòng", "Có thử lại không và bao nhiêu lần (TBD_PRODUCT); đề xuất mặc định không thử lại"],
                    ["Quyền báo step 3", "Đã chốt 2026-11-23: U-Boot báo step 3 qua driver mailbox của mình; REPORT là giao dịch đầu tiên theo bản release RoT", "Không còn mở"],
                    ["Environment evidence", "Baseline dùng external SPI NOR bus 1/CS 0 tại `0x00700000/0x00780000`; cặp `0x03fc0000/0x03fe0000` thuộc layout QSPI khác", "Xác nhận chip/board, vùng bảo vệ và persistence bằng reset/readback"],
                    ["FDT runtime", "Baseline dùng `0x82000000`; giá trị `0x83000000` còn cần xác minh", "Một địa chỉ cùng giới hạn expand/relocate"],
                    ["RoT/CSU", "Boot Service dùng MMIO 32-bit và polling RSP_READY; U-Boot client chưa có", "Base/PMP, timeout, cache, key policy, profile và quyền report step"],
                    ["Dung lượng DDR", "Device Tree khai báo 2 GiB tại `memory@80000000`; dung lượng khả dụng thực tế còn cần xác minh", "Một giá trị dung lượng để tính giới hạn trên của Kernel, DTB, initramfs và vùng relocate"],
                ]}},
            ]},
            {"heading": "Nguyên lý và phạm vi", "role": "context", "body": [
                {"p": "Bootflow sản phẩm của SOVRA phục vụ secure boot. RoT giữ boot state và xác thực từng stage theo boot profile build sẵn trong RoT-FW, trước khi stage đó được chạy. Theo `configs/sovra/sovra.dts` của repo RoT (profile_id 3), FSBL là step 1 do RoT tự xác thực, SPL là step 2, bundle OpenSBI, U-Boot và DTB là step 3, Kernel là step 4. U-Boot chạy ở S-mode, báo hoàn tất step 3 và yêu cầu RoT xác thực Kernel trước khi chuyển quyền. Đường raw QSPI dùng `cp.b` rồi `booti` trong baseline chỉ phục vụ phát triển, không phải bootflow sản phẩm."},
                {"p": "OpenSBI bàn giao cho U-Boot ở S-mode và tiếp tục cung cấp SBI service ở M-mode. U-Boot chọn nguồn, chuẩn bị image và chuyển quyền sang Linux. Việc U-Boot gọi lệnh handoff chỉ chứng minh bước chuyển điều khiển được yêu cầu, không tự chứng minh Linux đã chạy ổn định."},
                {"figure": {"id": "architecture_boot_chain", "src": "s3_1.png", "caption": "Chuỗi secure boot không SPL: stage, privilege mode và boot state RoT", "width": 13.5}},
                {"note": "Thiết kế SOVRA không dùng SPL (chốt 2026-11-25). Các hình chuỗi boot vẽ FSBL, OpenSBI, U-Boot và Linux; FSBL yêu cầu RoT xác thực bundle OpenSBI, U-Boot, DTB. Số step của U-Boot trong boot profile RoT là TBD cho tới khi nhóm RoT chốt profile; các mục khác của tài liệu vẫn ghi step 3 theo profile_id 3 trong repo RoT."},
                {"p": "Mũi tên đứt biểu diễn request Boot Service và trỏ tới boot state mà request làm chuyển. Boot state chỉ đi một chiều trong một chu kỳ boot; verify thất bại không đổi state. SPL ở step 2 lấy theo DTS tham chiếu của RoT và cần xác nhận với chuỗi boot thực tế của SOVRA."},
                {"table": {"id": "ad_platform", "caption": "Nền tảng mục tiêu và miền sử dụng", "cols": ["Thông số", "Giá trị từ source baseline", "Bên dùng"], "widths": [3.8, 8.0, 4.5], "rows": [
                    ["CPU", "Hai Rocket hart, RV64, S-mode cho U-Boot; MMU SV39", "Startup, boot policy, Linux handoff"],
                    ["DDR", "memory@80000000; Device Tree khai báo 0x80000000 byte (2 GiB), dung lượng khả dụng còn cần xác minh", "Kernel, FDT, initramfs và U-Boot runtime"],
                    ["Timebase", "`timebase-frequency = 500000`", "Countdown, timeout và log thời gian"],
                    ["UART", "`chosen/stdout-path = &uart0`", "Console, boot log và chẩn đoán"],
                    ["Storage", "PS QSPI aperture cho artifact; external SPI NOR bus 1/CS 0 cho Environment", "QSPI loader và Environment backend"],
                ]}},
                {"p": "Kiến trúc tách ba câu hỏi: khởi động từ đâu (boot policy), dữ liệu được đặt ở đâu và có hợp lệ về cấu trúc không (loader), và image có được phép thực thi không (security policy). Tách trách nhiệm này giúp xác định ranh giới lỗi và test đúng tầng. Raw QSPI, FIT, eMMC và CSU được biểu diễn thành các profile; network chỉ là kênh debug load firmware, không phải boot source sản phẩm."},
            ]},
            {"heading": "Sơ đồ khối đường boot hiện hành", "role": "overview", "body": [
                {"p": "Các khối dưới đây là trách nhiệm logic của U-Boot, không khẳng định mỗi khối là một module C riêng. Boot flow nhận handoff từ OpenSBI, chọn profile được policy cho phép, đọc artifact từ media tương ứng rồi chuẩn bị Linux handoff. Environment lưu trên SPI NOR; boot artifact nằm ở vùng PS QSPI hoặc eMMC theo profile. Hai miền dữ liệu không được gộp làm một."},
                {"figure": {"id": "architecture_overview", "src": "s3_2.png", "caption": "Sơ đồ khối đường khởi động đang có trong baseline", "width": 16.0}},
                {"p": "Mũi tên chính biểu diễn điều khiển khởi động. Mũi tên từ flash biểu diễn dữ liệu, còn UART mang trạng thái và lỗi. eMMC, I2C/EEPROM, CSU và network debug là các giao tiếp bổ sung; network không phải boot source của sản phẩm."},
            ]},
            {"heading": "Trách nhiệm các khối", "role": "components", "body": [
                {"p": "Entry chuẩn bị U-Boot sau handoff; boot policy quyết định hành động; Environment cung cấp cấu hình runtime; loader chịu trách nhiệm lấy artifact; Linux handoff thực hiện chuyển quyền. Console là đường quan sát và điều khiển khi boot bị giữ lại. Những tên này là ranh giới trách nhiệm logic; code U-Boot có thể đặt chúng trong command, driver và board script khác nhau."},
                {"table": {"id": "ad_layers", "caption": "Phân lớp phần mềm và quan hệ gọi", "cols": ["Lớp", "Module / ID", "Được gọi bởi"], "widths": [3.4, 8.0, 4.9], "rows": [
                    ["1. Startup và handoff", "Entry từ OpenSBI, UBOOT-SWS-001 / UBOOT-SWS-009", "Firmware nền tảng"],
                    ["2. Điều phối", "Boot Policy, Environment Manager, UBOOT-SWS-003 / UBOOT-SWS-004 / UBOOT-SWS-015", "Startup và autoboot"],
                    ["3. Loader và driver", "Image Loader, UART/QSPI/eMMC/I2C driver, UBOOT-SWS-005 / UBOOT-SWS-006 / UBOOT-SWS-011", "Boot Policy"],
                    ["4. Security và lỗi", "Security Gate, Error Handler, UBOOT-SWS-007 / UBOOT-SWS-008 / UBOOT-SWS-012", "Loader và policy"],
                    ["5. Linux handoff", "FDT/bootargs/initramfs, UBOOT-SWS-014", "Sau khi tiền điều kiện đạt"],
                ]}},
                {"table": {"id": "ad_blocks", "caption": "Trách nhiệm và đầu ra của từng khối logic", "cols": ["Khối", "Đầu vào", "Xử lý", "Đầu ra"], "widths": [3.1, 3.7, 5.2, 4.5], "rows": [
                    ["Entry / board init", "OpenSBI: hart ID, FDT", "Khởi tạo trạng thái U-Boot và console theo cấu hình board", "Điều khiển sang boot policy"],
                    ["Boot policy", "Environment runtime, menu hoặc countdown", "Chọn lệnh boot được cấu hình; profile hiện hành chỉ có QSPI khả dụng", "`run boot_qspi` hoặc console"],
                    ["Environment", "Mặc định và bản lưu SPI NOR", "Nạp biến, kiểm tra CRC và cung cấp cấu hình runtime", "`bootcmd`, địa chỉ và tham số"],
                    ["QSPI loader", "DTB, Image, initramfs tại PS QSPI", "Kiểm tra header tối thiểu và copy sang DDR", "Địa chỉ, kích thước và trạng thái lỗi"],
                    ["Linux handoff", "Kernel, FDT, initramfs trong DDR", "Gọi `booti` theo profile raw Image", "Quyền điều khiển sang Linux hoặc lỗi"],
                    ["UART console", "Lệnh người dùng, `boot_errmsg`", "Hiển thị trạng thái và nhận lệnh trong profile phát triển", "Log và lựa chọn khởi động"],
                ]}},
                {"p": "Environment chỉ chứa các biến và lệnh được chọn cho phiên boot. Bản lưu ở SPI NOR và các artifact ở PS QSPI là hai miền dữ liệu khác nhau; loader không được suy địa chỉ artifact từ offset Environment. Ranh giới giữa các khối được mô tả tiếp theo bằng dữ liệu vào, quyền sở hữu và phản hồi lỗi."},
            ]},
            {"heading": "Chi tiết quyết định thiết kế", "role": "components", "items": entries},
            {"heading": "Giao tiếp giữa các khối", "role": "interfaces", "body": [
                {"p": "Giao tiếp firmware là handoff qua thanh ghi và FDT; giao tiếp giữa policy và loader là lệnh U-Boot cùng biến Environment; giao tiếp loader với boot media là đọc địa chỉ nguồn; giao tiếp với Linux là các vùng DDR và quy ước `booti`. Mỗi bên nhận phải kiểm tra tiền điều kiện trước khi dùng dữ liệu do bên gửi tạo ra."},
                {"table": {"id": "ad_interfaces", "caption": "Dữ liệu và điều kiện tại ranh giới các khối", "cols": ["Nguồn và đích", "Dữ liệu hoặc lệnh", "Điều kiện và phản hồi"], "widths": [4.2, 5.8, 6.5], "rows": [
                    ["OpenSBI đến Entry", "hart ID trong `a0`, con trỏ FDT trong `a1`; S-mode", "Đường handoff theo đặc tả đầu vào; cần kiểm tra FDT hợp lệ trước khi dùng"],
                    ["Environment đến Boot policy", "`bootcmd`, `distro_bootcmd`, tham số địa chỉ và menu", "Chỉ dùng cấu hình hợp lệ; lỗi đọc dùng mặc định hoặc nhánh lỗi theo policy"],
                    ["Boot policy đến QSPI loader", "`bootcmd_qspi` gọi `boot_qspi`", "Đường QSPI hiện hành; menu eMMC trả lỗi unavailable"],
                    ["PS QSPI qua Loader đến DDR", "DTB, Linux Image, initramfs; `cp.b`", "Nguồn và vùng đích phải hợp lệ, không chồng lấn; các giá trị layout còn phải chốt"],
                    ["Loader qua Handoff đến Linux", "`booti` với địa chỉ Kernel, initrd size và FDT", "Nếu lệnh trả về hoặc tiền điều kiện sai, báo lỗi; không tuyên bố Linux đã chạy"],
                    ["Loader đến UART console", "`boot_errmsg` qua `boot_fail`", "Lưu nguyên nhân lỗi và giữ quyền điều khiển ở U-Boot"],
                    ["U-Boot và RoT/CSU", "Opcode và register map có hợp đồng; driver, base và profile runtime còn TBD", "Không là đường xác thực của baseline hiện hành"],
                ]}},
                {"p": "Lỗi đọc, lỗi định dạng và lỗi handoff là các trạng thái khác nhau. `boot_errmsg` mang nguyên nhân về console; `boot_fail` giữ U-Boot ở phía điều khiển. Boot Service RoT đã mô tả register map, opcode và response, nhưng U-Boot chưa có client; base/PMP, timeout, profile, cache và bằng chứng board vẫn phải chốt trước khi dùng."},
            ]},
            {"heading": "Dữ liệu và trạng thái tích hợp", "role": "data", "body": [
                {"p": "Loader đọc header và metadata ngay tại nguồn QSPI, sau đó copy DTB, Kernel và initramfs vào các vùng DDR dùng cho handoff. Địa chỉ nguồn, kích thước lấy từ header/DTB và địa chỉ đích phải tạo thành các khoảng không vượt quá dung lượng và không đè lên vùng U-Boot hoặc nhau. Script hiện hành chưa kiểm tra đầy đủ các khoảng này; đây là ràng buộc thiết kế cần đóng bằng layout đã duyệt."},
                {"table": {"id": "architecture_ddr_layout", "caption": "Layout DDR logic; vùng relocate phải kiểm tra ở runtime", "cols": ["Địa chỉ", "Vùng", "Kích thước và ghi chú"], "widths": [3.0, 5.5, 8.0], "rows": [
                    ["Đỉnh DDR", "Giới hạn DDR, phải chốt", "Device Tree: 2 GiB, đỉnh 0x100000000; tài liệu đầu vào: 256 MB, đỉnh 0x90000000 (TBD_HW)"],
                    ["Runtime", "U-Boot sau relocate, malloc, stack", "Cấp phát từ đỉnh DDR khi chạy; malloc 8 MiB; giá trị thật xem bằng `bdinfo`"],
                    ["0x88000000", "loadaddr mặc định", "CONFIG_SYS_LOAD_ADDR, dùng cho lệnh nạp thủ công"],
                    ["0x84000000", "initramfs, `ramdisk_addr_r`", "Mẫu 21,69 MiB, kết thúc 0x855AF6E2"],
                    ["0x82000000", "DTB, `fdt_addr_r`", "Mẫu 4,46 KiB; có thể expand khi chuẩn bị boot"],
                    ["0x81000000", "Linux Image, `kernel_addr_r`", "Mẫu 14,73 MiB, kết thúc 0x81EB9C00; còn 1,27 MiB tới DTB"],
                    ["0x80200000", "U-Boot, `u-boot.bin` và control DTB", "Entry từ OpenSBI; relocate lên đỉnh DDR sau init"],
                    ["0x80100000", "Pre-console buffer", "4 KiB theo tài liệu đầu vào"],
                    ["0x80000000", "OpenSBI, `fw_jump.bin`", "Đáy DDR; firmware nền tảng ở M-mode"],
                ]}},
                {"table": {"id": "ad_storage", "caption": "Phân biệt miền lưu trữ và trạng thái nguồn boot", "cols": ["Miền", "Vai trò", "Trạng thái"], "widths": [4.0, 6.5, 6.0], "rows": [
                    ["PS QSPI", "Nguồn DTB, Kernel, initramfs của đường raw", "Có trong script `boot_qspi`; layout cần xác nhận"],
                    ["External SPI NOR", "Environment dự phòng trên bus 1, CS 0", "Baseline: primary 0x00700000, redundant 0x00780000; cần evidence reset/readback"],
                    ["DDR", "Vùng đích cho Kernel, FDT và initramfs", "Địa chỉ runtime cần đối chiếu `bdinfo` và kích thước thật"],
                    ["eMMC / I2C / network debug", "eMMC là media, I2C đọc MAC từ EEPROM, network chỉ nạp firmware khi debug", "Cần controller, bus và quyền debug tương ứng"],
                    ["FIT / RoT-CSU", "Định dạng và xác thực mục tiêu", "FIT option có trong cấu hình; `boot_qspi` hiện gọi `booti` raw, CSU chưa tích hợp"],
                ]}},
                {"table": {"id": "architecture_qspi_layout", "caption": "Layout PS QSPI 64 MiB chứa boot artifact, aperture 0xC0000000", "cols": ["Offset", "Vùng", "Dự trữ", "Biến Environment"], "widths": [3.0, 5.0, 2.5, 6.0], "rows": [
                    ["0x03FE0000", "ENVB theo tài liệu đầu vào", "128 KiB", "Baseline không dùng"],
                    ["0x03FC0000", "ENVA theo tài liệu đầu vào", "128 KiB", "Baseline không dùng"],
                    ["0x01A00000", "`rootfs.bin`, initramfs", "37,75 MiB", "`qspi_rootfs_addr` = 0xC1A00000"],
                    ["0x00600000", "`kernel.bin`, Linux Image", "20 MiB", "`qspi_kernel_addr` = 0xC0600000"],
                    ["0x00500000", "`dtb.dtb`", "1 MiB", "`qspi_dtb_addr` = 0xC0500000"],
                    ["0x00300000", "`u-boot.bin`", "2 MiB", "FSBL nạp"],
                    ["0x00100000", "`fw_jump.bin`, OpenSBI", "2 MiB", "FSBL nạp"],
                    ["0x00000000", "`riscv-fsbl.bin`", "1 MiB", "BootROM đọc"],
                ]}},
                {"table": {"id": "architecture_nor_env_layout", "caption": "Layout Environment của baseline trên external SPI NOR, bus 1 CS 0", "cols": ["Offset", "Vùng", "Cấu hình defconfig"], "widths": [3.0, 6.0, 7.5], "rows": [
                    ["0x00780000", "Environment redundant", "CONFIG_ENV_OFFSET_REDUND"],
                    ["0x00700000", "Environment primary", "CONFIG_ENV_OFFSET"],
                ]}},
                {"p": "Mỗi bản Environment 128 KiB (ENV_SIZE 0x20000), sector xoá 64 KiB; vùng còn lại của SPI NOR chưa có layout được duyệt."},
                {"p": "Các địa chỉ DDR trong bảng layout là địa chỉ logic của boot flow; U-Boot có thể relocate và cấp phát runtime. Vì vậy sơ đồ không thay thế kiểm tra địa chỉ thực tế. Trước khi phê duyệt, cần đối chiếu giá trị Environment, `bdinfo`, kích thước artifact và layout flash của board."},
            ]},
            {"heading": "Kiến trúc driver và phần cứng", "role": "components", "body": [
                {"p": "Command và boot policy không truy cập phần cứng bằng địa chỉ tùy ý; chúng đi qua subsystem U-Boot và driver tương ứng. Driver chịu trách nhiệm probe controller, clock, pinmux, protocol và media. Vì vậy một lệnh đã được bật trong cấu hình chỉ chứng minh command có mặt, chưa chứng minh controller và board wiring hoạt động."},
                {"table": {"id": "architecture_driver_layers", "caption": "Các lớp từ boot policy tới controller và trạng thái tích hợp của baseline", "cols": ["Lớp", "Có trong baseline", "Chưa tích hợp"], "widths": [3.5, 8.0, 5.0], "rows": [
                    ["Lệnh và boot policy", "`bootmenu`, `run`; `fdt`, `cp.b`, `md`; `booti`, `bootm`; `sf`, `env`, `saveenv`", "Không có"],
                    ["Subsystem", "Environment (`env/sf.c`); FDT, FIT (`image-fit.c`); SPI-mem, SPI-NOR", "Block, network"],
                    ["Driver", "UART (`sifive,uart0`); PS QSPI (`zynqmp-qspi`); external SPI (`sifive,spi0`)", "eMMC, Ethernet, I2C, CSU mailbox"],
                    ["Phần cứng", "UART 0x10020000; PS QSPI 0xFF0F0000; SPI 0x10030000", "Controller, clock, pinmux của phần chưa tích hợp: TBD_HW"],
                ]}},
                {"p": "UART và đường QSPI phục vụ boot; eMMC cung cấp media, I2C đọc MAC từ EEPROM, CSU phục vụ secure boot và network chỉ phục vụ debug load firmware. Khi driver của profile đang chọn thất bại, boot policy phải kết thúc nhánh đó và chỉ fallback nếu policy đã định nghĩa."},
            ]},
            {"heading": "Trình tự điều khiển", "role": "dynamic_behavior", "body": [
                {"figure": {"id": "architecture_sequence", "src": "s3_6.png", "caption": "Trình tự boot raw QSPI của baseline phát triển, chưa có bước xác thực", "width": 16.0}},
                {"steps": ["OpenSBI bàn giao hart ID và FDT; U-Boot khởi tạo board, console và Environment.",
                           "Boot policy chọn đường khả dụng. Với profile hiện hành, `distro_bootcmd` dẫn tới `bootcmd_qspi` rồi `boot_qspi`.",
                           "Loader kiểm tra DTB, magic của RISC-V Image và kích thước initramfs trong DTB nguồn; sau đó copy ba artifact sang DDR.",
                           "U-Boot gọi `booti`. Mọi nhánh kiểm tra/copy lỗi hoặc `booti` trả về phải tới `boot_fail` và console."]},
                {"p": "Các kiểm tra hiện tại là kiểm tra cấu trúc tối thiểu, chưa chứng minh hash/chữ ký. Việc thêm FIT và RoT/CSU cần đường xác thực riêng cùng policy, ICD và test vector được duyệt."},
            ]},
            {"heading": "Kiến trúc secure boot với RoT", "role": "risks", "body": [
                {"p": "Production dùng FIT image gồm Kernel, DTB và initramfs. Toàn bộ file FIT được ký thêm một RoT manifest bằng công cụ release của RoT, với image_type KERNEL của step 4. U-Boot đưa FIT vào DDR, yêu cầu RoT xác thực rồi mới chạy `bootm` trên chính vùng đã xác thực. RoT không phân tích FIT, chỉ hash mọi byte của payload, nên mọi thứ nằm trong FIT đều được phủ. Cấu hình FIT trong defconfig không có nghĩa đường boot QSPI hiện tại đã đi qua các bước này."},
                {"figure": {"id": "architecture_secure_sequence", "src": "s3_8.png", "caption": "Trình tự secure boot toàn hệ thống không SPL; số step theo boot profile RoT là TBD", "width": 16.0}},
                {"p": "Mỗi stage gửi REPORT_STAGE_COMPLETE cho step của chính nó như giao dịch mailbox đầu tiên sau khi nhận quyền, rồi mới yêu cầu xác thực step kế tiếp. REPORT của step n mở khóa các vùng until handoff của step nhỏ hơn n. U-Boot là bên báo step 3, qua driver mailbox của U-Boot; OpenSBI không dùng mailbox. Hai điều kiện nằm ngoài U-Boot nhưng chặn toàn chuỗi. Thứ nhất, RoT-FW hiện trả POLICY_DENIED cho FIT_META ở step 3, nên boot state không tới được STEP_3_OK. Thứ hai, Linux cần driver mailbox để gửi REPORT(4), nếu không hệ thống không vào OS_RUNNING và vùng U-Boot S-mode vẫn bị khóa."},
                {"figure": {"id": "architecture_verification_paths", "src": "s3_7.png", "caption": "Chuỗi tin cậy: RoT xác thực bundle OpenSBI, U-Boot và toàn bộ FIT Linux", "width": 13.0}},
                {"p": "Ở step 4, RoT hash toàn bộ file FIT tại `fit_addr`, gồm metadata, Kernel, DTB và initramfs; sửa một byte bất kỳ đều làm chữ ký RoT sai. `bootm` sau đó copy Kernel, DTB, initramfs từ chính vùng đã xác thực; mã copy thuộc U-Boot, vốn đã được RoT xác thực ở step 3. FDT được `bootm` sửa sau khi copy, đây là sửa đổi của mã tin cậy. Policy KERNEL của RoT không khóa vùng nhớ, nên U-Boot không được ghi vào vùng FIT từ lúc verify tới khi `bootm` copy xong. Chữ ký FIT của U-Boot là lớp bổ sung tùy chọn; khi dùng, khóa nằm trong control DTB nên control DTB phải thuộc phần byte RoT đã xác thực ở step 3."},
                {"figure": {"id": "architecture_rot_mailbox", "src": "s3_9.png", "caption": "Kết nối U-Boot S-mode với RoT-FW qua boot mailbox và DDR dùng chung", "width": 16.0}},
                {"p": "U-Boot chỉ dùng bốn lệnh: REPORT_STAGE_COMPLETE, GET_VERSION, GET_BOOT_STATE và VERIFY_IMAGE với START=0. Khởi động, giữ, thả hay cập nhật firmware của NPU, LPU, DSP (VERIFY_IMAGE với START=1, CORE_HOLD, CORE_RELEASE) do Linux thực hiện sau khi boot, nằm ngoài phạm vi U-Boot. Vùng RoT đang kiểm tra hoặc đã khóa theo policy bị chặn ghi ở phần cứng; U-Boot ghi nhầm vào đó sẽ gặp lỗi bus (store access fault)."},
                {"p": "U-Boot không gửi payload qua mailbox. Request chỉ mang opcode, tham số và địa chỉ; RoT tự đọc header tại ADDR1 và payload tại load_address bằng DMA, không qua cache của CPU. Vì vậy U-Boot phải clean cache trước khi ghi CMD. Mailbox Client truy cập thanh ghi bằng MMIO 32-bit đơn, polling RSP_READY và không dùng IRQ. OpenSBI phải cấp quyền PMP cho S-mode tới vùng mailbox; base address và quyền truy cập còn TBD_HW."},
                {"p": "Những quyết định còn mở gồm việc nhóm RoT chấp nhận payload KERNEL là FIT, giới hạn kích thước và window DDR của image KERNEL, thời gian xử lý tối đa của một request, timeout phía U-Boot, xử lý race giữa abort và response, cache maintenance, có giữ chữ ký FIT của U-Boot hay không. Không được fallback từ một image xác thực thất bại sang raw image chưa xác thực."},
            ]},
        ] + ending() + [
            {"heading": "Phân bổ yêu cầu", "role": "allocation", "appendix": True, "body": [{"allocation": {"of": "SR", "by": "AD", "field": "satisfies", "caption": "Liên kết System Requirement đến Software Spec", "cols": ["UBOOT-SR", "Tên yêu cầu", "UBOOT-SWS"], "widths": [4.0, 6.2, 6.3], "all": True}}]},
        ]
    if kind == "DD":
        dd_sections = [
            {"heading": "Tóm tắt kỹ thuật", "role": "introduction", "body": [
                {"p": "Tài liệu này chuyển các quyết định cấp trên thành thuật toán, hợp đồng dữ liệu và điều kiện lỗi để kỹ sư có thể triển khai và review. Source baseline hiện có đường raw PS-QSPI đến DDR rồi gọi `booti`, cùng backend Environment redundant trên external SPI NOR. FIT signature được bật và có host helper tạo signed FIT/control-DTB, nhưng boot policy mặc định chưa gọi `bootm`; U-Boot chưa có RoT mailbox client, dù opcode và register map đã được mô tả."},
                {"table": {"id": "dd_engineering_summary", "caption": "Đường xử lý chính và tiêu chí dừng", "cols": ["Giai đoạn", "Thiết kế", "Điều kiện dừng"], "widths": [3.8, 7.2, 5.5], "rows": [
                    ["Nhận đầu vào", "Đọc FDT, Image và initramfs từ các offset QSPI đã cấu hình", "FDT/magic/metadata không hợp lệ"],
                    ["Chuẩn bị DDR", "Baseline tính kích thước rồi copy; kiểm range, overflow và overlap là bước thiết kế phải bổ sung trước copy", "Hiện chỉ lỗi lệnh copy có thể dừng nhánh; chưa có verdict range/overlap"],
                    ["Handoff", "Cập nhật FDT cuối cùng và gọi `booti` với Kernel, initramfs và FDT", "Tiền điều kiện thiếu hoặc `booti` trả về"],
                    ["Khởi động sản phẩm", "Báo step 3, nạp file FIT đã ký RoT, RoT VERIFY_IMAGE trên toàn FIT, rồi `bootm` trên vùng đã xác thực", "Report, kích thước, response RoT, timeout hoặc `bootm` lỗi"],
                ]}},
                {"note": "Các kiểm tra range, overflow và overlap là thiết kế bắt buộc cần bổ sung; script baseline hiện mới kiểm tra FDT, Image magic và metadata initramfs."},
            ]},
            {"heading": "Điều kiện hoàn thành thiết kế", "role": "conventions", "body": [
                {"table": {"id": "dd_definition_of_done", "caption": "Các đầu vào phải được chốt trước khi triển khai cho sản phẩm", "cols": ["Hạng mục", "Đầu ra cần có", "Trạng thái hiện tại"], "widths": [4.1, 7.0, 5.4], "rows": [
                    ["Bản đồ bộ nhớ", "Nguồn/đích, kích thước tối đa, vùng cấm và quy tắc chồng lấn", "Có địa chỉ trong baseline; dung lượng DDR khả dụng, giới hạn runtime và overlap cần chốt và cần evidence phần cứng"],
                    ["Flash layout", "Một layout cho artifact và một layout cho Environment trên đúng chip", "Artifact dùng PS-QSPI aperture; Environment dùng SPI bus 1/CS 0, 0x00700000/0x00780000 trong defconfig; cần evidence erase/readback"],
                    ["Boot policy", "Nguồn được phép, thứ tự, fallback và profile raw/FIT", "Raw QSPI có trong baseline; production chưa chốt"],
                    ["Giao tiếp bảo mật", "Key policy, manifest ABI, CSU request/response, timeout và mã lỗi", "TBD"],
                    ["Bằng chứng kiểm thử", "Test vector, raw log, artifact hash và board revision", "Chưa có trong tài liệu thiết kế"],
                ]}},
            ]},
            {"heading": "Phạm vi triển khai", "role": "conventions", "body": [
                {"p": "Tài liệu tách đường raw QSPI đã có trong baseline khỏi eMMC, Ethernet, FIT và RoT/CSU đang ở mức thiết kế mục tiêu. Sơ đồ không biến nhánh mục tiêu thành bằng chứng triển khai. Địa chỉ và timeout chưa được xác nhận giữ TBD_HW/TBD_PRODUCT."},
                {"p": "Baseline U-Boot v2024.01 được xác định theo revision của bản phát hành. Các vị trí mã ở bảng DD là đường dẫn tương đối trong repo; phiên bản, cấu hình và artifact dùng để kiểm thử phải được ghi trong báo cáo từng lần chạy."},
            ]},
            {"heading": "Mã nguồn triển khai và quy tắc tham chiếu", "role": "conventions", "body": [
                {"p": "Mỗi DD được đối chiếu với file, symbol, cấu hình hoặc Device Tree của baseline. Tên hàm được ghi khi đã xác định trực tiếp; phần chưa có implementation hoặc chưa có hợp đồng phần cứng được ghi TBD, không suy đoán tên hàm."},
                {"table": {"id": "dd_source_map", "caption": "Danh mục file nguồn và phân bổ Detail Design", "cols": ["File", "Vai trò", "Module (UBOOT-SWS)", "DD"], "widths": [5.1, 5.0, 4.0, 4.0], "rows": [
                    ["configs/viettel_sovra_rocket_deconfig", "Cấu hình build, boot delay, FIT/RSA/SHA-256, MMC/NET enablement, Environment layout", "UBOOT-SWS-003, UBOOT-SWS-004, UBOOT-SWS-006, UBOOT-SWS-007, UBOOT-SWS-011", "UBOOT-SDD-BOOT-008, UBOOT-SDD-ENV-002..004, UBOOT-SDD-IMG-001..002"],
                    ["board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env", "Boot policy, raw QSPI loader, runtime addresses và error path", "UBOOT-SWS-003, UBOOT-SWS-006, UBOOT-SWS-009, UBOOT-SWS-012, UBOOT-SWS-014", "UBOOT-SDD-BOOT-002..003, UBOOT-SDD-BOOT-006..007, UBOOT-SDD-ERR-003..004, UBOOT-SDD-MEM-001..002"],
                    ["board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c", "Board hook và board identification console", "UBOOT-SWS-002, UBOOT-SWS-013", "UBOOT-SDD-BOOT-002, UBOOT-SDD-DRV-001, UBOOT-SDD-ERR-003"],
                    ["include/configs/viettel_sovra_rocket.h", "Đăng ký boot target QSPI và bootcmd_qspi", "UBOOT-SWS-003, UBOOT-SWS-015", "UBOOT-SDD-BOOT-002..003"],
                    ["common/autoboot.c", "Xử lý countdown, abort và boot menu", "UBOOT-SWS-003, UBOOT-SWS-013, UBOOT-SWS-015", "UBOOT-SDD-BOOT-002, UBOOT-SDD-ERR-004"],
                    ["env/sf.c", "Đọc/ghi redundant Environment trên SPI NOR", "UBOOT-SWS-004, UBOOT-SWS-011", "UBOOT-SDD-ENV-002..004"],
                    ["arch/riscv/dts/viettel-sovra-rocket.dts", "CPU, DDR, UART, PS QSPI aperture và external SPI NOR", "UBOOT-SWS-005, UBOOT-SWS-011, UBOOT-SWS-014", "UBOOT-SDD-DRV-001..002, UBOOT-SDD-ENV-002, UBOOT-SDD-MEM-001..002"],
                    ["tools/sovra-sign-fit.py", "Host helper ký FIT và thêm public key vào control-DTB", "UBOOT-SWS-007", "UBOOT-SDD-IMG-001..002, UBOOT-SDD-SEC-001"],
                    ["cmd/booti.c; cmd/bootm.c; boot/image-fit.c", "U-Boot handoff raw Image và parser/verification FIT", "UBOOT-SWS-006, UBOOT-SWS-007, UBOOT-SWS-014", "UBOOT-SDD-BOOT-007..008, UBOOT-SDD-IMG-001..002"],
                    ["TBD: arch/riscv startup/OpenSBI handoff", "Ranh giới nhận a0/a1 và privilege mode trước board code", "UBOOT-SWS-001, UBOOT-SWS-009", "UBOOT-SDD-BOOT-001"],
                    ["TBD: drivers/mmc/; net/; drivers/i2c/; CSU mailbox", "Các nhánh eMMC, Ethernet debug, I2C/EEPROM và RoT/CSU chưa có implementation trong profile", "UBOOT-SWS-005, UBOOT-SWS-008, UBOOT-SWS-016", "UBOOT-SDD-BOOT-004..005, UBOOT-SDD-DRV-003..005, UBOOT-SDD-SEC-002..011"],
                ]}},
                {"note": "Tham chiếu file/symbol chỉ xác nhận vị trí triển khai, không thay thế yêu cầu hành vi, điều kiện pass hoặc bằng chứng test."},
            ]},
            {"heading": "Mục DD theo hàm và symbol", "role": "design", "body": [
                {"p": "Mỗi mục dưới đây được trình bày theo mẫu: vị trí mã, khai báo hoặc symbol, phát biểu hành vi, thuật toán rút gọn, liên kết SD/SR và trạng thái. Với các nhánh chưa có trong baseline, cột source ghi TBD thay vì gán nhầm vào hàm chung của U-Boot."},
                {"table": {"id": "dd_symbol_details", "caption": "Ánh xạ Detail Design tới hàm và symbol trong baseline", "cols": ["DD", "Vị trí mã và symbol", "Khai báo hoặc dữ liệu", "Hành vi và thuật toán", "Chi tiết hóa và hiện thực"], "widths": [1.6, 4.5, 3.6, 5.1, 2.8], "rows": [
                    ["DD-BOOT-001", "TBD: arch/riscv startup và OpenSBI handoff", "a0=hart ID; a1=FDT pointer", "Ranh giới nhận quyền điều khiển từ OpenSBI phải được xác nhận trong startup path; không gán `board_init()` cho việc đọc a0/a1 khi source hiện tại không chứa logic đó.", "AD-001, AD-009 / SR-BOOT-001; source mapping TBD"],
                    ["DD-BOOT-002", "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env; include/configs/viettel_sovra_rocket.h; common/autoboot.c", "bootcmd, distro_bootcmd, bootmenu_0, BOOT_TARGET_DEVICES(), autoboot_command()", "Source hiện đặt `boot_targets` chỉ gồm qspi; menu có QSPI, eMMC unavailable và console. `board_init()` chỉ trả 0, không tự rewrite Environment.", "AD-003, AD-015 / SR-BOOT-005, SR-ENV-005"],
                    ["DD-BOOT-003", "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: check_dtb, check_kernel, get_rootfs_size, boot_qspi", "qspi_dtb_addr, qspi_kernel_addr, qspi_rootfs_addr", "Kiểm tra FDT, RISC-V Image magic và initramfs metadata; đạt thì copy ba artifact và chuyển bước tiếp.", "AD-003, AD-006 / SR-BOOT-003"],
                    ["DD-BOOT-004", "TBD: drivers/mmc/ và board DTS", "eMMC controller/partition", "Khởi tạo eMMC, chọn partition và đọc artifact; lỗi init/read dừng nhánh.", "AD-005, AD-006 / SR-BOOT-004"],
                    ["DD-BOOT-005", "TBD: net/ và drivers/net/ debug profile", "MAC/PHY, network load parameters", "Chỉ nạp firmware trong debug mode; không gọi như boot source sản phẩm.", "AD-005, AD-015 / SR-BOOT-005"],
                    ["DD-BOOT-006", "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: setexpr và cp.b trong boot_qspi", "start, size, end của từng artifact", "Baseline lấy kích thước rồi copy; hàm kiểm overflow/range/overlap chưa tồn tại, trạng thái TBD.", "AD-006, AD-010 / SR-BOOT-006"],
                    ["DD-BOOT-007", "board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env: boot_qspi; cmd/booti.c", "kernel_addr_r=0x81000000, fdt_addr_r=0x82000000, ramdisk_addr_r=0x84000000", "Source copy DTB, Kernel và initramfs vào DDR rồi gọi `booti`; script không tự sửa `/chosen/bootargs`, mà dùng DTB runtime đã đọc từ QSPI. Nếu `booti` trả về thì gán `boot_errmsg=booti_returned` và chạy `boot_fail`.", "AD-009, AD-014 / SR-BOOT-007"],
                    ["DD-BOOT-008", "cmd/bootm.c; boot/image-fit.c; tools/sovra-sign-fit.py", "FIT configuration, hash/signature, keyed control-DTB", "U-Boot config bật FIT/RSA/SHA-256 và host helper tạo signed FIT/keyed control-DTB; boot policy mặc định trong `.env` vẫn gọi raw `booti`, nên FIT runtime boot qua `bootm` chưa phải đường mặc định.", "AD-006, AD-007 / SR-BOOT-008"],
                    ["DD-ENV-002", "env/sf.c: env_sf_load(), env_sf_save(); configs/viettel_sovra_rocket_deconfig", "CONFIG_ENV_IS_IN_SPI_FLASH, CONFIG_ENV_OFFSET=0x00700000, CONFIG_ENV_OFFSET_REDUND=0x00780000, bus 1/CS 0", "Đọc hai bản Environment, chọn bản hợp lệ, erase/write bản mới, readback so sánh trước khi retire bản cũ; geometry erase được kiểm tra trước khi ghi.", "AD-004 / SR-ENV-003"],
                    ["DD-DRV-001", "drivers/serial/serial_sifive.c: sifive_serial_setbrg/probe/putc/getc; board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.c: checkboard", "serial_sifive_ops, stdout-path=&uart0", "Console SiFive UART in/nhận ký tự; setbrg có nhánh lỗi clock trả 0 nên chưa chứng minh báo lỗi init.", "AD-005, AD-013 / SR-HW-001"],
                    ["DD-DRV-002", "drivers/spi/zynqmp_gqspi.c: zynqmp_qspi_probe/exec_op; drivers/spi/spi-sifive.c: sifive_spi_probe/exec_op; board DTS", "qspi, external_spi, spi-nor", "Hai controller riêng: PS QSPI artifact và external SPI NOR Environment; lỗi media cần test truyền lên loader.", "AD-005, AD-011 / SR-HW-002"],
                    ["DD-DRV-005", "TBD: drivers/i2c/; drivers/misc/eeprom/; board DTS", "I2C slave/offset, EEPROM MAC field", "Khởi tạo I2C, đọc EEPROM và kiểm tra MAC; chưa có contract bus/slave/offset trong baseline.", "AD-005 / SR-HW-004"],
                    ["DD-SEC-003..010", "TBD: CSU mailbox driver/interface", "VERIFY_IMAGE request, response, verdict, timeout", "Chuẩn bị image/metadata, gửi request, kiểm tra response và chỉ cấp quyền handoff khi PASS; mọi FAIL/timeout fail-closed.", "AD-007, AD-008, AD-016 / SR-HW-005, SR-SEC-001..007"],
                ]}},
            ]},
            {"heading": "Danh mục và chi tiết từng DD", "role": "design", "body": [
                {"p": "Mỗi mục dưới đây ghi vị trí mã, khai báo, tham số, phát biểu hành vi, thuật toán, liên kết lên Software Spec và System Requirement, trạng thái thiết kế và ghi chú. Mục chưa có implementation giữ TBD ở cột vị trí mã."},
                {"table": id_catalog("DD", entries)},
            ]},
            *grouped(entries, DD_GROUPS, "design", "DD"),
            {"heading": "Nguyên lý xử lý image và bộ nhớ", "role": "data", "body": [
                {"p": "Linux Image, DTB và initramfs là ba artifact độc lập của profile raw. Image chứa header của kernel RISC-V; DTB mô tả phần cứng và có vùng `/chosen` chứa tham số boot; initramfs là dữ liệu nạp cùng kernel. Header hoặc FDT hợp lệ về cấu trúc chỉ cho phép đọc metadata và chuẩn bị lệnh boot, chưa chứng minh image đến từ nguồn tin cậy."},
                {"p": "Mỗi artifact có một khoảng nguồn trên PS QSPI và một khoảng đích trong DDR. Với cặp địa chỉ và kích thước, ranh giới thiết kế là đoạn từ start đến start cộng size, loại trừ điểm cuối. DD yêu cầu kiểm tra overflow/range/overlap trước copy; source `boot_qspi` hiện mới kiểm tra FDT, Image magic và initramfs metadata rồi thực hiện `cp.b`, chưa có routine riêng chứng minh đầy đủ các bất biến này."},
                {"p": "Kích thước DTB lấy từ `totalsize`, kích thước Kernel đọc từ header Image, còn kích thước initramfs được tính từ `linux,initrd-end` trừ `linux,initrd-start` trong DTB nguồn. Nếu start và end đảo thứ tự hoặc metadata trỏ ra ngoài vùng hợp lệ, phép trừ và `cp.b` có thể dùng kích thước sai; DD cần chặn trường hợp này trước khi tích hợp. Với kích thước ví dụ 15.440.896 byte, Kernel kết thúc tại 0x81EB9C00, chỉ còn 1,27 MiB trước `fdt_addr_r`; một Kernel lớn hơn 16 MiB sẽ đè lên DTB nếu không có kiểm tra chồng lấn."},
                {"table": {"id": "dd_memory_transfer", "caption": "Ba cặp nguồn và đích của đường raw QSPI; độ dài phải được kiểm tra trước copy", "cols": ["Artifact", "Nguồn PS QSPI", "Kích thước copy", "Đích DDR"], "widths": [2.8, 4.4, 5.0, 4.3], "rows": [
                    ["DTB", "`qspi_dtb_addr` = 0xC0500000", "`fdt_size` = totalsize của FDT nguồn", "`fdt_addr_r` = 0x82000000"],
                    ["Linux Image", "`qspi_kernel_addr` = 0xC0600000", "`kernel_size` = u32 tại Image cộng 0x10", "`kernel_addr_r` = 0x81000000"],
                    ["initramfs", "`qspi_rootfs_addr` = 0xC1A00000", "`rootfs_size` = initrd-end trừ initrd-start", "`ramdisk_addr_r` = 0x84000000"],
                ]}},
            ]},
            {"heading": "Thiết kế đường boot QSPI hiện hành", "role": "overview", "body": [
                {"p": "Boot policy chỉ định nguồn; loader không tự lựa chọn nguồn khác khi một bước lỗi. `boot_qspi` là chuỗi lệnh ở board Environment: kiểm tra metadata tại nguồn, tính kích thước, copy sang DDR rồi gọi `booti`. Mỗi bước phụ thuộc kết quả của bước trước. Sơ đồ dưới đây biểu diễn cả ba điểm có thể quay về nhánh lỗi, gồm trường hợp `booti` trả quyền điều khiển."},
                {"figure": {"id": "dd_qspi_path", "src": "s4_2.png", "caption": "Kiểm tra, copy và handoff trên đường raw QSPI", "width": 12.5}},
                {"code": {"lang": "text", "text": "boot_qspi():\n  validate_fdt_and_image_header()\n  derive_fdt_kernel_initramfs_sizes()\n  validate_no_overflow()            # bắt buộc bổ sung\n  validate_source_and_ddr_ranges()   # bắt buộc bổ sung\n  validate_no_overlap()              # bắt buộc bổ sung\n  copy_fdt_kernel_initramfs_to_ddr()\n  prepare_final_fdt()\n  booti(kernel, initramfs, fdt)\n  fail(booti_returned)\n\non_any_error(reason):\n  record(reason)\n  print_to_console()\n  keep_control_in_u_boot()\n"}},
                {"table": {"id": "dd_boot_steps", "caption": "Thứ tự xử lý và nhánh lỗi trong `boot_qspi`", "cols": ["Bước", "Xử lý đang có", "Khi thất bại"], "widths": [2.0, 8.2, 6.3], "rows": [
                    ["1", "`distro_bootcmd` hoặc menu gọi `bootcmd_qspi`, rồi gọi `boot_qspi`", "Giữ quyền điều khiển ở U-Boot"],
                    ["2", "`check_dtb` kiểm tra FDT tại nguồn; `check_kernel` đọc magic Image tại offset +0x38", "Ghi `boot_errmsg`; gọi `boot_fail`"],
                    ["3", "`get_rootfs_size` lấy đầu/cuối initramfs từ `/chosen` của DTB nguồn", "Thiếu thuộc tính hoặc lệnh thất bại thì dừng boot; biên kích thước chưa kiểm tra đủ"],
                    ["4", "Đọc tổng kích thước FDT và kích thước Kernel; `cp.b` ba artifact từ PS QSPI sang DDR", "Copy lỗi thì báo lỗi; phải kiểm tra thêm giới hạn vùng nguồn/đích"],
                    ["5", "`booti` nhận Kernel, initramfs và FDT tại địa chỉ runtime", "Nếu `booti` trả về, gán lỗi `booti_returned` rồi về console"],
                ]}},
                {"p": "`check_dtb` dùng `fdt addr` để xem FDT nguồn có thể được xử lý; `check_kernel` so magic tại offset +0x38 của RISC-V Image. `get_rootfs_size` đọc hai thuộc tính initramfs trong `/chosen`. Các bước này là kiểm tra cấu trúc tối thiểu, chưa chứng minh hash hay chữ ký của ba artifact. Kiểm tra biên, chống tràn và overlap trước `cp.b` còn là điều kiện cần đóng khi hoàn thiện DD-BOOT-003, DD-MEM-003 và DD-IMG-001."},
                {"p": "`booti` nhận địa chỉ Kernel, cặp địa chỉ/kích thước initramfs và FDT đã đặt trong DDR. Khi handoff thành công U-Boot không còn điều khiển đường chạy này; nếu `booti` trả về, script gán `booti_returned`, gọi `boot_fail` và quay lại console. Muốn khẳng định Linux boot thành công phải có log và dấu mốc runtime riêng."},
            ]},
            {"heading": "Giao tiếp và quyền sở hữu dữ liệu", "role": "interfaces", "body": [
                {"p": "Ở mức triển khai, `a0` và `a1` là hợp đồng đầu vào của firmware; biến Environment là hợp đồng giữa boot policy và command; các địa chỉ runtime là hợp đồng giữa loader và `booti`. Bên nhận không được coi một con trỏ hoặc kích thước là hợp lệ chỉ vì bên gửi đã tạo ra nó. Hợp đồng dưới đây nêu giá trị đang dùng và điều kiện còn thiếu."},
                {"table": {"id": "dd_interface", "caption": "Hợp đồng giao tiếp của đường raw hiện hành", "cols": ["Ranh giới", "Dữ liệu / API", "Chủ sở hữu và điều kiện"], "widths": [4.1, 5.5, 6.9], "rows": [
                    ["OpenSBI đến U-Boot", "`a0`: hart ID; `a1`: FDT pointer", "Firmware nền tảng tạo; U-Boot nhận và kiểm tra trước khi dùng"],
                    ["Boot policy đến Loader", "`bootcmd_qspi` gọi `boot_qspi`", "Environment/boot policy chọn; Loader phải trả trạng thái lỗi rõ"],
                    ["PS QSPI đến DDR", "Địa chỉ QSPI, đích DDR; kích thước từ header và DTB", "Cần bổ sung kiểm tra phạm vi đọc, ghi và duyệt layout nguồn/đích"],
                    ["U-Boot đến Linux", "`booti` với Kernel, initrd size, FDT", "U-Boot bàn giao khi mọi tiền điều kiện đạt; Linux runtime cần bằng chứng riêng"],
                    ["U-Boot đến Console", "`boot_errmsg`, `boot_fail`", "U-Boot giữ log lỗi và không nhảy sang image khi load lỗi"],
                ]}},
                {"p": "OpenSBI nhảy tới U-Boot tại `0x80200000`, đặt boot hart ID trong `a0` và con trỏ FDT trong `a1`. Trước Linux handoff, U-Boot phải dùng FDT cuối cùng, cập nhật `/chosen/bootargs` cùng thuộc tính initramfs, rồi truyền boot hart ID và con trỏ FDT theo quy ước RISC-V. Baseline Environment dùng `fdt_addr_r=0x82000000`; giá trị `0x83000000` còn cần xác minh trước phê duyệt."},
                {"p": "Với lỗi từ một trong các lệnh kiểm tra hoặc copy, `boot_qspi` giữ nguyên nhân trong `boot_errmsg` nếu lệnh con có gán nó, rồi `boot_fail` in lỗi và trả false. Cần review các nhánh lỗi không gán thông điệp riêng, để console không chỉ hiện một lỗi trống hoặc quá chung."},
            ]},
            {"heading": "Environment và các nhánh có điều kiện", "role": "data", "body": [
                {"p": "Environment quyết định lệnh autoboot, địa chỉ nguồn và đích, nên bản lưu sai hoặc một biến không hợp lệ có thể đổi đường boot. Backend Environment dùng external SPI NOR bus 1/CS 0 với hai offset dự phòng; cặp offset 0x03fc0000/0x03fe0000 không áp dụng cho backend này. Trước khi cho phép `saveenv`, phải xác nhận dung lượng chip, phân vùng và vùng được bảo vệ trên đúng phần cứng."},
                {"figure": {"id": "dd_env_redundancy", "src": "s4_3.png", "caption": "Nguyên lý chọn và cập nhật redundant Environment", "width": 12.0}},
                {"table": {"id": "dd_env_boundary", "caption": "Environment backend và các nhánh chưa được đóng", "cols": ["Đường", "Thiết kế hoặc cấu hình", "Điều kiện trước khi dùng"], "widths": [3.5, 6.2, 6.8], "rows": [
                    ["Environment", "External SPI NOR, SiFive SPI bus 1/CS 0; hai bản tại `0x00700000` và `0x00780000`, size `0x20000`", "Đã có `env_sf_load()`/`env_sf_save()` và kiểm tra geometry/readback trong source; cần power-loss/recovery evidence trên đúng NOR"],
                    ["eMMC / I2C / Ethernet debug", "eMMC là media boot; I2C đọc MAC từ EEPROM; Ethernet chỉ load firmware khi debug", "Cần controller, driver, Device Tree và quyền debug tương ứng"],
                    ["FIT verification", "`CONFIG_FIT`, `CONFIG_FIT_SIGNATURE`, RSA và SHA-256 có trong defconfig; `tools/sovra-sign-fit.py` tạo signed FIT/keyed control-DTB", "Đường QSPI/JTAG hiện dùng raw `booti`; cần profile `bootm`, key provisioning và board evidence trước khi gọi là verified boot"],
                    ["RoT/CSU", "Register map và opcode đã mô tả; U-Boot mailbox client và RoT gate vẫn là mục tiêu ở UBOOT-SDD-SEC-*", "TBD_HW/TBD_PRODUCT: base/PMP, profile, cache/DMA, key, timeout và test vector"],
                ]}},
                {"p": "CRC giúp phát hiện Environment hỏng, còn cờ trạng thái giúp chọn bản mới/hợp lệ giữa hai vùng. Cơ chế dự phòng chỉ có ý nghĩa khi trình tự erase, write và đổi trạng thái chịu được mất nguồn. Chi tiết đó thuộc backend U-Boot và driver flash; tài liệu dự án phải kiểm tra trên đúng loại NOR thay vì suy từ việc `CONFIG_ENV_REDUNDANT` được bật."},
            ]},
            {"heading": "FIT verified boot: capability, quy trình và ranh giới", "role": "risks", "body": [
                {"p": "Baseline `configs/viettel_sovra_rocket_deconfig` đã bật `CONFIG_FIT`, `CONFIG_FIT_SIGNATURE`, `CONFIG_RSA`, `CONFIG_RSA_VERIFY` và `CONFIG_SHA256`. Fragment `configs/viettel_sovra_rocket_fit_dev.config` bổ sung `CONFIG_CMD_BOOTM` và tắt legacy image format. Vì vậy U-Boot có capability phân tích FIT, kiểm tra hash/chữ ký RSA-SHA256 và thực thi `bootm` khi profile FIT được chọn."},
                {"table": {"id": "dd_fit_verified_boundary", "caption": "Bằng chứng FIT đã có và điều kiện không được suy diễn", "cols": ["Hạng mục", "Bằng chứng source", "Kết luận được phép"], "widths": [3.8, 7.6, 6.0], "rows": [
                    ["Cấu hình verify", "`viettel_sovra_rocket_deconfig`: FIT/FIT_SIGNATURE/RSA/RSA_VERIFY/SHA256; `viettel_sovra_rocket_fit_dev.config`: thêm CMD_BOOTM", "Có capability FIT signature verification; fragment dev không tự provision key hay ép signed policy"],
                    ["Host signing", "`tools/sovra-sign-fit.py` gọi `mkimage -f -k -K -r`, kiểm `required=conf`, `algo=sha256,rsa2048`, rồi gọi `fit_check_sign`", "Có thể xuất signed FIT và control-DTB đã chứa public key; helper chỉ publish output sau host verification"],
                    ["Runtime parser", "`cmd/bootm.c`, `boot/image-fit.c`: nhận FIT, kiểm format/hash và xử lý configuration/signature", "Được dùng khi runtime gọi `bootm` với FIT và U-Boot chạy control-DTB đã khóa key"],
                    ["Raw default", "`viettel_sovra_rocket.env` hiện raw-QSPI copy Kernel/DTB/initramfs rồi gọi `booti`", "Không được gọi raw-QSPI default là verified boot; không fallback raw image sau FIT/signature failure"],
                ]}},
                {"p": "Quy trình host đã hiện thực: chuẩn bị ITS, control-DTB, cặp `<key>.key`/`<key>.crt`, `mkimage`, `fit_check_sign`, key-name và configuration name; chạy `tools/sovra-sign-fit.py`. Helper padding control-DTB, ký FIT, chèn public key vào node `/signature/key-<name>`, bắt buộc `required = \"conf\"` và `algo = \"sha256,rsa2048\"`, sau đó tự kiểm signed ITB bằng control-DTB vừa tạo. Private key không được đưa vào repository hay artifact CI."},
                {"p": "Chuỗi runtime production cần được đóng riêng: build U-Boot với profile FIT/bootm; đóng gói `u-boot-nodtb.bin` cùng keyed control-DTB đúng cùng build; load FIT vào vùng DDR đã được phê duyệt; gọi `bootm <addr>#<configuration>`; chỉ handoff sau parse, hash và chữ ký configuration thành công. Signature, configuration, key hoặc control-DTB sai phải dừng tại U-Boot với log gốc; không thử `booti` raw như fallback."},
                {"figure": {"id": "dd_fit_target", "src": "s4_4.png", "caption": "Chuỗi tạo FIT trên host, ký RoT, ghi QSPI, rồi U-Boot verify và bootm", "width": 14.5}},
                {"p": "Để kết luận verified boot runtime cần giữ evidence theo commit: hash ITS/FIT/keyed control-DTB/U-Boot binary, output `fit_check_sign`, `.config` thực tế, log `bootm` PASS, và negative vectors (FIT bị sửa, chữ ký sai, key/config sai, control-DTB không có required key). Board boot, chain-of-trust và CSU/RoT verdict vẫn là evidence riêng; không thể suy từ `CONFIG_FIT_SIGNATURE` hoặc host checker PASS."},
            ]},
            {"heading": "Manifest và giao tiếp CSU", "role": "design", "body": [
                {"p": "Hợp đồng Boot Service RoT dùng header 0x40 byte tại ADDR1, tiếp theo là khóa công khai đính kèm nếu có và signature; payload nằm riêng ở signed load_address. Đây không phải header FIT của U-Boot. RoT kiểm header_crc32 của byte 0x00..0x2F, chữ ký, key và anti-rollback; image_crc32 ở 0x0C chỉ để tham khảo và không được RoT kiểm. U-Boot chỉ tiền kiểm buffer/địa chỉ, chuẩn bị cache rồi dùng verdict RoT."},
                {"table": {"id": "dd_manifest", "caption": "Các trường manifest 0x40 byte theo đặc tả đầu vào", "cols": ["Offset", "Size", "Field", "Kiểm tra bắt buộc"], "widths": [1.8, 1.4, 4.1, 9.2], "rows": [
                    ["0x00", "4 B", "magic", "Khớp giá trị cấu hình"],
                    ["0x04", "2 B", "manifest_version", "Chỉ chấp nhận version được hỗ trợ"],
                    ["0x06", "2 B", "header_size", "Bằng chính xác 0x40"],
                    ["0x08", "4 B", "image_size", "Khác 0; không overflow; source range hợp lệ"],
                    ["0x0C", "4 B", "image_crc32", "Chỉ để tham khảo; RoT không kiểm CRC payload"],
                    ["0x10", "8 B", "load_address", "Nằm trong vùng policy cho phép; không chồng CSU/mailbox"],
                    ["0x18", "8 B", "entry_address", "Nằm trong image hoặc vùng executable hợp lệ"],
                    ["0x20", "4 B", "flags", "Reject bit chưa định nghĩa"],
                    ["0x24", "4 B", "monotonic_version", "So với persistent anti-rollback state"],
                    ["0x28", "4 B", "platform_id", "Khớp platform được cấu hình"],
                    ["0x2C", "2 B", "image_type", "Khớp step kế tiếp trong profile RoT-FW"],
                    ["0x2E", "2 B", "reserved0", "Bằng 0"],
                    ["0x30", "4 B", "header_crc32", "CRC bytes 0x00 đến 0x2F trước parse sâu"],
                    ["0x34", "2 B", "signature_algorithm", "Đặc tả yêu cầu Ed25519"],
                    ["0x36", "2 B", "key_slot", "Slot tồn tại và được policy cho phép"],
                    ["0x38", "1 B", "attach_public_key", "Chỉ nhận 0 hoặc 1"],
                    ["0x39", "1 B", "key_digest_alg", "Nhất quán với key mode"],
                    ["0x3A", "2 B", "public_key_size", "Nhất quán với key mode"],
                    ["0x3C", "4 B", "reserved1", "Bằng 0 với ABI version 1"],
                ]}},
                {"table": {"id": "dd_rot_mailbox", "caption": "Hợp đồng thanh ghi Boot Service RoT", "cols": ["Offset", "Thanh ghi", "Nội dung U-Boot dùng"], "widths": [2.0, 3.5, 10.8], "rows": [
                    ["0x00", "CMD", "OPCODE[15:0], PROTO_VER[19:16]=1, IRQ_EN[31]=0; ghi cuối"],
                    ["0x04", "PARAM", "Tham số opcode; REPORT step tại [7:0]; VERIFY START[0], core_id[15:8]"],
                    ["0x08..0x14", "ADDR1/ADDR2", "Hai địa chỉ 64-bit; mỗi địa chỉ ghi đủ LO và HI"],
                    ["0x18", "CTRL", "ABORT bit0; RSP_ACK bit1, kể cả response lỗi"],
                    ["0x1C", "STATUS", "BUSY, RSP_READY, ERROR, ABORT_PEND, WR_REJECT, ERR_CAT, RSP_LEN(byte)"],
                    ["0x24", "RDATA", "FIFO response, word 0 là info; chỉ đọc sau RSP_READY"],
                ]}},
                {"p": "Kênh mailbox có bốn trạng thái. BUSY bằng 1 từ lúc U-Boot ghi CMD tới khi U-Boot ghi RSP_ACK hoặc RoT xác nhận abort, nên BUSY bằng 0 tương đương IDLE. Khi BUSY, mọi lần ghi vào CMD, PARAM, ADDR1, ADDR2 bị bỏ qua và đặt WR_REJECT. Thiếu RSP_ACK thì kênh bị giữ BUSY vĩnh viễn."},
                {"figure": {"id": "dd_rot_channel_state", "src": "s4_5.png", "caption": "Trạng thái kênh boot mailbox và hành động U-Boot được phép ở từng trạng thái", "width": 16.0}},
                {"p": "Hình dưới chi tiết hóa bảy bước gọi lệnh của RoT: chờ IDLE, ghi tham số, ghi CMD, chờ RSP_READY, đọc STATUS, đọc RDATA và RSP_ACK, cùng nhánh timeout. Timeout luôn là FAIL, kể cả khi response tới sau abort mang info bằng 0. Hành vi khi response tới đúng lúc U-Boot ghi ABORT còn mở phía RoT (OP-01, OP-07); U-Boot phải chịu được cả hai kết quả và luôn trả kênh về IDLE trước giao dịch tiếp."},
                {"figure": {"id": "dd_rot_transaction", "src": "s4_6.png", "caption": "Trình tự một giao dịch Boot Service do rot_submit thực hiện", "width": 16.0}},
                {"p": "Giao dịch mailbox đầu tiên của U-Boot là REPORT_STAGE_COMPLETE opcode 0x0105 với PARAM[7:0]=3 (step của U-Boot trong profile SOVRA), ADDR1=ADDR2=0, theo bản release của RoT. Sau report PASS, U-Boot gửi GET_VERSION (0x0501) kiểm protocol 1 và capability VERIFY_IMAGE bit0, rồi GET_BOOT_STATE (0x0102) kiểm boot_state STEP_3_OK, profile_id và next_step 4; cả hai response có RSP_LEN=20. RoT-FW hiện chỉ quảng bá VERIFY_IMAGE, không quảng bá FIT_BUNDLE bit4. U-Boot S-mode dùng MMIO 32-bit đơn và polling STATUS.RSP_READY, không WFI/IRQ. Chờ BUSY=0; ghi PARAM/ADDR1/ADDR2 và zero các trường không dùng; barrier; ghi CMD cuối; đọc một STATUS snapshot, kiểm RSP_LEN theo opcode, đọc RDATA rồi RSP_ACK ngay cả khi lỗi. Không có request ID. PASS chỉ khi ERROR=ERR_CAT=WR_REJECT=info=0 và RSP_LEN hợp lệ. VERIFY_IMAGE opcode 0x0101 nhận ADDR1 là header+signature, START=0, core_id=0xFF, ADDR2=0; request không mang size hay thuật toán."},
                {"p": "Giới hạn hiện tại: profile SOVRA trong RoT source là ID 3 với SPL step2, FIT_META step3, KERNEL step4, khác ví dụ profile ID 2 trong hướng dẫn. RoT-FW hiện trả DENIED cho FIT_META, nên chính step 3 (bundle OpenSBI, U-Boot, DTB do SPL gửi) chưa thể đạt và U-Boot chưa có boot state hợp lệ để báo step 3. `configs/sovra/prj.conf` của RoT đặt ROT_MAX_IMAGE_LEN 64 KiB và window thực thi 128 KiB tại 0x10000000, nên một file FIT hàng chục MiB tại DDR 0x8xxxxxxx sẽ bị từ chối. Base MMIO, PMP S-mode, timeout, cache coherency và xử lý abort/response race còn TBD. flush_dcache_range của RISC-V baseline là weak no-op. RoT-FW development có thể ghi log rồi bỏ qua ROLLBACK, UNTRUSTED_KEY và SIGNATURE_INVALID; chỉ production test mới là bằng chứng bảo mật."},
            ]},
            {"heading": "Thiết kế secure boot với RoT trong U-Boot", "role": "design", "body": [
                {"p": "Trình tự dưới đây là thiết kế đích của profile secure. Nó thay đường raw QSPI ở bước nạp và handoff, nhưng giữ cách đọc QSPI qua aperture: `cp.b` chỉ còn là cách đưa file FIT đã ký vào DDR, không phải đường boot. File ký có dạng header 0x40, public key nếu đính kèm, chữ ký Ed25519 0x40, rồi FIT. Gọi độ dài ba phần đầu là region_len (0x80 khi khóa nằm trong efuse, 0xA0 khi đính kèm). Copy cả file tới `fit_addr - region_len` thì ADDR1 bằng địa chỉ đó và FIT nằm đúng `load_address` đã ký. Trong lúc RoT kiểm tra, vùng này bị khóa ghi; U-Boot chỉ polling STATUS nên không ghi vào đó. RoT xác thực trước, sau đó `bootm fit_addr#conf` mới parse và copy subimage. Hook `board_preboot_os()` trả `void` nên không dùng được để chặn boot."},
                {"figure": {"id": "dd_secure_boot_flow", "src": "s4_7.png", "caption": "Secure boot trong U-Boot: REPORT trước, RoT xác thực toàn bộ FIT, rồi mới bootm", "width": 12.0}},
                {"table": {"id": "dd_secure_boot_steps", "caption": "Bước, điều kiện đạt và căn cứ của secure boot trong U-Boot", "cols": ["Bước", "Điều kiện đạt", "Căn cứ hoặc trạng thái"], "widths": [4.0, 7.0, 5.5], "rows": [
                    ["REPORT_STAGE_COMPLETE(3)", "Giao dịch mailbox đầu tiên, gửi ngay sau khi driver mailbox khởi tạo; info bằng 0", "Hướng dẫn Boot Service RoT mục 6.7; đã chốt 2026-11-23"],
                    ["GET_VERSION, GET_BOOT_STATE", "PROTO_VER 1, capability VERIFY_IMAGE; boot state STEP_3_OK, next_step 4", "Hướng dẫn Boot Service RoT mục 6.4, 6.5"],
                    ["Nạp file FIT đã ký", "Đọc header ở đầu file trên QSPI, tính region_len từ attach_public_key và public_key_size; kiểm region_len + image_size nằm trong vùng `fit_addr` đã duyệt, không chồng U-Boot, đích Kernel, FDT, initramfs; copy tới `fit_addr - region_len`", "Chưa có kiểm range trong baseline; image_size chưa được tin trước verify"],
                    ["Chuẩn bị request", "ADDR1 bằng `fit_addr - region_len` căn 8 byte (region_len 0x80 khi khóa nằm trong efuse, 0xA0 khi đính kèm); clean cache vùng header và toàn bộ FIT", "`flush_dcache_range` RISC-V baseline là hàm rỗng, TBD"],
                    ["VERIFY_IMAGE", "ERROR, ERR_CAT, WR_REJECT, info bằng 0; RSP_LEN bằng 4; không timeout", "Hướng dẫn Boot Service RoT mục 6.3, 7.2"],
                    ["`bootm start` tới `prep`", "Parse FIT tại `fit_addr`, copy Kernel về `load` của FIT, FDT và initramfs; chữ ký FIT của U-Boot nếu policy giữ", "Không dùng `booti`, vì `booti` dời Image về `ram_base + text_offset`"],
                    ["`bootm go`", "Không có lần ghi nào vào vùng FIT từ verify tới khi copy xong; a0 là hart ID, a1 là FDT cuối cùng", "Policy KERNEL không khóa vùng nhớ"],
                ]}},
                {"table": {"id": "dd_fit_rot_layout", "caption": "File FIT ký RoT trên QSPI và vị trí trong DDR khi gửi VERIFY_IMAGE", "cols": ["Phần của file", "Kích thước", "Vị trí trong DDR", "Xử lý"], "widths": [4.8, 2.2, 4.3, 5.2], "rows": [
                    ["Header, image_type 0x07, load = entry = `fit_addr`", "0x40", "`fit_addr - region_len`, là ADDR1", "RoT đọc bằng DMA; vùng bị khóa ghi khi RoT kiểm tra"],
                    ["Public key, nếu đính kèm", "0x20", "Ngay sau header", "Như header"],
                    ["Chữ ký Ed25519", "0x40", "Kết thúc ngay trước `fit_addr`", "Như header; region_len = 0x80 hoặc 0xA0"],
                    ["FIT `.itb`: metadata, Kernel, DTB Linux, initramfs", "image_size", "`fit_addr`", "RoT hash toàn bộ; không khóa sau verify"],
                    ["Kernel, FDT, initramfs do `bootm` copy", "Theo FIT", "`load` của Kernel, FDT, initramfs", "Copy sau PASS; FDT do `bootm` sửa"],
                ]}},
                {"p": "Lệnh tạo file trên host:"},
                {"code": {"lang": "text", "text": "mkimage -f linux.its linux.itb\npython3 tools/make_manifest.py --image linux.itb --output linux.hdr \\\n    --field image_type=0x07 \\\n    --field load_address=<fit_addr> --field entry_address=<fit_addr> \\\n    --field monotonic_version=<n>\npython3 tools/sign_image.py --manifest linux.hdr --image linux.itb \\\n    --key <seed> --output linux.itb.signed\n# tuong duong: tools/release/rot_image_sign.py linux.itb --field ...\n# ket qua: header 0x40, public key neu dinh kem, chu ky 0x40, FIT\n"}},
                {"p": "Đây là công cụ RoT đã phát hành (`tools/make_manifest.py`, `tools/sign_image.py`), nên nhóm U-Boot không tự tạo header bằng tay. Seed trong repo chỉ dùng cho development; image production do hạ tầng release của RoT ký bằng khóa không nằm trong cây mã. Nên ký bằng khóa development ngay từ đầu, để khi sang production chỉ đổi khóa."},
                {"p": "RoT chỉ yêu cầu đúng format manifest của nó; nội dung FIT là gì không ảnh hưởng tới phép hash. Hướng FIT_META trong tài liệu kiến trúc RoT là cơ chế khác: RoT đọc metadata FIT và kiểm từng member, nhưng chưa có trong bản release, đang bị policy từ chối, và bảng image_type hiện không cho KERNEL, INITRD làm member. Nếu FIT vượt thời gian xử lý của một request, phương án dự phòng là nhóm STREAM_* của RoT; khi đó cần chốt lại hợp đồng với nhóm RoT."},
                {"p": "RoT cố ý chỉ trả mã lỗi ở mức thô để không giúp kẻ tấn công dò hệ thống; log chi tiết chỉ có ở RoT-FW bản development. U-Boot vì vậy ghi nguyên ERR_CAT và INFO, phân loại theo bảng dưới, và luôn dừng, không chạy image bị từ chối. Sau FAIL, boot state không đổi và RoT đã mở khóa vùng nhớ; thử lại hay không do policy sản phẩm quyết định, mỗi lần thử phải nạp lại image và đi qua RoT, không chuyển sang image dự phòng."},
                {"table": {"id": "dd_rot_error_classes", "caption": "Phân loại lỗi VERIFY_IMAGE theo tài liệu RoT và hành động của U-Boot", "cols": ["Loại", "ERR_CAT", "Hành động của U-Boot"], "widths": [3.2, 5.6, 7.7], "rows": [["Firmware có vấn đề", "MANIFEST, SIGNATURE, ROLLBACK", "Dừng boot, ghi ERR_CAT và INFO. Cần build và ký lại đúng khóa, đúng `monotonic_version`; không fallback sang bản cũ"], ["Cách gọi có vấn đề", "RANGE, STATE, DENIED, REQUEST, UNSUPPORTED, LIFECYCLE", "Dừng boot; gọi GET_BOOT_STATE và GET_VERSION để ghi boot state, profile, next_step, lifecycle vào log; đối chiếu boot profile và bố cục bộ nhớ"], ["Phía RoT có vấn đề", "WORK_BOUND, INTERNAL, CORE_START", "Dừng boot, ghi log; báo nhóm RoT hoặc integration. CORE_START không thể xảy ra với START=0"]]}},
            ]},
        ]
        principle = ["Nguyên lý xử lý image và bộ nhớ", "Thiết kế đường boot QSPI hiện hành", "Giao tiếp và quyền sở hữu dữ liệu",
                     "Environment và các nhánh có điều kiện", "FIT verified boot: capability, quy trình và ranh giới", "Manifest và giao tiếp CSU",
                     "Thiết kế secure boot với RoT trong U-Boot"]
        head = [s for s in dd_sections if s["heading"] in ("Tóm tắt kỹ thuật", "Điều kiện hoàn thành thiết kế", "Phạm vi triển khai", "Mã nguồn triển khai và quy tắc tham chiếu")]
        mid = [s for s in dd_sections if s["heading"] in principle]
        tail = [s for s in dd_sections if s not in head and s not in mid]
        # The original five-column mapping exceeded the 16.5 cm text area and
        # broke IDs and source paths across many lines. Keep every field, but
        # present the same rows as two readable, linked tables.
        for section in tail:
            if section["heading"] != "Mục DD theo hàm và symbol":
                continue
            body = section["body"]
            table = body[1]["table"]
            rows = table["rows"]
            body[1:2] = [
                {"table": {"id": "dd_symbol_locations",
                           "caption": "Vị trí mã và khai báo của các mục Detail Design",
                           "cols": ["DD", "Vị trí mã và symbol", "Khai báo hoặc dữ liệu"],
                           "widths": [3.0, 7.8, 5.7],
                           "rows": [[row[0], row[1], row[2]] for row in rows]}},
                {"table": {"id": "dd_symbol_behaviors",
                           "caption": "Hành vi và liên kết hiện thực của các mục Detail Design",
                           "cols": ["DD", "Hành vi và thuật toán", "Chi tiết hóa và hiện thực"],
                           "widths": [3.0, 8.4, 5.1],
                           "rows": [[row[0], row[3], row[4]] for row in rows]}},
            ]
        return head + mid + tail + ending() + [
            {"heading": "Phân rã thiết kế", "role": "allocation", "appendix": True, "body": [{"allocation": {"of": "AD", "by": "DD", "field": "refines", "caption": "Liên kết Software Spec đến Software Detail Design", "cols": ["UBOOT-SWS", "Tên quyết định", "UBOOT-SDD"], "widths": [4.0, 6.2, 6.3], "all": True}}]},
        ]
    parent = {"AT": "UR", "ST": "SR", "IT": "AD", "UT": "DD"}[kind]
    return intro + [
        {"heading": "Môi trường và bằng chứng", "role": "environment", "body": [{"table": test_environment_table(kind)}, {"p": "Mã môi trường trong bảng được dùng ở trường Môi trường của từng test case. Test specification là bản dự thảo: chỉ ghi PASS khi có kết quả thực tế, verdict, cấu hình, mã định danh thiết bị và raw log. Test phụ thuộc phần cứng, profile chưa chốt hoặc RoT/CSU được giữ ở trạng thái BLOCKED cho tới khi đủ điều kiện."}]},
        {"heading": "Danh mục test case", "role": "test_cases", "body": [{"table": id_catalog(kind, entries)}]},
        *([{"heading": "Các trường hợp kiểm thử", "role": "test_cases", "items": entries}] if kind == "AT" else
          [{"heading": "Các trường hợp kiểm thử", "role": "test_cases", "body": [
              {"p": "Mỗi test case ghi mục tiêu, mục được kiểm chứng, mã môi trường, điều kiện trước kèm trạng thái, các bước có lệnh và giá trị cụ thể, kết quả mong đợi quan sát được, cách chạy và bằng chứng phải thu. Test BLOCKED ghi rõ điều kiện còn thiếu; không test nào được ghi kết quả trong tài liệu này."}]}]
          + grouped(entries, {"ST": ST_GROUPS, "UT": UT_GROUPS, "IT": IT_GROUPS}[kind], "test_cases", kind)),
        {"heading": "Đối chiếu thiết kế và kiểm thử", "role": "allocation", "body": [{"allocation": {"of": parent, "by": kind, "field": "verifies", "caption": f"Liên kết {parent} đến {kind}", "cols": [f"UBOOT-{'SWS' if parent == 'AD' else 'SDD' if parent == 'DD' else parent}", "Tên", f"UBOOT-{kind}"], "widths": [4.0, 6.2, 6.3], "all": True}}]},
    ] + ending()


def ending() -> list[dict]:
    return [
        {"heading": "Thuật ngữ và viết tắt", "role": "glossary", "body": [{"glossary": "auto"}]},
    ]


def main() -> None:
    release_dir = ROOT / "output/release_doc"
    if release_dir.is_dir() and any(release_dir.iterdir()):
        raise RuntimeError("V0.1 has been frozen; start a new document revision before regenerating YAML")
    inventory = parse_readme()
    assert {kind: len(v) for kind, v in inventory.items()} == EXPECTED_COUNTS
    sr_ur = reverse_map(UR_SR, inventory, "UR", "SR")
    sr_parents: dict[str, list[str]] = defaultdict(list)
    for ur_id, children in sr_ur.items():
        for sr_id in children:
            sr_parents[sr_id].append(ur_id)
    ad_parents = reverse_map(AD_SR, inventory, "AD", "SR")
    dd_parents = reverse_map(DD_AD, inventory, "DD", "AD")
    dd_implements = reverse_map(DD_SR, inventory, "DD", "SR")
    tests = test_links(inventory)
    parent_maps = {"SR": sr_parents, "AD": ad_parents, "DD": dd_parents,
                   **{kind: tests[kind] for kind in ("AT", "ST", "IT", "UT")}}
    OUT.mkdir(parents=True, exist_ok=True)
    for kind in TYPE:
        filename, doc_name, title = FILES[kind]
        created_on = draft_created_on(OUT / filename)
        entries = [make_item(kind, item_id, wording, parent_maps.get(kind, {}).get(item_id, [])) for item_id, wording in inventory[kind].items()]
        if kind == "DD":
            for entry in entries:
                entry["implements"] = dd_implements[entry["id"]]
        assert all((kind == "UR") or entry.get("verifies") or entry.get("derives") or entry.get("satisfies") or entry.get("refines") for entry in entries)
        doc = {
            "doc_type": TYPE[kind], "doc_name": doc_name, "title": title,
            "version": DRAFT_VERSION, "status": "Draft", "date": created_on,
            "item_fields": ITEM_FIELDS_BY_KIND.get(kind),
            "approvals": {"prepared": {"name": "Nguyễn Đăng Khoa", "date": created_on}, "reviewed": {"name": "", "date": ""}, "approved": {"name": "", "date": ""}},
            "history": [{"version": DRAFT_VERSION, "date": created_on, "author": "Nguyễn Đăng Khoa",
                         "change": CREATION_NOTE}],
            "sections": sections(kind, entries),
        }
        doc = publicize(doc)
        (OUT / filename).write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=110), encoding="utf-8")
        print(f"{kind}: {len(entries)} items -> {filename}")


if __name__ == "__main__":
    main()
