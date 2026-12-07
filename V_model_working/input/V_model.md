# V-model cho U-Boot SOVRA

| Phía đặc tả, thiết kế | Phía kiểm chứng đối ứng | Quan hệ chính |
|---|---|---|
| User Requirement (`UR`) | Acceptance Test (`AT`) | AT kiểm chứng nhu cầu vận hành của UR. |
| System Requirement (`SR`) | System Test (`ST`) | SR phân rã từ UR; ST kiểm chứng SR trên hệ thống. |
| Software Design (`AD`) | Integration Test (`IT`) | Software Design đáp ứng SR; IT kiểm chứng tương tác giữa thành phần. |
| Detail Design (`DD`) | Unit Test (`UT`) | DD chi tiết AD; UT kiểm chứng logic của module. |

Một UR có thể phân rã thành nhiều SR; một SR có thể được nhiều AD đáp ứng. Cùng nguyên tắc đó, AD có thể dẫn đến nhiều DD và một test có thể kiểm chứng nhiều mục cấp trên. Liên kết hai chiều được ghi trong YAML, Excel và HTML. Sự tồn tại của liên kết không xác nhận tính đúng đắn của thiết kế hay kết quả test.

Phạm vi hiện tại bắt đầu tại U-Boot sau handoff của firmware nền tảng và kết thúc tại Linux handoff hoặc nhánh dừng lỗi. Bốn User Requirement chỉ nêu kết quả cần có từ góc nhìn người dùng; boot source, định dạng image, bộ nhớ và giao tiếp bảo mật nằm ở các tầng SR/AD/DD. BootROM, FSBL, OpenSBI, RoT/CSU và Linux là các thành phần giao tiếp. Các khả năng eMMC, Ethernet và secure boot chỉ được đóng khi cấu hình sản phẩm, phần cứng và interface tương ứng được phê duyệt. Xem [README.md](README.md) để đọc 186 mục cụ thể và [WORKING.md](../WORKING.md) để tái sinh artifact.
