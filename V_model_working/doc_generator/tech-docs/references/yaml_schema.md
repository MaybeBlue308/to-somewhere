# YAML source schema

One YAML file = one document. Sources are engineering files: stable lower_snake_case names, no
version in the file name (`sad_fw_architecture.yaml`), versioned by Git.

## Contents
1. Meta keys
2. Sections and roles
3. Blocks
4. Traceable items
5. Inline markup and cross-references
6. Complete example

## 1. Meta keys

| Key | Required | Meaning |
|---|---|---|
| `doc_type` | yes | URS, SRS, SAD, DDS, ICD, UTS, ITS, STS, UTR, ITR, STR, GUIDE, RN, PLAN, REPORT, GENERIC |
| `doc_name` | yes | TenHoSo for the file name: ASCII words joined by `-`, ≤ 45 chars (`FW-Architecture`) |
| `title` | yes | Human title on the cover and header |
| `subtitle` | no | Appended to the document-type line on the cover |
| `type_name` | no | Replaces the document-type line (e.g. "Integration Guide" for a GUIDE) |
| `references_widths` | no | Column widths (cm) for the auto references table |
| `version` | yes | `Vx.y` (see naming.md) |
| `status` | yes | `Draft`, `In review`, `Approved` (Approved only with `Vx.0`, x ≥ 1) |
| `date` | yes | `YYYY-MM-DD` of this version |
| `product_code`, `stage`, `subsystem`, `ip_core` | no | Override the project values for this document |
| `classification` | no | Override project classification (footer, cover) |
| `company_code` | no | Company document code (e.g. `HD.VSI.ZZ.XX`, QĐ 408/QĐ-VSI-TH Điều 9.3), shown as "Mã hiệu" on the cover |
| `approvals` | yes for Approved | `{prepared: {name, date}, reviewed: {...}, approved: {...}}` |
| `distribution` | no | `[{recipient, purpose}]` |
| `history` | yes | `[{version, date, author, change}]`, oldest first, last = current version |
| `references` | if cited | `[{id, title, version, note}]`; cite with `[[ref:id]]` |
| `terms` | no | Document-only glossary entries `[{term, definition}]` |
| `lint_allow` | no | `["CODE", "CODE:detail"]` — explain each with a YAML comment |
| `doc_id` | no | Legacy ID kept for project tools; not used by the engine |

## 2. Sections and roles

`sections` is a **flat list**: a subsection is the next entry with a higher `level`, never a
`heading` nested inside `body`.

```yaml
sections:
  - heading: Tổng quan kiến trúc     # no hand-typed number; numbering is automatic
    level: 1                          # 1..4, default 1, no jumps (1 → 3 is an error)
    id: overview                      # optional target for [[sec:overview]]
    role: overview                    # see `techdocs.py types SAD`; inherited by deeper levels
    appendix: true                    # level 1 only: "Phụ lục I" on a new page; sub-sections I.1, I.2
    items: [...]                      # traceable records (section 4)
    body: [...]                       # blocks (section 3)
```

Items render before the body unless the body contains `- items: here` at the place they belong.
Appendices go last; every section after the first `appendix: true` level-1 section up to the next
non-appendix level-1 section belongs to that appendix.

## 3. Blocks

```yaml
- p: "Paragraph with **bold**, `code_name()` and a reference to [[fig:job-seq]]."
- list: ["bullet one", "bullet two"]
- steps: ["first do this", "then that"]            # numbered procedure
- note: "Shaded note."
- warning: "Shaded warning (orange)."
- code: {lang: c, text: "int x = 0;\n"}             # real code/commands only — never diagrams
- table:
    id: memmap                                      # for [[tab:memmap]]
    caption: "NPU memory map"                       # required
    cols: [Region, NPU address, Size]
    rows:
      - [FW image, "`0x8000_0000`", 1 MiB]
    widths: [5, 6, 5.5]                             # cm, optional (auto otherwise); sum ≤ 16.5
    font_size: 9                                    # optional
- figure:
    id: job-seq
    src: sad_job_sequence.puml                      # .puml/.plantuml, .dot/.gv, .png/.jpg
    caption: "Job submission sequence"              # required
    width: 15                                       # cm, optional; default natural size
- allocation: {of: SR, by: SD, field: satisfies, caption: "SR → SD allocation", all: false}
- glossary: auto                                    # table of glossary terms used in this document
- references: auto                                  # table from meta.references
- todo: "What is still missing"                     # placeholder; error once status is Approved
- pagebreak: true
```

