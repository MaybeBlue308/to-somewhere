# U-Boot unit-level host contracts

Chạy từ `V_model_working`:

```bash
python3 tests/run_unit_tests.py \
  --source-root /workspaces-ssd/khoand30/working/u-boot_working
```

Bộ test chỉ đọc source/configuration và kiểm 9 DD có trạng thái `BASELINE_MAPPED`.
Kết quả nằm trong `output/test-results/` dưới dạng JUnit XML và JSON summary.

PASS ở đây chỉ chứng minh source/config khớp hợp đồng đã ghi trong Detail Design. Nó không chứng minh build thành công,
Environment persistence sau reset, boot Linux trên board, hay hành vi phần cứng. Các kết luận đó vẫn cần test/evidence ở
mức integration, system hoặc acceptance.
