"""Kiểm repo theo chuẩn bàn giao module CI/CD trước khi push: cùng các quy tắc CI kiểm, chạy trên máy local.

    python3 tools/precheck.py <repo>            kiểm cấu trúc, Makefile, file đặc tả, đối chiếu test trong code
    python3 tools/precheck.py <repo> --run      thêm: chạy `make ut` như CI, kiểm mã thoát và tên test trong JUnit,
                                                sinh báo cáo nháp vào <repo>/build/precheck/

Kiểm thêm thiết kế V-model trong doc/ như nền tảng đọc (tools/design_check.py, mã VM-*): lỗi VM-* không làm check
static.standard của CI đỏ, nhưng khiến SpecGate không soạn được đặc tả và nền tảng mở issue [CICD][AUDIT].
Cảnh báo được in ra nhưng không đổi kết luận.

Kết quả mở đầu bằng ĐẠT hoặc KHÔNG ĐẠT, rồi mỗi lỗi một dòng: mã quy tắc, vị trí, nội dung. Mã quy tắc là mã trong
bảng quy định của tài liệu BBSOC_EVT_CICD_Module-CI-Standard. Trả 0 khi đạt, 1 khi có lỗi.
Cần Python 3.10+ và openpyxl, pyyaml.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_excel import TEST_DIRS  # noqa: E402
from xlsx_to_testspec import Problems, load  # noqa: E402
import design_check  # noqa: E402

TARGET_RE = re.compile(r"^([A-Za-z0-9_.-]+(?:\s+[A-Za-z0-9_.-]+)*)\s*:(?!=)", re.M)


def make_targets(makefile: Path) -> set[str]:
    out = set()
    for m in TARGET_RE.finditer(makefile.read_text(errors="replace")):
        out.update(m.group(1).split())
    return out


def is_hw(repo: Path) -> bool:
    return (repo / "rtl").is_dir()


def check_layout(repo: Path, probs: Problems):
    need = ["README.md", "Makefile", "docs"] + (["rtl", "tb"] if is_hw(repo) else ["src", "tests/unit"])
    for p in need:
        if not (repo / p).exists():
            probs.add("REPO-LAYOUT", p, "thiếu file hoặc thư mục bắt buộc")
    if not (repo / "doc").is_dir():
        probs.add("REPO-LAYOUT", "doc/", "thiếu thư mục tài liệu thiết kế (URS, SRS, SAD, DDS)")
    if (repo / ".git").exists():
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "build"], capture_output=True, text=True).stdout
        if tracked.strip():
            probs.add("REPO-BUILD", "build/", "thư mục build/ được commit; thêm vào .gitignore và git rm --cached")


def check_make(repo: Path, specs: list[dict], probs: Problems):
    mk = repo / "Makefile"
    if not mk.is_file():
        return
    targets = make_targets(mk)
    text = mk.read_text(errors="replace")
    need = {"ut": "luôn cần"}
    for s in specs:
        envs = {t.get("env") for t in s["tests"] if t.get("mode") != "Thủ công"}
        if s["level"] == "IT" and "host" in envs:
            need["it"] = "ITS có test chạy trên host"
        if s["level"] == "IT" and envs & {"sim", "board"}:
            need["it-programs"] = "ITS có test chạy trên sim hoặc board"
        if s["level"] == "ST":
            need["st-programs"] = "có STS"
    for t, why in need.items():
        if t not in targets:
            probs.add("MAKE-TARGET", "Makefile", f"thiếu target '{t}' ({why})")
    if not is_hw(repo):
        if "CICDX_JUNIT" not in text:
            probs.add("MAKE-ENV", "Makefile", "không dùng biến CICDX_JUNIT: CI không đọc được kết quả từng test")
        ut = next((s for s in specs if s["level"] == "UT"), None)
        if ut and ut.get("scope", {}).get("cov_line") is None:
            probs.add("TS-SCOPE", f"{ut['file']}!Phạm vi và tiêu chí",
                      "UT của repo phần mềm, firmware phải đặt 'Ngưỡng coverage dòng (%)'")
        if ut and ut.get("scope", {}).get("cov_line") is not None and "CICDX_COVERAGE" not in text:
            probs.add("MAKE-ENV", "Makefile", "UTS đặt ngưỡng coverage nhưng Makefile không ghi CICDX_COVERAGE")


def ids_in_code(repo: Path, level: str, ip: str | None) -> dict[str, str]:
    """Mã test có code theo quy ước: trong thư mục của mức (TEST_DIRS), tên hàm test hoặc tên file (bỏ đuôi) là mã test.

    Tên hàm: mã test đứng ngay trước '(' (C, C++, Python: NPU_UT_0001(...)) hoặc ')' (GoogleTest: TEST(Suite, NPU_UT_0001)).
    Trả mã -> file."""
    idp = (re.escape(ip) if ip else r"[A-Z][A-Z0-9]*") + rf"_{level}_\d{{4}}"
    name_re, call_re = re.compile(rf"^{idp}$"), re.compile(rf"\b({idp})\s*[()]")
    found = {}
    for d in TEST_DIRS[level]:
        for f in sorted((repo / d).rglob("*")) if (repo / d).is_dir() else []:
            if not f.is_file() or f.suffix in (".o", ".elf", ".pyc"):
                continue
            rel = str(f.relative_to(repo))
            if name_re.match(f.stem):
                found.setdefault(f.stem, rel)
            try:
                text = f.read_text(errors="strict")
            except (UnicodeDecodeError, OSError):
                continue
            for m in call_re.finditer(text):
                found.setdefault(m.group(1), rel)
    return found


def check_gate(repo: Path, specs: list[dict], probs: Problems):
    for s in specs:
        code = ids_in_code(repo, s["level"], s["meta"].get("ip"))
        auto = {t["id"]: t for t in s["tests"] if t.get("mode") != "Thủ công"}
        manual = {t["id"] for t in s["tests"] if t.get("mode") == "Thủ công"}
        for tid, f in sorted(code.items()):
            if f"_{s['level']}_" not in tid:
                continue
            if tid in manual:
                probs.add("TS-MODE", f"{s['file']}", f"{tid} ghi Thủ công nhưng có test trong {f}; đổi thành Tự động")
            elif tid not in auto:
                probs.add("TS-NO-SPEC", f, f"test {tid} có trong code nhưng không có dòng ở {s['file']}")
        for tid, t in sorted(auto.items()):
            if tid not in code:
                probs.add("TS-NO-TEST", f"{s['file']}!Test case!A{t['row']}",
                          f"{tid} là test Tự động nhưng không có hàm test hoặc file tên {tid} trong "
                          + " hoặc ".join(f"{d}/" for d in TEST_DIRS[s["level"]]))


def run_ut(repo: Path, specs: list[dict], probs: Problems) -> None:
    ut = next((s for s in specs if s["level"] == "UT"), None)
    out = repo / "build" / "precheck"
    out.mkdir(parents=True, exist_ok=True)
    junit, cov = out / "junit.xml", out / "coverage.json"
    for p in (junit, cov):
        p.unlink(missing_ok=True)
    env = dict(os.environ, CICDX_JUNIT=str(junit), CICDX_COVERAGE=str(cov),
               CICDX_COVERAGE_HTML=str(out / "coverage"))
    print(f"chạy: make -C {repo} ut  (log: {out / 'ut.log'})")
    with open(out / "ut.log", "w") as log:
        rc = subprocess.run(["make", "-C", str(repo), "ut"], env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    names = set()
    if junit.is_file():
        try:
            names = {tc.get("name", "") for tc in ET.parse(junit).getroot().iter("testcase")}
        except ET.ParseError as e:
            probs.add("RUN-RESULT", str(junit), f"JUnit không đọc được: {e}")
    else:
        log_ids = set(re.findall(r"^\s*([A-Z][A-Z0-9]*_UT_\d{4}) (?:PASS|FAIL)", (out / "ut.log").read_text(), re.M))
        if not log_ids:
            probs.add("RUN-RESULT", "make ut", "không ghi JUnit vào $CICDX_JUNIT và log không có dòng '<ID> PASS'")
        names = log_ids
    if ut:
        ids = {t["id"] for t in ut["tests"]}
        for n in sorted(names - ids):
            probs.add("RUN-RESULT", "JUnit", f"tên test '{n}' không phải mã test trong UTS")
    print(f"make ut trả {rc}; {len(names)} test có kết quả")
    if rc != 0:
        probs.add("RUN-EXIT", "make ut", f"trả mã {rc}: có test lỗi hoặc build lỗi (xem {out / 'ut.log'})")
    if ut:
        from gen_test_report import main as report
        args = [str(repo), "--level", "UT", "--commit", "local", "--ref", "local", "--runner", "precheck",
                "-o", str(out)]
        if junit.is_file():
            args += ["--junit", str(junit)]
        else:
            args += ["--log", str(out / "ut.log")]
        if cov.is_file():
            args += ["--coverage", str(cov)]
        report(args)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--run", action="store_true", help="chạy make ut như CI và sinh báo cáo nháp")
    a = ap.parse_args(argv)
    repo = Path(a.repo).resolve()
    probs = Problems()
    check_layout(repo, probs)
    specs = load(repo, probs)
    check_make(repo, specs, probs)
    check_gate(repo, specs, probs)
    warns = Problems()
    design_check.check(repo, probs, warns, specs)
    if a.run:
        run_ut(repo, specs, probs)
    n_tests = sum(len(s["tests"]) for s in specs)
    print(("ĐẠT" if not probs else f"KHÔNG ĐẠT: {len(probs)} lỗi") + f" ({len(specs)} file đặc tả, {n_tests} test)")
    for code, where, msg in probs:
        print(f"  {code:<13} {where}: {msg}")
    for code, where, msg in warns:
        print(f"  cảnh báo {code:<13} {where}: {msg}")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
