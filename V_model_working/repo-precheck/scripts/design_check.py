"""Kiểm tài liệu thiết kế V-model trong doc/ như nền tảng đọc: bảng hạng mục trong doc/*.docx, trường liên kết, @trace.

    python3 tools/design_check.py <repo>          (trong kit: python3 tools/design_check.py <repo>)

Một nguồn cho cả hai phía: precheck của kit và check static.standard của CI chạy đúng file này (kit nhận bản sao do
cicdx/stdspec/export_kit.py sinh). Mã VM-* và DOC-NAME (doc/) là quy định của Module-CI-Standard V1.1.

Nền tảng (cicdx.vmodel) chỉ nhận một dạng bảng: mỗi hạng mục một bảng, ô đầu của hàng đầu là đúng mã hạng mục, ô kế bên
là tên; mỗi hàng sau là "tên trường | giá trị". Bảng khác dạng đó bị bỏ qua mà không báo gì. Công cụ này đọc giống hệt
nền tảng, rồi báo thêm những bảng có vẻ là hạng mục nhưng sai dạng, để sửa trước khi push.

Lỗi (precheck KHÔNG ĐẠT):
  VM-DOC        doc/ không có file .docx
  VM-TABLE      bảng hoặc đoạn văn có mã hạng mục nhưng sai dạng, nên nền tảng không đọc được
  VM-FIELD      tên trường viết khác tên chuẩn (dấu hai chấm, tiếng Anh, sai chính tả, `Chi tiết hoá` thay vì
                `Chi tiết hóa`: chỉ `hóa` hợp lệ, U-27 2026-11-11)
  VM-FIELD-ROWS một trường ghi ở hai hàng trở lên trong cùng bảng hạng mục: gộp vào một hàng, nhiều mã ngăn bằng `;`
                hoặc `,` (U-27 2026-11-11; PMUBR_SR_0015 ghi hai hàng `Dẫn xuất từ`)
  VM-NOT-READY  chưa có SR, hoặc chưa có AD/DD nào có trường liên kết: SpecGate không soạn được đặc tả, issue AUDIT
  DOC-NAME      tên file trong doc/ không theo REPO-NAMING-STD (MASANPHAM_GiaiDoan[_..]_TenHoSo_Vx.y.docx)
Cảnh báo (không đổi kết luận):
  VM-ID-FORMAT  mã không đúng <IP>_<UR|SR|AD|DD>_<4 chữ số> (NPU_SD_0001, NPU_SR_01, UR-001, ARC-001); nền tảng đề
                xuất đổi mã
  VM-GAPS       trường liên kết trỏ tới mã không có trong doc/
  VM-SR-FIELDS  SR thiếu Phương pháp kiểm hoặc Tiêu chí đạt
  VM-TRACE      đã có code nhưng không có @trace (hoặc Vị trí mã) trỏ tới một DD có thật
  VM-VERIFY     cột Kiểm chứng của file đặc tả ghi mã không có trong doc/
Chỉ dùng thư viện chuẩn của Python.
"""
from __future__ import annotations

import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the kit's tools import each other
import layout as layout  # noqa: E402

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# Cùng hai dạng mã mà nền tảng đọc: <Module>_<Kind>_<số> và dạng gạch ngang cũ (UR-001, SYS-BOOT-001, ARC-001, DD-001)
ID_RE = re.compile(r"\b(?:([A-Z][A-Z0-9]{1,9})_(UR|SR|SD|AD|DD|UT|IT|ST)_(\d{4}|\d{2,3}(?!\d))|"
                   r"(UR|SYS-[A-Z]+|ARC|DD|UT|IT|ST|AT)-(\d{3,4}))\b")
STANDARD = re.compile(r"^[A-Z][A-Z0-9]{1,9}_(UR|SR|AD|DD)_\d{4}$")
# REPO-NAMING-STD for the Word design documents in doc/ (the product code is any approved code: the platform serves
# every product, so only its form is checked)
DOC_NAME_RE = re.compile(r"^[A-Z0-9]{1,8}_(EVT|DVT|MP|AS)((?:_[A-Za-z0-9-]{1,10}){0,2})_[A-Za-z0-9-]{1,45}_V\d+\.\d+"
                         r"\.docx$")
