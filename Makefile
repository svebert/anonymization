PYTHON ?= python
PIP ?= pip

.PHONY: install install-all engines-up engines-down test benchmark

install:
	$(PYTHON) -m venv .venv
	. .venv/bin/activate && $(PIP) install -e .[dev]

install-all:
	. .venv/bin/activate && $(PIP) install -e .[dev,spacy,flair,presidio]
	. .venv/bin/activate && $(PYTHON) -m spacy download de_core_news_sm

engines-up:
	docker compose up -d tide philter

engines-down:
	docker compose down

test:
	. .venv/bin/activate && pytest

benchmark:
	. .venv/bin/activate && PYTHONPATH=src $(PYTHON) -m anonymization.cli --texts 250
