# Planificación del proyecto (Etapa 1)

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil
**Autor:** Victor Valero · **Fecha:** 2026-12-02 · **Versión:** revisión 4 (actualizada con la ENA 2025)

> **Proyecto.** Efecto causal del fertilizante químico sobre el rendimiento del maíz en el Perú, y su heterogeneidad por riego y región natural.

Esta propuesta cubre los cinco componentes que el sílabo pide para la Etapa 1: pregunta causal, DAG justificado, estrategia de identificación, plan de datos y código. Agrega el cronograma hacia las Etapas 2 y 3, los riesgos y la declaración de transparencia.

El proyecto avanza en dos tiempos. Primero, un **laboratorio**: datos simulados con verdad conocida (n = 5 000, semilla 42) donde se mide el error de cada método. Segundo, los **datos reales** de la Encuesta Nacional Agropecuaria 2025 (INEI), donde no hay verdad conocida y la credibilidad descansa en el DAG y en los supuestos declarados. Cada cifra indica de cuál de los dos proviene.

---

## 1. Pregunta causal y estimandos

**Pregunta.** ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural (costa, sierra, selva)?

| Elemento | Definición |
|---|---|
| Unidad | Parcela × cultivo de maíz en una campaña agrícola |
| Tratamiento $T$ | Uso de fertilizante químico (0/1) |
| Resultado $Y$ | Rendimiento de maíz (kg/ha) |
| Nivel en la jerarquía GCE | **Nivel 2** (intervencional): $P(Y \mid do(T))$ |
| Estimando principal | $\tau_{ATE} = \mathbb{E}[Y \mid do(T=1)] - \mathbb{E}[Y \mid do(T=0)] = \mathbb{E}[Y(1) - Y(0)]$, por tipo de maíz en los datos reales |
| Estimandos secundarios | CATE $\tau(r, g) = \mathbb{E}[Y(1)-Y(0) \mid \text{región}=r, \text{riego}=g]$; ATT y ATU (el relevante para una política de entrega a quienes hoy no fertilizan); NDE/NIE por mano de obra (solo en la simulación) |

**Hipótesis.** H1: $\tau > 0$. H2: el efecto es mayor con riego. H3: el efecto difiere por región y tipo de maíz. H4: la diferencia ingenua sobrestima el efecto. H5: existe confusión por variables no observadas (capital del hogar, fertilidad del suelo).

---

## 2. DAG justificado

### 2.1 Variables y roles

Los nombres son los mismos en la simulación y en la ENA 2025.

| Variable | Rol | En la ENA 2025 |
|---|---|---|
| Región natural | Confusor (clima, mercado, sistema productivo) | `REGION` |
| Altitud | Causa del clima y del riego | Coordenadas + Open-Meteo |
| Precipitación, temperatura | Clima de la campaña: causa del riego y del rendimiento | NASA POWER, de la siembra a la cosecha |
| Tamaño de la unidad agropecuaria | Confusor | `P104_SUP_ha` |
| Título de propiedad | Proxy del capital; control negativo | `P112` |
| Crédito | Proxy del capital: depende del título y facilita comprar insumos | `P902` |
| Riego | Confusor y modificador del efecto | `P212` |
| Semilla mejorada | Confusor (decisión conjunta con $T$ en la siembra) | `P214` (certificada) |
| Abono, plaguicida | Insumos que se adoptan en paquete con el fertilizante | `P236`, `P240` |
| Cultivo asociado | Confusor (el maíz comparte la parcela) | `P208` |
| Distancia a la capital de provincia | Confusor; **no** es instrumento válido | No disponible |
| Mano de obra (días/ha) | **Mediador** post-tratamiento: no se ajusta | No disponible |
| Capital / liquidez del hogar $U_c$ | **Confusor latente** | No observado |
| Fertilidad del suelo $U_s$ | Causa de $Y$ | No observado |

### 2.2 DAG del laboratorio (v2)

- **Región →** altitud, precipitación, distancia, tamaño, riego, semilla, crédito, abono, plaguicida, cultivo asociado, fertilizante, rendimiento
- **Altitud →** temperatura, riego · **Precipitación →** riego, rendimiento
- **Distancia →** semilla, fertilizante, rendimiento
- **Tamaño →** título, fertilizante, mano de obra · **Título →** crédito · **Crédito →** fertilizante
- **Riego →** semilla, plaguicida, fertilizante, mano de obra, rendimiento
- **Semilla →** fertilizante, rendimiento · **Abono, plaguicida →** rendimiento · **Cultivo asociado →** fertilizante, rendimiento
- **Fertilizante →** mano de obra, rendimiento · **Mano de obra →** rendimiento
- **Latentes:** $U_c \to$ {tamaño, título, crédito, riego, semilla, abono, plaguicida, fertilizante, rendimiento}; $U_s \to$ rendimiento

