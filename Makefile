.PHONY: check test lint
check: lint test ## Validar calidad y pruebas
lint: ## Revisar estilo sin modificar archivos
	ruff check scripts tests
	ruff format --check scripts tests
test: ## Ejecutar pruebas sin acceso a GCP
	pytest -q
