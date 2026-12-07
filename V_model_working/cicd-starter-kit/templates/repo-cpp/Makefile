# Module C++ - Makefile theo chuẩn bàn giao CI/CD. CMake + CTest build, GoogleTest ghi JUnit.
CICDX_JUNIT         ?= build/junit.xml
CICDX_COVERAGE      ?= build/coverage.json
CICDX_COVERAGE_HTML ?= build/coverage
BUILD := build/cmake

.PHONY: ut clean
ut:
	@mkdir -p $(dir $(CICDX_JUNIT)) $(dir $(CICDX_COVERAGE)) $(CICDX_COVERAGE_HTML)
	cmake -S . -B $(BUILD) -DCMAKE_BUILD_TYPE=Debug >/dev/null
	cmake --build $(BUILD) -j4
	@rc=0; $(BUILD)/ut_ring --gtest_output=xml:$(abspath $(CICDX_JUNIT)) || rc=1; \
	gcovr -r . --filter src/ --json $(CICDX_COVERAGE) --html-details $(CICDX_COVERAGE_HTML)/index.html \
	  --print-summary $(BUILD); \
	exit $$rc

clean:
	rm -rf build