El notebook 03 lo guarda en `resultados/revision_03/modelos/` (`.gml` y aristas `.csv`) junto con el SCM.

### 2.3 DAG corregido con los datos reales

Al pasar a la ENA se verificó el DAG antes de estimar (notebook 04, §3):

- **El front-door riego → fertilizante → rendimiento no identifica el efecto.** Falla la condición 1 porque el riego afecta el rendimiento directamente, y la condición 2 si el capital influye en la compra de fertilizante. Además, responde por el efecto del riego, no del fertilizante.
- **Sin el clima, el efecto no es identificable.** El riego es un colisionador entre el capital y el clima: al ajustar por riego, que es obligatorio, se abre `fertilizante ← capital → riego ← clima → rendimiento`. Por eso se agregó el clima de cada campaña desde NASA POWER.
- **Con el clima y tres supuestos, el efecto se identifica por backdoor.** Lo confirmaron la d-separación y `CausalModel.identify_effect` de DoWhy.

| Supuesto | Qué afirma (flecha que se supone ausente) |
|---|---|
| **S1** | El capital afecta el rendimiento solo a través de insumos observados (riego, semilla, abono, plaguicida, fertilizante) |
| **S2** | La fertilidad del suelo no decide si se fertiliza, dada la geografía |
| **S3** | El clima afecta la decisión de fertilizar solo a través del riego |

### 2.4 Aristas ausentes justificadas

| Arista ausente | Justificación |
|---|---|
| Rendimiento → cualquier variable | El rendimiento se mide al cierre de la campaña |
| Fertilizante → riego, semilla, tamaño | Son decisiones previas o simultáneas en la siembra (capas temporales del FCI) |
| Título → rendimiento, título → fertilizante | El título actúa a través del crédito y del capital. Su asociación con $T$ es la huella de $U_c$, y por eso sirve como **control negativo** |
| Distancia ↛ solo vía $T$ | La distancia afecta $Y$ por precios y semilla. Por eso **no es instrumento válido** (laboratorio: F = 57 y sesgo de +134 %) |
| Altitud → precipitación (quitada en v2) | La lluvia la explica el régimen climático regional. Sin apoyo en FCI ni en la falsación |
| Temperatura → rendimiento (quitada en v2) | Dados región, altitud y lluvia, no aporta. Sin apoyo en los datos |

### 2.5 Validación del DAG en el laboratorio

- **Falsación con DoWhy** (condiciones locales de Markov, correlación parcial): el DAG v1 viola 73 de 159 condiciones (46 %) y el **DAG v2 viola 42 de 148 (28 %)**. El 81 % de las violaciones restantes son pares de hijos de $U_c$, que es la firma del latente.
- **FCI** (notebook 02): sin conocimiento previo marca aristas `<->` título–fertilizante, crédito–fertilizante, tamaño–fertilizante y título–semilla, consistentes con $U_c$. Con capas temporales recupera F → Y en el 75 % de 100 remuestras.
- **Independencia:** $T \not\perp Y(0) \mid X$ en el diseño observacional (p < 10⁻⁴) y $T \perp Y(0) \mid X, U$ (p = 0.87). Es evidencia directa de que la ignorabilidad falla sin $U_c$.

---

## 3. Estrategia de identificación

### 3.1 Criterio backdoor

En el DAG de trabajo con clima observado, el conjunto mínimo que bloquea todos los caminos de puerta trasera de $T$ a $Y$ (DoWhy) es

$$Z^* = \{\text{región}, \text{clima}, \text{tamaño}, \text{riego}, \text{semilla}, \text{abono}, \text{plaguicida}, \text{cultivo asociado}\},$$

ninguno de ellos descendiente de $T$. Entonces

$$P(y \mid do(T=t)) = \sum_{z} P(y \mid T=t, Z^*=z)\,P(Z^*=z), \qquad \tau_{ATE} = \mathbb{E}_{Z^*}\big[\mathbb{E}[Y\mid T=1,Z^*] - \mathbb{E}[Y\mid T=0,Z^*]\big].$$

El análisis ajusta además por altitud, departamento, título y crédito, que también satisfacen el criterio y mejoran la precisión. La mano de obra es mediador y **no** se ajusta.

### 3.2 Limitación: el capital latente

