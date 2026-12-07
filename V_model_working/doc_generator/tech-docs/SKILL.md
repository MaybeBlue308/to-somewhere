---
name: tech-docs
description: Write, revise, regenerate or migrate controlled engineering documents — V-model URS/SRS/SAD/DDS/ICD, unit/integration/system test specs and reports (UTS/ITS/STS/STR), integration/programming/user guides, release notes — as professional .docx + .pdf that all share one format, one naming scheme (REPO-NAMING-STD) and one terminology policy. Use this skill whenever the user asks for any technical document, spec, design doc, test plan/report, guide or "tài liệu"/"doc"/"đặc tả"/"thiết kế"/"báo cáo" in an engineering project, asks to update or re-export existing docs, or complains that docs look inconsistent, unprofessional, use awkward Vietnamese translations of English terms, or draw diagrams as text — even if they never name this skill. Do not hand-build Word files for these; the engine here is what keeps every document identical in layout.
---

# tech-docs

Every document produced through this skill looks the same because the **layout is decided by code,
not by whoever writes the content**. You write content as YAML plus diagram sources; the engine adds
the cover, document-control page, numbering, captions, header/footer, glossary and references, names
the file, and renders the PDF. If you hand-craft a .docx instead (python-docx, docx-js, pandoc), the
result drifts from the house format — which is exactly the problem this skill exists to remove.

CLI (all commands accept `--config path/to/docs.config.yaml`; default: search upward from cwd):

```bash
TD="python3 ~/.claude/skills/tech-docs/scripts/techdocs.py"
# Inside a repo that vendored the engine, use it instead so teammates get byte-identical output:
TD="python3 tools/techdocs/scripts/techdocs.py"
$TD doctor            # engine version + LibreOffice / PlantUML / Graphviz / pdftoppm found?
```

When a project README lists document identifiers such as `SW_User_Requirement`, configure
`readme_documents` in its `docs.config.yaml`, then run `$TD from-readme path/to/README.md`.
This creates missing YAML skeletons and builds DOCX/PDF; it preserves existing YAML. A README
inventory supplies document selection only. Technical statements and test cases must be written
in YAML from verified sources. `--no-build` creates only the missing YAML files. An entry marked
`skip` in the README is not generated.

## The rules, and why they exist

1. **Edit the YAML, never the generated .docx/.pdf.** Outputs are rebuilt from sources; hand edits
   are lost and break traceability. `check` reports a .docx whose hash no longer matches its build.
2. **English technical terms, Vietnamese prose.** Engineers read "flush", "invalidate", "doorbell",
   "warm restart", "golden"; translations like "xả", "vô hiệu", "chuông", "khởi động lại ấm",
   "mẫu vàng" read as amateur and do not map to code or datasheets. The lint carries an avoid-list
   (references/glossary_base.yaml) and blocks the build on the clear-cut ones. When a document needs
   a new term, add it to the project glossary with a Vietnamese definition — the glossary section of
   each document is generated from the terms it actually uses.
2b. **No arrow symbols in text, no symbols in titles.** Write "A đến B", "từ BOOT sang READY",
   "đọc slot, rồi ghi consumer index" — not "A → B" or "A -> B". Headings and table/figure captions are
   plain words ("Phân bổ SR đến SD", not "Phân bổ SR → SD"; "và" instead of "/"). Code in `backticks`
   is exempt. Lint codes TEXT-ARROW, TITLE-SYMBOL, FIG-ARROW (arrow characters inside diagram labels).
2c. **Cite documents, never the conversation.** A reviewed document does not quote chat
   («…»), does not give "<person>, <date>" as a source and does not carry "chờ … xác nhận" notes; open
   questions go to the review. Requirements have no "Lý do"/"Nguồn" rows: ground them in referenced
   standards, datasheets and comparable products listed in the references table and cite them with
   `[[ref:ID]]`. Lint codes CHAT-SOURCE (error) and REQ-FIELD (warning).