Figure sources are looked up in `paths.diagrams`, then next to the YAML file, then the project root.

## 4. Traceable items

```yaml
items:
  - id: NPU_SD_0006                 # must match ids.pattern in docs.config.yaml
    title: "FW — Executor hai hart"
    text: "Phát biểu ..."
    satisfies: [NPU_SR_0026, NPU_SR_0028]      # link fields: derives, satisfies, refines, implements, verifies
    verify: [T, A]                  # T Test, A Analysis, I Inspection, D Demonstration
    acceptance: "..."
    steps: ["...", "..."]           # lists render as numbered steps / bullets
```

Rows appear in the order of `item_fields` (engine default or `docs.config.yaml`); empty keys are
skipped. Every link target must exist in some source of the project.

**Detailed design (DDS).** One item per function (trivial accessors may share an item), plus one item
per data structure. Function items use, in this order: `location` (file), `prototype` (C declaration in
backticks), `text` (what it does), `params` (list, one line per parameter: direction, meaning, range),
`returns`, `pre` and `post` (conditions before and after), `context` (who calls it, on which core or
thread, reentrancy), `data` (shared data read or written), `algorithm` (numbered lines in a `|-` block),
`errors`, then `refines` and `implements`, and `notes` (for instance what changed in reused code).

**Points.** A requirement that holds several points writes each one on its own line of `text`,
starting `a)`, `b)`, `c)`… (in a `>-` block, leave a blank line before each point). A link field can
then name one point as `<ID>.<letter>`; a plain `<ID>` stands for the whole item, every point included:

```yaml
  - id: NPU_UR_0003
    text: >-
      Hệ thống phải …, đáp ứng các yêu cầu sau:

      a) Gửi được job …

      b) Gửi job xong, ứng dụng không phải đứng chờ …
  - id: NPU_SR_0012
    derives: [NPU_UR_0003.a, NPU_UR_0003.b]
```

Lint: LINK when the point does not exist, POINT-SEQ when points skip or repeat a letter, POINT-COVER
(warning) when an item is linked but some of its points are not. An `allocation` table shows
`NPU_SR_0012 (a, b)` and the points still unallocated.

## 5. Inline markup and cross-references

`**bold**`, `*italic*` (single stars hugging non-space text), `` `code` `` (monospace, shaded), `[[fig:id]]` → "Hình 3", `[[tab:id]]` → "Bảng 2",
`[[sec:id]]` → "mục 4.2" (or "Phụ lục I" for an appendix), `[[ref:id]]` → "[id]". Unresolved references are lint errors. Keep
register names, file paths and functions in backticks so they are exempt from term and acronym checks.

## 6. Complete example

```yaml
doc_type: SAD
doc_name: FW-Architecture
title: "Generic NPU Firmware — Architecture"
version: V1.1
status: In review
date: 2026-10-10
approvals:
  prepared: {name: "Nguyen Van A", date: 2026-10-10}
  reviewed: {name: "", date: ""}
  approved: {name: "", date: ""}
history:
  - {version: V1.0, date: 2026-10-09, author: "Nguyen Van A", change: "Approved baseline"}
  - {version: V1.1, date: 2026-10-10, author: "Nguyen Van A", change: "Memory map updated from board measurement"}
references:
  - {id: SRS, title: "SOVRA_EVT_NPU_FW-System-Requirements", version: V1.1}
sections:
  - heading: Giới thiệu
    role: introduction
    body:
      - p: "Tài liệu mô tả kiến trúc FW NPU, đáp ứng các yêu cầu trong [[ref:SRS]]."
  - heading: Tổng quan kiến trúc
    role: overview
    body:
      - p: "[[fig:components]] cho thấy các thành phần FW và driver host."
      - figure: {id: components, src: sad_components.puml, caption: "Thành phần FW và host"}
  - heading: Thuật ngữ và viết tắt
    role: glossary
    body: [{glossary: auto}]
  - heading: Tài liệu tham chiếu
    role: references
    body: [{references: auto}]
```
