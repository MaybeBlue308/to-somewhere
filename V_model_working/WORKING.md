# Quá trình làm bộ tool V-model

Cập nhật 2026-11-09. Bộ tool tại `/workspaces-ssd/khoand30/working/V_model_working` dùng cho nhiều thiết kế. SOVRA/U-Boot là **bộ dữ liệu mẫu** ở chính workspace này. Mọi đầu ra hiện ở mức **Draft V0.1**; trace là liên kết tài liệu, không phải kết quả chạy test.

Source baseline để lập tài liệu hiện tại là working tree `/workspaces-ssd/khoand30/working/u-boot_working`, branch `dev_external_flash`, HEAD quan sát `03c2d36e01` (`v2024.01-11-g03c2d36e01-dirty`). Các thay đổi cục bộ trong source được coi là một phần baseline đang review và phải được commit hoặc loại bỏ trước release.

## Thư mục và trách nhiệm

| Thư mục | Nội dung |
|---|---|
| `input/` | Dữ liệu đầu vào của workspace mẫu: README có 186 ID, đặc tả PDF/DOCX, ghi chú, `docs.config.yaml`, glossary và sơ đồ. `sovra_legacy.py` giữ phép ánh xạ của bộ mẫu và phải đối chiếu với source baseline nêu trên. Workspace thiết kế mới chỉ cần `input/README.md`, tùy chọn thêm PDF/DOCX/TXT/Markdown. |
| `yaml/` | Tám YAML đặc tả và test. Với thiết kế mới có thêm `id_map.json` để giữ ID ổn định khi chạy lại. |
| `doc_generator/` | Runner `run.py` và engine `tech-docs/`; lint, build, check tài liệu theo cấu hình của từng workspace. Không chứa cấu hình U-Boot dựng sẵn. |
| `xlsx_generator/` | Tạo workbook tám sheet từ YAML; `--allow-gaps` cho phép xuất bảng đang chờ review. `.venv/` là môi trường chạy của tool. |
| `html_generator/` | Trích ID, tiêu đề, trang và quan hệ từ tám PDF; nhúng PDF/ảnh trang vào HTML offline, dựng cây trace SPEC rồi TEST. |
| `script/` | Bốn lệnh sinh, `audit_trace.py` kiểm tra cấu trúc liên kết, `audit_outputs.py` đối chiếu đầu ra và ghi manifest. `generic_yaml.py` là parser dùng chung. |
| `output/` | `spec/`, `test/`: 8 DOCX + 8 PDF; `xlsx/`: 1 bảng; `html/`: 1 trang; `import_review.json`, `trace_gaps.json`, `manifest.json`; `.techdocs/`: cache build và text trích từ tài liệu bổ sung. `release_doc/` chỉ dùng sau khi verify. |
| `out/` | Bản sao quan sát của đầu ra mới nhất từ `output/`; không dùng làm nguồn và không phải thư mục release. |

`README.md` ở gốc giới thiệu bộ tool; `QUICK_USE.md` có lệnh dùng nhanh. `input/README.md` là nguồn nội dung của từng thiết kế. Không sửa các file sinh trong `output/` bằng tay.

## Input → output và cách triển khai

```text
input/README.md ── gen_yaml ──> yaml/*.yaml ──┬── gen_doc ──> 8 DOCX + 8 PDF
                                              └── gen_xlsx ──> 1 XLSX / 8 sheet
                                            8 PDF ── gen_html ──> 1 HTML offline
                    README + YAML + đầu ra ── audit_outputs ──> báo cáo + hash
```

`gen_yaml.py` có hai chế độ. Với workspace mới, parser đọc bullet/đánh số dưới tám tiêu đề UR, SR, AD, DD, AT, ST, IT, UT; gán ID dạng `UR-001`, `SR-001`, ... và giữ ánh xạ theo nội dung trong `yaml/id_map.json`. Nếu README thiếu tiêu đề tầng, quy tắc dự phòng được ghi trong `output/import_review.json` để review. Tool tự tạo `input/docs.config.yaml` và một sơ đồ placeholder cho thiết kế mới. Tám YAML có trường còn thiếu được đánh `TBD`; không tự tạo quan hệ cha/con hay verdict test.

PDF/DOCX/TXT/Markdown tùy chọn trong `input/` được trích text vào `output/.techdocs/input_extract/`, ghi hash và đường dẫn trong `output/import_review.json`, rồi liệt kê là tài liệu tham khảo trong YAML. Chúng giúp đối chiếu nội dung. Việc xác nhận câu chữ yêu cầu, phân rã và test phù hợp vẫn cần người review; tool không biến văn bản tham khảo thành yêu cầu được duyệt.

`gen_doc.py` dùng cấu hình trong workspace, chạy `lint → build → check` bằng Docker image `techdocs-env:local`. `gen_xlsx.py` đọc cùng YAML và tạo bảng trace. `gen_html.py` đọc tám PDF từ `output/spec/` và `output/test/`, không đọc XLSX. HTML trích quan hệ từ nhãn trong PDF và hiển thị cây UR→SR→AD→DD cùng AT/ST/IT/UT đối ứng.

`audit_outputs.py` kiểm tra hash README và tài liệu bổ sung, ID/tiêu đề/nội dung giữa YAML và PDF, ID/trang/quan hệ trong HTML, dòng XLSX, hash DOCX/PDF theo manifest build, rồi ghi hash 18 file phân phối vào `output/manifest.json`. `audit_trace.py` ghi `output/trace_gaps.json`: tầng trống, ID thiếu cha, cha không có mục con, spec không có test và liên kết tới ID sai. `PASS artifacts` và `REVIEW trace` có thể cùng xuất hiện: file sinh đúng nhưng V-model chưa đầy đủ về nội dung. Audit cấu trúc không thay thế review ngữ nghĩa hoặc bằng chứng test thực thi.

## Cách chạy cho thiết kế mới

Tạo `/path/to/design_workspace/input/README.md` với tám nhóm. Từ thư mục bộ tool:

```bash
python3 script/gen_yaml.py --workspace /path/to/design_workspace
python3 script/gen_doc.py --workspace /path/to/design_workspace
python3 script/gen_xlsx.py --workspace /path/to/design_workspace
python3 script/gen_html.py --workspace /path/to/design_workspace
xlsx_generator/.venv/bin/python script/audit_outputs.py --workspace /path/to/design_workspace
```

Sau lần sinh đầu, đọc `output/import_review.json` và `output/trace_gaps.json`. Sửa câu chữ trong README thì chạy lại từ `gen_yaml`; bổ sung quan hệ đã review trực tiếp vào YAML thì chạy lại từ `gen_doc`. Nếu sửa YAML thủ công, không chạy lại `gen_yaml` trước khi chuyển những sửa đổi đó vào nguồn có thể tái tạo. Quan hệ dùng các trường `derives` (SR→UR), `satisfies` (AD→SR), `refines` (DD→AD), `verifies` (AT→UR, ST→SR, IT→AD, UT→DD). Một mục có thể có nhiều cha, một cha có nhiều con.

