# ENA 2025 — extracto de productores de maíz

**Fuente:** Instituto Nacional de Estadística e Informática (INEI), *Encuesta Nacional Agropecuaria (ENA) 2025*, publicada en la [Plataforma Nacional de Datos Abiertos](https://www.datosabiertos.gob.pe/dataset/encuesta-nacional-agropecuaria-ena-2025-instituto-nacional-de-estad%C3%ADstica-e-inform%C3%A1tica-inei).
**Licencia:** [Open Data Commons Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/). Este extracto se distribuye con la misma licencia.

Generado por [`notebooks/creacion_datos/01_descarga_ena_2025.ipynb`](../../../notebooks/creacion_datos/01_descarga_ena_2025.ipynb). Los archivos conservan **todas las columnas originales sin modificar**; solo se filtraron filas: 11 797 productores que cosecharon maíz, de 35 694 en la ENA.

| Archivo | Contenido | Filtro |
|---|---|---|
| `03_CAP200AB.csv` | Cultivos cosechados por parcela: superficie, producción, riego, semilla | Cultivo = maíz |
| `07_CAP200E.csv` | Costos por cultivo: **uso de fertilizantes (`P238`)**, abono, semilla | Cultivo = maíz |
| `01_CARATULA.csv` | Ubicación y coordenadas del productor | Productor con maíz |
| `01_CAP100A_01.csv`, `02_CAP100B_01.csv` | Unidad agropecuaria: superficie total | Productor con maíz |
| `01_CAP100A_03.csv`, `02_CAP100B_02.csv` | Parcelas: tenencia y título de propiedad (`P112`) | Productor con maíz |
| `17_CAP900.csv` | Crédito | Productor con maíz |
| `diccionarios/` | Diccionarios de datos de estos módulos y cuestionario ENA 2025 | — |

Códigos de maíz: `2107` amarillo duro, `2108` amiláceo, `2109` choclo, `2110` morado, `2706` chala.
Clave del productor: `CCDD, CCPP, CCDI, NSEGM, ID_PROD, UA`. Peso muestral: `FACTOR_PRODUCTOR`.

## Archivos derivados

| Archivo | Contenido | Creado por |
|---|---|---|
| `maiz_analitica.csv` | Base analítica: maíz amarillo duro y amiláceo, con T, Y, covariables, clima y altitud | `02_limpieza_ena_2025.ipynb` |
| `clima_celdas_nasa_power.csv` | Lluvia y temperatura mensual 2022–2025 por celda de 0.5° ([NASA POWER](https://power.larc.nasa.gov)) | `02_limpieza_ena_2025.ipynb` |
| `altitud_coordenadas.csv` | Altitud de cada coordenada ([API de elevación de Open-Meteo](https://open-meteo.com/en/docs/elevation-api)) | `02_limpieza_ena_2025.ipynb` |
