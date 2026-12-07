# STD-FLOWCHART-01 — Quy định tiêu chuẩn vẽ flowchart và hình trong tài liệu
Phiên bản 1.3 | Hiệu lực 26/11/2026 | Phạm vi: lưu đồ quy trình và mọi hình vẽ trong tài liệu nội bộ | Công cụ: draw.io web / VSCode extension.

Mục đích: thống nhất, dễ đọc, dễ hiểu, chuyên nghiệp. Nội dung dưới đây chuyển thể từ quy định người dùng cung cấp, giữ nguyên yêu cầu cốt lõi; tham chiếu ISO 5807 / ANSI theo tài liệu nguồn, không phải chứng nhận tuân thủ quốc tế độc lập.

Thay đổi so với 1.0: viền mọi hình và mọi đường nối màu đen; Process và Predefined Process bo góc tròn; nhãn nhánh đặt cạnh đường nối, không đè lên đường; màu nền gán theo vai trò khối (mục 5.2).
Thay đổi so với 1.2: nhãn trên đường nối cách đường tối thiểu 8 px; dữ liệu dạng bảng đưa vào bảng tài liệu, không vẽ thành hình; thêm quy trình vẽ lại hình (mục 8) và quy định riêng cho sequence diagram, sơ đồ khối, máy trạng thái (mục 9); PNG trong tài liệu xuất từ file draw.io.
Thay đổi so với 1.1: chỉ 4 màu nền nhạt (xanh dương, xanh lá, cam, vàng), bỏ đỏ và xám; chữ trong khối in đậm, màu cùng tông đậm của nền; lỗi dùng cam, chờ/thủ công/chưa tích hợp và ghi chú dùng vàng.

## 1. Ký hiệu
| Loại | Hình | Mục đích |
|---|---|---|
| Terminator | Bầu dục (ellipse) | Start / End |
| Process | Chữ nhật bo góc tròn | Hành động, xử lý |
| Decision | Thoi | Rẽ nhánh có điều kiện |
| Data (I/O) | Bình hành | Dữ liệu vào/ra |
| Predefined Process | Chữ nhật viền đôi, bo góc tròn | Quy trình con |
| On-page Connector | Tròn nhỏ có ký tự | Nối cùng trang |
| Off-page Connector | Ngũ giác home plate | Nối sang trang khác |

Đúng 1 Start, có thể nhiều End (ít nhất 1). Không dùng hình trang trí, 3D, đổ bóng, ngôi sao, đám mây cho nghiệp vụ.
Bo góc của Process dùng bán kính nhỏ cố định (8 px) để vẫn phân biệt rõ với Start/End hình bầu dục.

## 2. Luồng và kết nối
- Hướng chính trên xuống hoặc trái sang phải.
- Tất cả đường nối orthogonal, màu đen, có đầu mũi tên đặc; không chéo hoặc cong tự do.
- Hạn chế giao cắt; nếu không tránh được, dùng Line Jump dạng cung để biểu thị không liên kết.
- Nhãn trên đường nối (Có/Không, tên lệnh, dữ liệu...) không có nền và đặt **cạnh** đường, **cách đường tối thiểu 8 px**: đoạn dọc thì nhãn bên phải đường, đoạn ngang thì nhãn phía trên đường; nhãn nhánh đặt gần khối Decision. Nhãn không được chạm hoặc che đường, mũi tên, khối khác.

## 3. Bố cục
- Align/Distribute node cùng hàng/cột; kích thước đồng nhất cho node cùng loại/cấp.
- Một font, cỡ chữ nhất quán cùng loại, đọc được khi in A4.
- Chừa lề, không sát mép trang.

## 4. Văn bản và logic
- Process: động từ + danh từ. Decision: câu hỏi Có/Không. Tối đa 2 dòng mỗi node.
- Mọi nhánh Decision có nhãn rõ (Có/Không, Pass/Fail, Approved/Rejected...).
- Process đúng 1 vào/1 ra; Decision đúng 1 vào, ít nhất 2 ra.
- Không dead end: mọi nhánh đến End hoặc quay lại bước xử lý trước.