Yêu cầu chạy: Python 3.10+, Docker image `techdocs-env:local`, Poppler (`pdfinfo`, `pdftotext`, `pdftoppm`). `gen_xlsx.py` tự cài dependency vào `.venv/` của tool ở lần đầu. Bản mới luôn giữ V0.1 trong giai đoạn review; chỉ đưa bản được người dùng verify vào `output/release_doc/`, sau đó mới xét tăng phiên bản.

## Kết quả kiểm tra cụ thể

- Bộ mẫu SOVRA chạy `gen_yaml` từ README 186 ID và audit nghiêm ngặt: 8 PDF, 183 trang, 186 ID, 308 liên kết đúng theo YAML, 186 dòng XLSX, 18 file có hash trong manifest. Bộ mẫu có tài liệu và cấu hình riêng trong `input/`; `input/sovra_legacy.py` chỉ được gọi cho bộ mẫu này.
- Workspace thử nghiệm `/tmp/vmodel-generic-complete` chỉ có README ba mục và một TXT tham khảo: sinh 8 YAML, 8 DOCX, 8 PDF, XLSX, HTML; lint 0 lỗi/0 cảnh báo; audit `PASS artifacts` cho 18 file và `REVIEW trace` với 11 khoảng trống. TXT được trích text và kiểm tra hash.
- Workspace thử nghiệm `/tmp/vmodel-eight-stages` có một mục ở mỗi tầng và không có ID: sinh đủ 8 DOCX/PDF, bảng tám sheet và HTML. Trước khi bổ sung quan hệ, audit đọc đúng 8 ID và báo `REVIEW trace` với 14 khoảng trống. Sau khi thêm bảy quan hệ vào YAML và sinh lại đầu ra, audit báo `PASS artifacts`, `PASS trace`, 0 khoảng trống. Hai workspace thử nghiệm nằm ngoài thư mục phát hành, chỉ dùng để kiểm tra tính dùng chung.

Bộ mẫu SOVRA vẫn có các điểm cần xác nhận theo nguồn kỹ thuật, chẳng hạn layout Environment và test phần cứng. Các trường chưa có hợp đồng được giữ `TBD` hoặc `BLOCKED`. Không dùng kết quả audit tài liệu để khẳng định board boot hay test đã đạt.

### Phân rã lại tầng người dùng trong Draft V0.1

| UR | Kết quả người dùng cần | SR phân rã trực tiếp | AT đối ứng |
|---|---|---:|---|
| UR-001 | Sau bật nguồn/reset, thiết bị khởi động được hệ điều hành Linux | 13 | AT-001 |
| UR-002 | Nhận biết trạng thái và nguyên nhân lỗi | 7 | AT-002 |
| UR-003 | Chỉ phần mềm được cho phép được khởi động | 12 | AT-003 |
| UR-004 | Cấu hình và chẩn đoán trong giai đoạn phát triển theo quyền | 6 | AT-004 |

Một SR có thể phục vụ nhiều UR nên tổng số lượt liên kết là 38, trong khi số SR duy nhất là 31. Chi tiết nguồn boot QSPI/eMMC/Ethernet, chuẩn bị Kernel/DTB và giao tiếp RoT/CSU vẫn có mặt ở SR, AD, DD và các test kỹ thuật; chúng không còn là UR độc lập. Câu chữ nguồn và bảng UR→SR được cập nhật trong `input/README.md`; `input/sovra_legacy.py` giữ các ánh xạ này để tái sinh YAML, sau đó XLSX và HTML dùng cùng quan hệ.

## Rà soát trước bàn giao ngày 2026-11-05

**Kết luận:** bộ tool và bộ tài liệu **có thể chuyển cho người khác review ở trạng thái Draft V0.1**. Bộ SOVRA **chưa đủ điều kiện phê duyệt/nghiệm thu hoặc đưa vào `release_doc/`**.

| Mức | Phát hiện và căn cứ | Việc cần làm |
|---|---|
| Đã sửa, chờ review | Theo ý kiến người dùng, 12 UR mang nhiều chi tiết kỹ thuật đã được rút thành 4 nhu cầu: Linux khởi động được, người vận hành biết trạng thái/lỗi, chỉ phần mềm được phép được khởi động, người phát triển cấu hình/chẩn đoán trong phạm vi quyền. QSPI/eMMC/Ethernet, DTB và RoT/CSU nằm ở SR/AD/DD. Bốn UR có tiêu chí chấp nhận riêng; bốn AT kiểm tra bốn kết quả người dùng. | Chủ sản phẩm review câu chữ và phạm vi bốn nhu cầu trước khi phê duyệt. |
| Chặn phê duyệt | Sau vòng rà nội dung mới, 26 SR, 7 AD và 24 DD vẫn hiện rõ `Chưa hoàn thiện` ở các trường schema tương ứng; các cụm chính là Environment, eMMC/Ethernet, FIT và RoT/CSU. | Chốt layout, profile, policy và ICD theo nguồn có thẩm quyền rồi viết tiêu chí riêng có thể đo/quan sát cho từng mục. |
| Chặn phê duyệt | Ba mismatch test `ST-BOOT-002`, `IT-001`, `UT-BOOT-001` đã được sửa đúng tầng. Các test khác vẫn là test specification dự thảo theo nhóm; 42 test `BLOCKED`, 56 test `NOT RUN`. | Review test vector, bước, oracle và bằng chứng của từng cặp requirement–test trước khi chạy hoặc phê duyệt. |
| Chặn release | Cả 98 test case chưa có verdict thực thi: 54 `NOT RUN`, 44 `BLOCKED`. Các mục phụ thuộc Environment layout, board, RoT/CSU policy/ICD chưa đủ điều kiện chạy. Chữ ký prepared/reviewed/approved vẫn trống. | Thu log, cấu hình, commit/hash artifact, board ID và kết quả thực tế; giải quyết blocker và phê duyệt theo quy trình. |
| Đã sửa | PDF đầu vào có tên `...V01.pdf` nhưng bìa ghi V0.2; metadata tham chiếu trong tám tài liệu đã đổi thành V0.2. Tên file đầu ra đã thống nhất `SOVRA` với mã dự án; tên file nguồn giữ nguyên. | Giữ trace nguồn và kiểm tra lại nếu PDF đầu vào được thay thế. |

Sau khi rút UR/AT và cập nhật ánh xạ phân rã, đã chạy lại bốn bước sinh và audit: 8 DOCX kiểm tra `OK`, 8 PDF/183 trang, 186 ID, 308 liên kết, 186 dòng XLSX, 18 file trong manifest và 0 khoảng trống **cấu trúc**. Bảng UR→SR nằm trong `input/README.md`; HTML hiển thị cùng quan hệ. Unit test của XLSX generator đạt. Lint tài liệu có 0 lỗi nhưng vẫn có cảnh báo thuật ngữ/acronym; cần xử lý trong vòng biên tập nội dung. Không tăng phiên bản trước khi người dùng verify.

