"""Lint: every rule the format, naming and terminology policy depends on. Errors block the build.

Suppress a finding for one document with `lint_allow: ["CODE", "CODE:detail"]` in its meta, and
say why in a YAML comment next to it.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

from . import config as C
from . import diagrams as D
from . import glossary as G
from . import model as M
from .doctypes import DOC_TYPES

BOX_CHARS = re.compile(r"[─-╿▲-◄▶◀►]")
ASCII_ART = re.compile(r"(\+-{2,}|-{2,}\+|\|\s{2,}\S.*\|\s*$|-{2,}>|<-{2,}|={2,}>|^\s*[|v^]\s*$)")
ACRONYM_RE = re.compile(r"(?<![\w-])[A-Z][A-Z0-9]{1,7}(?![\w]|-\w)")
IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\(\))?$")
PATH_RE = re.compile(r"^[\w./-]+\.(c|h|S|s|py|sh|tcl|ld|yaml|yml|md|json|mk)$|^[\w.-]+/[\w./-]*$")
NON_ASCII_IDENT = re.compile(r"^[^\s`]*[^\x00-\x7F][^\s`]*_[^\s`]*$|^[^\s`]*_[^\s`]*[^\x00-\x7F][^\s`]*$")
CODE_FILE_EXT = {".c", ".h", ".S", ".s", ".py", ".sh", ".tcl", ".ld", ".mk", ".cpp", ".hpp", ".sv", ".v"}
# Arrows are symbols, not Vietnamese prose; headings/captions are plain words (owner's rule 2026-10-11).
TEXT_ARROW_RE = re.compile(r"→|←|↔|⇒|⇐|⟶|⟵|->|=>|<-")
TITLE_SYMBOL_RE = re.compile(r"[→←↔⇒⇐⟶<>=+*/\\|&#~^%@$≤≥×±≈≠∞]|->")
FIG_LABEL_ARROW_RE = re.compile(r"[→←↔⇒⇐⟶⟵]")
# A document cites documents, not conversations: "<person>, <date>: «…»" sources and "chờ <person> xác nhận"
# notes are what a chat log looks like, not a reviewed deliverable (owner's rule 2026-10-13).
def _load_calques():
    """Word-by-word translations to avoid (references/style_avoid.yaml): [(compiled regex, phrase, use, level)]."""
    import yaml
    out = []
    for e in yaml.safe_load((C.REFERENCES / "style_avoid.yaml").read_text(encoding="utf-8")) or []:
        for ph in e.get("avoid") or []:
            out.append((re.compile(rf"(?<![\w]){re.escape(ph)}(?![\w])", re.I), ph, e.get("use", ""), e.get("level", "error")))
    return out


CALQUES = _load_calques()
CHAT_SOURCE_RE = re.compile(r"\b(?:chủ dự án|người dùng|khách hàng|owner|user)\b[^.;\n]{0,50}?\b20\d\d-\d\d-\d\d\b"
                            r"|\b(?:chờ|đợi)\s+(?:chủ dự án|người dùng|khách hàng|owner)\b", re.I)
ACRONYM_OK = {"OK", "ID", "IDS", "VS", "TODO", "NA", "TBD", "KB", "MB", "GB", "TB", "MHZ", "GHZ"}


@dataclass
class Finding:
    severity: str          # "error" | "warning"
    code: str
    where: str
    msg: str
    detail: str = ""

    def __str__(self):
        return f"{self.severity.upper():7} {self.code:14} {self.where}: {self.msg}"


class Linter:
    def __init__(self, cfg: C.Config, all_docs: list[M.Doc], terms: dict):
        self.cfg = cfg
        self.docs = all_docs
        self.terms = terms
        self._symbols = None
        self.items = {it.get("id"): it for d in all_docs for it in M.iter_items(d) if it.get("id")}
        self.all_ids = set(self.items)

    # ------------------------------------------------------------ helpers
    def symbols(self) -> set[str]:
        if self._symbols is None:
            self._symbols = set()
            for root in self.cfg.data.get("code_roots") or []:
                for p in (self.cfg.root / root).rglob("*"):
                    if p.is_file() and (p.suffix in CODE_FILE_EXT or p.name == "Makefile"):
                        try:
                            txt = p.read_text(errors="ignore")
                            self._symbols |= set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", txt))
                            self._symbols |= set(re.findall(r"-D([A-Za-z_][A-Za-z0-9_]*)", txt))   # -DNAME
                        except OSError:
                            pass
        return self._symbols

    def path_exists(self, rel: str) -> bool:
        bases = [self.cfg.root]
        for r in self.cfg.data.get("code_roots") or []:
            cr = (self.cfg.root / r).resolve()
            bases += [cr, cr.parent]
        return any((b / rel).exists() for b in bases)

    # ------------------------------------------------------------ rules
    def lint(self, doc: M.Doc) -> list[Finding]:
        out: list[Finding] = []
        add = lambda sev, code, where, msg, detail="": out.append(Finding(sev, code, where, msg, detail))
        meta, name = doc.meta, doc.path.name
        status = meta.get("status")

        # meta + naming + version/status consistency (REPO-NAMING-STD §2, §31.9-10)
        if doc.doc_type not in DOC_TYPES:
            add("error", "META-TYPE", name, f"doc_type {doc.doc_type!r} unknown; one of {', '.join(DOC_TYPES)}")
        for key in ("title", "doc_name", "version", "status", "date"):
            if not meta.get(key):
                add("error", "META-MISSING", name, f"`{key}` is required")
        for code, msg in C.check_naming(self.cfg, meta):
            add("error", code, name, msg)
        if status and status not in C.STATUSES:
            add("error", "META-STATUS", name, f"status {status!r} must be one of {C.STATUSES}")
        vp = C.version_parts(meta.get("version", ""))
        if vp and status:
            major, minor = vp
            if minor == 0 and major >= 1 and status != "Approved":
                add("error", "VER-STATUS", name, f"{meta['version']} means an approved baseline; status is {status!r}. "
                    "Use Vx.y (y>0) until it is approved")
            if (minor > 0 or major == 0) and status == "Approved":
                add("error", "VER-STATUS", name, f"{meta['version']} is an unapproved revision but status is Approved; "
                    f"approving it creates baseline V{major + 1}.0")
        if status == "Approved":
            appr = meta.get("approvals") or {}
            for role in ("prepared", "reviewed", "approved"):
                r = appr.get(role) or {}
                if not (r.get("name") and r.get("date")):
                    add("error", "APPROVAL", name, f"status Approved needs approvals.{role}.name and .date")
        hist = meta.get("history") or []
        if not hist:
            add("error", "HISTORY", name, "history must list at least the current version")
        elif str(hist[-1].get("version")) != str(meta.get("version")):
            add("error", "HISTORY", name, f"last history entry is {hist[-1].get('version')}, document is {meta.get('version')} "
                "(newest entry goes last)")
        for h in hist:
            if not C.version_parts(h.get("version", "")):
                add("error", "HISTORY", name, f"history version {h.get('version')!r} is not Vx.y")
            if not str(h.get("author") or "").strip():
                add("error", "HISTORY", name, f"history {h.get('version')} has no author; a re-issued document "
                    "names the previous authors (QĐ 408/QĐ-VSI-TH, Điều 16.3)", str(h.get("version")))
        try:
            dt.date.fromisoformat(str(meta.get("date")))
        except ValueError:
            add("error", "META-DATE", name, "date must be YYYY-MM-DD")

        # structure: required roles, figures per role, heading hygiene
        spec = DOC_TYPES.get(doc.doc_type, DOC_TYPES["GENERIC"])
        roles = {s.role for s in doc.num.sections if s.role}
        for r in spec["roles"]:
            if r == "references" and not meta.get("references"):
                continue
            if r not in roles:
                add("error", "ROLE-MISSING", name, f"no section with role `{r}` (run `techdocs.py types {doc.doc_type}`)")
        for r in spec["figures"]:
            has_fig = any(s.role == r and any(isinstance(b, dict) and "figure" in b for b in s.raw.get("body") or [])
                          for s in doc.num.sections)
            if r in roles and not has_fig:
                add("error", "FIG-REQUIRED", name, f"role `{r}` must contain at least one figure (diagram), not text")
        prev = 0
        for s in doc.num.sections:
            w = f"§{s.number}"
            for sym in set(TITLE_SYMBOL_RE.findall(self._title_text(s.heading))):
                add("error", "TITLE-SYMBOL", w, f"heading {s.heading!r} contains “{sym}”; headings are plain words "
                    "(“và”, “đến”…)", sym)
            if M.HEADING_NUM_RE.match(s.heading):
                add("error", "HEAD-NUM", w, f"heading {s.heading!r} carries its own number; numbering is automatic")
            if s.level > prev + 1:
                add("error", "HEAD-LEVEL", w, f"level jumps from {prev} to {s.level}")
            prev = s.level
            for b in s.raw.get("body") or []:
                if isinstance(b, dict) and "heading" in b:
                    add("error", "BLOCK", w, f"subsection {b.get('heading')!r} is nested in `body`; sections are a "
                        "flat list — make it a sibling entry of `sections:` with `level: {}`".format(s.level + 1))
                    continue
                if not isinstance(b, dict) or len([k for k in b if k in M.BLOCK_KEYS]) != 1:
                    add("error", "BLOCK", w, f"block must have exactly one of {', '.join(M.BLOCK_KEYS)}: {str(b)[:60]}")
                    continue
                self._block(doc, s, b, add)

        # items: ID format, duplicates, links
        id_re = self.cfg.id_re
        seen = set()
        linkers = [o.get(lf) for o in self.items.values() for lf in self.cfg["link_fields"]]
        for it in M.iter_items(doc):
            iid = str(it.get("id", ""))
            for sym in set(TITLE_SYMBOL_RE.findall(self._title_text(it.get("title", "")))):
                add("error", "TITLE-SYMBOL", iid, f"item title {it.get('title')!r} contains “{sym}”; titles are "
                    "plain words (“và”, “đến”…)", sym)
            if any(k in it for k in ("rationale", "source")):
                add("warning", "REQ-FIELD", iid, "requirement has rationale/source rows: drop them and ground the "
                    "requirement in referenced standards and documents ([[ref:…]]) instead")
            if id_re and not id_re.fullmatch(iid):
                add("error", "ID-FORMAT", iid or "?", f"item id does not match {self.cfg['ids']['pattern']}")
            if iid in seen:
                add("error", "ID-DUP", iid, "duplicate item id")
            seen.add(iid)
            for lf in self.cfg["link_fields"]:
                for tgt in it.get(lf) or []:
                    base, pt = M.split_ref(tgt)
                    if base not in self.all_ids:
                        add("error", "LINK", iid, f"{lf} → {tgt} does not exist")
                    elif pt and pt not in M.points(self.items[base]):
                        add("error", "LINK", iid, f"{lf} → {tgt}: {base} has no point {pt})")
            # Points "a)", "b)"… are what downstream items cite, so they run without gaps.
            pts = M.points(it)
            if pts and pts != [chr(ord("a") + i) for i in range(len(pts))]:
                add("error", "POINT-SEQ", iid, f"points must run a), b), c)… without gaps or repeats; found "
                    f"{', '.join(p + ')' for p in pts)}")
            # Once something links to an item with points, every point needs a link (a plain link covers all).
            if pts and any(M.split_ref(t)[0] == iid for ts in linkers for t in ts or []):
                missing = [p for p in pts if p not in M.covered_points(iid, it, linkers)]
                if missing:
                    add("warning", "POINT-COVER", iid, f"no item links to point(s) {', '.join(p + ')' for p in missing)}",
                        ",".join(missing))

        # prose: terminology, pseudo-identifiers, acronyms, cross-references, symbols
        names = [t.term for t in self.terms.values()] + [a for t in self.terms.values() for a in t.aliases]
        names += [str(t.get("term")) for t in meta.get("terms") or []]
        known_acr = set(names) | {w for n in names for w in re.split(r"[\s/]+", n) if w.isupper()}
        known_acr |= {str(a) for a in self.cfg.data.get("acronym_ok") or []}
        ref_ids = {str(r.get("id")) for r in meta.get("references") or []}
        for where, text in M.corpus(doc):
            for m in CHAT_SOURCE_RE.finditer(G.prose(text)):
                add("error", "CHAT-SOURCE", where, f"“{m.group(0)[:50]}” is a conversation note (a person as the source, "
                    "or waiting on a person): cite a document ([[ref:…]]) or state the fact; open questions go to "
                    "the review, not into the text", m.group(0)[:50])
            seen_calque = set()
            for rx, ph, use, level in CALQUES:
                if rx.search(G.prose(text)) and not any(ph != o and ph.lower() in o.lower() for o in seen_calque):
                    seen_calque.add(ph)
                    add(level, "CALQUE", where, f"“{ph}” is a word-by-word translation; write {use}", ph)
            for arrow in set(TEXT_ARROW_RE.findall(G.prose(text))):
                add("error", "TEXT-ARROW", where, f"arrow symbol “{arrow}” in text: write it in words "
                    "(“đến”, “sang”, “rồi”…); code stays in `backticks`", arrow)
            for t, phrase, level in G.avoid_hits(self.terms, text):
                add(level, "TERM-AVOID", where, f"“{phrase}” → use the English term “{t.term}”", phrase)
            for span in re.findall(r"`([^`]+)`", text):
                if NON_ASCII_IDENT.match(span):
                    add("error", "TERM-PSEUDO", where, f"`{span}` looks like an identifier but is not ASCII; "
                        "quote the real name from the code", span)
                elif self.cfg.data.get("code_roots"):
                    base = span[:-2] if span.endswith("()") else span
                    if IDENT_RE.match(span) and ("_" in base or span.endswith("()")) and base not in self.symbols():
                        add("warning", "SYMBOL", where, f"`{span}` not found under code_roots", span)
                    elif PATH_RE.match(span) and "/" in span and not self.path_exists(span):
                        add("warning", "SYMBOL", where, f"path `{span}` does not exist", span)
            for kind, rid in M.REF_RE.findall(text):
                target = {"fig": doc.num.figures, "tab": doc.num.tables, "sec": doc.num.sec_ids}.get(kind)
                if (kind == "ref" and rid not in ref_ids) or (target is not None and rid not in target):
                    add("error", "XREF", where, f"[[{kind}:{rid}]] has no target", rid)
            for acr in set(ACRONYM_RE.findall(G.prose(M.REF_RE.sub("", text)))):
                if acr not in known_acr and acr not in ACRONYM_OK and not (id_re and id_re.search(acr)) \
                        and not re.fullmatch(r"[A-Z]+[0-9]+", acr) and acr not in ref_ids:
                    add("warning", "ACRONYM", where, f"{acr} is not in the glossary (add it, or quote it as `code`)", acr)
        for t in meta.get("terms") or []:
            if not t.get("definition"):
                add("error", "TERM-DEF", name, f"terms: {t.get('term')} has no definition")
        lang = self.cfg["language"]
        for t in G.used_terms(self.terms, [x for _, x in M.corpus(doc)]):
            d = str(t.definition.get(lang) or t.definition.get("en") or "").strip()
            if TEXT_ARROW_RE.search(G.prose(d)):
                add("error", "TEXT-ARROW", name, f"glossary definition of {t.term!r} uses an arrow symbol; "
                    "write it in words in the glossary file", f"glossary:{t.term}")
            if not d or d.endswith(("...", "…")) or "..." in d:
                add("error", "TERM-DEF", name, f"glossary term {t.term!r} is used but its definition is empty or a "
                    "placeholder — complete it in the glossary file", t.term)

        allow = {str(a) for a in meta.get("lint_allow") or []}
        used_allow = {a for a in allow for f in out if a in (f.code, f"{f.code}:{f.detail}")}
        out = [f for f in out if f.code not in allow and f"{f.code}:{f.detail}" not in allow]
        for a in sorted(allow - used_allow):
            out.append(Finding("warning", "LINT-ALLOW", name, f"lint_allow {a!r} matches nothing; remove it", a))
        # Repeated findings about the same word collapse into one line with a count and the first
        # place, so a long document's report stays readable.
        groups: dict = {}
        for f in out:
            key = (f.code, f.detail) if f.detail else (f.code, f.where, f.msg)
            if key in groups:
                groups[key][1] += 1
            else:
                groups[key] = [f, 1]
        result = []
        for f, n in groups.values():
            if n > 1:
                f = Finding(f.severity, f.code, f.where, f"{f.msg}  [×{n}, first here]", f.detail)
            result.append(f)
        return result

    @staticmethod
    def _title_text(t: str) -> str:
        """Title text without `code spans` and [[refs]] (identifiers and paths are not prose symbols)."""
        return M.REF_RE.sub(" ", G.prose(str(t)))

    def _block(self, doc: M.Doc, s: M.Section, b: dict, add) -> None:
        w = f"§{s.number}"
        status = doc.meta.get("status")
        for k in ("table", "figure", "allocation"):
            cap = (b.get(k) or {}).get("caption") if isinstance(b.get(k), dict) else None
            for sym in set(TITLE_SYMBOL_RE.findall(self._title_text(cap or ""))):
                add("error", "TITLE-SYMBOL", w, f"caption {cap!r} contains “{sym}”; captions are plain words", sym)
        if "code" in b:
            c = b["code"]
            text = c.get("text", "") if isinstance(c, dict) else str(c)
            art = sum(1 for ln in text.split("\n") if BOX_CHARS.search(ln) or ASCII_ART.search(ln))
            if art >= 2:
                add("error", "ASCII-ART", w, "code block is a text-art diagram; draw it as a figure "
                    "(PlantUML/Graphviz) and reference it")
            long = [ln for ln in text.split("\n") if len(ln.expandtabs(4)) > 72]
            if long:
                add("warning", "CODE-WIDTH", w, f"{len(long)} code line(s) over 72 characters wrap on the page; "
                    f"break them: {long[0][:40]!r}…")
        if "figure" in b:
            f = b["figure"] or {}
            if not f.get("caption"):
                add("error", "CAPTION", w, f"figure {f.get('src')} has no caption")
            src = f.get("src")
            if not src:
                add("error", "FIG-SRC", w, "figure needs `src`")
            else:
                p = D.resolve(self.cfg, doc.path, src)
                if not p.is_file():
                    add("error", "FIG-SRC", w, f"figure source {src} not found")
                elif p.suffix.lower() not in D.SUPPORTED:
                    add("error", "FIG-SRC", w, f"{src}: unsupported type (use {', '.join(D.SUPPORTED)})")
                elif p.suffix.lower() in D.PLANTUML_EXT + D.DOT_EXT:
                    for n, ln in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                        label = ln.split(":", 1)[1] if ":" in ln else ""
                        if FIG_LABEL_ARROW_RE.search(ln) or "->" in label or "=>" in label:
                            add("error", "FIG-ARROW", w, f"{src}:{n}: arrow symbol inside diagram text; "
                                "write it in words", f"{src}:{n}")
        if "table" in b:
            t = b["table"] or {}
            if not t.get("caption"):
                add("error", "CAPTION", w, f"table {t.get('cols', [])[:3]} has no caption")
            ncol = len(t.get("cols") or [])
            for r in t.get("rows") or []:
                if len(r) != ncol:
                    add("error", "TABLE", w, f"row has {len(r)} cells, header has {ncol}: {str(r)[:50]}")
            if t.get("widths") and len(t["widths"]) != ncol:
                add("error", "TABLE", w, "widths count differs from column count")
        if "allocation" in b and not (b["allocation"] or {}).get("caption"):
            add("error", "CAPTION", w, "allocation table has no caption")
        if "todo" in b:
            add("error" if status == "Approved" else "warning", "TODO", w, f"open placeholder: {str(b['todo'])[:60]}")
        for key in ("p", "note", "warning"):
            if key in b and BOX_CHARS.search(str(b[key])):
                add("error", "ASCII-ART", w, "box-drawing characters in prose; use a figure")
