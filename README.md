# Fertilizante y rendimiento del maíz en el Perú — Proyecto de inferencia causal

[![CI](https://github.com/vicvalero2205/des504-fertilizante-maiz/actions/workflows/ci.yml/badge.svg)](https://github.com/vicvalero2205/des504-fertilizante-maiz/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil
**Autor:** Victor Valero

> ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural?

## Por dónde empezar

Las **presentaciones** explican el proyecto y sus resultados:

| Presentación | Contenido |
|---|---|
| [Avance del proyecto](presentaciones/avance_revision1.pdf) | Versión más reciente (revisión 3): DAG, modelo causal estructural, experimento aleatorio y CATE |
| [Resultados del Bloque I](presentaciones/resultados_bloqueI.pdf) | Estimadores, cotas de Manski, descubrimiento causal y robustez |
| [Presentación explicada](presentaciones/presentacion_explicada.pdf) | Pregunta, variables y DAG, con diccionario de abreviaturas |

## Estructura

```text
├── presentaciones/          PDF de las presentaciones
├── notebooks/
│   ├── creacion_datos/      00 · simula los datos y los guarda en datos/
│   └── test/                01–03 · análisis causal sobre esos datos
├── src/                     funciones que usan los notebooks
├── datos/synthetic/         datos simulados (observacional y experimento aleatorio)
├── identificacion causal/   15 DAGs, script.py y resultados
├── tests/                   pruebas de estructura y de los DAGs
├── .github/                 CI, plantillas de issues y pull requests
├── referencias/             papers de apoyo
├── docs/                    planificación del proyecto (Etapa 1)
├── requirements-dev.txt     dependencias de desarrollo
├── pyproject.toml           configuración de ruff y pytest
└── Makefile                 atajos de instalación, lint y tests
```

## Proyecto de identificación causal

La carpeta [`identificacion causal/`](identificacion%20causal/) contiene un
proyecto independiente con **15 DAGs** para estudiar el efecto del riego sobre
el rendimiento del maíz:

- [`dags.json`](identificacion%20causal/dags.json): DAGs, conjuntos de ajuste,
  variables latentes y alias de columnas.
- [`script.py`](identificacion%20causal/script.py): validación, SCM con DoWhy y
  estimación del ATE.
- [`README.md`](identificacion%20causal/README.md): inventario de DAGs y
  limitaciones.

```bash
python "identificacion causal/script.py" --list
python "identificacion causal/script.py" --no-fit
python "identificacion causal/script.py"
```

El script prioriza datos reales en `datos/raw/` y, si no existen, usa el banco
sintético de `datos/synthetic/maiz_dgp/`.

### Notebooks

| Notebook | Contenido |
|---|---|
| [`creacion_datos/00_creacion_datos_simulados`](notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) | Simula 5 000 parcelas en dos diseños (observacional y aleatorio) y muestra el efecto verdadero |
| [`test/01_revision1_fertilizante_maiz`](notebooks/test/01_revision1_fertilizante_maiz.ipynb) | Revisión 1: DAG a priori y estimadores de Nivel 1 |
| [`test/02_bloqueI_completo_fertilizante_maiz`](notebooks/test/02_bloqueI_completo_fertilizante_maiz.ipynb) | Revisión 2: Bloque I completo, cotas de Manski, PC/FCI y robustez |
| [`test/03_scm_dowhy_experimento_aleatorio`](notebooks/test/03_scm_dowhy_experimento_aleatorio.ipynb) | Revisión 3: SCM con DoWhy, ATE con `do()`, experimento aleatorio y CATE |

## Cómo ejecutar

```bash
pip install -r requirements.txt
jupyter lab
```

Ejecutar primero `notebooks/creacion_datos/00_creacion_datos_simulados.ipynb` y después los de `notebooks/test/`. Semilla: 42.

Para desarrollo y pruebas:

```bash
pip install -r requirements-dev.txt
make lint
make test
```

El flujo de integración continua está en
[`.github/workflows/ci.yml`](.github/workflows/ci.yml) y se ejecuta en Python
3.11, 3.12 y 3.13.

## Licencia

Este proyecto se distribuye bajo la licencia MIT. Consulta [`LICENSE`](LICENSE).
Si el repositorio del curso exige otra licencia institucional, esa licencia
tendrá prioridad.

## Cómo citar

Los metadatos de citación están en [`CITATION.cff`](CITATION.cff). GitHub puede
mostrar un botón **Cite this repository** a partir de ese archivo.

## Contribuir

Lee [`CONTRIBUTING.md`](CONTRIBUTING.md). Al participar, aceptas el
[`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md). Para reportar vulnerabilidades,
sigue [`SECURITY.md`](SECURITY.md).
