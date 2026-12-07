---
name: standard-flowchart
description: Create, redraw, edit, review, or validate flowcharts and other document figures (sequence diagrams, block or context diagrams, state machines) as editable draw.io files according to STD-FLOWCHART-01. Use for workflow diagrams, process maps, decision flows, swimlanes, quy trình, sơ đồ luồng, lưu đồ, flowchart, vẽ lại hình trong tài liệu, or requests to convert textual steps into diagrams. Tabular data goes to document tables, not figures. Do not use for circuit diagrams.
metadata:
  version: '1.3'
  standard: STD-FLOWCHART-01
  effective-date: '2026-11-25'
---

# Standard Flowchart Skill

## Mục tiêu
Tạo lưu đồ đúng nghiệp vụ, dễ đọc, nhất quán và có thể chỉnh sửa bằng draw.io. Áp dụng cho tài liệu nội bộ; ưu tiên tính chính xác hơn trang trí. Không tự thêm bước, điều kiện, vai trò hoặc kết quả nghiệp vụ chưa được cung cấp.

## Nguồn quy định
- Đọc [flowchart-standards.md](references/flowchart-standards.md) trước khi tạo hoặc kiểm tra lưu đồ.
- Khi tạo/sửa `.drawio`, đọc [drawio-implementation.md](references/drawio-implementation.md) và tham khảo [example.drawio](assets/example.drawio).
- Dùng [validate_flowchart.py](scripts/validate_flowchart.py) khi có môi trường Python 3; không cần thư viện ngoài.
- Quy định STD-FLOWCHART-01 là bắt buộc. Các giá trị bố cục bổ sung chỉ là mặc định triển khai, không phải quy định gốc. Không âm thầm bỏ qua mâu thuẫn; nêu rõ ngoại lệ cần người sở hữu quy trình phê duyệt.

## Quy trình thực thi bắt buộc

### 1. Phân tích yêu cầu
Khi vẽ lại hình có sẵn, làm theo mục 8 của quy định: xác định thông điệp, chọn loại hình theo mục 9, bố cục lại từ đầu; dữ liệu dạng bảng đưa vào bảng tài liệu thay vì vẽ hình.
Xác định phạm vi, đầu vào/đầu ra, Start, End, các bước xử lý, điểm quyết định, điều kiện nhánh, vòng lặp, subprocess và vai trò nếu có. Đọc tệp nguồn trước khi suy luận. Giữ nguyên tên tín hiệu, biến, mã nghiệp vụ và thuật ngữ chuyên ngành. Không coi thiếu thông tin là điều kiện Fail. Nếu thông tin thiếu ảnh hưởng đến logic, hỏi đúng điểm còn thiếu; nếu vẫn tạo bản nháp, ghi rõ giả định ngoài sơ đồ và đánh dấu trạng thái DRAFT. Không phát minh nhánh hoặc kết quả.

### 2. Xây dựng mô hình logic trước khi vẽ
Lập danh sách node (id, loại, nhãn, trạng thái, vai trò nếu có) và edge (source, target, nhãn điều kiện nếu có). Mỗi lưu đồ có đúng một Start, ít nhất một End. Mọi Process có đúng 1 vào/1 ra; Decision đúng 1 vào, ít nhất 2 ra có nhãn khác nhau, đầy đủ và không mâu thuẫn. Mặc định dùng câu hỏi nhị phân Có/Không; các nhãn Pass/Fail, Approved/Rejected chỉ dùng nếu phù hợp ngữ cảnh. Nếu nhiều nhánh hội tụ, dùng connector phù hợp hoặc tái cấu trúc có căn cứ để không tạo Process nhiều cổng vào; không thêm điều kiện giả. Mọi node nghiệp vụ phải truy cập được từ Start, mọi nhánh phải đến End hoặc quay lại bước trước theo logic nguồn. Vòng lặp không có lối thoát phải báo lỗi hoặc nêu ngoại lệ cần phê duyệt. Với connector qua trang, kiểm tra cặp và trang đích trên toàn bộ tài liệu.

