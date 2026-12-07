# Repo HW - Makefile theo chuẩn bàn giao CI/CD.
# make lint: Verilator lint toàn thiết kế. make ut: mỗi tb/<ID>.sv là một test block-level,
# in "<ID> PASS" hoặc "<ID> FAIL: ..." và lệnh trả mã khác 0 khi có test lỗi.
BUILD := build
TB    := $(wildcard tb/*_UT_*.sv)

.PHONY: lint ut clean
lint:
	verilator --lint-only -Wall -f rtl/files.f --top-module npu_top

ut: lint
	@mkdir -p $(BUILD)/ut; rc=0; \
	for t in $(TB); do id=$$(basename $$t .sv); \
	  verilator --binary --timing -Wno-fatal -f rtl/files.f $$t --top-module tb \
	    --Mdir $(BUILD)/ut/$$id -o sim >$(BUILD)/ut/$$id.build.log 2>&1 \
	    || { echo "$$id FAIL: build lỗi, xem $(BUILD)/ut/$$id.build.log"; rc=1; continue; }; \
	  $(BUILD)/ut/$$id/sim | tee $(BUILD)/ut/$$id.log; \
	  grep -q "^$$id PASS" $(BUILD)/ut/$$id.log || rc=1; \
	done; exit $$rc

clean:
	rm -rf $(BUILD)
