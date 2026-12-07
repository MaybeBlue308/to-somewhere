# Module C - Makefile theo chuẩn bàn giao CI/CD (BBSOC_EVT_CICD_Module-CI-Standard).
# CI đặt CICDX_JUNIT, CICDX_COVERAGE, CICDX_COVERAGE_HTML; chạy tay thì dùng giá trị mặc định dưới đây.
CICDX_JUNIT         ?= build/junit.xml
CICDX_COVERAGE      ?= build/coverage.json
CICDX_COVERAGE_HTML ?= build/coverage

CC     ?= gcc
CFLAGS += -std=c11 -O0 -g -Wall -Wextra -Werror --coverage -Isrc -Itests/stubs
LDLIBS += -lcmocka

BUILD  := build
SRC    := $(wildcard src/*.c)
STUBS  := $(wildcard tests/stubs/*.c)
UT     := $(patsubst tests/unit/%.c,$(BUILD)/ut/%,$(wildcard tests/unit/test_*.c))

.PHONY: all build ut it it-programs st-programs clean

all: build

build: $(SRC)
	@mkdir -p $(BUILD)
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror -Isrc -c $(SRC) -o $(BUILD)/module.o

# Mỗi file tests/unit/test_*.c là một nhóm CMocka, build thành một chương trình.
$(BUILD)/ut/%: tests/unit/%.c $(SRC) $(STUBS)
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) $^ -o $@ $(LDLIBS)

# UT: chạy mọi nhóm, gộp JUnit vào $(CICDX_JUNIT), coverage vào $(CICDX_COVERAGE).
# Lệnh trả mã khác 0 khi có test lỗi.
ut: $(UT)
	@rm -f $(BUILD)/ut/*.xml $(BUILD)/ut/*.gcda
	@mkdir -p $(dir $(CICDX_JUNIT)) $(dir $(CICDX_COVERAGE)) $(CICDX_COVERAGE_HTML)
	@rc=0; for t in $(UT); do \
	  CMOCKA_MESSAGE_OUTPUT=xml CMOCKA_XML_FILE=$$t.xml $$t || rc=1; \
	done; \
	{ echo '<?xml version="1.0" encoding="UTF-8"?>'; echo '<testsuites>'; \
	  for f in $(BUILD)/ut/*.xml; do sed -e '/<?xml/d' -e '/<\/*testsuites/d' $$f; done; \
	  echo '</testsuites>'; } > $(CICDX_JUNIT); \
	gcovr -r . --filter src/ --json $(CICDX_COVERAGE) --html-details $(CICDX_COVERAGE_HTML)/index.html \
	  --print-summary $(BUILD)/ut; \
	exit $$rc

# IT trên simulation: mỗi tests/it/<ID>.c thành build/it/<ID>.elf (theo trang ABI trong HW-CI-Data của repo phần cứng).
# Bỏ target này nếu module chưa có IT trên simulation.
RV_CC     ?= riscv64-unknown-elf-gcc
RV_CFLAGS ?= -march=rv64imac -mabi=lp64 -mcmodel=medany -O2 -nostdlib -nostartfiles -Wl,--no-warn-rwx-segments -Isrc
IT_ELF    := $(patsubst tests/it/%.c,$(BUILD)/it/%.elf,$(wildcard tests/it/*_IT_*.c))

$(BUILD)/it/%.elf: tests/it/%.c tests/it/crt0.S tests/it/link.ld $(SRC)
	@mkdir -p $(dir $@)
	$(RV_CC) $(RV_CFLAGS) -T tests/it/link.ld tests/it/crt0.S $< $(SRC) src/target/*.c -o $@

it-programs: $(IT_ELF)

# ST trên board: mỗi tests/st/<ID>.c thành build/st/<ID>.elf, cùng ABI với IT (crt0, linker script của tests/it/).
# Nạp và chạy trên board theo các bước ở HW-CI-Data của repo phần cứng; kết quả đọc qua UART.
ST_ELF    := $(patsubst tests/st/%.c,$(BUILD)/st/%.elf,$(wildcard tests/st/*_ST_*.c))

$(BUILD)/st/%.elf: tests/st/%.c tests/it/crt0.S tests/it/link.ld $(SRC)
	@mkdir -p $(dir $@)
	$(RV_CC) $(RV_CFLAGS) -T tests/it/link.ld tests/it/crt0.S $< $(SRC) src/target/*.c -o $@

st-programs: $(ST_ELF)

clean:
	rm -rf $(BUILD)