Ca kiểm tra mới ngày 2026-11-05 trên `/tmp/vmodel-handoff-review-20261105` chỉ đặt README không có ID vào `input/`, một mục ở mỗi tầng: 8 YAML, 8 DOCX/PDF, XLSX tám sheet và HTML được tạo; lint 0 lỗi/0 cảnh báo, check tám DOCX `OK`, audit `PASS artifacts` cho 18 file và `REVIEW trace` với 14 khoảng trống. Đây là hành vi đúng vì README thử nghiệm không cung cấp quan hệ đã review. Workspace tạm không thuộc bộ tài liệu bàn giao.

## Biên tập nội dung thiết kế ngày 2026-11-05

Theo nhận xét tài liệu thiết kế quá nặng danh sách trace, đã sửa nguồn sinh bộ mẫu SOVRA trong `input/sovra_legacy.py` và `diagram/`, sau đó sinh lại toàn bộ đầu ra Draft V0.1. Software Design giải thích nguyên lý BootROM/FSBL/OpenSBI/U-Boot/Linux, tách boot policy, loader và security policy; trình bày sơ đồ khối raw QSPI, trách nhiệm sáu khối logic, bảy ranh giới giao tiếp, miền lưu trữ, sơ đồ trình tự và luồng FIT mục tiêu. Danh sách AD ID được đặt sau toàn bộ phần thiết kế. Detail Design giải thích ba artifact, nguồn/đích DDR, cách tính kích thước, điều kiện chống tràn/overlap, thuật toán QSPI và nhánh lỗi; nội dung về FIT, Environment và RoT/CSU ghi rõ điều kiện chưa chốt. Danh sách DD ID cũng nằm sau phần thiết kế.

Các hình dùng `sw_boot_chain.dot`, `sw_architecture_blocks.dot`, `sw_architecture_boot_sequence.puml`, `sw_ddr_layout.dot`, `sw_qspi_layout.dot`, `sw_driver_layers.dot`, `sw_verification_paths.dot`, `sw_fit_target_flow.dot`, `sw_memory_transfer.dot`, `sw_env_redundancy.dot` và `sw_qspi_detail.dot`. Ba sơ đồ cũ không còn tham chiếu đã được bỏ khỏi `diagram/`. Nét liền biểu diễn đường có căn cứ trong baseline; nét đứt biểu diễn nhánh mục tiêu hoặc hợp đồng chưa đóng. Đã xem trực tiếp preview PDF của từng nhóm hình, bảng manifest và các trang có nội dung dày. Bảng và sơ đồ nằm trong khổ A4; layout QSPI được chuyển sang dạng dọc để chữ không bị thu nhỏ.

Thiết kế phân biệt rõ **đường raw QSPI đang có trong baseline** với eMMC, Ethernet, FIT verification và RoT/CSU **chưa được tích hợp trong bootflow hiện hành**. PS QSPI là nguồn artifact; external SPI NOR là nơi lưu Environment. Các kiểm tra biên/overlap trước `cp.b`, layout flash, policy bảo mật và ICD RoT/CSU vẫn là việc phải chốt; sơ đồ không phải bằng chứng boot thực tế. Mục tiêu còn thiếu hợp đồng không được mô tả như chức năng đã triển khai.

Nguồn code đối chiếu nằm tại `/workspaces-ssd/khoand30/working/u-boot_working`: boot script `board/viettel/viettel_sovra_rocket/viettel_sovra_rocket.env`, header `include/configs/viettel_sovra_rocket.h`, defconfig `configs/viettel_sovra_rocket_deconfig` (branch `dev_external_flash`, HEAD đã quan sát: `03c2d36e01`, worktree có thay đổi cục bộ). Trong boot script, `boot_qspi` gọi `check_dtb`, `check_kernel`, `get_rootfs_size`, ba lệnh `cp.b`, `booti`, rồi `boot_fail` nếu lệnh trả về hoặc kiểm tra lỗi.

Sau khi sinh lại: lint 0 lỗi (còn cảnh báo thuật ngữ/acronym), check 8 DOCX `OK`, 8 PDF tổng 183 trang, XLSX 186 dòng, HTML tự chứa 8 PDF, audit đầu ra `PASS` 186 ID/308 liên kết chính xác/18 file, audit trace 0 khoảng trống cấu trúc. Các đầu ra ở `output/spec/`, `output/test/`, `output/xlsx/`, `output/html/`; `output/manifest.json` ghi hash. Trạng thái vẫn **Draft V0.1**, chưa chuyển `release_doc/`.

### Rà soát lý thuyết theo đặc tả đầu vào

Nội dung thiết kế được đối chiếu với `SORVA_EVT_UBOOT_SPEC_V01.pdf` và baseline U-Boot. Các phần đã bổ sung gồm chuỗi Reset→BootROM→FSBL→OpenSBI→U-Boot→Linux theo M/S-mode; hợp đồng `a0`/`a1`; layout DDR 256 MiB; layout QSPI 64 MiB; nguyên lý redundant Environment; phân lớp command/subsystem/driver/controller; verified FIT bằng U-Boot và đường CSU dùng WFI, IRQ, MMIO; cấu trúc 18 trường của manifest 0x40 byte và thứ tự kiểm tra an toàn.

Ba khác biệt hoặc giới hạn được ghi ngay trong tài liệu: PDF ghi runtime DTB `0x83000000` nhưng bảng DDR và baseline dùng `0x82000000`; PDF đặt Environment tại `0x03FC0000/0x03FE0000` nhưng defconfig baseline dùng external SPI NOR bus 1/CS 0 tại `0x00700000/0x00780000`; FIT/CSU là thiết kế mục tiêu, trong khi `boot_qspi` hiện hành vẫn copy ba artifact raw và gọi `booti`. Các điểm này phải được chủ thiết kế chốt, không được audit tài liệu tự động coi là đã xác nhận.

### Tái cấu trúc theo đối tượng đọc

Sau phản hồi tài liệu khó đọc cho cả quản lý và kỹ sư, Software Design được mở đầu bằng một trang trạng thái và một trang quyết định cần phê duyệt. Detail Design được mở đầu bằng đường xử lý chính, điều kiện dừng và danh sách đầu vào phải chốt. Phần `boot_qspi` có pseudocode thể hiện cả kiểm tra hiện có và ba kiểm tra bắt buộc cần bổ sung: overflow, phạm vi nguồn/đích và chồng lấn.

Các thẻ AD/DD ID không còn nằm giữa nội dung thiết kế. Chúng được chuyển thành Phụ lục I; bảng allocation là Phụ lục II. Thuật ngữ và tài liệu tham chiếu nằm trước phụ lục. Nhờ vậy người quản lý có thể dừng sau phần tóm tắt/quyết định; kỹ sư đọc tiếp các phần thuật toán và hợp đồng; người làm trace vẫn có đầy đủ ID ở cuối tài liệu.