FIELDS = ["Phát biểu", "Dẫn xuất từ", "Đáp ứng", "Chi tiết hóa", "Hiện thực", "Vị trí mã", "Phương pháp kiểm",
          "Tiêu chí đạt", "Kiểm chứng", "Ưu tiên", "Loại", "Mảng", "Nguồn", "Xử lý lỗi", "Loại thiết kế", "Ghi chú"]
# "Chi tiết hoá" (dấu kiểu cũ) là VM-FIELD nhưng vẫn được đọc, để liên kết không mất trong lúc chờ sửa
LINKS = ("Dẫn xuất từ", "Đáp ứng", "Chi tiết hóa", "Chi tiết hoá", "Hiện thực")
ALIAS = {   # cách viết hay gặp -> tên chuẩn
    "statement": "Phát biểu", "description": "Phát biểu", "mô tả": "Phát biểu", "nội dung": "Phát biểu",
    "derived from": "Dẫn xuất từ", "derives": "Dẫn xuất từ", "parent": "Dẫn xuất từ", "dẫn xuất": "Dẫn xuất từ",
    "satisfies": "Đáp ứng", "traces to": "Đáp ứng", "truy vết": "Đáp ứng",
    "refines": "Chi tiết hóa", "chi tiết hoá": "Chi tiết hóa", "chi tiết": "Chi tiết hóa",
    "implements": "Hiện thực", "realizes": "Hiện thực",
    "location": "Vị trí mã", "code location": "Vị trí mã", "file": "Vị trí mã", "source": "Vị trí mã",
    "verification method": "Phương pháp kiểm", "verification": "Phương pháp kiểm", "phương pháp kiểm tra": "Phương pháp kiểm",
    "acceptance criteria": "Tiêu chí đạt", "acceptance": "Tiêu chí đạt", "tiêu chí chấp nhận": "Tiêu chí đạt",
    "verifies": "Kiểm chứng",
}
LABEL = {"mã", "id", "mã hạng mục", "mã yêu cầu", "item", "item id", "requirement id", "stt"}
CODE_EXT = {".c", ".h", ".S", ".s", ".cpp", ".hpp", ".cc", ".py", ".v", ".sv", ".svh", ".vh", ".scala", ".rs", ".go"}
SKIP = {".git", "doc", "docs", "build", "out", "__pycache__", "tests", "tb"}
DOC_DIRS = layout.OLD_DESIGN_DIRS   # docs/designs/ (D-43) nằm trong docs/; doc/ vẫn đọc, có cảnh báo DOC-PLACE (D-44)



def _add_field(fields: dict, label: str, value: str):
    """Một trường lặp lại trong bảng hạng mục giữ đủ các giá trị, như cicdx.vmodel.add_field (file này chạy riêng trong
    bộ kit nên không import vmodel): hai hàng 'Dẫn xuất từ' của PMUBR_SR_0015 (UR_0002, UR_0005) truy vết tới cả hai."""
    old = fields.get(label)
    if not old or not value or value == old:
        fields[label] = old or value
        return
    only_ids = lambda t: not ID_RE.sub("", t).strip(" ,;/\n")       # noqa: E731
    fields[label] = f"{old}, {value}" if only_ids(old) and only_ids(value) else f"{old}\n{value}"

def _text(el) -> str:
    return "".join(t.text or "" for t in el.findall(f".//{W}t")).replace("\xa0", " ").strip()


def _kind(item_id: str) -> str:
    m = ID_RE.fullmatch(item_id)
    if m.group(2):
        return "AD" if m.group(2) in ("AD", "SD") else m.group(2)
    k = m.group(4)
    return "SR" if k.startswith("SYS-") else {"ARC": "AD"}.get(k, k)


