# Datos

| Carpeta | Contenido |
|---|---|
| `raw/` | Base entregada por el docente. **Pendiente**: copiarla aquí sin modificar. |
| `synthetic/maiz_dgp/` | DGP sintético que genera el notebook (`student.csv` y `truth_instructor_only.csv`). Se regenera al ejecutarlo con semilla 42. |

`truth_instructor_only.csv` contiene los confusores latentes (`u_capital`, `u_suelo`) y los resultados potenciales. Solo sirve para medir el sesgo de los estimadores; nunca entra como covariable, salvo en el estimador "oráculo".
