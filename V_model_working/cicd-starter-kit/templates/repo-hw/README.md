# npu_counter (repo mẫu phần cứng)

Bộ đếm 4 bit có enable, dùng làm mẫu cho repo RTL.

| Lệnh | Làm gì |
|---|---|
| `make lint` | Verilator lint toàn thiết kế |
| `make ut` | Chạy từng testbench `tb/<ID>.sv`, in `<ID> PASS` hoặc `<ID> FAIL` |

Toolchain: Verilator 5.050 (có sẵn trong image CI).
Đặc tả test: `docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`. Thông tin cho CI dựng simulation và chạy board:
`docs/BBSOC_EVT_NPU_HW-CI-Data_V0.1.xlsx`.
