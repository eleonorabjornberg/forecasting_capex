PY ?= .venv/bin/python

data:
	$(PY) -m capex.build

test:
	$(PY) -m pytest -q

.PHONY: data test
