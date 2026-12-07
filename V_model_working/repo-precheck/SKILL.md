---
name: repo-precheck
description: Use when checking a repository's folder structure and V-model documents before a push to a CI/CD repo. Runs the platform's own precheck (same code as the CI check static.standard) and explains or fixes each finding.
author: locnq
version: 1.0.0
---

# repo-precheck

Kiểm cấu trúc thư mục và tài liệu của một repo **trên máy mình, trước khi push**, bằng đúng code mà CI của nền
tảng dùng cho check `static.standard`. Push lên mà các lỗi dưới đây còn thì CI báo đỏ hoặc pipeline agent không chạy.

Bản công cụ trong `scripts/` lấy từ nền tảng CI/CD ngày 2026-11-12 (cicdx `6d6f4ce`). Khi chuẩn đổi, xin bản mới từ
locnq, không tự sửa script.

## Cần gì

- Python 3.10 trở lên.
- `pip install openpyxl pyyaml` (chỉ `precheck.py` cần; `design_check.py` chỉ dùng thư viện chuẩn).

## Chạy

```bash
python3 <skill>/scripts/precheck.py <repo>          # cấu trúc, Makefile, đặc tả test Excel, tài liệu Word, @trace
python3 <skill>/scripts/design_check.py <repo>      # chỉ tài liệu thiết kế Word (URS, SRS, SAD, DDS), chi tiết hơn
python3 <skill>/scripts/precheck.py <repo> --run    # thêm: chạy `make ut` như CI, đọc kết quả từng test
```

Dòng đầu là `ĐẠT` hoặc `KHÔNG ĐẠT: N lỗi`. Mỗi dòng sau là `MÃ  vị trí: nội dung`. Mã là mã quy định trong
Module-CI-Standard. Dòng `cảnh báo ...` không làm đổi kết luận. Exit code 0 là đạt, 1 là còn lỗi.

Chạy tự động trước mỗi push (trong repo):

```bash
printf '#!/bin/sh\npython3 /duong/dan/repo-precheck/scripts/precheck.py "$(git rev-parse --show-toplevel)" || exit 1\n' > .git/hooks/pre-push
chmod +x .git/hooks/pre-push
```

## Cấu trúc repo cần có

Repo phần mềm (không có thư mục `rtl/`):

```text
README.md
Makefile                 target `ut` luôn có; `it`, `it-programs`, `st-programs`, `*-sim` khi đặc tả cần
src/
tests/unit/              do nền tảng sinh (xem mục "Phần của nền tảng")
tests/it/  tests/st/     test tích hợp, test hệ thống của bạn; tên hàm/file chứa đúng mã test (VD PMUBR_IT_0001)
docs/designs/            tài liệu thiết kế Word: URS, SRS, SAD, DDS
docs/testspecs/          đặc tả test Excel: UTS, ITS, STS
```

Repo phần cứng (có `rtl/`): `README.md`, `Makefile`, `rtl/`, `tb/`, cùng `docs/designs/`, `docs/testspecs/`.

Không commit `build/` (thêm vào `.gitignore`) và không commit báo cáo test (UTR, ITR, STR): CI tự sinh.

Tên tài liệu trong `docs/` theo REPO-NAMING-STD:
`MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y.(docx|xlsx|pdf)`,
ví dụ `BBSOC_EVT_NPU_System-Requirements_V0.1.docx`, `SOVRA_EVT_PMU_BR_Unit-Test-Specification_V0.2.xlsx`.
Không thêm tiền tố (`A1.`), không dùng gạch ngang thay gạch dưới giữa các phần. Mỗi loại tài liệu chỉ giữ một bản
hiện hành; đổi phiên bản bằng `git mv`.

## Phần của nền tảng (repo phần mềm)

Unit test, đặc tả UT (UTS), `tests/unit/`, rule `ut` của Makefile (`tests/unit/ut.mk`) và static check là của nền
tảng: nền tảng sinh và thay phần của owner qua pull request. Các dòng có chú thích
`(nền tảng tự sinh phần unit test: cảnh báo)` **không phải việc của bạn**: không tự viết `tests/unit/`, không tự
tạo UTS để cho hết cảnh báo. IT, ST và đặc tả ITS, STS là của bạn.

## Đọc kết quả và sửa