## 5. Màu sắc

### 5.1. Bảng màu
Chỉ dùng 4 màu nền nhạt. Chữ bên trong khối **in đậm**, cùng tông với nền nhưng đậm (tương phản với nền ≥ 4,5:1).
Viền mọi khối và mọi đường nối màu đen `#000000`. Nhãn trên đường nối chữ thường, màu đen `#000000`.

| Màu | Nền (fill) | Chữ trong khối (bold) | Tương phản | Ý nghĩa |
|---|---|---|---|---|
| Xanh dương nhạt | #DAE8FC | #1F4E79 | 6,98:1 | Xử lý tiêu chuẩn, trung tính |
| Xanh lá nhạt | #D5E8D4 | #1E5631 | 6,72:1 | Thành công, được duyệt |
| Cam nhạt | #FFE6CC | #A04000 | 5,40:1 | Lỗi, thất bại, từ chối |
| Vàng nhạt | #FFF2CC | #7F6000 | 5,26:1 | Cảnh báo, chờ, can thiệp thủ công, chưa tích hợp/TBD; ghi chú |

Không dùng màu khác (kể cả đỏ, xám) cho khối. Một cặp nền/chữ luôn đi cùng nhau: khối nền xanh lá thì chữ xanh lá đậm.

### 5.2. Gán màu theo vai trò khối
| Khối | Màu |
|---|---|
| Start | Xanh dương |
| Process, Decision, Data, Predefined Process trên luồng thường | Xanh dương |
| End trung tính (không thành công cũng không lỗi) | Xanh dương |
| Process kết quả thành công, End kết thúc thành công | Xanh lá |
| Process hoặc Decision xử lý lỗi, End kết thúc thất bại | Cam |
| Bước chờ, cảnh báo, can thiệp thủ công, phần chưa tích hợp/TBD (kể cả End dừng ở thao tác thủ công) | Vàng |
| Connector (on-page, off-page) | Cùng màu với luồng chứa nó; hai đầu một cặp cùng màu |
| Ghi chú, chú giải | Vàng (shape note hoặc khung chữ nhật), chữ vàng đậm, không bắt buộc in đậm |
| Tiêu đề trang | Không nền, chữ đen in đậm |

Cùng vai trò dùng cùng màu xuyên suốt tài liệu; màu truyền tải ý nghĩa, không trang trí; không neon. Swimlane dùng một trong 4 nền nhạt, không lấn át nội dung. Nhãn chữ phải đủ nghĩa khi in đen trắng: End ghi rõ kết quả (ví dụ "Kết thúc: dừng boot"); phần chưa tích hợp ghi rõ bằng chữ hoặc nét đứt, không chỉ dựa vào màu vàng.

## 6. Flowchart phức tạp
- Mỗi lưu đồ vừa 1 trang A4 hoặc 1 màn hình chuẩn.
- Gom bước phức tạp thành Predefined Process và vẽ chi tiết ở lưu đồ riêng.
- On-page Connector thay đường dài; các điểm nối cùng cặp trùng ký tự.
- Off-page Connector ghi rõ trang đích (VD: Sang trang 2).

## 7. Checklist nghiệm thu
- [ ] Đúng loại hình (mục 9); dữ liệu dạng bảng đã đưa vào bảng tài liệu.
- [ ] Flowchart: đúng một Start và đủ End; logic không có đường cụt.
- [ ] Mọi nhánh Decision có nhãn; mọi nhãn đường nối nằm cạnh đường, cách đường tối thiểu 8 px, không che mũi tên.
- [ ] Đường nối màu đen, có mũi tên; giao cắt có Line Jump.
- [ ] Viền hình màu đen; Process/Predefined Process bo góc tròn.
- [ ] Màu nền đúng bảng 5.1 và đúng vai trò 5.2; chữ trong khối in đậm, đúng màu đậm đi cặp với nền.
- [ ] Hình đặt vào tài liệu ở cỡ thật vẫn đọc được (chữ in ra không nhỏ hơn khoảng 8 pt).
- [ ] Hiểu được khi in đen trắng.
- [ ] Người mới hiểu >80% nội dung chỉ bằng nhìn hình (cần người thật đánh giá).

