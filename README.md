# Fertilizante y rendimiento del maíz en el Perú — Proyecto de inferencia causal

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil
**Autor:** Victor Valero

> ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural?

El proyecto combina identificación por backdoor y estimación de Nivel 1 (AIPW/DML), cotas de Manski, descubrimiento causal (PC/FCI con `causal-learn`) y un modelo causal estructural construido desde el DAG con DoWhy (`dowhy.gcm`) para consultar $\mathbb{E}[Y \mid do(T)]$, validado con un experimento aleatorio simulado.

## Contenido

| Carpeta | Qué contiene |
|---|---|
| [`datos/`](datos/) | Datos sintéticos con verdad conocida: asignación observacional (`maiz_dgp/`) y experimento aleatorio (`maiz_rct/`) |
| [`src/`](src/) | Código modular: DGP, estimadores, factibilidad, cotas, descubrimiento causal, robustez y SCM |
| [`notebooks/`](notebooks/) | Análisis reproducibles, uno por revisión |
| [`resultados/`](resultados/) | Tablas, figuras y SCM guardados que generan los notebooks 02 y 03 |
| [`referencias/`](referencias/) | Evidencia bibliográfica que sustenta cada arista del DAG, los supuestos y los métodos |
| [`presentaciones/`](presentaciones/) | Diapositivas Beamer (PDF y fuente `.tex`) |
| [`docs/`](docs/) | Pregunta y alcance, planificación (Etapa 1) y actas de las revisiones |

### Notebooks

| Notebook | Revisión | Contenido |
|---|---|---|
| [`01_revision1_fertilizante_maiz.ipynb`](notebooks/01_revision1_fertilizante_maiz.ipynb) | 1 (2026-11-04) | DAG a priori, estimadores de Nivel 1, descarte de IV |
| [`02_bloqueI_completo_fertilizante_maiz.ipynb`](notebooks/02_bloqueI_completo_fertilizante_maiz.ipynb) | 2 (2026-11-25) | Bloque I (caps. 1–12), cotas de Manski, factibilidad, PC/FCI, robustez y mediación |
| [`03_scm_dowhy_experimento_aleatorio.ipynb`](notebooks/03_scm_dowhy_experimento_aleatorio.ipynb) | 3 (2026-12-02) | DAG v2 falsado, SCM con DoWhy, ATE con `do()`, independencia T–Y, RCT validado, CATE |

### Presentaciones

| Archivo | Contenido |
|---|---|
| [`avance_revision1.pdf`](presentaciones/avance_revision1.pdf) | Avance actualizado a la revisión 3 (22 diapositivas) |
| [`resultados_bloqueI.pdf`](presentaciones/resultados_bloqueI.pdf) | Resultados del Bloque I (22 diapositivas) |
| [`presentacion_explicada.pdf`](presentaciones/presentacion_explicada.pdf) | Presentación del proyecto con diccionario de abreviaturas y DAG |

### Documentos

- [Planificación (Etapa 1)](docs/planificacion_etapa1.md)
- [Pregunta y alcance](docs/fase1_pregunta_alcance.md)
- Actas de revisión: [1](docs/revisiones/revision_01_2026-11-04.md) · [2](docs/revisiones/revision_02_2026-11-25.md) · [3](docs/revisiones/revision_03_2026-12-02.md)

## Cómo ejecutar

```bash
pip install -r requirements.txt
cd notebooks
jupyter lab
```

Los notebooks se abren desde `notebooks/`, porque resuelven `../src`, `../datos` y `../resultados` con rutas relativas. La semilla canónica es 42; al ejecutarlos se regeneran los datos sintéticos y los resultados.

Para recompilar las presentaciones: `cd presentaciones && pdflatex <archivo>.tex` (usan las figuras de `presentaciones/figuras/` y de `resultados/`).
