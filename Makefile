PY ?= python3
export PYTHONPATH := src
VENV := .venv

.PHONY: run setup test demo dashboard bench price clean

# ONE COMMAND: install pinned deps, run the full test suite, run demo + benchmark on sample data.
run: setup test demo

setup:
	$(PY) -m venv $(VENV)
	$(VENV)/bin/pip install -q --disable-pip-version-check -r requirements.txt
	-$(VENV)/bin/pip install -q --disable-pip-version-check -r requirements-oracle.txt

test:
	$(VENV)/bin/python -m pytest tests -q

demo:
	$(VENV)/bin/python -m bondengine demo

dashboard:
	$(VENV)/bin/python -m bondengine serve --port 8000

price:
	$(VENV)/bin/python -m bondengine price-file $(FILE)

bench:
	$(VENV)/bin/python -m bondengine demo --n 100000

clean:
	rm -rf $(VENV) artifacts .pytest_cache .hypothesis
