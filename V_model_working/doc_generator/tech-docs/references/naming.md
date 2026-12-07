# Naming and versioning (REPO-NAMING-STD V1.0, applied)

Source: "QUY ĐỊNH ĐẶT TÊN FILE VÀ THƯ MỤC – SoC/ASIC PROJECT REPOSITORY", Document ID
REPO-NAMING-STD, V1.0 (Controlled Standard). The engine enforces the parts below; the lint codes are
`NAME-*`, `VER-STATUS`, `APPROVAL`, `HISTORY`, and the build refuses to overwrite approved files.

## Controlled document file name

```
MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.(docx|pdf)
```

| Field | Config key | Rule |
|---|---|---|
| MASANPHAM | `project.product_code` | Approved product code, ≤ 8 chars (A-Z, 0-9). Ask the owner; never invent |
| GiaiDoan | `project.stage` | `EVT`, `DVT`, `MP`, `AS` |
| Module-Subsystem | `project.subsystem` (or per doc) | ≤ 10 chars, omit if not applicable |
| IPCore | `project.ip_core` (or per doc) | ≤ 10 chars, omit if not applicable |
| TenHoSo | `doc_name` | Words joined by `-`, no spaces, no Vietnamese accents, ≤ 45 chars |
| Vx.y | `version` | ≤ 4 chars |

The document number printed on the cover and header is the name without `_Vx.y`.

## Versions

| Version | Meaning | Status allowed |
|---|---|---|
| `V0.y` | Draft before the first approval | Draft, In review |
| `V1.0` | First approved baseline | Approved (approver names + dates required) |
| `V1.1`, `V1.2` | Edits after V1.0, not approved | Draft, In review |
| `V2.0` | Second approved baseline | Approved |

Never `final`, `latest`, `new`, `final2`, `approved_final`. Approved files are frozen: the build will
not overwrite `*_V1.0.docx` with different content — create `V1.1`.

## Other rules that apply to documentation work
- Directories: `lower_snake_case`. Sources (YAML, diagrams, scripts) keep stable technical names and
  are versioned by Git, never by `Vx.y` in the file name.
- One owner and one source of truth per artifact: the YAML is the source; .docx/.pdf are outputs.
- Frozen releases need a manifest and SHA-256; `output/.techdocs/manifest.json` records source and
  output hashes per document and feeds `techdocs.py check`.

## `doc_name` catalogue (pick the closest; keep it identical across versions)

| doc_type | doc_name examples |
|---|---|
| URS | `User-Requirements`, `Product-Requirements` |
| SRS | `System-Requirements`, `FW-System-Requirements`, `SoC-Requirements` |
| SAD | `FW-Architecture`, `SW-Architecture`, `Subsystem-Architecture` |
| DDS | `FW-Detailed-Design`, `Host-Driver-Detailed-Design`, `Tool-Detailed-Design` |
| ICD | `HW-FW-ICD`, `Host-NPU-ICD` |
| UTS / ITS / STS | `Unit-Test-Specification`, `Integration-Test-Specification`, `System-Test-Specification` |
| UTR / ITR / STR | `Unit-Test-Report`, `Integration-Test-Report`, `System-Test-Report` |
| GUIDE | `Integration-Guide`, `Programming-Guide`, `User-Guide`, `Application-Note` |
| RN | `Firmware-ReleaseNote`, `Release-Note` |
| PLAN / REPORT | `FPGA-Prototyping-Plan`, `DV-TestPlan`, `Coverage-Report`, `Bringup-Report` |
| (xlsx, not built here) | `Requirement-Traceability-Matrix` |

Example: product SOVRA, stage EVT, subsystem NPU, SAD →
`SOVRA_EVT_NPU_FW-Architecture_V1.1.docx` and `.pdf`.
