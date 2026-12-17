# Fertilizante y rendimiento del maíz en el Perú — Proyecto de inferencia causal

[![CI](https://github.com/vicvalero2205/des504-fertilizante-maiz/actions/workflows/ci.yml/badge.svg)](https://github.com/vicvalero2205/des504-fertilizante-maiz/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil  
**Autor:** Victor Valero

> ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural?

## La historia del proyecto

1. **El laboratorio.** Con datos simulados de verdad conocida (ATE = 518 kg/ha) se prueba qué métodos recuperan el efecto. La comparación ingenua lo multiplica por 3.5; ajustar por lo observado deja un sesgo de +9 a +12 % por el capital del hogar, que no se observa; un SCM con `do()` hereda ese sesgo; la distancia no sirve como instrumento.
2. **Los datos reales.** La Encuesta Nacional Agropecuaria 2025 (INEI) aporta 15 137 parcelas de maíz. Antes de estimar se verifica el DAG: el frontdoor riego → fertilizante → rendimiento no es válido y, sin el clima, el efecto no se identifica. Se agrega el clima de cada campaña desde NASA POWER y se declaran tres supuestos.
3. **Los resultados.** El fertilizante sube el rendimiento **+554 kg/ha (+20 %)** en el maíz amarillo duro y **+91 kg/ha (+6 %)** en el amiláceo. El riego no amplifica el efecto (H2 no se confirma). Las estimaciones caen dentro de las cotas de Manski, pero la del amiláceo es frágil ante un confusor moderado.

## Por dónde empezar

| Presentación | Contenido |
|---|---|
| [**Avance del proyecto**](presentaciones/avance_revision1.pdf) | La historia completa: laboratorio, DAG corregido, ENA 2025 y resultados reales |
| [Resultados del Bloque I](presentaciones/resultados_bloqueI.pdf) | El laboratorio en detalle: estimadores, cotas de Manski, descubrimiento causal y robustez |
| [Presentación explicada](presentaciones/presentacion_explicada.pdf) | Pregunta, variables y DAG paso a paso, con diccionario de abreviaturas |

## Estructura

```text
├── presentaciones/          PDF de las presentaciones
├── notebooks/
│   ├── creacion_datos/      00 simula · 01 descarga ENA 2025 · 02 limpia y agrega clima/altitud
│   └── test/                01–03 laboratorio · 04 datos reales
├── src/                     funciones que usan los notebooks
├── datos/
│   ├── real/                ENA 2025 (INEI): extracto de maíz y base analítica
│   └── synthetic/           datos simulados (observacional y experimento aleatorio)
├── identificacion causal/   15 DAGs, script.py y documentación
├── tests/                   pruebas de estructura y de los DAGs
├── .github/                 CI, plantillas de issues y pull requests
├── referencias/             papers de apoyo con DOI
├── docs/                    planificación del proyecto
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
- [`README.md`](identificacion%20causal/README.md): inventario de DAGs,
  resultados y limitaciones.

```bash
python "identificacion causal/script.py" --list
python "identificacion causal/script.py" --no-fit
python "identificacion causal/script.py"
```

El script prioriza datos reales en `datos/raw/`, `datos/real/` y `datos/`; si
no encuentra una base real compatible, usa el banco sintético de
`datos/synthetic/maiz_dgp/`.

## Notebooks

| Notebook | Contenido |
|---|---|
| [`creacion_datos/00_creacion_datos_simulados`](notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) | Simula 5 000 parcelas en dos diseños con verdad conocida |
| [`creacion_datos/01_descarga_ena_2025`](notebooks/creacion_datos/01_descarga_ena_2025.ipynb) | Descarga la ENA 2025 y guarda el extracto de productores de maíz |
| [`creacion_datos/02_limpieza_ena_2025`](notebooks/creacion_datos/02_limpieza_ena_2025.ipynb) | Construye tratamiento, resultado y covariables; agrega clima y altitud |
| [`test/01_revision1_fertilizante_maiz`](notebooks/test/01_revision1_fertilizante_maiz.ipynb) | Revisión 1: DAG a priori y estimadores de Nivel 1 |
| [`test/02_bloqueI_completo_fertilizante_maiz`](notebooks/test/02_bloqueI_completo_fertilizante_maiz.ipynb) | Revisión 2: cotas de Manski, PC/FCI, robustez y mediación |
| [`test/03_scm_dowhy_experimento_aleatorio`](notebooks/test/03_scm_dowhy_experimento_aleatorio.ipynb) | Revisión 3: DAG v2, SCM con DoWhy, `do()`, RCT y CATE |
| [`test/04_analisis_datos_reales`](notebooks/test/04_analisis_datos_reales.ipynb) | Revisión 4: DAG corregido, ATE, CATE, cotas y robustez con ENA 2025 |

## Datos y reproducibilidad

Las fuentes son la [ENA 2025](datos/real/ena_2025_maiz/) del INEI (Plataforma
Nacional de Datos Abiertos, licencia ODbL), [NASA POWER](https://power.larc.nasa.gov)
y [Open-Meteo](https://open-meteo.com). El clima y la altitud consultados se
guardan en `datos/real/ena_2025_maiz/`, por lo que no hace falta volver a llamar
a las API para reproducir los notebooks.

Los datos reales se conservan en el repositorio únicamente cuando su licencia
lo permite. No se deben añadir datos personales, credenciales ni archivos
privados.

## Cómo ejecutar

```bash
pip install -r requirements.txt
jupyter lab
```

Ejecutar primero los notebooks de `notebooks/creacion_datos/` en orden y
después los de `notebooks/test/`. Semilla: 42. Los resultados se guardan en
`resultados/` al ejecutar los notebooks.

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
