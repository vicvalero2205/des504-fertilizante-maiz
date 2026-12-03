# Fertilizante y rendimiento del maíz en el Perú — Proyecto de inferencia causal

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
│   ├── creacion_datos/      00 · simula los datos · 01 · descarga los datos reales (ENA 2025)
│   └── test/                01–03 · análisis causal sobre esos datos
├── src/                     funciones que usan los notebooks
├── datos/
│   ├── real/                ENA 2025 (INEI): extracto de productores de maíz
│   └── synthetic/           datos simulados (observacional y experimento aleatorio)
├── referencias/             papers de apoyo
└── docs/                    planificación del proyecto (Etapa 1)
```

### Notebooks

| Notebook | Contenido |
|---|---|
| [`creacion_datos/00_creacion_datos_simulados`](notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) | Simula 5 000 parcelas en dos diseños (observacional y aleatorio) y muestra el efecto verdadero |
| [`creacion_datos/01_descarga_ena_2025`](notebooks/creacion_datos/01_descarga_ena_2025.ipynb) | Descarga la ENA 2025 del INEI (datos abiertos) y guarda el extracto de productores de maíz |
| [`test/01_revision1_fertilizante_maiz`](notebooks/test/01_revision1_fertilizante_maiz.ipynb) | Revisión 1: DAG a priori y estimadores de Nivel 1 |
| [`test/02_bloqueI_completo_fertilizante_maiz`](notebooks/test/02_bloqueI_completo_fertilizante_maiz.ipynb) | Revisión 2: Bloque I completo, cotas de Manski, PC/FCI y robustez |
| [`test/03_scm_dowhy_experimento_aleatorio`](notebooks/test/03_scm_dowhy_experimento_aleatorio.ipynb) | Revisión 3: SCM con DoWhy, ATE con `do()`, experimento aleatorio y CATE |

## Cómo ejecutar

```bash
pip install -r requirements.txt
jupyter lab
```

Ejecutar primero los notebooks de `notebooks/creacion_datos/` y después los de `notebooks/test/`.

**Datos reales:** [ENA 2025](datos/real/ena_2025_maiz/) del INEI, Plataforma Nacional de Datos Abiertos, licencia ODbL. Los notebooks de `test/` aún usan los datos simulados; la integración de la ENA es la siguiente etapa. Semilla: 42.
