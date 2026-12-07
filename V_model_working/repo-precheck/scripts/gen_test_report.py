"""Bộ sinh báo cáo: UTR, ITR hoặc STR (.xlsx) từ file đặc tả và kết quả của một lần chạy.

    python3 tools/gen_test_report.py <repo> --level UT --junit junit.xml [--coverage coverage.json]
            [--log run.log] --commit <sha> --ref <branch|tag> --run <url> --env "<loại>|<thành phần>|<phiên bản>"
            [--duration <s>] [--runner CI/CD] -o <thư mục>

Tên báo cáo theo REPO-NAMING-STD, lấy tiền tố và Vx.y từ file đặc tả được đối chiếu:
docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx cho BBSOC_EVT_NPU_Unit-Test-Report_V0.1.xlsx.

Kết quả lấy từ JUnit XML (--junit) hoặc từ các dòng `<ID> PASS` / `<ID> FAIL: ...` trong log (--log).
Mỗi test trong đặc tả có đúng một dòng; test Tự động không có kết quả là Chưa chạy; test Thủ công để người chạy
test điền. Kết luận: Không đạt khi có test Lỗi hoặc coverage dưới ngưỡng ở trang Phạm vi và tiêu chí; Chưa đủ
khi không lỗi nhưng có test Bỏ qua hoặc Chưa chạy; Đạt khi còn lại.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the kit's tools import each other
from gen_excel import DOC_NAMES, LEVELS, MODES, PRIORITIES, STATUS_VI, to_report
from xlsx_to_testspec import Problems, find_spec, load_one

ID_LINE = re.compile(r"^\s*([A-Z][A-Z0-9]*_(?:UT|IT|ST)_\d{3,}) (PASS|FAIL)\b:?\s*(.*)$")


def from_junit(path: Path) -> dict:
    out = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        name = tc.get("name", "")
        bad = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
        status = "fail" if bad is not None else "skipped" if tc.find("skipped") is not None else "pass"
        msg = (bad.get("message") or (bad.text or "")).strip()[:300] if bad is not None else ""
        out[name] = {"status": status, "time_s": float(tc.get("time") or 0), "message": msg}
    return out


def from_log(path: Path) -> dict:
    out = {}
    for line in path.read_text(errors="replace").splitlines():
        m = ID_LINE.match(line)
        if m:
            out[m.group(1)] = {"status": "pass" if m.group(2) == "PASS" else "fail", "time_s": None,
                               "message": m.group(3)}
    return out


def coverage_rows(path: Path) -> tuple[list, float | None, float | None]:
    """Các dòng của trang Coverage (Tệp, Số dòng, Dòng đã chạy, %, Số nhánh, Nhánh đã chạy, %) và tổng."""
    text = path.read_text(errors="replace")
    rows, lt, lc, bt, bc = [], 0, 0, 0, 0
    if text.lstrip().startswith(("TN:", "SF:")):                        # lcov: build/coverage/coverage.info, chuẩn
        d, cur = {}, None
        for raw in text.splitlines():
            ln = raw.strip()
            if ln.startswith("SF:"):
                cur = [ln[3:].strip(), {}, {}]
            elif cur and ln.startswith("DA:") and ln[3:].split(",")[0].isdigit():
                p = ln[3:].split(",")
                cur[1][int(p[0])] = cur[1].get(int(p[0]), 0) + (int(float(p[1])) if p[1].replace(".", "").isdigit() else 0)
            elif cur and ln.startswith("BRDA:") and len(ln[5:].split(",")) >= 4:
                p = ln[5:].split(",")
                cur[2][(p[0], p[1], p[2])] = cur[2].get((p[0], p[1], p[2]), 0) + (int(p[3]) if p[3].isdigit() else 0)
            elif cur and ln == "end_of_record":
                n, cov, nb, cb = len(cur[1]), sum(c > 0 for c in cur[1].values()), len(cur[2]), sum(c > 0 for c in cur[2].values())
                lt, lc, bt, bc = lt + n, lc + cov, bt + nb, bc + cb
                rows.append([cur[0], n, cov, round(100 * cov / max(1, n), 1), nb or None, cb if nb else None,
                             round(100 * cb / nb, 1) if nb else None])
                cur = None
    else:
        d = json.loads(text)
    if "files" in d and isinstance(d["files"], list):                  # gcovr --json
        for f in d["files"]:
            lines = [ln for ln in f.get("lines", []) if not ln.get("gcovr/noncode")]
            cov = sum(1 for ln in lines if ln.get("count", 0) > 0)
            br = [b for ln in lines for b in ln.get("branches", [])]
            brc = sum(1 for b in br if b.get("count", 0) > 0)
            lt, lc, bt, bc = lt + len(lines), lc + cov, bt + len(br), bc + brc
            rows.append([f["file"], len(lines), cov, round(100 * cov / max(1, len(lines)), 1), len(br), brc,
                         round(100 * brc / len(br), 1) if br else None])
    elif "files" in d:                                                  # coverage.py json
        for name, f in d["files"].items():
            s = f["summary"]
            lt, lc = lt + s["num_statements"], lc + s["covered_lines"]
            nb, cb = s.get("num_branches", 0), s.get("covered_branches", 0)
            bt, bc = bt + nb, bc + cb
            rows.append([name, s["num_statements"], s["covered_lines"], round(s["percent_covered"], 1), nb or None,
                         cb if nb else None, round(100 * cb / nb, 1) if nb else None])
    line_pct = round(100 * lc / lt, 1) if lt else None
    br_pct = round(100 * bc / bt, 1) if bt else None
    if rows:
        rows.append(["Tổng", lt, lc, line_pct, bt or None, bc if bt else None, br_pct])
    return rows, line_pct, br_pct


def coverage_rows_of(cov: dict) -> tuple[list, float | None, float | None]:
    """Như coverage_rows, từ coverage CI đã tính cho lần chạy (đã trừ phần loại trừ có lý do, đã tính 0% cho file
    nguồn không có trong dữ liệu): báo cáo và cổng UT nói cùng một con số."""
    rows = [[f["path"] + (" (không có trong dữ liệu coverage)" if f.get("unmeasured") else ""), f["lines"], f["covered"],
             f.get("percent"), f.get("branches") or None, f.get("branches_covered") if f.get("branches") else None,
             f.get("branch_percent")] for f in sorted(cov.get("files") or [], key=lambda f: f["path"])]
    if rows:
        rows.append(["Tổng", cov.get("lines"), cov.get("covered"), cov.get("percent"), cov.get("branches") or None,
                     cov.get("branches_covered") if cov.get("branches") else None, cov.get("branch_percent")])
    return rows, cov.get("percent"), cov.get("branch_percent")


def build(spec: dict, got: dict, cov: tuple, a) -> tuple[dict, dict, dict, list, dict]:
    today = a.date or datetime.date.today().isoformat()
    results, by_req, rows = {}, {}, []
    for t in spec["tests"]:
        manual = t.get("mode") == "Thủ công"
        r = got.get(t["id"])
        if r is None:
            r = {"status": "not_run", "time_s": None,
                 "message": "Test thủ công: người chạy test điền kết quả" if manual
                 else "Không thấy kết quả của test này trong lần chạy"}
        st = STATUS_VI[r["status"]]
        actual = r["message"] or ("Như kết quả mong đợi" if r["status"] == "pass" else None)
        results[t["id"]] = {"status": st, "actual": actual, "time": r["time_s"],
                            "date": today if r["status"] != "not_run" else None,
                            "run": (a.run_label or None) if r["status"] != "not_run" else None}
        rows.append((t, st, r["message"]))
        for req in t.get("verifies", []):
            by_req.setdefault(req, []).append(r["status"])
    count = lambda sel: [sum(1 for t, st, _ in rows if sel(t) and st == v)  # noqa: E731
                         for v in ("Đạt", "Lỗi", "Bỏ qua", "Chưa chạy")]
    n = dict(zip(("pass", "fail", "skipped", "not_run"), count(lambda t: True)))
    cov_rows, cl, cb = cov
    scope = spec.get("scope", {})
    th = {"coverage_line": scope.get("cov_line"), "coverage_branch": scope.get("cov_branch")}
    verdicts = {}
    for key, val in (("coverage_line", cl), ("coverage_branch", cb)):
        if th[key] is not None:
            verdicts[key] = "Chưa đo" if val is None else "Đạt" if val >= th[key] else "Không đạt"
    trace = {req: "Lỗi" if "fail" in ss else "Đạt" if all(x == "pass" for x in ss) else "Chưa đủ"
             for req, ss in by_req.items()}
    below = any(v == "Không đạt" for v in verdicts.values())
    conclusion = "Không đạt" if n["fail"] or below else "Chưa đủ" if n["not_run"] or n["skipped"] else "Đạt"
    total = len(rows)
    defects = []
    for t, st, m in rows:
        if st in ("Lỗi", "Chưa chạy"):
            sev = ("Cao" if t.get("priority") == "Cao" else "Trung bình") if st == "Lỗi" else None
            defects.append([len(defects) + 1, t["id"], f"{t.get('title', '')}: {st.lower()}" + (f". {m}" if m else ""),
                            sev, None, None, "Mở", None])
    open_major = sum(1 for d in defects if d[3] in ("Nghiêm trọng", "Cao"))
    summary = {"conclusion": conclusion, "date": today, "commit": a.commit, "ref": a.ref, "run": a.run,
               "duration": a.duration, "runner": a.runner, "total": total, "passed": n["pass"],
               "failed": n["fail"], "skipped": n["skipped"], "not_run": n["not_run"],
               "pass_rate": round(100 * n["pass"] / total, 1) if total else None,
               "coverage_line": cl, "coverage_branch": cb, "design_total": len(trace),
               "design_passed": sum(1 for v in trace.values() if v == "Đạt"), "open_major": open_major,
               "thresholds": {"pass_rate": 100, **{k: v for k, v in th.items() if v is not None}, "open_major": 0},
               "verdicts": {"pass_rate": "Đạt" if total and n["pass"] == total else "Không đạt" if n["fail"]
                            else "Chưa đủ", **verdicts, "open_major": "Đạt" if open_major == 0 else "Không đạt"}}
    groups = {}
    for e in LEVELS[spec["level"]][3]:
        groups[f"Môi trường: {e}"] = [sum(1 for t, _, _ in rows if t.get("env") == e)] + count(
            lambda t, e=e: t.get("env") == e)
    for p in PRIORITIES:
        groups[f"Ưu tiên: {p}"] = [sum(1 for t, _, _ in rows if t.get("priority") == p)] + count(
            lambda t, p=p: t.get("priority") == p)
    for m in MODES:
        groups[f"Cách chạy: {m}"] = [sum(1 for t, _, _ in rows if t.get("mode") == m)] + count(
            lambda t, m=m: t.get("mode") == m)
    return summary, results, trace, defects, groups


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("--level", required=True, choices=list(LEVELS))
    ap.add_argument("--junit")
    ap.add_argument("--log")
    ap.add_argument("--coverage")
    ap.add_argument("--commit", default="")
    ap.add_argument("--ref", default="")
    ap.add_argument("--run", default="", help="URL hoặc mã lần chạy CI")
    ap.add_argument("--run-label", default="", help="nhãn ngắn của lần chạy cho cột Lần chạy, ví dụ #2210")
    ap.add_argument("--date", default="")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--runner", default="CI/CD")
    ap.add_argument("--env", action="append", default=[], help="<loại>|<thành phần>|<phiên bản>[|ghi chú]")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args(argv)
    spec_doc, _report_doc = DOC_NAMES[a.level]
    probs = Problems()
    spec_path, parts = find_spec(Path(a.repo), spec_doc, probs)
    if not spec_path:
        print(f"ERROR DOC-MISSING docs/ không có file *_{spec_doc}_Vx.y.xlsx")
        return 1
    spec = load_one(spec_path, a.level, probs, parts or None)
    if probs:
        for code, where, msg in probs:
            print(f"ERROR {code} {where}: {msg}")
        return 1
    got = {}
    if a.junit:
        got.update(from_junit(Path(a.junit)))
    if a.log:
        got.update(from_log(Path(a.log)))
    cov = coverage_rows(Path(a.coverage)) if a.coverage else ([], None, None)
    summary, results, trace, defects, groups = build(spec, got, cov, a)
    run_env = [(x.split("|") + [None] * 4)[:3] + [(x.split("|") + [None] * 4)[3] or "Lần chạy CI"] for x in a.env]
    out = to_report(spec_path, Path(a.out), a.level, summary, results, cov[0], trace, defects, run_env, groups)
    print(f"{out}: {summary['conclusion']}, {summary['passed']}/{summary['total']} đạt, lỗi {summary['failed']}, "
          f"chưa chạy {summary['not_run']}" + (f", coverage dòng {cov[1]} %" if cov[1] is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