## 8. Vẽ lại hình có sẵn
Mục đích là vẽ lại cho đúng và dễ đọc, không phải chỉ đổi màu hoặc định dạng hình cũ.

1. Đọc hình cũ và đoạn văn đi kèm trong tài liệu; viết ra một câu thông điệp chính của hình và người đọc của nó.
2. Chọn loại hình theo mục 9. Nếu nội dung là danh sách thuộc tính, layout bộ nhớ, map thanh ghi, ánh xạ nguồn và đích hay bất kỳ dữ liệu hàng–cột nào thì **không vẽ hình**: đưa vào bảng tài liệu cùng định dạng với các bảng khác.
3. Liệt kê nội dung bắt buộc (thành phần, bước, thông điệp, điều kiện) đối chiếu với spec; không thêm thông tin, không bỏ điều kiện lỗi. Chi tiết đã có trong văn bản hoặc bảng thì không lặp lại trong hình.
4. Giới hạn: mỗi khối tối đa 2 dòng; mỗi hình khoảng 12–15 khối hoặc 12–15 thông điệp; vượt thì tách hình hoặc gom thành quy trình con.
5. Bố cục lại từ đầu trên lưới: một trục chính, nhánh phụ một bên, khoảng cách đều; không chuyển tự động bố cục cũ.
6. Đặt bề rộng hình theo khổ nội dung A4 (khoảng 640–760 px ở cỡ chữ 14) để khi chèn vào tài liệu chữ không bị thu quá nhỏ; hình dài thì xếp dọc.
7. Xuất PNG từ chính file draw.io, xem trong PDF ở cỡ thật, sửa đến khi đạt checklist mục 7.

## 9. Quy định theo loại hình
Mục 1–5 áp dụng cho mọi loại hình. Quy tắc logic Start/End, Decision của mục 4 chỉ áp dụng cho flowchart.

| Loại hình | Dùng khi | Quy định riêng |
|---|---|---|
| Flowchart | Quy trình có bước và rẽ nhánh | Mục 1–4, 6 |
| Sequence diagram | Tương tác theo thời gian giữa hai bên trở lên | Participant là khối bo góc ở đầu cột; lifeline nét đứt đen; request nét liền, response nét đứt; nhãn thông điệp nằm trên mũi tên, cách mũi tên tối thiểu 6 px, căn từ phía bên gửi; tự gọi là vòng ngắn bên phải; khung alt/loop viền đen, tên khung in đậm; tối đa khoảng 15 thông điệp, đánh số nếu người đọc cần đối chiếu với văn bản |
| Sơ đồ khối, ngữ cảnh | Thành phần và giao tiếp giữa chúng | Khối bo góc; thành phần trung tâm có thể to hơn; giao tiếp là mũi tên vuông góc có nhãn dữ liệu hoặc giao thức; mũi tên hai đầu cho trao đổi hai chiều; nhóm (miền phần cứng, privilege mode) là khung không nền, viền đen, tên in đậm; phần chưa tích hợp nền vàng nét đứt |
| Máy trạng thái | Trạng thái và điều kiện chuyển | Trạng thái là khối bo góc (tên in đậm, tối đa 2 dòng); trạng thái ban đầu chỉ bằng chấm tròn đen; chuyển trạng thái là mũi tên có nhãn sự kiện hoặc hành động; trạng thái lỗi nền cam |

Người soạn chịu trách nhiệm cuối cùng về tính chính xác.