### Chuẩn hoá bảng ID ngày 2026-11-09

Các SPEC item trong YAML và DOCX/PDF dùng schema riêng theo từng tầng, được khai
báo tại `input/id_table_schema.yaml`. UR dùng `ID, Detail, Loại, Phát biểu, Ưu tiên`;
SR dùng `ID, Detail, Phát biểu, Dẫn xuất từ`; Software Spec dùng `ID,
Detail, Loại thiết kế, Giao diện cung cấp, Đáp ứng`; Software Detail Design dùng
`ID, Detail, Vị trí mã, Khai báo, Tham số, Phát biểu, Giá trị trả về, Ngữ cảnh gọi,
Thuật toán, Hình vẽ (nếu có), Chi tiết hóa`. Vì vậy các trường chung `Input`, `Output`
và `Điều kiện pass` không còn bị ép vào mọi SPEC. Giá trị chưa được rà soát giữ
`TBD` hoặc “Chưa hoàn thiện”, còn quan hệ cha/con vẫn được kiểm tra riêng.

TEST giữ schema kiểm thử riêng. Sau thay đổi, audit đạt 186 ID, 308 liên kết,
186 dòng Excel và 0 khoảng trống cấu trúc.

Với workspace mới chỉ có README liệt kê tám tầng, tool có thể dựng đủ 8 tài liệu, XLSX và HTML, nhưng không thể suy ra hợp đồng giao tiếp hoặc sơ đồ thiết kế thật từ một danh sách tên mục. Tác giả thiết kế cần bổ sung nội dung kỹ thuật và sơ đồ có nguồn trước khi phê duyệt; audit chỉ xác nhận tính nhất quán của đầu ra và liên kết ID. Bộ SOVRA dùng `sovra_legacy.py` để chứa phần biên tập mẫu, không nằm trong engine dùng chung.

### Rà soát ranh giới U-Boot và Linux ngày 2026-11-05

Câu cũ “U-Boot khởi động được Linux theo cấu hình sản phẩm đã được phê duyệt” đã bị loại vì làm lẫn kết quả end-to-end với trách nhiệm của bootloader. UR-001 hiện nêu trực tiếp nhu cầu: sau bật nguồn hoặc reset, **thiết bị khởi động được hệ điều hành Linux**. Ghi chú ngay trước bảng UR xác định rõ U-Boot không cấu hình dịch vụ hay chức năng runtime của Linux; U-Boot chọn profile/source, nạp và kiểm tra artifact, chuẩn bị FDT/bootargs/initramfs rồi bàn giao hợp lệ. AT-001 kiểm kết quả end-to-end, còn SR/ST-BOOT-007 kiểm riêng ranh giới U-Boot handoff.

Đã đối chiếu PDF đầu vào với checkout `/workspaces-ssd/khoand30/working/u-boot_working`, branch `dev_external_flash`, HEAD quan sát `03c2d36e01`, worktree dirty và các file board chưa được commit. PDF mô tả raw Linux Image bằng `booti` và FIT bằng `bootm`; source hiện có `boot_qspi` đọc ba artifact raw rồi gọi `booti`. Environment redundant trên SPI NOR đã có code `env_sf_load()`/`env_sf_save()`; FIT/RSA/SHA-256 được bật và có host helper ký FIT, nhưng raw boot policy mặc định chưa gọi `bootm`. Menu eMMC trả unavailable, `CONFIG_MMC` và `CONFIG_NET` đều tắt. Vì vậy eMMC, Ethernet debug, FIT production runtime và RoT/CSU được ghi là mục tiêu có điều kiện hoặc TBD, không phải chức năng đã chứng minh.

Toàn bộ 16 AD và 37 DD đã đổi từ câu dạng đầu việc “Thiết kế...” sang quyết định/hành vi thiết kế có chủ thể, input và điều kiện lỗi. Bốn UR, 31 SR, 16 Software Spec và 37 Software Detail Design hiện dùng các trường riêng theo `id_table_schema.yaml`; các giá trị chưa chốt vẫn hiện `Chưa hoàn thiện` hoặc `TBD`. Cả 98 test chưa có kết quả thực thi: 42 `BLOCKED`, 56 `NOT RUN`. Do đó bộ hiện tại đủ để review nội dung và trace ở trạng thái **Draft V0.1**, nhưng **chưa đủ điều kiện bàn giao release hoặc nghiệm thu**.

Theo phản hồi tiếp theo, UR-001 được rút gọn thành “thiết bị khởi động được hệ điều hành Linux”. Toàn bộ 20 IT cũng bỏ các tiền tố lặp như “kiểm tra tích hợp” hoặc trạng thái “có điều kiện” khỏi tên test; tên mục chỉ nói thẳng giao tiếp/hành vi cần kiểm tra, còn blocker nằm trong Điều kiện trước. Ví dụ `IT-001` là “Kiểm tra quá trình handoff từ OpenSBI sang U-Boot”.

Lần sinh cuối đạt: lint 0 error, 8 DOCX `OK`, 8 PDF/183 trang, 186 ID, 308 liên kết chính xác, 186 dòng Excel, HTML không có liên kết đích bị thiếu và 0 khoảng trống trace cấu trúc. Đã kiểm trực quan trang UR/SR và HTML 1440×1000; text xuống dòng, cây V-model và sidebar hiển thị đúng. Các warning thuật ngữ/acronym và hình `sw_verification_paths.dot` bị thu nhỏ 79% vẫn là việc biên tập cần xử lý, không phải bằng chứng nội dung đã được phê duyệt.

### Chuẩn hóa theo Reference/Version 0.2

Đã tham khảo tám tài liệu PMU BootROM trong `Reference/Version 0.2`: cách tách mục đích/phạm vi, ranh giới hệ thống, nhóm yêu cầu/test, môi trường, điều kiện trước, kết quả mong đợi, bằng chứng và ma trận trace. Tầng SPEC của U-Boot nay dùng tên `User Requirement → System Requirement → Software Design → Detail Design`; mã nội bộ `AD-*` được giữ để bảo toàn liên kết cũ nhưng hiển thị là `Software Design`.

### Chuẩn hóa lại bảng ID theo Reference/Version 0.2 ngày 2026-11-09

Đã điều chỉnh generator để cấu trúc bảng gần với bộ PMU reference, trong khi vẫn giữ namespace U-Boot `UBOOT-*`:

- S1 User Requirement có bảng danh mục `ID | Tên yêu cầu | Phát biểu tóm tắt | Loại | Ưu tiên`, sau đó là bảng chi tiết từng UR.
- S2 System Requirement có bảng `Mã | Tên yêu cầu | Phát biểu | Dẫn xuất từ`, sau đó là bảng chi tiết từng SR.
- S3 Software Spec có bảng `Quyết định | Nội dung | Lý do`, bảng phân lớp/module, bảng nền tảng và bảng chi tiết từng SWS.
- S4 Software Detail Design có bảng `File | Vai trò | Module (UBOOT-SWS) | DD`, tiếp theo là danh mục DD và bảng chi tiết từng DD theo source/symbol.
- T1–T4 có bảng môi trường `Mã | Môi trường | Thành phần`, bảng danh mục testcase và bảng chi tiết testcase với `Kiểm chứng`, `Điều kiện trước`, `Các bước`, `Kết quả mong đợi`, `Bằng chứng`.

Phần lý thuyết, sơ đồ khối, giao tiếp và flow vẫn là nội dung riêng của U-Boot, được đối chiếu với working tree `/workspaces-ssd/khoand30/working/u-boot_working`; không sao chép nội dung PMU BootROM. Bản sinh hiện tại đạt 8 PDF, 183 trang, 186 ID, 308 liên kết, 186 dòng XLSX, HTML 0 liên kết thiếu và audit output PASS. Các bản mới nhất đã được sao vào `out/`; vẫn giữ Draft V0.1.

Quy ước mã tài liệu đầu ra đã đổi theo yêu cầu của Nguyễn Đăng Khoa: `S1.SOVRA` User Requirement, `S2.SOVRA` System Requirement, `S3.SOVRA` Software Design, `S4.SOVRA` Detail Design; test dùng `T1.SOVRA` Acceptance, `T2.SOVRA` System, `T3.SOVRA` Integration và `T4.SOVRA` Unit. Người soạn Draft V0.1 được ghi là Nguyễn Đăng Khoa; reviewer/approver vẫn để trống.

### Cập nhật sau review bảng ID — 2026-11-09

Đã sửa lỗi hồi quy trong renderer bảng phân rã: sau khi publicize ID sang namespace
`UBOOT-UR`, `UBOOT-SR`, `UBOOT-SWS`, `UBOOT-SDD` và các tầng test, renderer
không nhận diện được loại ID nên các bảng ma trận bị rỗng. Renderer hiện nhận cả ID
nội bộ và ID public; các bảng dùng header theo namespace public, ví dụ
`UBOOT-UR | Tên yêu cầu | UBOOT-SR`, bám cách trình bày ma trận trong
`Reference/Version 0.2`.

Đã đồng thời sửa các nội dung bảng danh mục để bám reference: S1 dùng caption
`Yêu cầu chức năng`, S3 dùng `Quyết định thiết kế phần mềm chính` và không lặp tiêu
đề trong cột Nội dung. Source map S4 bỏ đường dẫn không tồn tại
`common/image-fit.c`; baseline chỉ có `boot/image-fit.c`.

Sau review tiếp theo, bảng chi tiết từng ID đã được tách theo đúng loại tài liệu:
UR không còn `Input/Output/Điều kiện pass`; SR chỉ có `Phát biểu` và `Dẫn xuất từ`
ngoài `ID + Detail` ở hàng đầu, tránh lặp `Tên yêu cầu`;
Software Spec có `Loại thiết kế`, `Giao diện cung cấp`, `Đáp ứng`; Software Detail
Design có các trường map mã nguồn, khai báo, tham số, phát biểu, giá trị trả về,
ngữ cảnh gọi, thuật toán, hình vẽ và chi tiết hóa. `script/audit_outputs.py` cũng
đọc `item_fields` theo từng YAML thay vì kiểm tra một bộ trường chung.

Kết quả sinh và audit mới: 8 PDF, 183 trang, 186 ID, 308 liên kết, 186 dòng XLSX,
HTML không thiếu liên kết đích, audit artifacts PASS. Các bảng UR→SR, SR→SWS,
SWS→SDD và UR/SR/SWS/SDD→AT/ST/IT/UT đã có dòng dữ liệu trong PDF. Toàn bộ đầu
ra mới đã được sao sang `out/`; phiên bản vẫn giữ Draft V0.1.

### Host source-contract Unit Test — 2026-11-10

T4 Unit Test Specification đã được cập nhật từ 37 DD hiện tại. Chín DD có trạng thái
`BASELINE_MAPPED` có test `AUTOMATED_HOST`: BOOT-002, BOOT-003, ENV-002,
DRV-001, DRV-002, MEM-001, MEM-002, ERR-003 và ERR-004. Ba mươi tư UT còn lại
tiếp tục là `NOT RUN` hoặc `BLOCKED`; tool không sinh PASS cho thiết kế
`PARTIAL_TBD`/`TARGET_BLOCKED`.

Implementation nằm tại `tests/unit/test_uboot_baseline.py`, runner tại
`tests/run_unit_tests.py`. Runner chỉ đọc checkout do `--source-root` hoặc
`UBOOT_SOURCE_ROOT` chỉ định và ghi JUnit/JSON vào `output/test-results/`. Lần chạy
ghi nhận checkout `u-boot_working`, branch `dev_external_flash`, commit
`03c2d36e01461d2a81f6aadfbc1d315e853d2441`, worktree dirty: 9/9 source-contract
test PASS. Kết quả này chỉ chứng minh source/configuration khớp DD; không phải bằng
chứng build, ghi flash, persistence sau reset, boot Linux hay runtime phần cứng.

Sau khi tái sinh: lint 0 lỗi, 8 DOCX `OK`, 8 PDF/205 trang, 186 ID, 308 liên kết
chính xác, 186 dòng Excel, HTML 0 liên kết thiếu và audit trace 0 khoảng trống cấu
trúc. Tài liệu vẫn là Draft V0.1.

### Chuẩn hoá nội dung, test case và sơ đồ ngày 2026-11-11

Nguồn biên tập của bộ SOVRA được tách khỏi `input/sovra_legacy.py` thành bốn module dữ liệu trong `input/`, generator chỉ
ghép và publicize ID:

| Module | Nội dung |
|---|---|
| `sovra_content.py` | Tên và tiêu chí đạt của 31 SR (mỗi SR một tiêu chí riêng, không còn 9 SR bảo mật dùng chung một câu), nhóm mục con cho S2, S4, T2, T4, bảng môi trường test có mã (A1; S1, S2, S3; I1, I2, I3; U1, U2, U3) và 4 kịch bản AT. |
| `sovra_tests_st.py` | 31 System Test trên board: lệnh U-Boot cụ thể, giá trị đọc, token lỗi, trường hợp âm; 17 NOT RUN, 14 BLOCKED. |
| `sovra_tests_it.py` | 20 Integration Test theo mô hình CI (`make it` trên host harness I1, `make it-programs` trên simulation I2) kèm 5 nhóm; 9 NOT RUN, 11 BLOCKED. |
| `sovra_tests_ut.py` | 34 Unit Test chưa tự động với vector, biên và lỗi cụ thể; 12 NOT RUN có thể hiện thực bằng `make ut`, 22 BLOCKED. 9 UT tự động giữ trong `UT_BASELINE_SCENARIOS`. |

