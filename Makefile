.PHONY: help install lint test dags run clean

help:
	@echo "Comandos disponibles:"
	@echo "  make install  Instala dependencias de desarrollo"
	@echo "  make lint     Ejecuta ruff"
	@echo "  make test     Ejecuta pytest"
	@echo "  make dags     Lista los DAGs del proyecto"
	@echo "  make run      Ejecuta el analisis de identificacion causal"
	@echo "  make clean    Limpia caches y artefactos temporales"

install:
	pip install -r requirements-dev.txt

lint:
	ruff check .

test:
	pytest

dags:
	python "identificacion causal/script.py" --list

run:
	python "identificacion causal/script.py"

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache .ruff_cache htmlcov .coverage
