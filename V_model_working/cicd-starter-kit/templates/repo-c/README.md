# npu_queue (repo mẫu C)

Queue gửi job cho NPU: `npu_queue_init`, `npu_queue_submit` ghi doorbell qua HAL.

| Lệnh | Làm gì |
|---|---|
| `make build` | Build module |
| `make ut` | Unit test (CMocka), JUnit vào `$CICDX_JUNIT`, coverage vào `$CICDX_COVERAGE` |
| `make it-programs` | Build `tests/it/<ID>.c` thành `build/it/<ID>.elf` cho simulation |
| `make st-programs` | Build `tests/st/<ID>.c` thành `build/st/<ID>.elf` để chạy trên board |

Toolchain: gcc 13.3, CMocka 1.1.7, gcovr 8.6, riscv64-unknown-elf-gcc 16.1 (có sẵn trong image CI).
Đặc tả test: `docs/BBSOC_EVT_NPU_Unit-Test-Specification_V0.1.xlsx`, `docs/BBSOC_EVT_NPU_Integration-Test-Specification_V0.1.xlsx`,
`docs/BBSOC_EVT_NPU_System-Test-Specification_V0.1.xlsx`. Thiết kế: `doc/` (URS, SRS, SAD, DDS).