2d. **Natural Vietnamese, never word-by-word translation.** Write as a Vietnamese engineer explains
   to a colleague: one idea per sentence, subject first, plain verbs. Calques read as machine output and
   hide the meaning — "xen kẽ hỏi vòng chặt/thưa" (tight/loose polling) means "luân phiên polling liên tục
   và polling có nghỉ giữa các lần đọc"; "chờ có trần" (bounded wait) is "chờ có timeout"; "ca lỗi" is
   "trường hợp lỗi"; "hai hart đỗ trong boot ROM" (parked) is "đang chờ trong boot ROM"; "dải vắt qua hai
   cửa sổ" (straddle) is "trải qua hai cửa sổ"; "tiêm lỗi" (inject) is "cố ý gây lỗi". Split long lists
   joined by semicolons into sentences or numbered items. Re-read every requirement aloud: if a reader
   needs the English original to understand it, rewrite it. Lint code CALQUE (phrase list in
   references/style_avoid.yaml; add every new calque found in a review there).
2e. **Requirements are a generic design.** A UR or SR never names a specific model (YOLOv8), board
   (VCU118, ZCU102), CPU core, bitstream file or kernel branch. Write "model tham chiếu", "board mục tiêu",
   "CPU host", "nền tảng mục tiêu", and define them once: the URS scope paragraph and, in the SRS, the
   measurement definitions. A later port or another test model then changes that definition only.
   Platform facts (board, SoC, addresses, clocks, IRQ numbers, bitstream, kernel branch, measured
   baselines) are design data: keep them in the SAD (a target-platform table), never as a table in the
   URS or SRS, which only point to it. The glossary follows the same rule (no addresses or file names in
   definitions). Requirements describe the product (for an SoC: the chip after tape-out); an FPGA
   prototype is only the platform the tests run on. What the prototype lacks (a reset line, coherence…)
   and the workaround used while testing go to the SAD, and acceptance criteria may name the workaround;
   the statement keeps the product behaviour. Do not add current-state or vendor-comparison sections to
   a URS: cite vendors inline with `[[ref:ID]]`.
3. **Diagrams are figures, never text-art.** Box-drawing characters in a code block break as soon as
   a font or a diacritic changes, cannot be captioned or listed, and look unfinished. Draw with
   PlantUML (sequence, state, component, deployment, activity) or Graphviz; the engine renders them at
   one DPI with one style so text in every figure has the same size. Read
   references/diagram_style.md before drawing. Design documents (SAD, SRS context, ICD) must have
   figures in specific sections — the lint enforces it.
4. **Names and versions follow REPO-NAMING-STD** (references/naming.md):
   `MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y`. `Vx.0` = approved baseline
   (needs approver names and dates); `Vx.y` with y > 0 = revision not yet approved; `V0.y` = draft
   before the first approval. An approved file is never overwritten — revise as `Vx.1`. Never use
   final/latest/new in names. Ask the user for the product code and stage if the config lacks them;
   do not invent a product code, it must be an approved one.
5. **Identifiers in prose are real names from the code**, quoted with backticks (`npu_submit()`,
   `job_end`, `fw/npu/exec/exec.c`). Never coin pseudo-identifiers in Vietnamese (`hết_job`). With
   `code_roots` set, the lint warns about quoted names that do not exist.
6. **The house style is the company's** (VSI QĐ 408/QĐ-VSI-TH, 08/08/2026, and the brand-font directive
   Chỉ thị 7507/CT-CNVTQĐ: A4, Times New Roman 14 pt black for internal technical documents, Roboto in
   diagrams and, with `font: Roboto`, in customer-facing deliverables;
   margins 20/20/30/15 mm, page number centred at the top, appendices "Phụ lục I"…). It is built into
   the template — see references/company_style.md for what is applied and what is left to Voffice.
   The company identity (parent organisation, issuing unit, "LƯU HÀNH NỘI BỘ", ownership notice, no
   "./.") lives in `assets/company.yaml`; `init` copies it into each project's docs.config.yaml.
7. **Look at the rendered pages before saying a document is done.** Schema-valid is not the same as
   readable. `build` writes contact sheets (8 pages per image); open them and run the checklist below.
   If LibreOffice is unavailable, say plainly that layout was not visually checked.

## Workflow

1. **Config.** Find `docs.config.yaml`; if none, create one:
   `$TD init --product SOVRA --stage EVT --subsystem NPU --project-name "..." --docs docs`.
   Fill `ids.pattern` (traceable IDs), `code_roots`, `approvers`, project `glossary` file.
