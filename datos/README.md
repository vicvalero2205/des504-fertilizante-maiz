# Datos

| Carpeta | Tipo | Creado por |
|---|---|---|
| `real/ena_2025_maiz/` | **Datos reales:** extracto de la ENA 2025 (INEI) con los productores de maíz | [`01_descarga_ena_2025.ipynb`](../notebooks/creacion_datos/01_descarga_ena_2025.ipynb) |
| `real/ena_2025_maiz/maiz_analitica.csv` | **Base analítica:** 15 137 registros parcela × cultivo con T, Y, covariables, clima y altitud | [`02_limpieza_ena_2025.ipynb`](../notebooks/creacion_datos/02_limpieza_ena_2025.ipynb) |
| `synthetic/maiz_dgp/` | Simulados, diseño observacional (hay confusión) | [`00_creacion_datos_simulados.ipynb`](../notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) |
| `synthetic/maiz_rct/` | Simulados, experimento aleatorio (mismas parcelas) | [`00_creacion_datos_simulados.ipynb`](../notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) |

En los datos simulados, `student.csv` tiene las variables observables y `truth_instructor_only.csv` la verdad simulada (confusores latentes y resultados potenciales), que solo sirve para medir el sesgo de los estimadores.
