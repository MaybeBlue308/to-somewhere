# Tài liệu thiết kế

| Tài liệu | Nội dung | Mã ID |
|---|---|---|
| URS | Yêu cầu người dùng | `<IP>_UR_<nnnn>` |
| SRS | Yêu cầu hệ thống | `<IP>_SR_<nnnn>` |
| SAD | Kiến trúc, giao diện, memory map | `<IP>_AD_<nnnn>` |
| DDS | Thiết kế chi tiết từng hàm | `<IP>_DD_<nnnn>` |

Code ghi `@trace <ID>` ở chỗ hiện thực. Test ghi ID được kiểm ở cột `verifies` của các file `docs/*_Unit-Test-Specification_Vx.y.xlsx`, `*_Integration-Test-Specification_Vx.y.xlsx`, `*_System-Test-Specification_Vx.y.xlsx`. Báo cáo UTR, ITR, STR do CI sinh.

Tên file theo REPO-NAMING-STD: `MASANPHAM_GiaiDoan[_Module-Subsystem][_IPCore]_TenHoSo_Vx.y`, ví dụ
`BBSOC_EVT_NPU_System-Requirements_V0.1.docx`, `BBSOC_EVT_NPU_FW-Architecture_V0.1.docx`.
