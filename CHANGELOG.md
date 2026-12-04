# Changelog

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el versionado sigue [Semantic Versioning](https://semver.org/lang/es/).

## [Unreleased]

## [0.1.0] - 2026-12-03

### Added

- Proyecto `identificacion causal/` con 15 DAGs para estudiar el efecto del
  riego sobre el rendimiento del maíz.
- `identificacion causal/dags.json` con nodos, aristas, conjuntos de ajuste,
  variables latentes y alias de columnas.
- `identificacion causal/script.py` para cargar datos reales o sintéticos,
  validar los DAGs, ajustar SCM con DoWhy y estimar el ATE.
- `identificacion causal/README.md` con el inventario de DAGs, uso y
  limitaciones.
- Documentación de comunidad: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`,
  `SECURITY.md`, `CITATION.cff` y `LICENSE`.
- Plantillas de issues y pull requests en `.github/`.
- Flujo de integración continua en `.github/workflows/ci.yml`.
- Tests de estructura y aciclicidad de los DAGs en `tests/test_dags.py`.
- Herramientas de desarrollo: `pyproject.toml`, `requirements-dev.txt`,
  `Makefile` y `.pre-commit-config.yaml`.

### Changed

- `.gitignore` ampliado para excluir entornos virtuales, cachés y artefactos
  de pruebas.
- Correcciones menores de estilo en `src/descubrimiento.py` y
  `src/estimadores.py` para que `ruff` pase.

## [0.0.1] - 2026-11-25

### Added

- Versión inicial del proyecto del curso DES504: DAG a priori, estimadores,
  cotas de Manski, descubrimiento causal, robustez y SCM con DoWhy.
