# Thin wrappers. `python demo.py` is the real entry point and works without make.
PYTHON ?= python

.PHONY: demo check collect test

demo:
	$(PYTHON) demo.py

check:
	$(PYTHON) demo.py --check

collect:
	$(PYTHON) demo.py --collect --rerun

test:
	$(PYTHON) -m pytest -q