### 3. Chuẩn hóa văn bản và ký hiệu
Chọn hình đúng chức năng theo bảng chuẩn. Process bắt đầu bằng động từ + danh từ; Decision là câu hỏi; mỗi node tối đa 2 dòng hiển thị. Gắn nhãn tất cả nhánh Decision. Start/End phải nhận biết được bằng văn bản, không chỉ bằng màu. Không dịch tên tín hiệu hoặc thuật ngữ nếu làm đổi nghĩa. Ngôn ngữ theo yêu cầu/nguồn, thống nhất trong một lưu đồ.

### 4. Thiết kế bố cục
Chọn một hướng chính TB hoặc LR theo kích thước trang. Đặt luồng chính trên trục, nhánh phụ ở bên, vòng lặp đi ngoài cụm node. Align/Distribute, kích thước và font đồng nhất cho node cùng loại, chừa lề. Đường orthogonal màu đen có mũi tên đặc, tránh chồng lấn; bật Line Jump dạng arc khi giao cắt. Nhãn đường nối không nền, đặt cạnh đường và cách đường tối thiểu 8 px (đoạn dọc: bên phải; đoạn ngang: phía trên), gần Decision, không chạm hay che đường, mũi tên. Viền mọi hình màu đen; Process và Predefined Process bo góc tròn bán kính cố định. Chỉ dùng 4 màu nền nhạt (xanh dương, xanh lá, cam, vàng) gán theo vai trò khối (bảng 5.2 của quy định); chữ trong khối in đậm, cùng tông đậm của nền (xanh lá nhạt đi với xanh lá đậm); nhãn đường nối chữ thường màu đen. Nếu phức tạp, tách subprocess hoặc trang có connector thay vì thu nhỏ chữ khó đọc. Mỗi lưu đồ vừa 1 A4 hoặc màn hình chuẩn.

### 5. Tạo sản phẩm
Mặc định tạo `.drawio` XML không nén, chỉnh sửa được, không chỉ ảnh hoặc Mermaid. Nếu người dùng chỉ muốn review, không sửa nguồn khi chưa yêu cầu. Nếu chỉ có khả năng trả văn bản, cung cấp XML đầy đủ trong code block và hướng dẫn lưu `.drawio`, không tuyên bố đã tạo tệp. Nếu cần preview, xuất từ chính file draw.io nếu môi trường hỗ trợ, không dùng ảnh tự sinh thay cho sơ đồ có logic chính xác. Giữ bản gốc khi chỉnh sửa nếu không được yêu cầu ghi đè.

### 6. Kiểm tra và sửa
1. Chạy `python scripts/validate_flowchart.py [--kind flowchart|block|sequence|state] path/to/output.drawio` từ thư mục skill (hoặc đường dẫn tuyệt đối). Exit 0: không phát hiện lỗi tự động; exit 1: có lỗi; exit 2: không đọc/kiểm tra được định dạng.
2. Sửa lỗi, chạy lại. Nếu không chạy được, kiểm tra thủ công và ghi rõ hạn chế. Không ghi PASS nếu chưa chạy.
3. Mở/render bằng draw.io nếu có thể. Kiểm tra hình khối, đường gấp khúc, giao cắt, Line Jump, nhãn, vùng trắng, độ dài thực tế, cỡ chữ A4, màu và khả năng hiểu khi in đen trắng. Kiểm tra connector, vòng lặp và tính đúng nghiệp vụ so với nguồn.
4. Không tự nhận đã đạt tiêu chí người mới hiểu >80% nếu chưa có người đánh giá thực tế. Ghi `Chưa nghiệm thu người dùng` nếu chưa kiểm chứng.

### 7. Trả kết quả
Cung cấp file `.drawio` (và preview nếu được yêu cầu/có khả năng), mô tả ngắn phạm vi, các giả định hoặc điểm chưa xác nhận, kết quả kiểm tra tự động và những kiểm tra thủ công chưa thực hiện. Chỉ gọi là sẵn sàng nghiệm thu khi không còn lỗi đã biết; phê duyệt cuối cùng do người soạn/chủ quy trình. Không tự đưa tài liệu lên dịch vụ bên ngoài.

## Tiêu chí ưu tiên
Tính đúng nghiệp vụ → logic khép kín → ký hiệu đúng → khả năng đọc → nhất quán màu sắc. Nếu không thể đồng thời thỏa mọi quy định, báo rõ vi phạm và đề xuất phương án, không tự tuyên bố đạt chuẩn.