Mỗi test có trường `status` (AUTOMATED_HOST, NOT RUN, BLOCKED), `automation` và mã môi trường ở đầu trường `env`; bảng danh mục
và cột Trạng thái lấy từ các trường này. Không còn test nào sinh bằng khuôn mẫu "ghi nhận output, trạng thái và raw log".

Cấu trúc tài liệu: S1 có mục Quy ước; S2 chia yêu cầu theo năm nhóm BOOT, ENV, HW, SEC, ERR; S4 đưa các mục nguyên lý
(image và bộ nhớ, đường QSPI, giao tiếp, Environment, FIT, manifest) lên trước bảng DD, bảng DD chia bảy nhóm; T2, T3, T4
có mục "Nhóm testcase" như bộ tham chiếu PMU. `DD-BOOT-008` đổi từ TARGET_BLOCKED sang PARTIAL_TBD vì phần kiểm Image magic
có trong baseline. Khác biệt dung lượng DDR (Device Tree khai báo 2 GiB tại `memory@80000000`, PDF ghi 256 MB) được ghi
vào bảng quyết định cần chốt, bảng nền tảng, DD-MEM-001 và sơ đồ DDR; chưa tự chọn giá trị nào.

Sơ đồ: 12 hình vẽ lại bằng Graphviz (bỏ file PlantUML context), cùng bảng màu và quy ước (nét liền baseline, nét đứt mục tiêu,
đỏ nhánh dừng), bố cục dọc hoặc bảng HTML để bề rộng tự nhiên gần 16 cm khổ chữ và không bị thu nhỏ; bản đồ DDR, layout
QSPI, phân lớp driver và bảng nguồn đích dùng bảng thay cho chuỗi hộp mũi tên; sơ đồ QSPI ghi đúng token lỗi của
`viettel_sovra_rocket.env`; sơ đồ DDR ghi kết thúc Kernel mẫu 0x81EB9C00 và khoảng trống 1,27 MiB tới DTB.

`input/docs.config.yaml` có `acronym_ok` cho các từ viết hoa là trạng thái hoặc tên thanh ghi. Lint còn cảnh báo thuật ngữ
("luồng", "ngắt") ở mức warning; chúng là việc biên tập, không chặn build.

Điểm còn phải xác nhận theo nguồn, đã ghi trong từng test: thông điệp log chuẩn của U-Boot v2024.01 khi FDT không hợp lệ;
`sf probe 0:0` có tới PS QSPI qua driver zynqmp-qspi hay không; hành vi khi cả hai bản Environment bị xoá; alignment 4 KiB
cho Kernel và initramfs trong UT-MEM-003 là giả định dự thảo; tên thanh ghi và opcode của RoT/CSU trong các test SEC lấy từ
README và S4, chưa có ICD.

### Secure boot với RoT và sơ đồ mailbox ngày 2026-11-23

Bootflow sản phẩm được trình bày là secure boot; raw QSPI `cp.b` rồi `booti` chỉ còn là baseline phát triển. Căn cứ RoT lấy
từ repo `working/rot`: `docs/HDSD_RoT_BootService.md`, `include/rot/mbx/mbx_proto.h`, `include/rot/sec/sec_profile.h`,
`src/sec/sec_profile.c` và profile `configs/sovra/sovra.dts` (profile_id 3: FSBL, SPL, bundle {OpenSBI, U-Boot, DTB}, KERNEL).

Sơ đồ nằm ở `diagram/`, đặt tên theo tài liệu và thứ tự hình. Render bằng engine qua `script/render_diagrams.sh <tên file>`:
200 DPI, cùng font và house style; PNG được chép về `diagram/`.

| Hình | Nội dung | Thay đổi |
|---|---|---|
| s3_1 | Chuỗi secure boot: stage, privilege mode, boot state RoT | Vẽ lại, thêm thang boot state và request |
| s3_6 | Trình tự raw QSPI baseline | Render lại ở 200 DPI (bản cũ 651 px bị phóng mờ) |
| s3_7 | Chuỗi tin cậy và phạm vi hai lớp xác thực | Vẽ lại; hai lớp đều bắt buộc |
| s3_8 | Trình tự secure boot toàn hệ thống | Mới, PlantUML |
| s3_9 | Kết nối U-Boot, mailbox, RoT-FW, DDR | Mới |
| s4_4 | Chuỗi FIT tới bootm | Sửa nhãn đè lên node |
| s4_5 | State machine kênh mailbox | Mới |
| s4_6 | Một giao dịch `rot_submit` | Mới, PlantUML |
| s4_7 | Secure boot trong U-Boot tới `bootm go` | Mới |
| s4_8 | Bố cục FIT và dữ liệu RoT đọc | Mới |

S3 đổi mục "Kiến trúc mục tiêu cho image được xác thực" thành "Kiến trúc secure boot với RoT"; bảng quyết định có thêm dòng
"Quyền báo step 3". S4 có mục mới "Thiết kế secure boot với RoT trong U-Boot" với bảng bước và điều kiện đạt. Đoạn giới hạn
trong "Manifest và giao tiếp CSU" tách hai ý: FIT_META bị từ chối chặn chính step 3; FIT Linux không thể là FIT_META vì
KERNEL và INITRD không phải member của bundle.

Kết quả: lint 0 lỗi, 8 DOCX OK, 8 PDF/272 trang, 202 ID, 338 liên kết, audit artifacts PASS, trace 0 khoảng trống.
Bản sao trước khi sửa: `/tmp/vm_diagram_backup_20261123/`.

Quyết định của chủ thiết kế cùng ngày, đã đưa vào ID, test và sơ đồ:

1. Bám bản release của RoT: REPORT_STAGE_COMPLETE là giao dịch mailbox đầu tiên của U-Boot, sau đó mới GET_VERSION,
   GET_BOOT_STATE, VERIFY_IMAGE. Sửa SR-SEC-008, DD-SEC-011, ST-SEC-008, IT-014, UT-SEC-011.
2. U-Boot là bên báo step 3, qua driver CSU/mailbox của U-Boot; OpenSBI không dùng mailbox.
3. RoT xác thực toàn bộ file FIT Linux (Kernel, DTB, initramfs): FIT được ký thêm RoT manifest bằng
   `rot/tools/release/rot_image_sign.py` với image_type KERNEL (0x07), load_address = entry_address = fit_addr. File ký có
   dạng header 0x40, chữ ký 0x40, FIT; U-Boot copy cả file tới fit_addr - 0x80, gửi VERIFY_IMAGE với ADDR1 = fit_addr - 0x80,
   PASS rồi mới `bootm fit_addr#conf`. RoT không phân tích FIT, chỉ hash byte. Chữ ký FIT của U-Boot thành lớp tùy chọn.
   Sửa DD-SEC-004, SR-SEC-001 (tiêu chí), ST-SEC-001, IT-010 và các bước ST-SEC-002/003.

