# Kit for putting a repository on CI/CD

Read this first. After these 6 steps, every push makes CI check the repository, run the tests and write a report.
Full guide with figures: `BBSOC_EVT_CICD_Repo-Setup-Guide_V0.2.en.pdf` (Vietnamese `.vi.pdf`).

## What is in the kit

| Path | Used for |
|---|---|
| `templates/repo-c/` | Complete C template repository: design, UT (CMocka), IT on simulation, ST on a board |
| `templates/repo-cpp/`, `repo-python/`, `repo-hw/` | C++ (GoogleTest), Python (pytest) and hardware (Verilator) template repositories |
| `templates/word/` | Word templates URS, SRS, SAD, DDS (filled NPU copies, to show how to write them) |
| `templates/excel/` | Empty Excel templates: UTS, ITS, STS, HW-CI-Data |
| `tools/precheck.py` | Checks a repository locally against the rules CI checks, plus the design tables in `doc/` |
| `tools/design_check.py` | Checks only the design in `doc/` |

Every template repository passes `precheck` (ĐẠT). To see what a compliant repository looks like, open `templates/repo-c/`.

## 6 steps

**1. Get the repository added to an IP.** A PM or Lead opens the CI/CD Console (http://172.19.25.2:1180), Module
configuration page, and adds the repository to the project IP. Without this a push starts nothing.

**2. Restructure the folders** after the template repository of the same kind:

| Path | Content |
|---|---|
| `README.md` | What the module does, how to build it |
| `Makefile` | A `ut` target; `it`, `it-programs`, `st-programs` when there are IT and ST |
| `.gitignore` | Contains `build/` |
| `src/` | Code (hardware repository: `rtl/`) |
| `tests/unit/`, `tests/stubs/` | Unit tests and stubs (hardware repository: `tb/`) |
| `tests/it/`, `tests/st/` | Integration and system tests: each `<test ID>.c` file is one program |
| `doc/` | Word design: URS, SRS, SAD, DDS |
| `docs/` | Excel test specifications: UTS, ITS, STS |

Do not commit `build/`; do not create `.gitea/workflows/` (the platform generates it).

**3. Write the design in `doc/`.** Each item is **its own table**:

| `NPU_DD_0001` | `npu_queue_init, npu_queue_submit` |
|---|---|
| Phát biểu | ... |
| Chi tiết hoá | `NPU_AD_0001` |
| Hiện thực | `NPU_SR_0001, NPU_SR_0002` |
| Vị trí mã | `src/npu_queue.c` |

- The first cell holds only the ID `<Module>_<UR|SR|AD|DD>_<4 digits>`; the name goes in the next cell.
- Field names exactly as in the template, no colon, not translated: Phát biểu (statement); Dẫn xuất từ (an SR cites URs);
  Đáp ứng (an AD cites SRs); Chi tiết hoá (a DD cites ADs); Hiện thực (a DD cites SRs); Vị trí mã (a DD names its code
  file). An SR also has Phương pháp kiểm (verification method) and Tiêu chí đạt (acceptance criteria).
- A horizontal table (one item per row), a label row "Mã | ...", or items written as paragraphs: the platform **cannot
  read them**.
- In the code, write `/* @trace NPU_DD_0001 */` right above the function that implements that item.

**4. Write the test specifications in `docs/`.** Copy a template from `templates/excel/` and rename it, e.g.
`BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`. One row per test, ID `NPU_UT_0001`; the Kiểm chứng (verifies) column
holds DD IDs (UTS), AD IDs (ITS) or SR IDs (STS). In the code, **the test function or test file is named exactly after
the test ID**. Delete the grey sample rows. A repository without tests skips this step: push `doc/` and SpecGate opens a
pull request with the UTS, test skeletons and a `Makefile`.

**5. Check locally** (Python 3.10+, `pip install openpyxl pyyaml`):

```sh
python3 tools/precheck.py <repo>          # layout, file names, Excel, design in doc/
python3 tools/precheck.py <repo> --run    # also runs make ut as CI does
```

Fix until it says **ĐẠT** (pass). Each error carries a code (REPO-*, MAKE-*, DOC-*, TS-*, VM-*) and its fix.

**6. Push** and open a pull request into `main`. Results are on the Console (Pipelines page) and in the repository
Issues: when a step is blocked, the platform opens an issue `[CICD][<step>] ...` and tags the pusher.

## What CI runs today

| Level | When | Status |
|---|---|---|
| Standard check (`static.standard`) | Every push and pull request | Runs |
| UT (`make ut`) | Every push and pull request | Runs, UTR report |
| IT on host (`make it`) | Every push and pull request | Runs |
| IT on simulation (`make it-programs`) | Every push and pull request | Runs when the IP has an approved simulation (today NPU_HW v1.0.1, VtRPU v1.1.0) |
| ST on a board (`make st-programs`) | On the board schedule | In progress: the Console will let you pick a board (lab or the CI host), run at once when it is free, wait while it is busy. Until then `precheck` still checks the STS and ST program names |

Questions: ask the assistant in the right column of the Console, or tell the platform team with a link to the run or issue.