| Mã | Nghĩa | Sửa |
|---|---|---|
| REPO-LAYOUT | thiếu file/thư mục bắt buộc ở trên | tạo đúng chỗ; thiết kế vào `docs/designs/`, đặc tả vào `docs/testspecs/` |
| REPO-BUILD | `build/` đã được commit | thêm vào `.gitignore`, `git rm -r --cached build` |
| DOC-PLACE (cảnh báo) | tài liệu ở chỗ cũ (`doc/`, thẳng `docs/`, thư mục khác) | `git mv` vào `docs/designs/` (Word) hoặc `docs/testspecs/` (Excel) |
| DOC-NAME | tên file sai REPO-NAMING-STD, hoặc file lạ trong `docs/` | đổi tên bằng `git mv`; file không phải tài liệu chuẩn (VD `CONTRIBUTING.md`) để ngoài `docs/` |
| DOC-DUP | hai bản của cùng một tài liệu | giữ bản hiện hành |
| DOC-REPORT | commit báo cáo test | xóa khỏi repo, CI sinh |
| DOC-MISSING | thiếu file đặc tả bắt buộc | tạo từ template của kit (phần UT của repo phần mềm: bỏ qua) |
| DOC-SHEET, DOC-COL, DOC-SAMPLE | file Excel lệch template: đổi tên/xóa trang, đổi cột, còn dòng mẫu | dùng lại template, không đổi tên trang và cột, xóa dòng mẫu |
| DOC-COVER, DOC-APPROVAL | trang bìa thiếu ô, hoặc bản `Vx.0` chưa có người duyệt/ngày, trạng thái chưa `Đã duyệt` | điền đủ; bản nháp để `V0.x` |
| TS-ID, TS-DUP | mã test sai mẫu `<IP>_<UT\|IT\|ST>_<4 số>` hoặc trùng | sửa mã trong Excel và trong code cho khớp |
| TS-VALUE, TS-ENV, TS-ENV-LEGACY | giá trị ngoài danh sách: môi trường (UT: `host`, `sim`; IT: `host`, `sim`, `gsim`, `fpga`; ST: `sim`, `gsim`, `fpga`), cách chạy, ưu tiên, trạng thái; trang Môi trường thiếu phiên bản cụ thể | chọn giá trị trong danh sách thả xuống của template |
| TS-MODE | test ghi `Thủ công` nhưng trong code đã có test mang mã đó | đổi thành `Tự động` |
| TS-NO-SPEC | code có test mang mã không có trong đặc tả | thêm dòng vào đặc tả, hoặc sửa mã trong code |
| TS-TRACE | cột Kiểm chứng không phải mã thiết kế đúng cấp (UT→DD, IT→AD, ST→SR) | ghi đúng mã có trong tài liệu thiết kế |
| TS-NO-TEST | test `Tự động` trong đặc tả nhưng không có hàm/file mang mã đó trong `tests/it/`, `tests/st/` | viết test, hoặc đổi chế độ thành `Thủ công` nếu đúng là chạy tay |
| TS-REQ, TS-REF, TS-SCOPE, TS-BLANK | chưa có test, chưa ghi tài liệu được kiểm chứng, trang phạm vi thiếu, dòng trống giữa dữ liệu | điền đủ |
| MAKE-TARGET | Makefile thiếu target mà đặc tả cần (`it`, `it-programs`, `st-programs`, `*-sim`, `coverage`) | thêm target chạy đúng nhóm test đó |
| VM-DOC | không có file Word thiết kế | thêm URS/SRS/SAD/DDS vào `docs/designs/` |
| VM-TABLE | bảng có mã hạng mục nhưng sai dạng nên nền tảng không đọc | mỗi hạng mục một bảng: ô đầu hàng đầu là mã, ô kế là tên; các hàng sau `tên trường \| giá trị` |
| VM-FIELD, VM-FIELD-ROWS | tên trường viết sai (`Chi tiết hoá` phải là `Chi tiết hóa`, không dấu `:`, không dịch) hoặc một trường ở hai hàng | dùng đúng tên trường chuẩn; gộp nhiều mã vào một hàng, ngăn bằng `;` |
| VM-NOT-READY | chưa có SR, hoặc chưa có AD/DD nào có trường liên kết | bổ sung; thiếu cái này agent không soạn được đặc tả |
| VM-ID-FORMAT, VM-GAPS, VM-SR-FIELDS, VM-TRACE, VM-VERIFY (cảnh báo) | mã sai mẫu `<IP>_<UR\|SR\|AD\|DD>_<4 số>`, liên kết tới mã không có, SR thiếu Phương pháp kiểm/Tiêu chí đạt, code thiếu `@trace`, đặc tả kiểm mã không có | sửa theo nội dung dòng; đổi mã thì đổi đồng bộ ở mọi tài liệu và code |
| RUN-EXIT, RUN-RESULT (chỉ với `--run`) | `make ut` lỗi hoặc không in kết quả từng test | xem log trong `build/precheck/` |

## Khi một agent AI chạy skill này

1. Chạy `precheck.py` rồi `design_check.py` trên repo; dán nguyên văn kết quả.
2. Gom lỗi theo mã, mỗi mã một dòng: bao nhiêu chỗ, ví dụ một vị trí, cách sửa theo bảng trên.
3. Tách riêng phần của nền tảng (cảnh báo có chú thích "nền tảng tự sinh") và nói rõ là không cần làm.
4. Chỉ tự sửa những việc cơ học và an toàn: `git mv` tài liệu về đúng thư mục, đổi tên file theo chuẩn, thêm
   `build/` vào `.gitignore`. Đổi mã hạng mục, sửa nội dung tài liệu Word/Excel, đổi chế độ test: hỏi người viết trước.
5. Chạy lại cả hai lệnh sau khi sửa; báo `ĐẠT`/`KHÔNG ĐẠT` và những gì còn lại. Không push thay người dùng.
