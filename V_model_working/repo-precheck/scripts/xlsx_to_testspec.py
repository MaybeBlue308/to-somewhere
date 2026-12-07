"""Bộ import: các file đặc tả trong docs/testspecs/ (còn ở thẳng docs/ vẫn đọc, D-44) thành cấu trúc spec nội bộ, kèm lỗi theo mã quy tắc của chuẩn.

    python3 tools/xlsx_to_testspec.py <repo> [-o out.yaml]

Tên file theo REPO-NAMING-STD: MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.xlsx, với TenHoSo là
Unit-Test-Specification (UT), Integration-Test-Specification (IT) hoặc System-Test-Specification (ST); mức của
mỗi test lấy theo file chứa nó. Mỗi lỗi là (mã quy tắc, vị trí file!trang!ô, nội dung). Trả mã 1 khi có lỗi.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the kit's tools import each other
import layout as layout  # noqa: E402
from gen_excel import (COVER_FIELDS, DOC_NAMES, DOC_STATES, ENV_COLS, ENV_KINDS, LEVELS,
                       MODES, PRIORITIES, REF_COLS, SAMPLE, S_CONTROL, S_COVER, S_ENV, S_REFS, S_SCOPE, S_TESTS,
                       SCOPE_KEYS, TEST_COLS, TEST_SHEETS, TEST_TYPES)

FILES = {v[0]: k for k, v in DOC_NAMES.items()}           # Unit-Test-Specification -> UT
REPORT_NAMES = {v[1] for v in DOC_NAMES.values()}
NAME_RE = re.compile(r"^(?P<product>[A-Z0-9]{1,8})_(?P<stage>EVT|DVT|MP|AS)((?:_[A-Za-z0-9-]{1,10}){0,2})_"
                     r"(?P<doc>[A-Za-z0-9-]{1,45})_(?P<ver>V\d+\.\d+)\.xlsx$")
DESIGN_ID = re.compile(r"^[A-Z][A-Z0-9]*_(UR|SR|AD|DD)_\d{2,4}(\.[a-z])?$")
LIST_BY_LINE = {"steps"}
ALLOWED = {"priority": PRIORITIES, "type": TEST_TYPES, "mode": MODES}


class Problems(list):
    """Errors (the list itself) and warnings (`.warns`): a warning is printed and reported but changes no verdict."""

    def __init__(self, *a):
        super().__init__(*a)
        self.warns: list[tuple[str, str, str]] = []

    def add(self, code: str, where: str, msg: str):
        self.append((code, where, msg))

    def warn(self, code: str, where: str, msg: str):
        self.warns.append((code, where, msg))


# Module-CI-Standard V1.1 renamed the environment `board` to `fpga`. The old name is still read (warning
# TS-ENV-LEGACY) so no repository turns red on the day the rule changed. `sim` was renamed to `gsim` then, and since
# 2026-11-10 (decision D-19) it is an environment of its own: the module's own simulator (QEMU, Verilator, ...),
# next to the platform's `gsim`. A specification still written to V1.0 that meant the platform's simulation by
# `sim` is asked for a `make <level>-sim` target (MAKE-TARGET), which tells its owner to write `gsim`.
LEGACY_ENV = {"board": "fpga"}
# The columns of a test case the platform acts on: the id names the test, Kiểm chứng ties it to the design, Môi trường
# says where it runs. An empty one is an error (TS-REQ). The other required columns describe the test for a reader
# (priority, type, how it runs, objective, precondition, steps, expected result): empty, they are a warning, as are
# the cover, the scope sheet and the environment sheet (the user, 2026-11-10: forms left blank do not fail a
# repository; what ties specification, test code and design together does)
ACTED_ON = ("id", "verifies", "env")


def _s(v) -> str:
    return "" if v is None else str(v).strip()


def _where(path: Path) -> str:
    """docs/testspecs/<tên> hay docs/<tên>: đường dẫn trong repo của file đặc tả, để lỗi chỉ đúng chỗ."""
    p = Path(path)
    return f"{layout.TESTSPECS}/{p.name}" if p.parent.name == "testspecs" else f"docs/{p.name}"


def find_spec(repo: Path, doc: str, probs: Problems) -> tuple[Path | None, dict]:
    """Đúng một file *_<doc>_Vx.y.xlsx trong docs/testspecs/ (hoặc còn ở thẳng docs/, D-44); trả (đường dẫn, các phần
    của tên). Có ở cả hai chỗ cũng là DOC-DUP."""
    hits = layout.spec_files(repo, f"*_{doc}_V*.xlsx")
    if not hits:
        return None, {}
    if len(hits) > 1:
        probs.add("DOC-DUP", layout.TESTSPECS + "/", f"có {len(hits)} file {doc}: "
                  + ", ".join(layout.rel(repo, h) for h in hits)
                  + "; chỉ giữ bản hiện hành trong docs/testspecs/, đổi phiên bản bằng git mv")
    new = [h for h in hits if layout.rel(repo, h).startswith(layout.TESTSPECS + "/")]
    hits = new or hits                                  # docs/testspecs/ trước; trong một chỗ: bản cuối theo tên
    m = NAME_RE.match(hits[-1].name)
    if not m or m.group("doc") != doc:
        probs.add("DOC-NAME", layout.rel(repo, hits[-1]),
                  f"tên không đúng MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_{doc}_Vx.y.xlsx")
        return hits[-1], {}
    return hits[-1], m.groupdict()


def _table(ws, cols, where, probs, max_top: int = 12):
    """Các dòng của bảng có tiêu đề cột ở một trong các dòng đầu: ([(số dòng, {khoá: giá trị})], {khoá: cột})."""
    labels = {c[0]: c[1] for c in cols}
    for top in range(1, max_top):
        head = [_s(c.value).rstrip(" *") for c in ws[top]]
        if head and head[0] == cols[0][0]:
            break
    else:
        probs.add("DOC-COL", f"{where}!{ws.title}", f"không thấy dòng tiêu đề cột (cột đầu '{cols[0][0]}')")
        return [], {}
    keys = [labels.get(h) for h in head]
    expected = [c[0] for c in cols]
    got = [h for h in head if h]
    if got[:len(expected)] != expected:
        probs.add("DOC-COL", f"{where}!{ws.title}!{top}", "tên hoặc thứ tự cột khác mẫu; cần: " + ", ".join(expected))
    out, blank_at = [], None
    for r, row in enumerate(ws.iter_rows(min_row=top + 1, values_only=True), top + 1):
        rec = {k: v for k, v in zip(keys, row) if k and _s(v) != ""}
        if any(_s(v).startswith(SAMPLE.split(",")[0]) for v in rec.values()):
            probs.add("DOC-SAMPLE", f"{where}!{ws.title}!A{r}", "dòng mẫu của template còn trong file: xoá cả dòng "
                      "và nhập dữ liệu thật")
            continue
        if rec:
            if blank_at is not None:
                probs.add("TS-BLANK", f"{where}!{ws.title}!A{blank_at}", "dòng trống giữa các dòng dữ liệu")
                blank_at = None
            out.append((r, rec))
        elif out and blank_at is None:
            blank_at = r
    return out, {k: get_column_letter(i + 1) for i, k in enumerate(keys) if k}


def _kv(ws, where, probs) -> tuple[dict, dict]:
    """Trang Phạm vi và tiêu chí: nhãn ở cột A, nội dung ở cột B. Trả (khoá -> giá trị, khoá -> số dòng)."""
    by_label = {label: key for key, label, _req, _hint in SCOPE_KEYS}
    vals, rows = {}, {}
    for r in range(1, ws.max_row + 1):
        key = by_label.get(_s(ws.cell(row=r, column=1).value))
        if key:
            vals[key], rows[key] = ws.cell(row=r, column=2).value, r
    for key, label, _req, _hint in SCOPE_KEYS:
        if key not in rows:
            probs.add("DOC-COL", f"{where}!{ws.title}", f"thiếu mục '{label}'")
    return vals, rows


def load_one(path: Path, level: str, probs: Problems, parts: dict | None = None) -> dict:
    name = _where(path)
    wb = load_workbook(path, data_only=False)
    missing = [s for s in TEST_SHEETS if s not in wb.sheetnames]
    for s in missing:
        probs.add("DOC-SHEET", name, f"thiếu trang '{s}' (không đổi tên, không xoá trang)")
    if missing:
        return {}
    _code, _en, _vi, envs_ok, kind, ddoc, _scope = LEVELS[level]

    # Bìa
    labels = {label: key for label, key in COVER_FIELDS}
    meta: dict = {}
    cover_row: dict = {}
    for r, row in enumerate(wb[S_COVER].iter_rows(values_only=True), 1):
        if len(row) > 2 and _s(row[1]) in labels:
            meta[labels[_s(row[1])]] = _s(row[2])
            cover_row[labels[_s(row[1])]] = r
    for key, label in (("title", "Tên module"), ("date", "Ngày"), ("status", "Trạng thái"), ("project", "Sản phẩm"),
                       ("stage", "Giai đoạn"), ("ip", "Mã IP"), ("repo", "Repo"), ("owner", "Người phụ trách")):
        if not meta.get(key):
            probs.warn("DOC-COVER", f"{name}!{S_COVER}!C{cover_row.get(key, '?')}", f"ô '{label}' trống")
    if meta.get("status") and meta["status"] not in DOC_STATES:
        probs.add("TS-VALUE", f"{name}!{S_COVER}!C{cover_row['status']}",
                  f"Trạng thái '{meta['status']}' không hợp lệ; chỉ nhận {', '.join(DOC_STATES)}")
    if parts:
        for key, part, label in (("doc_version", "ver", "Phiên bản"), ("project", "product", "Sản phẩm"),
                                 ("stage", "stage", "Giai đoạn")):
            if meta.get(key) and meta[key] != parts[part]:
                probs.warn("DOC-COVER", f"{name}!{S_COVER}!C{cover_row.get(key, '?')}",
                          f"{label} = {meta[key]} khác {parts[part]} trong tên file")
        approved_ver = re.fullmatch(r"V\d+\.0", parts["ver"]) and parts["ver"] != "V0.0"
        if approved_ver or meta.get("status") == "Đã duyệt":
            ws = wb[S_CONTROL]
            names = {_s(ws.cell(row=r, column=1).value): (_s(ws.cell(row=r, column=2).value),
                                                          _s(ws.cell(row=r, column=4).value)) for r in range(5, 10)}
            for role in ("Người kiểm tra", "Người phê duyệt"):
                if not all(names.get(role, ("", ""))):
                    probs.add("DOC-APPROVAL", f"{name}!{S_CONTROL}",
                              f"bản {parts['ver']} là bản duyệt: '{role}' phải có họ tên và ngày")
            if not approved_ver:
                probs.add("DOC-APPROVAL", f"{name}!{S_COVER}", f"Trạng thái Đã duyệt nhưng phiên bản {parts['ver']} "
                          "không phải Vx.0")
            elif meta.get("status") != "Đã duyệt":
                probs.add("DOC-APPROVAL", f"{name}!{S_COVER}", f"phiên bản {parts['ver']} là bản duyệt; Trạng thái "
                          "phải là Đã duyệt")

    # Phạm vi và tiêu chí
    scope, srow = _kv(wb[S_SCOPE], name, probs)
    for key, label, req, _hint in SCOPE_KEYS:
        must = req == "Có"                       # ngưỡng coverage của UT phần mềm: precheck và CI kiểm theo loại repo
        v = scope.get(key)
        if must and _s(v) == "":
            probs.warn("TS-SCOPE", f"{name}!{S_SCOPE}!B{srow.get(key, '?')}", f"'{label}' trống")
        if key in ("cov_line", "cov_branch") and _s(v) != "":
            try:
                f = float(str(v).replace(",", "."))
                if not 0 <= f <= 100:
                    raise ValueError
                scope[key] = f
            except ValueError:
                probs.add("TS-SCOPE", f"{name}!{S_SCOPE}!B{srow.get(key, '?')}", f"'{label}' phải là số từ 0 đến 100")
                scope[key] = None
    scope = {k: (_s(v) if k not in ("cov_line", "cov_branch") else v) for k, v in scope.items() if _s(v) != ""}

    # Môi trường test
    environment = []
    for r, rec in _table(wb[S_ENV], ENV_COLS, name, probs)[0]:
        if _s(rec.get("kind")) and _s(rec.get("kind")) not in ENV_KINDS:
            probs.add("TS-VALUE", f"{name}!{S_ENV}!A{r}", f"Loại '{rec.get('kind')}' không hợp lệ; chỉ nhận "
                      + ", ".join(ENV_KINDS))
        if not _s(rec.get("item")) or not _s(rec.get("version")):
            probs.warn("TS-ENV", f"{name}!{S_ENV}!A{r}", "mỗi dòng phải có Thành phần và Phiên bản")
        elif _s(rec.get("version")).lower() in ("latest", "mới nhất", "x"):
            probs.warn("TS-ENV", f"{name}!{S_ENV}!C{r}", f"phiên bản '{rec['version']}' không cụ thể")
        if _s(rec.get("kind")) in ("Board", "Bitstream"):
            probs.warn("TS-ENV-BOARD", f"{name}!{S_ENV}!A{r}", f"dòng {rec.get('kind')} không còn dùng: platform chọn "
                       "board và bitstream theo release của IP (Platform-Redesign-Plan 4.3); xoá dòng này")
        environment.append({"kind": _s(rec.get("kind")), "item": _s(rec.get("item")),
                            "version": _s(rec.get("version"))})
    if not environment:
        probs.warn("TS-ENV", f"{name}!{S_ENV}", "chưa có thành phần nào")

    # Test case
    rows, col = _table(wb[S_TESTS], TEST_COLS, name, probs)
    ip = meta.get("ip") or "[A-Z][A-Z0-9]*"
    id_re = re.compile(rf"^{re.escape(meta['ip']) if meta.get('ip') else ip}_{level}_\d{{4}}$")
    tests, seen = [], {}
    for r, rec in rows:
        where = lambda key: f"{name}!{S_TESTS}!{col.get(key, '?')}{r}"           # noqa: E731
        for _label, key, req, _w in TEST_COLS:
            if req and _s(rec.get(key)) == "":
                (probs.add if key in ACTED_ON else probs.warn)("TS-REQ", where(key), f"'{_label}' trống")
        tid = _s(rec.get("id"))
        if tid and not id_re.match(tid):
            probs.add("TS-ID", where("id"), f"mã test {tid} sai mẫu {meta.get('ip') or '<Mã IP>'}_{level}_<4 chữ số>")
        if tid in seen:
            probs.add("TS-DUP", where("id"), f"mã test {tid} trùng với dòng {seen[tid]}")
        seen.setdefault(tid, r)
        env = _s(rec.get("env"))
        if env in LEGACY_ENV and LEGACY_ENV[env] in envs_ok:
            probs.warn("TS-ENV-LEGACY", where("env"), f"Môi trường '{env}' là tên cũ, đổi thành '{LEGACY_ENV[env]}' "
                       "(Module-CI-Standard V1.1)")
            env = LEGACY_ENV[env]
        if env and env not in envs_ok:
            probs.add("TS-VALUE", where("env"), f"Môi trường '{env}' không hợp lệ cho {level}; chỉ nhận "
                      + ", ".join(envs_ok))
        for key, allowed in ALLOWED.items():
            v = _s(rec.get(key))
            if v and v not in allowed:
                probs.add("TS-VALUE", where(key), f"'{v}' không hợp lệ; chỉ nhận {', '.join(allowed)}")
        verifies = [x.strip() for x in _s(rec.get("verifies")).replace(",", ";").split(";") if x.strip()]
        for v in verifies:
            m = DESIGN_ID.match(v)
            if not m:
                probs.add("TS-TRACE", where("verifies"), f"'{v}' không phải mã thiết kế <Module>_<UR|SR|AD|DD>_<số>")
            elif m.group(1) != kind:
                probs.add("TS-TRACE", where("verifies"), f"{level} kiểm mã {kind} trong {ddoc}; '{v}' là mã "
                          f"{m.group(1)}")
        t = {"id": tid, "level": level, "env": env, "verifies": verifies, "row": r}
        for k, v in rec.items():
            if k in ("id", "env", "verifies"):
                continue
            t[k] = [x.strip() for x in _s(v).splitlines() if x.strip()] if k in LIST_BY_LINE else _s(v)
        tests.append(t)
    if not tests:
        probs.add("TS-REQ", f"{name}!{S_TESTS}", "chưa có test nào")

    refs = [{"id": _s(rec.get("id")), "title": _s(rec.get("title")), "version": _s(rec.get("version"))}
            for _, rec in _table(wb[S_REFS], REF_COLS, name, probs)[0] if rec.get("id")]
    if not refs:
        probs.add("TS-REF", f"{name}!{S_REFS}", f"chưa ghi tài liệu thiết kế được kiểm chứng ({ddoc})")
    return {"file": name, "level": level, "meta": meta, "scope": scope, "environment": environment,
            "tests": tests, "references": refs}


def load(repo: Path, probs: Problems) -> list[dict]:
    """Mọi file đặc tả của repo; lỗi ghi vào probs."""
    for d in (layout.OLD_TESTSPECS, layout.TESTSPECS):         # docs/designs/: design.py báo tên (có hạn chuyển)
        folder = repo / d
        for f in sorted(folder.glob("*")) if folder.is_dir() else []:
            if not f.is_file() or f.name.lower() in ("readme.md", ".gitkeep") or f.name.startswith("~$"):
                continue
            if f.suffix.lower() == ".xlsx" and any(f"_{x}_V" in f.name for x in FILES):
                continue                                        # find_spec báo lỗi tên của file đặc tả
            where = layout.rel(repo, f)
            if not NAME_RE.match(f.stem + ".xlsx") or f.suffix.lower() not in (".xlsx", ".docx", ".pdf"):
                probs.add("DOC-NAME", where, f"{d}/ chỉ chứa tài liệu tên theo REPO-NAMING-STD "
                          "MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.(xlsx|docx|pdf)")
            elif NAME_RE.match(f.stem + ".xlsx").group("doc") in REPORT_NAMES:      # a .docx or .pdf too
                probs.add("DOC-REPORT", where, "báo cáo do CI sinh, không commit vào repo")
    for where, folder in layout.misplaced(repo):
        probs.warn("DOC-PLACE", where, f"chuyển vào {folder}/ (git mv): chuẩn thư mục mới, thiết kế Word ở "
                   f"{layout.DESIGNS}/, đặc tả test Excel ở {layout.TESTSPECS}/; chỗ cũ vẫn được đọc")
    specs = []
    for doc, lv in FILES.items():
        path, parts = find_spec(repo, doc, probs)
        if path:
            one = load_one(path, lv, probs, parts or None)
            if one:
                specs.append(one)
    if not specs:
        probs.add("DOC-MISSING", layout.TESTSPECS + "/",
                  "không có file *_Unit-Test-Specification_Vx.y.xlsx (UTS là bắt buộc)")
    elif not any(s["level"] == "UT" for s in specs):
        probs.add("DOC-MISSING", layout.TESTSPECS + "/", "thiếu UTS (*_Unit-Test-Specification_Vx.y.xlsx)")
    for key, label in (("project", "Sản phẩm"), ("ip", "Mã IP")):
        vals = {s["meta"].get(key) for s in specs if s["meta"].get(key)}
        if len(vals) > 1:
            probs.warn("DOC-COVER", layout.TESTSPECS + "/", f"'{label}' khác nhau giữa các file đặc tả: {', '.join(sorted(vals))}")
    return specs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    probs = Problems()
    specs = load(Path(a.repo), probs)
    for code, where, msg in probs:
        print(f"ERROR {code} {where}: {msg}", file=sys.stderr)
    text = yaml.safe_dump({"specs": specs}, allow_unicode=True, sort_keys=False)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text)
    else:
        sys.stdout.write(text)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
