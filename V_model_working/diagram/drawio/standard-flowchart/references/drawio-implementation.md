# Quy ước triển khai draw.io (STD-FLOWCHART-01 v1.3)

Nguồn tham chiếu kỹ thuật: https://www.drawio.com/docs/reference/file-format/ và https://www.drawio.com/docs/reference/diagram-generation/style-reference/.

## XML
Tạo `mxfile > diagram > mxGraphModel > root`, gồm cell id 0 và layer id 1. Mỗi node có `vertex="1"` và `mxGeometry` (x, y, width, height). Mỗi edge có `edge="1"`, source/target hợp lệ, `mxGeometry relative="1" as="geometry"`. Dùng ID duy nhất trong mỗi trang. Escape XML đúng quy cách. Không nén XML cho sản phẩm mới. Dùng các thuộc tính style tường minh thay vì theme có hiệu ứng trang trí.

## Style node
Common: `whiteSpace=wrap;html=1;shadow=0;glass=0;fontFamily=Arial;fontSize=14;fontStyle=1;strokeColor=#000000;strokeWidth=1.5;align=center;verticalAlign=middle;` + cặp `fillColor`/`fontColor` theo bảng dưới. `strokeColor` luôn là `#000000`; `fontStyle=1` (in đậm) cho mọi khối luồng.

| Màu | `fillColor` | `fontColor` |
|---|---|---|
| Xanh dương nhạt | `#DAE8FC` | `#1F4E79` |
| Xanh lá nhạt | `#D5E8D4` | `#1E5631` |
| Cam nhạt | `#FFE6CC` | `#A04000` |
| Vàng nhạt | `#FFF2CC` | `#7F6000` |

Ghi chú (flowType `note`): `shape=note;size=12;` hoặc chữ nhật, `fillColor=#FFF2CC;fontColor=#7F6000;strokeColor=#000000;`, chữ thường hoặc đậm, cỡ chữ có thể nhỏ hơn khối luồng. Tiêu đề trang: `text;` không nền, `fontStyle=1;fontColor=#000000;`. Arial 14 (px trong style), lề 40 và kích thước dưới đây là mặc định đề xuất, không phải yêu cầu gốc. Kiểm tra kích thước thực tế khi in.

| Loại | Style riêng | Kích thước tham khảo |
|---|---|---|
| Start/End | `ellipse;perimeter=ellipsePerimeter;` | 120×56 |
| Process | `shape=rectangle;rounded=1;absoluteArcSize=1;arcSize=16;` | 180×64 |
| Decision | `rhombus;perimeter=rhombusPerimeter;` | 180×100 |
| Data | `shape=parallelogram;perimeter=parallelogramPerimeter;` | 180×64 |
| Predefined Process | `shape=process;rounded=1;absoluteArcSize=1;arcSize=16;` | 180×64 |
| On-page Connector | `ellipse;perimeter=ellipsePerimeter;aspect=fixed;` | 40×40 |
| Off-page Connector | `shape=offPageConnector;` | 120×72 |

`absoluteArcSize=1;arcSize=16` cho góc bo bán kính 8 px không đổi khi đổi kích thước khối. Không bo góc Decision, Data, connector.

Nhãn Start/End: dùng `Start`, `End`, `Bắt đầu`, `Kết thúc` hoặc thêm hậu tố trạng thái cho End. On-page Connector dùng chữ cái hoặc mã ngắn; mỗi cặp một điểm gửi, một điểm nhận. Điểm nhận có thể tập hợp nhiều luồng nếu logic không mơ hồ; khi cần gộp luồng dùng một cặp riêng cho mỗi luồng hoặc làm rõ điểm hội tụ và kiểm tra thủ công. Off-page Connector ghi rõ đích. Không tạo thêm Start/End giả cho từng đoạn nối trang; phân biệt lưu đồ logic và trang vật lý, nghiệm thu toàn bộ liên kết nếu chia trang.

## Style edge
`edgeStyle=orthogonalEdgeStyle;rounded=0;curved=0;orthogonalLoop=1;jettySize=auto;html=1;endArrow=block;endFill=1;endSize=8;startArrow=none;jumpStyle=arc;jumpSize=8;strokeColor=#000000;strokeWidth=1.5;fontFamily=Arial;fontSize=14;fontStyle=0;fontColor=#000000;labelBackgroundColor=none;`

Nhãn đường nối giữ chữ thường (`fontStyle=0`) màu đen, khác chữ trong khối.

