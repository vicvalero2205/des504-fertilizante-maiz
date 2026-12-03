# Fertilizante y rendimiento del maíz en el Perú — Proyecto de inferencia causal

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil
**Autor:** Victor Valero

> ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural?

## La historia del proyecto

1. **El laboratorio.** Con datos simulados de verdad conocida (ATE = 518 kg/ha) se prueba qué métodos recuperan el efecto. La comparación ingenua lo multiplica por 3.5; ajustar por lo observado deja un sesgo de +9 a +12 % por el capital del hogar, que no se observa; un SCM con $do(\cdot)$ hereda ese sesgo; la distancia no sirve como instrumento.
2. **Los datos reales.** La Encuesta Nacional Agropecuaria 2025 (INEI) aporta 15 137 parcelas de maíz. Antes de estimar se verifica el DAG: el front-door riego → fertilizante → rendimiento no es válido y, sin el clima, el efecto no se identifica. Se agrega el clima de cada campaña desde NASA POWER y se declaran tres supuestos.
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
│   ├── creacion_datos/      00 simula · 01 descarga la ENA 2025 · 02 limpia y agrega clima y altitud
│   └── test/                01–03 laboratorio (datos simulados) · 04 datos reales
├── src/                     funciones que usan los notebooks
├── datos/
│   ├── real/                ENA 2025 (INEI): extracto de maíz y base analítica
│   └── synthetic/           datos simulados (observacional y experimento aleatorio)
├── referencias/             papers de apoyo (con DOI)
└── docs/                    planificación del proyecto
```

### Notebooks

| Notebook | Contenido |
|---|---|
| [`creacion_datos/00_creacion_datos_simulados`](notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) | Simula 5 000 parcelas en dos diseños (observacional y aleatorio) con verdad conocida |
| [`creacion_datos/01_descarga_ena_2025`](notebooks/creacion_datos/01_descarga_ena_2025.ipynb) | Descarga la ENA 2025 de datos abiertos y guarda el extracto de productores de maíz |
| [`creacion_datos/02_limpieza_ena_2025`](notebooks/creacion_datos/02_limpieza_ena_2025.ipynb) | Construye T, Y y covariables; agrega clima (NASA POWER) y altitud (Open-Meteo) |
| [`test/01_revision1_fertilizante_maiz`](notebooks/test/01_revision1_fertilizante_maiz.ipynb) | Revisión 1: DAG a priori, estimadores de Nivel 1 y descarte de IV |
| [`test/02_bloqueI_completo_fertilizante_maiz`](notebooks/test/02_bloqueI_completo_fertilizante_maiz.ipynb) | Revisión 2: Bloque I completo, cotas de Manski, PC/FCI, robustez y mediación |
| [`test/03_scm_dowhy_experimento_aleatorio`](notebooks/test/03_scm_dowhy_experimento_aleatorio.ipynb) | Revisión 3: DAG v2, SCM con DoWhy, `do()`, experimento aleatorio y CATE |
| [`test/04_analisis_datos_reales`](notebooks/test/04_analisis_datos_reales.ipynb) | Revisión 4: DAG corregido e identificación, ATE, CATE, cotas de Manski y robustez con la ENA 2025 |

## Cómo ejecutar

```bash
pip install -r requirements.txt
jupyter lab
```

Ejecutar primero los notebooks de `notebooks/creacion_datos/` (en orden) y después los de `notebooks/test/`. Semilla: 42. Los resultados (tablas y figuras) se guardan en `resultados/` al ejecutarlos.

**Fuentes de datos:** [ENA 2025](datos/real/ena_2025_maiz/) del INEI (Plataforma Nacional de Datos Abiertos, licencia ODbL), [NASA POWER](https://power.larc.nasa.gov) y [Open-Meteo](https://open-meteo.com). El clima y la altitud ya consultados quedan guardados en `datos/real/ena_2025_maiz/`, así que no hace falta volver a llamar a las API.
