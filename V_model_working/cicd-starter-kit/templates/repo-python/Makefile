# Module Python - Makefile theo chuẩn bàn giao CI/CD. CI đặt CICDX_JUNIT, CICDX_COVERAGE, CICDX_COVERAGE_HTML.
CICDX_JUNIT         ?= build/junit.xml
CICDX_COVERAGE      ?= build/coverage.json
CICDX_COVERAGE_HTML ?= build/coverage

.PHONY: ut clean
ut:
	@mkdir -p $(dir $(CICDX_JUNIT)) $(dir $(CICDX_COVERAGE))
	PYTHONPATH=src python3 -m pytest tests/unit -q --junitxml=$(CICDX_JUNIT) \
	  --cov=src/npu_tool --cov-branch --cov-report=json:$(CICDX_COVERAGE) --cov-report=html:$(CICDX_COVERAGE_HTML)

clean:
	rm -rf build .pytest_cache .coverage
