# RULE V-Model — Thiết kế, kiểm chứng và porting U-Boot

## 1. Mục tiêu bắt buộc

Tài liệu thiết kế là nguồn sự thật chính. Tài liệu phải đủ rõ, chi tiết và có
thể kiểm chứng để từ đó:

1. sinh ra đặc tả kiểm thử tương ứng;
2. sinh ra hoặc hướng dẫn sinh mã kiểm thử;
3. sinh ra các artefact, cấu hình và bước porting cần thiết;
4. truy ngược được từ kết quả test về yêu cầu và thiết kế ban đầu.

Không được coi một tài liệu là hoàn tất chỉ vì đã có file PDF/DOCX. Mỗi mục
thiết kế phải có phát biểu hành vi, điều kiện đầu vào, đầu ra quan sát được,
nhánh lỗi, trạng thái triển khai và vị trí hiện thực hoặc lý do `TBD/BLOCKED`.

## 2. Chuỗi phân rã và mã kiểm chứng

| Tầng | Mã nguồn | Mục tiêu | Tài liệu kiểm thử bắt buộc |
|---|---|---|---|
| User Requirement | UR | Người dùng/hệ thống cần đạt gì | AT — `UR → AT` |
| System Requirement | SR | Hành vi hệ thống có thể đo được | ST — `SR → ST` |
| Software Architecture | AD | Phân rã và ranh giới khối phần mềm | IT — `AD → IT` |
| Software Detailed Design | DD | Thuật toán, dữ liệu, symbol và cấu hình hiện thực | UT — `DD → UT` |

Quy ước kiểm chứng công khai:

- `UR` phải được cover bởi ít nhất một `AT`.
- `SR` phải được cover bởi ít nhất một `ST` kiểm tra hành vi hệ thống.
- `AD` phải được cover bởi ít nhất một `IT` kiểm tra giao tiếp giữa các khối.
- `DD` có implementation baseline phải được cover bởi ít nhất một `UT`.
- ID ở cột `Kiểm chứng` phải tồn tại thật trong tầng tương ứng; không dùng ID ví
  dụ, ID treo hoặc mã ngoài module.

## 3. Điều kiện để thiết kế được xem là đủ rõ

Mỗi UR/SR/AD/DD phải có:

- ID duy nhất và tên hành vi cụ thể;
- quan hệ cha/con đầy đủ;
- input, output và trạng thái quan sát được;
- tiêu chí đạt có giá trị, ngưỡng, thời điểm hoặc điều kiện rõ ràng;
- hành vi lỗi, timeout, retry/fallback và điều kiện fail-closed nếu có;
- trạng thái `BASELINE_MAPPED`, `PARTIAL_TBD` hoặc `TARGET_BLOCKED`;
- vị trí mã, symbol, file cấu hình hoặc ghi rõ `TBD` khi chưa có implementation;
- `@dd`/`@trace <machine-id>` trong source khi DD được đánh dấu baseline.

Không dùng các tiêu chí chung như “output đúng theo mục tiêu”. Nếu chưa có giá
trị thiết kế được phê duyệt, ghi `TBD_PRODUCT` hoặc `TBD_HW` và đánh dấu test
`BLOCKED/NOT RUN`, không tự suy đoán để tạo PASS.

## 4. Từ test spec tới test code

Mỗi dòng test spec phải đủ thông tin để sinh một test skeleton và sau đó hoàn
thiện thành test chạy được:

- ID test là tên hàm, tên file hoặc entrypoint duy nhất;
- `verifies`/`Kiểm chứng` trỏ tới đúng ID thiết kế;
- precondition, input/vector, bước thực hiện, expected output/behavior và bằng
  chứng cần lưu;
- trạng thái `AUTOMATED_HOST`, `MANUAL`, `BLOCKED` hoặc `NOT RUN`;
- không ghi PASS nếu mới có stub, TODO hoặc chỉ kiểm tra sự tồn tại của file.

Cả S1–S4 và T1–T4 không hiển thị mục “Thông tin bổ sung” hoặc bảng “Tài liệu
tham chiếu” ROT1–ROT4. Test case truy ngược tới yêu cầu/thiết kế bằng trường
`verifies`/`Kiểm chứng`; các ghi chú kỹ thuật cần thiết nằm trong nội dung
thiết kế thay vì một bảng tham chiếu riêng.
Nội dung phát hành không nêu đường dẫn tuyệt đối của máy làm việc hoặc tên
tài liệu đầu vào. Vị trí mã trong DD chỉ dùng đường dẫn tương đối trong repo và
symbol cần kiểm chứng.

Generator có thể sinh skeleton, fixture, runner, Makefile target và manifest,
nhưng người phụ trách vẫn phải bổ sung assertion/harness thực sự. CI chỉ báo
PASS khi test đã được thu thập và thực thi.

## 5. Từ thiết kế tới artefact và porting

Thiết kế phải chỉ ra đủ dữ liệu để sinh hoặc lập kế hoạch porting:

- board/config/defconfig, Device Tree và memory map;
- boot source, flash layout, địa chỉ, kích thước, alignment và ownership;
- driver/controller/bus/chip-select/partition;
- thứ tự build, dependency, firmware handoff và artifact hash;
- cấu hình bảo mật, key/FIT policy, timeout và nhánh lỗi;
- lệnh build, đóng gói, ký, flash, boot và bằng chứng cần thu.

