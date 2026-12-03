# Identificación causal: riego y cosecha de maíz

Colección de **15 DAGs alternativos** para estudiar el efecto causal del riego
sobre el rendimiento del maíz. Los DAGs están en `dags.json` y todo el código
Python está en `script.py`. El script valida cada estructura, construye el SCM
con DoWhy (`dowhy.gcm`) para los DAGs estimables y estima
`E[Y | do(riego=1)] − E[Y | do(riego=0)]`.

## Estructura

```text
identificacion causal/
├── dags.json       # 15 DAGs, alias de columnas y metadatos
├── script.py       # carga, validación, SCM, estimación y figuras
├── README.md
└── resultados/     # generado por script.py (ignorado por git)
    ├── ate_scm.csv
    ├── resumen.json
    ├── scm/<dag>_mecanismos.csv
    └── figuras/<dag>.png
```

## Datos

El script busca datos en este orden:

1. `datos/raw/*.csv`
2. `datos/real/*.csv`
3. `datos/*.csv`
4. `datos/synthetic/maiz_dgp/student.csv` (respaldo)

**Importante:** hoy no existe `datos/raw/`, por lo que las ejecuciones usan el
banco sintético del curso. Esos resultados **no son evidencia empírica sobre el
Perú**; sirven para comprobar que la estructura, el SCM y el flujo de estimación
funcionan. Cuando se coloque la base real en `datos/raw/`, el script la usará
automáticamente. Para fallar en lugar de usar el respaldo sintético:

```bash
python "identificacion causal/script.py" --require-real
```

### Columnas y alias

Las columnas canónicas son:

| Columna | Rol |
|---|---|
| `region` | Región natural (costa, sierra, selva) |
| `altitud_msnm` | Altitud de la parcela |
| `dist_capital_km` | Distancia a la capital de provincia |
| `precip_mm` | Precipitación de la campaña |
| `temp_c` | Temperatura |
| `tamano_ha` | Tamaño de la parcela |
| `titulo` | Título de propiedad (0/1) |
| `riego` | **Tratamiento**: uso de riego (0/1) |
| `semilla_mejorada` | Uso de semilla mejorada (0/1) |
| `fertilizante` | Uso de fertilizante (0/1) |
| `mano_obra_dias_ha` | Días de mano de obra por hectárea |
| `rendimiento_kg_ha` | **Resultado**: rendimiento de maíz |

Los alias se declaran en `meta.columnas` de `dags.json`. Si la base real usa
otros nombres, añádelos allí; el script normaliza mayúsculas, acentos y
separadores, y convierte etiquetas como `sí/no` a 0/1.

## Uso

Desde la raíz del repositorio:

```bash
pip install -r requirements.txt

# Listar DAGs
python "identificacion causal/script.py" --list

# Validar sin ajustar SCM
python "identificacion causal/script.py" --no-fit

# Ejecutar todos los DAGs estimables
python "identificacion causal/script.py"

# Un DAG concreto
python "identificacion causal/script.py" --only dag_01_backdoor_completo

# Base real concreta y figuras
python "identificacion causal/script.py" --data datos/raw/mi_base.csv --plots

# Mecanismos BETTER de DoWhy (más lentos)
python "identificacion causal/script.py" --better
```

Opciones principales: `--data`, `--out`, `--seed`, `--n-samples`, `--no-fit`,
`--only`, `--plots`, `--require-real`, `--better`.

## Los 15 DAGs