2. **New document.** `$TD types SAD` shows the required section roles; `$TD new SAD --name
   FW-Architecture --title "..."` writes a skeleton with every required section, `todo` placeholders
   and starter diagrams for sections that need one.
3. **Write content** in the YAML (full schema: references/yaml_schema.md). Lead each section with
   what the reader must know; put tables and items after one or two sentences of context. Use
   `[[fig:id]]`, `[[tab:id]]`, `[[sec:id]]`, `[[ref:id]]` for cross-references — numbers are resolved
   at build time, so never type "Hình 3" by hand.
4. **Lint** `$TD lint [file.yaml]` — fix every error; fix warnings unless there is a reason (then add
   `lint_allow` with a YAML comment saying why).
5. **Build** `$TD build [file.yaml]` — lint again, render diagrams, write `.docx`, export `.pdf`
   (TOC and lists filled), write previews under `build/techdocs/preview/<stem>/sheet-NN.png`.
6. **Review the previews** with the checklist: scan `sheet-NN.png` (8 pages each) for layout, then
   open `page-NN.png` (110 DPI) for every page with a figure, a dense table or code to check that
   the text is legible. Fix sources, rebuild.
7. **`$TD check`** before reporting: every document must be OK (not STALE / MISSING / MODIFIED).
8. **Report** the output paths and version; say what changed and whether the version needs approval.

### Revising a document
Bump the version (`V1.0` → `V1.1`, status `Draft` or `In review`), append a `history` entry (newest
last) with author and a one-line change summary, then build. The old `V1.0` files stay untouched.
When the owner approves, set `V2.0`, `status: Approved`, and fill `approvals.*.name/date`.

### Writing tips that avoid rework
- Sections are a flat list; subsections are siblings with `level: 2/3`, not blocks inside `body`.
- A requirement with several points writes them as lines `a)`, `b)`… in `text`; downstream items cite one
  point as `NPU_UR_0003.b` so coverage is checked point by point (references/yaml_schema.md §4).
- Code blocks: ≤ 72 characters per line (Courier 10.5 pt on 16.5 cm); the lint warns when longer.
- State/message names, registers and macros go in backticks (`READY`, `CTRL.GO`, `NPU_E_TIMEOUT`);
  project words in capitals that are not terms go to `acronym_ok` in docs.config.yaml.
- Tables with 5+ columns: shorten headers or merge columns before shrinking `font_size` below 10.

### Visual review checklist
- Cover: title, document type, identification table complete (number, version, status, stage…).
- Document control: approvals table, history ends with the current version.
- PDF: TOC, list of figures, list of tables populated with page numbers.
- Body: headings numbered; no heading stranded at the bottom of a page; no leftover `todo`.
- Figures: legible, text about body size, not cropped; caption under each, numbered.
- Tables: caption above, header row repeated across pages, no column squeezed to one word per line
  (set `widths` when auto widths are poor), long tables split by topic rather than one giant table.

## Migrating existing documents
Typical when a project has older Word/YAML docs (e.g. a `gen_docs.py`-style flat YAML):
- Keep every traceable ID and link unchanged; items stay under `sections[].items`, so project
  trace tools keep working.
- Add meta (`doc_type`, `doc_name`, `version` as `Vx.y`, `status`, `approvals`, `history` with
  author), section `role`s, captions for every table, `glossary`/`references` sections.
- Strip hand-typed heading numbers ("4.1 …") — numbering is automatic.
- Replace every text-art code block by a PlantUML/Graphviz figure that shows the same thing.
- Run lint and replace avoided translations by the English term (read the sentence; do not blind
  search-and-replace — e.g. "hàng đợi" may mean ring or queue).
- If the repo has its own doc generator, switch its build target to the vendored engine
  (`$TD vendor tools/techdocs`) instead of maintaining two formats.

## References
- `references/yaml_schema.md` — every meta key and block type, with a complete example. Read before
  writing or migrating YAML.
- `references/diagram_style.md` — which diagram for which question, drawing conventions, examples.
- `references/naming.md` — naming/versioning rules and the catalogue of `doc_name` values.
- `references/company_style.md` — company presentation rules (VSI QĐ 408, Chỉ thị 7507) and how they map to the engine.
- `references/glossary_base.yaml` — base terms and avoid-lists (project file extends/overrides).
- `$TD types [TYPE]` — document types and required section roles (single source: doctypes.py).
