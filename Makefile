PYTHON ?= python3

.PHONY: build run install test lint

build:
	$(PYTHON) -m compileall -q src
	$(PYTHON) -B -c 'import src.main'

run:
	@$(PYTHON) -B -X utf8 -m src.main

install:
	$(PYTHON) -m pip install -r requirements-dev.txt

test:
	$(PYTHON) -B -X utf8 -m unittest discover -s tests -v

lint:
	$(PYTHON) -B -m flake8 src tests
