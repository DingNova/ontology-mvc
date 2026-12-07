PYTHON ?= python3

.PHONY: verify benchmark report deliver all

verify:
	$(PYTHON) -m mvc verify
	$(PYTHON) -m pytest -q -p no:cacheprovider

benchmark:
	$(PYTHON) -m mvc benchmark

report:
	$(PYTHON) -m mvc report

deliver:
	$(PYTHON) -m mvc deliver

all: verify benchmark report