| ID | Estrategia | ¿Estimable? | Supuesto clave |
|---|---|:---:|---|
| `dag_01_backdoor_completo` | Backdoor | Sí | Todos los confusores son observables; los mediadores no se ajustan |
| `dag_02_backdoor_parsimonioso` | Backdoor | Sí | El clima afecta a la cosecha solo a través del riego |
| `dag_03_clima_confusor` | Backdoor | Sí | Clima y región confunden el riego y afectan directamente a Y |
| `dag_04_acceso_economico` | Backdoor | Sí | Distancia, tamaño y título resumen el acceso económico |
| `dag_05_capital_latente` | Confusor latente | No | El capital del hogar no se observa y confunde todo el sistema |
| `dag_06_suelo_latente` | Confusor latente | No | La fertilidad del suelo no se observa y afecta a riego y cosecha |
| `dag_07_mediacion_completa` | Mediación | Sí | Todo el efecto pasa por semilla, fertilizante y mano de obra |
| `dag_08_interaccion_fertilizante` | Interacción | No | El riego modifica el efecto del fertilizante (nodo producto) |
| `dag_09_semilla_confusor` | Backdoor | Sí | La semilla se decide antes del riego |
| `dag_10_fertilizante_confusor` | Backdoor | Sí | El fertilizante se decide antes del riego |
| `dag_11_frontdoor` | Frontdoor | No | Confusión latente, pero todo el efecto pasa por el fertilizante |
| `dag_12_instrumento_distancia` | Instrumento diagnóstico | Sí* | La distancia viola la exclusión; se estima por backdoor |
| `dag_13_asociacional` | Asociación | Sí | Sin ajuste; línea base de la diferencia ingenua |
| `dag_14_region` | Backdoor | Sí | La región es el único confusor |
| `dag_15_mediacion_fertilizante` | Mediación | Sí | Todo el efecto pasa por el fertilizante |

`dag_12` es estimable por backdoor, pero **no** es una estimación IV válida: el
DAG muestra explícitamente que la distancia afecta directamente al rendimiento.

## Validación que hace el script

Para cada DAG comprueba:

- que el grafo sea acíclico;
- que tratamiento y resultado estén en el grafo;
- que el conjunto de ajuste exista y no contenga descendientes del tratamiento;
- que el conjunto de ajuste bloquee todos los caminos de puerta trasera
  (se eliminan las aristas salientes de `riego` y se prueba d-separación).

Los DAGs con latentes se marcan como **no estimables**: el script informa que
el backdoor no se satisface y no ajusta un SCM observacional que aparentaría
identificar lo que no está identificado.

## Resultados con el banco sintético

Ejecución por defecto (`n = 5 000`, semilla 42). Cifras en kg/ha:

| DAG | ATE SCM | Diferencia ingenua | Lineal ajustado |
|---|---:|---:|---:|
| `dag_01_backdoor_completo` | 1 018.1 | 2 373.4 | 838.1 |
| `dag_02_backdoor_parsimonioso` | 844.6 | 2 373.4 | 848.6 |
| `dag_03_clima_confusor` | 818.1 | 2 373.4 | 838.1 |
| `dag_04_acceso_economico` | 850.1 | 2 373.4 | 837.8 |
| `dag_07_mediacion_completa` | 677.4 | 2 373.4 | 838.1 |
| `dag_09_semilla_confusor` | 1 002.3 | 2 373.4 | 771.9 |
| `dag_10_fertilizante_confusor` | 595.6 | 2 373.4 | 605.5 |
| `dag_12_instrumento_distancia` | 856.8 | 2 373.4 | 856.1 |
| `dag_13_asociacional` | 2 362.0 | 2 373.4 | 2 373.4 |
| `dag_14_region` | 847.8 | 2 373.4 | 856.0 |
| `dag_15_mediacion_fertilizante` | 564.0 | 2 373.4 | 838.1 |

Lectura rápida:

- La diferencia ingenua (~2 373) está muy confundida y no debe interpretarse
  como efecto causal.
- Los DAGs que ajustan por confusores observados se concentran en el rango
  aproximado de 600–1 000 kg/ha.
- El DAG de mediación completa (677) y el de solo fertilizante (564) estiman
  efectos totales menores porque imponen canales causales distintos.
- La dispersión entre DAGs es el resultado relevante: **la estimación depende
  de los supuestos de identificación**, no solo de los datos.
- Los DAGs con capital o suelo latente no se estiman; requerirían cotas de
  Manski, proxies o análisis de sensibilidad.

## Salidas

- `resultados/ate_scm.csv`: tabla comparativa por DAG.
- `resultados/resumen.json`: validación, metadatos y estimaciones.
- `resultados/scm/<dag>_mecanismos.csv`: padres y mecanismo aprendido por nodo.
- `resultados/figuras/<dag>.png`: representación del DAG (con `--plots`).

## Limitaciones

- El banco sintético no es la base real del curso.
- El SCM de DoWhy aprende mecanismos de ruido aditivo; los DAGs con
  interacciones deterministas o latentes no se ajustan.
- La validez de cada DAG depende de sus supuestos, no de que el ajuste numérico
  converja.
- Antes de usar resultados con la base real, revisar el mapeo de columnas,
  faltantes, soporte por región × riego y la calidad de las variables proxy.