def _norm(name: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", name).strip().rstrip(":：").strip()).lower()


def read(repo: Path, probs, warns) -> dict[str, dict]:
    """{mã: {title, fields, doc}} đúng như nền tảng đọc; kèm lỗi cho phần sai dạng."""
    items: dict[str, dict] = {}
    canon = {f.lower(): f for f in FIELDS}
    docs = layout.design_docs(repo)
    if layout.has_design_dir(repo) and not docs:
        probs.add("VM-DOC", layout.DESIGNS + "/", f"chưa có file Word (.docx) của URS, SRS, SAD, DDS (trong "
                                                  f"{layout.DESIGNS}/)")
    for path in docs:
        rel = str(path.relative_to(repo))
        if not DOC_NAME_RE.match(path.name) and (path.relative_to(repo).parts[0] == "doc"
                                                  or rel.startswith(layout.DESIGNS + "/")):   # thẳng docs/: importer báo
            probs.add("DOC-NAME", rel, "tên không đúng MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.docx "
                                       "(ví dụ BBSOC_EVT_NPU_System-Requirements_V0.1.docx)")
        try:
            root = ET.fromstring(zipfile.ZipFile(path).read("word/document.xml"))
        except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError):
            probs.add("VM-DOC", rel, "không mở được file Word")
            continue
        in_tables: set[str] = set()
        for n, table in enumerate(root.iter(f"{W}tbl"), 1):
            rows = [[_text(c) for c in r.findall(f"./{W}tc")] for r in table.findall(f"./{W}tr")]
            if not rows or not rows[0]:
                continue
            first = rows[0][0]
            where = f"{rel}!bảng {n}"
            if ID_RE.fullmatch(first):                                   # đúng dạng nền tảng đọc
                fields = {}
                rows_of: dict[str, int] = {}
                for r in rows[1:]:
                    if len(r) < 2:
                        continue
                    name = r[0]
                    good = canon.get(unicodedata.normalize("NFC", name).lower())
                    if good is None:
                        good = canon.get(_norm(name)) or ALIAS.get(_norm(name))
                        if good:
                            probs.add("VM-FIELD", f"{where} ({first})",
                                      f"tên trường '{name}' phải viết đúng '{good}' (không dấu hai chấm, không dịch), "
                                      "nếu không nền tảng bỏ qua trường này")
                    key = good or _norm(name)
                    rows_of[key] = rows_of.get(key, 0) + 1
                    _add_field(fields, name, r[1])
                for key, n_rows in rows_of.items():
                    if n_rows > 1 and key:
                        probs.add("VM-FIELD-ROWS", f"{where} ({first})",
                                  f"trường '{key}' ghi ở {n_rows} hàng: gộp vào một hàng, nhiều mã ngăn bằng ';' hoặc ','")
                items[first] = {"title": rows[0][1] if len(rows[0]) > 1 else "", "fields": fields, "doc": rel}
                in_tables.add(first)
                continue
            # các dạng sai hay gặp
            col0 = [r[0] for r in rows if r]
            ids_col0 = [c for c in col0[1:] if ID_RE.fullmatch(c)]
            m = ID_RE.match(first)
            if _norm(first) in LABEL and len(rows[0]) > 1 and ID_RE.fullmatch(rows[0][1]):
                probs.add("VM-TABLE", f"{where} ({rows[0][1]})",
                          f"hàng đầu là nhãn '{first} | {rows[0][1]}': xoá ô nhãn, hàng đầu phải là '<mã> | <tên>'")
                in_tables.add(rows[0][1])
            elif len(ids_col0) >= 1 and _norm(first) in LABEL | {"tên", "name"}:
                probs.add("VM-TABLE", where,
                          f"bảng ngang ({len(ids_col0)} hạng mục, mỗi hàng một hạng mục, vd {ids_col0[0]}): nền tảng "
                          "chỉ đọc mỗi hạng mục một bảng riêng, hàng đầu '<mã> | <tên>', các hàng sau '<trường> | <giá trị>'")
                in_tables.update(ids_col0)
            elif m and m.start() == 0 and first != m.group(0):
                probs.add("VM-TABLE", f"{where} ({m.group(0)})",
                          f"ô đầu '{first[:60]}' có thêm chữ sau mã: ô đầu chỉ ghi mã {m.group(0)}, tên để ở ô bên cạnh")
                in_tables.add(m.group(0))
        # mã chỉ xuất hiện ở đoạn văn hoặc heading, không có bảng
        loose = []
        in_cell = {id(p) for t in root.iter(f"{W}tbl") for p in t.iter(f"{W}p")}
        for p in root.iter(f"{W}p"):
            if id(p) in in_cell:
                continue
            m = ID_RE.match(_text(p))
            if m and _kind(m.group(0)) in ("UR", "SR", "AD", "DD"):
                loose.append(m.group(0))
        loose = sorted(set(loose) - set(items) - in_tables)
        if loose:
            probs.add("VM-TABLE", rel,
                      f"{len(loose)} mã chỉ có ở đầu đoạn văn hoặc heading, không có bảng hạng mục (vd {', '.join(loose[:3])}): "
                      "mỗi hạng mục phải là một bảng")
    for i in items:
        if _kind(i) in ("UR", "SR", "AD", "DD") and not STANDARD.match(i):
            warns.add("VM-ID-FORMAT", items[i]["doc"], f"{i} chưa theo dạng <IP>_<UR|SR|AD|DD>_<4 chữ số>")
    return items