Chọn exitX/exitY/entryX/entryY hợp lý và waypoint nếu cần, tránh đường đi xuyên node. Bật jumpStyle trên mọi edge là mặc định thuận tiện; phải render để xác nhận giao cắt thật có hiệu ứng. Không biến góc đường nối thành đường cong.

### Nhãn nhánh đặt cạnh đường
Gắn nhãn trực tiếp vào edge (`value="Có"`), `labelBackgroundColor=none`, và thêm style vị trí theo hướng đoạn đầu của edge:

| Edge rời Decision | Thêm vào style | Kết quả |
|---|---|---|
| Đi xuống hoặc đi lên (exitY=1 hoặc 0) | `align=left;verticalAlign=middle;spacingLeft=10;` | Nhãn nằm bên phải đường, cách khoảng 8 px |
| Sang phải hoặc sang trái (exitX=1 hoặc 0) | `align=center;verticalAlign=bottom;spacingBottom=8;` | Nhãn nằm phía trên đường, cách khoảng 8 px |

`spacingLeft`/`spacingBottom` dưới 8 làm chữ dính vào đường; validator báo lỗi. Thông điệp trong sequence diagram dùng
`align=left;verticalAlign=bottom;spacingBottom=6;` và offset để nhãn bắt đầu gần bên gửi.

Với edge có nhãn, đặt `<mxGeometry x="-0.4" relative="1" as="geometry" />` để nhãn gần Decision. Edge không nhãn không cần các thuộc tính này. Render để chắc nhãn không chạm khối khác hoặc mũi tên.

## Metadata kiểm tra (quy ước bổ sung cho skill)
Khuyến nghị bọc node trong `<object id="n1" label="Bắt đầu" flowType="start"><mxCell ... vertex="1" parent="1">...</mxCell></object>` để script phân biệt Start, End và connector. Các flowType: start, end, process, decision, data, subprocess, onpage, offpage, note, swimlane. Với onpage đặt `connectorRole="send"` hoặc `"receive"`; nhãn trùng cặp. Với offpage dùng `connectorRole`, `linkId` trùng cặp toàn tài liệu và ghi đích rõ trên nhãn. Script có hỗ trợ suy luận một số kiểu node không metadata, nhưng có thể cần bổ sung metadata để kiểm tra chính xác. Không gắn metadata sai để vượt kiểm tra.

## Bố cục mặc định
A4 dọc `pageWidth=827;pageHeight=1169` hoặc ngang đảo chiều; pageScale=1; gridSize=10; lề tham khảo 40. Khoảng cách node dọc 50–70, ngang 60–100 (đủ chỗ cho nhãn nhánh nằm cạnh đường). Tăng kích thước đồng đều nếu cần, không giảm chữ quá mức. Với swimlane, kiểm tra tọa độ tương đối trong container. Kiểm tra preview trong draw.io; XML đúng không đồng nghĩa sơ đồ đọc tốt.

## Loại hình khác flowchart
Đặt loại hình để validator chỉ áp các quy tắc phù hợp: `python3 scripts/validate_flowchart.py --kind sequence file.drawio`
(`flowchart` mặc định, `block`, `sequence`, `state`). Với loại khác flowchart, validator bỏ quy tắc Start/End, số cổng
vào/ra và khả năng truy cập, vẫn kiểm màu, viền, chữ đậm, mũi tên, nhãn.

| flowType | Dùng cho | Style |
|---|---|---|
| `block` | Thành phần trong sơ đồ khối | như Process |
| `state` | Trạng thái | như Process |
| `initial` | Trạng thái ban đầu | `ellipse;aspect=fixed;fillColor=#000000;` 16×16, không nhãn |
| `participant` | Bên tham gia sequence | `shape=umlLifeline;perimeter=lifelinePerimeter;container=1;dropTarget=0;collapsible=0;size=<chiều cao đầu>;` + màu khối, lifeline đen |
| `frame` | Khung alt/loop | `shape=umlFrame;width=<rộng tab>;height=22;` viền đen, `fillColor` (tab) xanh dương, `swimlaneFillColor=none` |
| `group` | Khung nhóm trong sơ đồ khối | `rounded=1;absoluteArcSize=1;arcSize=16;fillColor=none;strokeColor=#000000;verticalAlign=top;align=left;fontStyle=1;fontColor=#000000;` |

## Xuất PNG cho tài liệu
Hình trong tài liệu là PNG xuất từ trang đầu của file `.drawio` (draw.io desktop: File > Export as > PNG, Zoom 250%,
Border 10, nền trắng; hoặc script xuất của dự án). Không vẽ lại cùng nội dung bằng công cụ khác để tránh hai nguồn.
