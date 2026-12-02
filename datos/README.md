# Datos

Datos simulados por [`notebooks/creacion_datos/00_creacion_datos_simulados.ipynb`](../notebooks/creacion_datos/00_creacion_datos_simulados.ipynb) (semilla 42).

| Carpeta | Diseño |
|---|---|
| `synthetic/maiz_dgp/` | Observacional: el productor decide si fertiliza (hay confusión) |
| `synthetic/maiz_rct/` | Experimento aleatorio: mismas parcelas, fertilizante asignado al azar |

En cada carpeta, `student.csv` tiene las variables observables y `truth_instructor_only.csv` la verdad simulada (confusores latentes y resultados potenciales), que solo sirve para medir el sesgo de los estimadores.