Cũng đổi UR-001 (FIT đã ký, chỉ boot sau xác thực), SR-BOOT-003 (raw QSPI là profile phát triển), SR-BOOT-008 (sản phẩm dùng
FIT và bootm sau RoT verify), AD-001 (RoT bắt buộc trong profile sản phẩm) và ST-BOOT-008. `acronym_ok` thêm tên opcode.

Điều kiện phía RoT còn chặn, cần gửi nhóm RoT: FIT_META ở step 3 bị policy từ chối; `configs/sovra/prj.conf` đặt
ROT_MAX_IMAGE_LEN 64 KiB và window 128 KiB tại 0x10000000, không chứa được FIT hàng chục MiB trong DDR; cần xác nhận payload
KERNEL được phép là FIT và thời gian xử lý tối đa của một request đủ hash cả FIT.

Kết quả cuối: lint 0 lỗi, 8 DOCX OK, 8 PDF/273 trang, 202 ID, 338 liên kết, audit artifacts PASS, trace 0 khoảng trống.

### Cập nhật theo tài liệu RoT_VerifyImage_Explaination ngày 2026-11-25

Nguồn mới: `rot/docs/RoT_VerifyImage_Explaination.md`, chép vào `input/` để có hash trong audit. Thay đổi:

- Tham chiếu: mọi tài liệu trừ S1 có bảng "Tài liệu tham chiếu" với ROT1 (HDSD Boot Service), ROT2 (tài liệu mới),
  ROT3 (source RoT-FW), ROT4 (công cụ ký); `ROT_REFERENCES` trong `sovra_legacy.py`, trích dẫn bằng `[[ref:ROTn]]`.
- Công cụ ký chính thức: `tools/make_manifest.py` rồi `tools/sign_image.py`; `tools/release/rot_image_sign.py` là bản gộp.
  Sửa khối lệnh trong S4, DD-SEC-004, sơ đồ s4_4 và s4_8.
- Độ dài vùng header không còn ghi cứng 0x80: region_len = 0x40 + public key nếu đính kèm + 0x40 (0x80 hoặc 0xA0);
  U-Boot đọc header ở đầu file trên QSPI để tính. Sửa DD-SEC-004, ST-SEC-001, IT-010, ST-BOOT-008, bảng bước S4,
  sơ đồ s3_8, s3_9, s4_7, s4_8.
- Thử lại sau FAIL: RoT cho phép (boot state không đổi, vùng đã mở khóa); sản phẩm quyết định; mỗi lần nạp lại và đi
  qua RoT; không chuyển sang image dự phòng. Sửa DD-SEC-010 (README và DD), node lỗi s4_7, bảng quyết định S3.
- Phân loại ERR_CAT thành ba nhóm (firmware, cách gọi, phía RoT) và hành động của U-Boot: bảng mới
  `dd_rot_error_classes` trong S4, DD-SEC-010.
- Khóa vùng nhớ: vùng đang kiểm tra bị khóa ghi, ghi nhầm gây lỗi bus; PASS mà chạy code khác là do cache. Thêm vào
  DD-SEC-008 và đoạn phạm vi trong S3 (U-Boot chỉ dùng REPORT, GET_VERSION, GET_BOOT_STATE, VERIFY_IMAGE START=0).
- Bảng quyết định S3 thêm "Boot profile SOVRA" (tài liệu mới lấy ví dụ FSBL, U-Boot, OpenSBI, kernel, khác sovra.dts)
  và "Thử lại sau VERIFY_IMAGE FAIL".
- `acronym_ok` thêm tên ERR_CAT; `analysis/UBOOT_ERROR_HANDLING_CATALOG.md` cập nhật (MBX-20, FIT-03, A12, bảng quyết định).

Kết quả: lint 0 lỗi, 8 PDF/280 trang, 202 ID, 338 liên kết, audit artifacts PASS, trace 0 khoảng trống.
Bản sao trước khi sửa: `/tmp/vm_backup_20261125/`.

## 2026-11-25: bản draw.io cho hình

- Thêm `diagram/drawio/` gồm 18 file `.drawio` sửa được (15 Graphviz, 3 sequence PlantUML) và README.
- Script `script/diagrams_to_drawio.py`: Graphviz dàn trang bằng `dot -Tjson` với cùng font, cỡ chữ như engine; bảng
  HTML được đo lại bằng Chrome headless để không cắt chữ; sequence diagram tự dàn lifeline, bar, frame, note.
  Không ghi đè `.drawio` đã có trừ khi có `--force`. PNG trong tài liệu vẫn render từ `.dot`/`.puml`.

## 2026-11-25: tách hình S2.1

- S2.1 (`diagram/s2_1.dot`) giờ là U-Boot trong hệ thống SOVRA theo thiết kế secure boot: RoT-FW qua boot mailbox,
  FIT đã ký trên PS QSPI, DDR dùng chung, `bootm` khi PASS. Thêm S2.2 (`diagram/s2_2.dot`) mô tả baseline raw QSPI
  (`boot_qspi`, `cp.b`, `booti`) với địa chỉ thật từ `viettel_sovra_rocket.env` và phần chưa có.
- Tài liệu SR mục Bối cảnh hệ thống: đoạn mô tả, bảng ranh giới thêm RoT-FW và DDR, hình baseline kèm đoạn giải thích.
- Bản draw.io: tạo lại `s2_1.drawio`, thêm `s2_2.drawio`. Pipeline: lint 0 lỗi, 8 PDF 282 trang, audit PASS, 0 trace gap.

## 2026-11-25: đồng bộ tài liệu test với spec secure boot

- Viết lại theo thiết kế đã chốt: AT-001 (FIT đã ký, RoT PASS rồi `bootm`; chuyển BLOCKED), AT-006 (RoT bắt buộc,
  chữ ký FIT của U-Boot tùy policy), ST-ERR-005 (timeout boot mailbox RoT, ABORT), IT-015 (Image Loader nạp file FIT
  đã ký RoT, region_len 0x80/0xA0, load_address bằng fit_addr, parse FIT chỉ sau PASS; tool ký chính thức).
- Bổ sung bước kiểm: region_len 0xA0 (ST-SEC-001, IT-015, UT-SEC-001), load_address khác fit_addr và không ghi vùng
  FIT từ PASS tới khi `bootm` copy xong (ST-SEC-002, UT-SEC-001, UT-SEC-008), log STATUS/ERR_CAT/info theo nhóm lỗi
  (ST-SEC-003, UT-SEC-005), giới hạn image 64 KiB và window RoT (ST-SEC-006), thử lại N lần (ST-SEC-007, UT-SEC-010).