Sin los supuestos S1–S3, **ningún conjunto observable** satisface el backdoor, y el ATE no está identificado puntualmente. Por eso cada estimación se acompaña de:

1. **Cotas de Manski** con MTR + MTS, que no usan el DAG.
2. **Sensibilidad:** E-value y Γ* de Rosenbaum.
3. **Controles negativos:** el título, que el fertilizante no puede causar.

En el laboratorio, donde el capital latente es fuerte por construcción, esta estrategia muestra lo que está en juego: el AIPW tiene un sesgo de +12 % (582 frente a 518 kg/ha); las cotas MTR + MTS son [0, 727] kg/ha (IC de Imbens-Manski [0, 762]); el E-value es 2.10 y Γ* = 3.1; y el control negativo detecta la confusión (título z = 5.3, tamaño z = 11.4).

### 3.3 Estrategias descartadas

| Estrategia | Motivo |
|---|---|
| Front-door riego → fertilizante → rendimiento | El riego afecta el rendimiento directamente; el capital confunde riego y fertilizante (§2.3) |
| Front-door por mano de obra | Existe efecto directo $T \to Y$; además, la ENA no mide la mano de obra por cultivo |
| IV con distancia | Viola la exclusión; además, la ENA no trae la distancia |
| RCT | No disponible con datos observacionales; se usa como **benchmark simulado** (§5) |
| RDD / DiD | La ENA 2025 es un corte transversal. Un DiD requeriría varias ENA por distrito y el shock de precios de la urea de 2022 |

### 3.4 Validez externa

El efecto estimado aplica a parcelas de maíz amarillo duro y amiláceo de la campaña 2024–2025. Extrapolar a otros cultivos, a otras campañas climáticas o a dosis distintas no está justificado. El ATU (no el ATE) es el estimando para una política de entrega.

---

## 4. Plan de datos

| Paso | Detalle | Estado |
|---|---|---|
| Base real | ENA 2025 del INEI desde la Plataforma Nacional de Datos Abiertos (licencia ODbL); extracto de 11 797 productores de maíz | ✅ `creacion_datos/01_descarga_ena_2025` |
| Construcción de variables | $T$ (`P238`), $Y$ (producción × kg por unidad ÷ superficie cosechada) y covariables, uniendo módulos por productor y parcela | ✅ `creacion_datos/02_limpieza_ena_2025` |
| Clima y altitud | NASA POWER (lluvia y temperatura de la siembra a la cosecha, corregida por altitud) y Open-Meteo (altitud) | ✅ con caché en `datos/real/ena_2025_maiz/` |
| Auditoría y filtros | Datos completos, superficie ≥ 0.01 ha, rendimiento dentro del percentil 0.5–99.5 por tipo de maíz: 15 137 registros de 9 968 productores | ✅ |
| Banco de pruebas | `datos/synthetic/maiz_dgp/` y `maiz_rct/` con verdad en `truth_instructor_only.csv`; tasas de las variables nuevas calibradas con la ENA | ✅ `creacion_datos/00_creacion_datos_simulados` |
| Reproducibilidad | Semilla 42 en todo; resultados por revisión en `resultados/revision_XX/` al ejecutar los notebooks | ✅ |

---

## 5. Código

```text
des504-fertilizante-maiz/
├── src/
│   ├── dgp_maiz.py        # DGP con verdad conocida; asignacion = "observacional" | "aleatoria"; CATE verdadero
│   ├── estimadores.py     # naive, OLS, IPW, AIPW cross-fit, IV, matching PS
│   ├── cotas.py           # Manski (sin supuestos, MTS, MTR), bootstrap, Imbens-Manski
│   ├── factibilidad.py    # overlap, ESS, MDE, celdas del CATE
│   ├── descubrimiento.py  # PC/FCI con causal-learn, capas temporales, bootstrap
│   ├── robustez.py        # E-value, Rosenbaum, placebos, mediación
│   └── scm_maiz.py        # DAG v1/v2, SCM con DoWhy, guardar/cargar, do(), RCT virtual, falsación
└── notebooks/
    ├── creacion_datos/    # 00 simulación · 01 descarga ENA · 02 limpieza ENA
    └── test/              # 01–03 laboratorio · 04 datos reales
```

**Resultado de validación en el laboratorio (notebook 03):**

| Método | ATE (kg/ha) | Sesgo |
|---|---|---|
| Verdad | 518 | — |
| Diferencia ingenua | 1 802 | +248 % |
| AIPW (observacional) | 582 [535, 629] | +12 % |
| SCM observable, `do()` | 564 | +9 % |
| SCM oráculo (con $U$), `do()` | 512 | −1 % |
| Experimento aleatorio (DGP) | 526 [444, 610] | +2 % (el IC cubre la verdad) |