Từ các trường này, công cụ có thể sinh file cấu hình, template patch, command
sequence hoặc checklist porting. Artefact sinh ra không thay thế việc review
thiết kế và không biến `TARGET_BLOCKED` thành implementation.

## 6. Gate trước khi phát hành

Chỉ chuyển sang bước tiếp theo khi tất cả gate đạt:

1. `design`: không dangling ID, không criteria chung/sai, mọi baseline DD có trace.
2. `traceability`: UR/ SR/ AD/ DD đều có coverage test theo quy ước ở mục 2.
3. `testspec`: từng test có vector, expected và verdict semantics rõ ràng.
4. `generation`: sinh được YAML/DOCX/PDF/XLSX và test skeleton không lỗi cấu trúc.
5. `precheck`: test được collect; test blocked được báo đúng trạng thái.
6. `CI`: chỉ kết luận PASS cho test đã chạy; CI/flash không tự chứng minh board boot.

Mọi thay đổi DD phải đồng bộ source mapping, YAML, tài liệu sinh ra, trace
matrix và patch upstream nếu có thay đổi source U-Boot. Thay đổi thuần CI/CD
không đưa vào patch upstream.

## 7. Nguyên tắc báo cáo

Báo cáo phải tách riêng:

- thiết kế đã phê duyệt;
- test spec đã sinh;
- test code đã hiện thực;
- test đã chạy và kết quả;
- porting/build/flash đã thực hiện;
- phần còn `TBD`, `BLOCKED`, `MANUAL` hoặc chưa có bằng chứng runtime.

Không gộp “có tài liệu”, “có test”, “test PASS” và “board boot thành công” thành
một trạng thái duy nhất.

## 8. Quản lý bản dự thảo và lịch sử sửa đổi

Bộ làm việc S1–S4 và T1–T4 vẫn mang metadata `Draft V0.1` và chưa có chữ ký
phê duyệt. Bản V0.1 đã được đóng băng tại `output/release_doc` theo yêu cầu
của chủ tài liệu. Thư mục này chỉ giữ 8 DOCX, 8 PDF, một XLSX trace và một
HTML, không tự tạo phê duyệt. Audit và manifest hash nằm ngoài thư mục release.
Trong suốt thời gian biên tập bản dự thảo, mỗi tài liệu chỉ có **một** dòng ở
“Lịch sử sửa đổi”, với nội dung đúng nguyên văn:

> Tạo mới tài liệu thiết kế U-boot theo chuẩn V-model

Sửa nội dung, sinh lại DOCX/PDF/XLSX hoặc chạy kiểm tra không tạo thêm dòng
lịch sử, không tự tăng phiên bản và không đổi ngày tạo của dòng này. Phiên bản
U-Boot, RoT, giao thức hay tài liệu tham khảo ghi trong nội dung là thông tin
kỹ thuật, không phải phiên bản phát hành của tài liệu V-model.

Sau khi đã đóng băng V0.1, mọi thay đổi nội dung tiếp theo phải mở phiên bản
tài liệu mới và thêm một dòng lịch sử mô tả thay đổi của phiên bản đó. Giữ
nguyên dòng lịch sử và nội dung của bản V0.1 đã lưu. Chỉ ghi trạng thái
`Đã duyệt` khi có thông tin phê duyệt thật; công cụ không được ghi đè bản đã
đóng băng.

## 9. Trình bày tài liệu

- S1–S4 và T1–T4 dùng tiếng Việt, khổ A4 dọc; lề trái 30 mm, phải 15 mm,
  trên và dưới 20 mm.
- Nội dung chính 14 pt, canh đều, thụt đầu dòng 1,27 cm, cách đoạn sau 6 pt,
  giãn dòng 1,15; bảng và chú thích hình 12 pt.
- Font của bộ đầu ra hiện hành là Liberation Serif theo cấu hình generator.
  Thay font phải sửa cấu hình nguồn và sinh lại toàn bộ đầu ra cùng một lần.
- Không giữ hai bản DOCX của cùng tài liệu trong một repo; bản PDF để đọc và
  bản DOCX/XLSX máy đọc phục vụ CI phải đồng bộ với cùng nguồn YAML.

## 10. Sơ đồ

- Giữ đúng tên block, nội dung kỹ thuật, hướng mũi tên; không thêm hoặc xóa
  block ngoài quyết định thiết kế đã được chốt.
- Dùng sơ đồ phẳng, nền trắng, font sans-serif rõ, các block thẳng hàng và chữ
  không chồng lấn; không dùng 3D, icon trang trí hay gradient phức tạp.
- Màu theo vai trò: user space vàng nhạt; kernel/framework xanh dương nhạt;
  driver/control cam nhạt; hardware/data xanh lá nhạt; IRQ/event/metadata tím
  nhạt; capture/video đỏ hoặc hồng nhạt khi có.
- Data path dùng nét liền; control/status/event có thể dùng nét đứt. File nguồn
  hình phải có mã `sX_Y` khớp hình trong tài liệu và giữ được khả năng sửa.
- Bản nguồn hiện tại dùng draw.io và xuất PNG cho DOCX/PDF. Yêu cầu lưu SVG
  theo tên `sX_Y.svg` còn cần thực hiện trước khi coi bộ hình đã đạt đầy đủ
  quy ước hình vẽ.