def _ids(text: str) -> list[str]:
    return [m.group(0) for m in ID_RE.finditer(text or "")]


def _field(item: dict, name: str) -> str:
    f = item["fields"]
    return f.get(name) or (f.get("Chi tiết hoá", "") if name == "Chi tiết hóa" else "")


def check(repo: Path, probs, warns, specs=()) -> dict[str, dict]:
    repo = Path(repo)
    if not layout.has_design_dir(repo):
        return {}
    items = read(repo, probs, warns)
    design = {i: v for i, v in items.items() if _kind(i) in ("UR", "SR", "AD", "DD")}
    srs = [i for i in design if _kind(i) == "SR"]
    linked = [i for i in design if _kind(i) in ("AD", "DD") and any(_field(design[i], f) for f in LINKS)]
    if not any(c == "VM-DOC" for c, _w, _m in probs):
        if not srs:
            probs.add("VM-NOT-READY", layout.DESIGNS + "/", "chưa có hạng mục SR nào (bảng có mã <Module>_SR_<số>)")
        if not linked:
            probs.add("VM-NOT-READY", layout.DESIGNS + "/", "chưa có hạng mục AD hoặc DD nào có trường liên kết "
                                                            "(Đáp ứng, Chi tiết hóa hoặc Hiện thực)")
    for i, it in sorted(design.items()):
        k = _kind(i)
        refs = list(dict.fromkeys(r for f in LINKS for r in _ids(_field(it, f))))
        for r in refs:
            base = r.split(".")[0]
            if base not in items and _kind(base) in ("SR", "AD", "DD"):
                warns.add("VM-GAPS", f"{it['doc']} ({i})", f"trỏ tới {base} nhưng thiết kế không có hạng mục này")
        if k == "SR":
            miss = [f for f in ("Phương pháp kiểm", "Tiêu chí đạt") if not it["fields"].get(f)]
            if miss:
                warns.add("VM-SR-FIELDS", f"{it['doc']} ({i})", "thiếu " + " và ".join(miss))
    # code -> thiết kế
    code = [p for p in repo.rglob("*") if p.is_file() and p.suffix in CODE_EXT
            and not (set(p.relative_to(repo).parts[:-1]) & SKIP)]
    dds = {i for i in design if _kind(i) == "DD"}
    if code and dds:
        traced = set()
        for p in code:
            try:
                for line in re.findall(r"@trace\b([^\n]*)", p.read_text(errors="replace")):
                    traced.update(x for x in _ids(line) if x in dds)
            except OSError:
                pass
        located = {i for i in dds if (repo / (_field(design[i], "Vị trí mã") or "#none")).is_file()}
        if not traced and not located:
            warns.add("VM-TRACE", "src/", "code chưa có `@trace <mã DD>` nào trỏ tới DD có trong doc/ (hoặc DD ghi "
                                          "Vị trí mã): agent không sinh được test từ thiết kế")
    for s in specs:
        for t in s.get("tests", []):
            for v in t.get("verifies") or []:
                base = str(v).split(".")[0]
                if design and base not in items:
                    warns.add("VM-VERIFY", f"{s['file']}!Test case!A{t.get('row', '?')}",
                              f"{t['id']} kiểm chứng {base} nhưng doc/ không có hạng mục này")
    return items


class _P(list):
    def add(self, code, where, msg):
        self.append((code, where, msg))


def main(argv=None) -> int:
    repo = Path((argv or sys.argv[1:] or ["."])[0]).resolve()
    probs, warns = _P(), _P()
    items = check(repo, probs, warns)
    kinds = {}
    for i in items:
        kinds[_kind(i)] = kinds.get(_kind(i), 0) + 1
    print(("ĐẠT" if not probs else f"KHÔNG ĐẠT: {len(probs)} lỗi") + " (thiết kế: "
          + ", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) + ")")
    for code, where, msg in probs:
        print(f"  {code:<13} {where}: {msg}")
    for code, where, msg in warns:
        print(f"  cảnh báo {code:<13} {where}: {msg}")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