El SCM hereda los supuestos del DAG: sin $U_c$ repite el sesgo del AIPW. Un RCT **virtual** desde ese SCM queda balanceado, pero su estimación (570 kg/ha) arrastra el mismo sesgo. El balance valida la asignación, no el modelo.

**Resultados con datos reales (notebook 04):**

| | Maíz amarillo duro | Maíz amiláceo |
|---|---|---|
| Diferencia ingenua | 3 091 kg/ha | 324 kg/ha |
| AIPW (bajo S1–S3) | **554 [287, 821] kg/ha (+20 %)** | **91 [41, 141] kg/ha (+6 %)** |
| Manski MTR + MTS | [0, 1 782] | [0, 343] |
| E-value | 1.6 | 1.4 (frágil) |
| Control negativo (título) | z = −1.3 | z = 1.1 |

H1, H3 y H4 se sostienen; **H2 no se confirma** con datos reales; el control negativo no detecta confusión residual, pero el resultado del amiláceo es frágil ante un confusor moderado.

---

## 6. Cronograma

| Hito | Clases del curso | Entregable del proyecto | Estado |
|---|---|---|---|
| Revisión 1 | Clase 5 (caps. 1–5) | Pregunta, DAG a priori, estimadores de Nivel 1, descarte de IV | ✅ 2026-11-04 |
| Revisión 2 | Bloque I (caps. 1–12) | Cotas de Manski, factibilidad, PC/FCI, robustez, mediación | ✅ 2026-11-25 |
| Revisión 3 — Etapa 1: Planificación | Clases 6–8 (caps. 13–19) | DAG v2 falsado, SCM con DoWhy guardado en archivo, `do()`, independencia T–Y, RCT validado, CATE simulado, **esta propuesta** | ✅ 2026-12-02 |
| **Revisión 4 — datos reales** | Caps. 13–16 | ENA 2025 integrada, DAG corregido y verificado, clima de NASA POWER, ATE y CATE reales, cotas y robustez | ✅ 2026-12-02 |
| Etapa 2: Ejecución primaria | Clases 9–11 (caps. 20–25) | CATE real con DML y causal forest (EconML); gasto en fertilizante como proxy de dosis; reporte intermedio | Pendiente |
| Etapa 3: Finalización | Clases 12–16 | Panel de varias ENA por distrito (DiD con el shock de la urea de 2022), sensibilidad exhaustiva, contrafactuales (cap. 19), ATU para política, informe LaTeX y defensa | Pendiente |

**Tareas inmediatas (Etapa 2):**

1. CATE con DML (EconML `CausalForestDML`) sobre la ENA, con IC al 95 %, comparado con el CATE por celdas.
2. Tratamiento continuo: gasto en fertilizante por hectárea.
3. Decidir el estimando del maíz amarillo duro de costa, sin overlap (95 % fertiliza).
4. Sensibilidad del SCM a la fuerza de $U_c$, con un SCM oráculo calibrado por escenario.

---

## 7. Riesgos y mitigación

| Riesgo | Impacto | Mitigación |
|---|---|---|
| La ENA no mide el capital del hogar | ATE identificado solo bajo S1–S3 | Cotas de Manski, E-value, control negativo; crédito y título como proxies |
| Sin overlap en el maíz amarillo duro de costa | Efecto extrapolado | Reportar con recorte de overlap y por región |
| Celdas pequeñas (selva con riego, amiláceo de selva) | CATE no interpretable | Reportar n y SE por celda; DML con regularización |
| Tratamiento binario esconde la dosis | Efecto promedio de dosis heterogéneas | Gasto en fertilizante como tratamiento continuo |
| Clima a 0.5° y altitud aproximada | Error de medición en confusores | Sensibilidad con y sin clima (cambia poco la estimación) |
| Versionado del SCM (pickle) | El `.pkl` solo carga con la misma versión de DoWhy | Se guardan además el DAG (`.gml`, `.csv`) y la tabla de mecanismos |

---

## 8. Transparencia y uso de IA

- **Datos:** el laboratorio usa un DGP sintético con verdad conocida; los datos reales son la ENA 2025 del INEI (licencia ODbL), con clima de NASA POWER y altitud de Open-Meteo.
- **IA:** se usó un asistente de código (Claude Code) para implementar módulos, notebooks y documentos. Todos los resultados se reproducen ejecutando los notebooks con semilla 42.