- Lý do BLOCKED của nhóm RoT cập nhật: driver mailbox mới chạy cosim, RoT-FW giới hạn image KERNEL 64 KiB và window.
- Pipeline: lint 0 lỗi, 8 PDF 283 trang, audit PASS, 0 trace gap. Tiêu đề SR-SEC-001..005 và test tương ứng vẫn dùng
  chữ "CSU" (khớp nhau, chưa đổi).

## 2026-11-25: bootflow.drawio

- `diagram/drawio/bootflow.drawio`: flowchart bootflow riêng U-Boot (không SPL), vẽ lại bằng skill
  `diagram/drawio/standard-flowchart`: một lưu đồ logic (1 Start), 5 trang A4 nối bằng off-page connector, metadata
  flowType/connectorRole/linkId, Arial 14. `validate_flowchart.py`: PASS, 0 lỗi, 0 cảnh báo. Sinh bằng
  `script/bootflow_drawio.py`. Trạng thái DRAFT, chưa nghiệm thu người dùng, chưa đưa vào PDF.

## 2026-11-25: skill standard-flowchart v1.1

- Chuẩn hóa `diagram/drawio/standard-flowchart` lên v1.1 (bản 1.0 sao lưu ở /tmp/standard-flowchart.v1.0.bak):
  viền mọi hình và đường nối đen #000000; màu chỉ ở nền, gán theo vai trò khối (bảng 5.2); Process và Predefined Process
  bo góc (absoluteArcSize=1, arcSize=16); nhãn nhánh không nền, đặt cạnh đường (dọc: bên phải, ngang: phía trên, x=-0.4).
  Cập nhật SKILL.md, references/, assets/example.drawio, scripts/validate_flowchart.py (lỗi nếu viền/đường không đen,
  Process không bo góc, nhãn có nền hoặc nằm đè đường; cảnh báo màu sai vai trò, cặp connector khác màu).
- `bootflow.drawio` sinh lại theo v1.1: validator PASS 0 lỗi 0 cảnh báo.
- `diagram/drawio/flowchart_skill.md` (bản quy định gốc 1.0) chưa sửa theo v1.1.

## 2026-11-25: quy ước tên file draw.io

- Hình trong tài liệu: `<mã hình>_<caption bỏ dấu, nối _>.drawio`; hình chưa vào tài liệu chỉ dùng tên hình (`bootflow.drawio`).
  Đã đổi tên 19 file trong `diagram/drawio/`. `script/diagrams_to_drawio.py` đặt tên theo caption lấy từ `yaml/*.yaml`,
  cảnh báo khi tên cũ khác caption hiện tại, không tự đổi tên.

## 2026-11-25: skill standard-flowchart v1.2 (màu)

- 4 nền nhạt, chữ trong khối in đậm cùng tông đậm: xanh dương #DAE8FC/#1F4E79 (xử lý), xanh lá #D5E8D4/#1E5631
  (thành công), cam #FFE6CC/#A04000 (lỗi), vàng #FFF2CC/#7F6000 (chờ, thủ công, chưa tích hợp/TBD, ghi chú); tương
  phản 5,26 đến 6,98:1. Bỏ đỏ và xám. Viền, mũi tên đen; nhãn đường nối chữ thường đen. Bản 1.1 sao lưu ở
  /tmp/standard-flowchart.v1.1.bak. Validator báo lỗi nếu nền ngoài 4 màu, chữ sai màu cặp, chữ không đậm.
- Sinh lại `bootflow.drawio` (PASS 0/0) và `s2_1_..._draft.drawio` (0 lỗi hình thức) theo v1.2.

## 2026-11-25: áp STD-FLOWCHART-01 v1.2 cho toàn bộ hình

- 15 nguồn `diagram/*.dot` chuyển bằng `script/restyle_dot_v12.py` (chạy lại không đổi gì thêm): nền theo vai trò
  (xanh dương baseline/dữ liệu, vàng chưa tích hợp/TBD/RoT mục tiêu, xanh lá thành công, cam lỗi), chữ khối in đậm
  `fontname="Arial Bold"` trên từng node (cờ `-Nfontname` của engine ghi đè `node [...]` mặc định), bảng HTML in đậm
  cùng tông, viền/mũi tên/nhãn cạnh đen, cluster không nền. Sửa chú thích màu trong comment `.dot`.
  Bản gốc: /tmp/restyle/orig (s3_1 có node U-Boot đổi sang xanh dương trước khi chuyển).
- PlantUML: house style `doc_generator/tech-docs/assets/plantuml_style.iuml` chuyển sang bảng màu v1.2 (bản gốc
  /tmp/restyle/plantuml_style.iuml.orig); áp cho s3_6, s3_8, s4_6.
- Render lại 18 PNG bằng engine; sinh lại 19 file draw.io (`diagrams_to_drawio.py` đọc fontname Bold, nhãn cạnh
  không nền, sequence dùng màu v1.2); xóa bản `_draft` của S2.1.
- AD: ghi chú "Quy ước hình" viết lại theo v1.2. Build: lint 0 lỗi, 8 PDF 284 trang, audit PASS, 0 trace gap.

## 2026-11-26: skill v1.3, vẽ lại hình, hình bảng thành bảng

- Skill `standard-flowchart` v1.3 (bản 1.2 ở /tmp/standard-flowchart.v1.2.bak): nhãn đường nối cách đường tối thiểu
  8 px (validator báo lỗi nếu spacing nhỏ hơn); dữ liệu dạng bảng đưa vào bảng tài liệu; mục 8 quy trình vẽ lại hình;
  mục 9 quy định cho sequence, sơ đồ khối, máy trạng thái; validator có `--kind flowchart|block|sequence|state`.
- s3_3, s3_4, s3_5, s4_1, s4_8 chuyển thành bảng trong `input/sovra_legacy.py` (id giữ như figure cũ; s3_4 tách hai
  bảng PS QSPI và SPI NOR). Bản trước khi sửa: /tmp/restyle/sovra_legacy.before_tables.py.
- 14 hình còn lại vẽ lại từ đầu trên draw.io bằng `script/figures_drawio.py` + `script/drawio_fig.py`; draw.io là nguồn,
  PNG xuất bằng `script/export_drawio_png.py`. Nguồn `.dot`/`.puml`/`.svg` cũ chuyển vào `diagram/legacy_src/`.
- Theo quyết định 2026-11-26 (bỏ SPL, step TBD): s3_1, s3_7, s3_8 vẽ chuỗi FSBL, OpenSBI, U-Boot, Linux; caption mới;
  thêm ghi chú ngay sau s3_1. Câu chữ spec về step 3 giữ nguyên.
- Bề rộng hình đặt theo kích thước thật (chữ khoảng 8–9 pt); s4_3, s4_7 bị giới hạn chiều cao 20 cm.
- `bootflow.drawio` sinh lại với khoảng cách nhãn mới. Validator PASS cho 14 hình và bootflow; build lint 0 lỗi,
  8 PDF 284 trang, audit PASS, 0 trace gap.
