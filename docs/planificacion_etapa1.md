# Planificación del proyecto (Etapa 1)

**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026) · Prof. Dr. Jaime Lincovil
**Autor:** Victor Valero · **Fecha:** 2026-12-02 · **Versión:** revisión 3

> **Proyecto.** Efecto causal del fertilizante químico sobre el rendimiento del maíz en el Perú, y su heterogeneidad por riego y región natural.

Esta propuesta cubre los cinco componentes que el sílabo pide para la Etapa 1: pregunta causal, DAG justificado, estrategia de identificación, plan de datos y código esqueleto. Agrega además el cronograma hacia las Etapas 2 y 3, los riesgos y la declaración de transparencia. Las cifras citadas salen del DGP sintético (n = 5 000, semilla 42) que sirve de banco de pruebas mientras se integra la base del curso. No son resultados empíricos sobre el Perú.

---

## 1. Pregunta causal y estimandos

**Pregunta.** ¿Cuánto aumenta el rendimiento del maíz (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural (costa, sierra, selva)?

| Elemento | Definición |
|---|---|
| Unidad | Parcela de maíz en una campaña agrícola |
| Tratamiento $T$ | Uso de fertilizante químico (0/1) |
| Resultado $Y$ | Rendimiento de maíz (kg/ha) |
| Nivel en la jerarquía GCE | **Nivel 2** (intervencional): $P(Y \mid do(T))$ |
| Estimando principal | $\tau_{ATE} = \mathbb{E}[Y \mid do(T=1)] - \mathbb{E}[Y \mid do(T=0)] = \mathbb{E}[Y(1) - Y(0)]$ |
| Estimandos secundarios | CATE $\tau(r, g) = \mathbb{E}[Y(1)-Y(0) \mid \text{región}=r, \text{riego}=g]$; ATT y ATU (este es el relevante para una política de entrega a quienes hoy no fertilizan); NDE/NIE por mano de obra |

**Hipótesis.** H1: $\tau > 0$. H2: el efecto es mayor con riego. H3: el efecto difiere por región. H4: la diferencia ingenua sobrestima el efecto. H5: existe confusión por variables no observadas (capital del hogar, fertilidad del suelo).

---

## 2. DAG justificado

### 2.1 Variables y roles

| Variable | Rol | Observada |
|---|---|---|
| Región natural | Confusor (clima, mercado, sistema productivo) | Sí |
| Altitud | Causa de temperatura y riego | Sí |
| Precipitación, temperatura | Clima de la campaña | Sí |
| Distancia a la capital de provincia | Confusor (acceso a insumos y precios) | Sí |
| Tamaño de parcela | Confusor | Sí |
| Título de propiedad | Hijo del tamaño y del capital (no es confusor de T–Y) | Sí |
| Riego | Confusor y modificador del efecto | Sí |
| Semilla mejorada | Confusor (decisión conjunta con T en la siembra) | Sí |
| Mano de obra (días/ha) | **Mediador** post-tratamiento: no se ajusta | Sí |
| Capital / liquidez del hogar $U_c$ | **Confusor latente** | No |
| Fertilidad del suelo $U_s$ | Causa de $Y$ (no de $T$) | No |

### 2.2 DAG v2 (esta revisión)

Aristas (35 en la codificación con dummies de región; el SCM usa `region` como un solo nodo):

- **Región →** altitud, precipitación, distancia, tamaño, riego, semilla, fertilizante, rendimiento
- **Altitud →** temperatura, riego
- **Distancia →** semilla, fertilizante, rendimiento
- **Tamaño →** título, fertilizante, mano de obra
- **Riego →** semilla, fertilizante, mano de obra, rendimiento
- **Semilla →** fertilizante, rendimiento
- **Fertilizante →** mano de obra, rendimiento · **Mano de obra →** rendimiento · **Precipitación →** rendimiento
- **Latentes:** $U_c \to$ {tamaño, título, riego, semilla, fertilizante, rendimiento}; $U_s \to$ rendimiento

Archivo: `resultados/revision_03/modelos/scm_maiz_oraculo_dag.gml` (con latentes) y `scm_maiz_observable_dag.gml` (sin latentes). Figura: `resultados/revision_03/figuras/dag_v2_scm.png`.

### 2.3 Aristas ausentes justificadas

| Arista ausente | Justificación |
|---|---|
| Rendimiento → cualquier variable | El rendimiento se mide al cierre de la campaña |
| Fertilizante → riego, semilla, tamaño | Son decisiones previas o simultáneas en la siembra (capas temporales del FCI) |
| Título → rendimiento, título → fertilizante | El título no cambia la productividad dados capital y tamaño. Su asociación con $T$ es la huella de $U_c$, y por eso sirve como **control negativo** |
| Distancia ↛ solo vía $T$ | La distancia afecta $Y$ por precios y semilla. Por eso **no es instrumento válido** (revisión 1: F ≈ 81, sesgo +120 %) |
| Altitud → precipitación (quitada en v2) | La lluvia la explica el régimen climático regional. Sin apoyo en FCI ni en la falsación |
| Temperatura → rendimiento (quitada en v2) | Dados región, altitud y lluvia, no aporta. Sin apoyo en los datos |

### 2.4 Validación del DAG (d-separación)

- **Falsación con DoWhy** (condiciones locales de Markov, correlación parcial, 50 permutaciones): el DAG v1 viola 48 de 83 condiciones y el **DAG v2 viola 19 de 73**. Ninguno se rechaza frente a DAGs permutados (p < 0.02). La mayoría de las violaciones restantes son pares de hijos de $U_c$, que es la firma del latente.
- **FCI** (revisión 2): sin conocimiento previo marca aristas `<->` título–fertilizante y título–semilla, consistentes con $U_c$. Con capas temporales recupera F → Y en el 95 % de 100 remuestras.
- **Independencia en los datos simulados:** $T \not\perp Y(0) \mid X$ en el diseño observacional (p < 10⁻⁶) y $T \perp Y(0) \mid X, U$ (p = 0.46). Es evidencia directa de que el supuesto de ignorabilidad falla sin $U_c$.

---

## 3. Estrategia de identificación

### 3.1 Criterio backdoor

En el DAG **sin latentes**, el único conjunto mínimo que bloquea todos los caminos de puerta trasera de $T$ a $Y$ (verificado con d-separación en $G_{\underline{T}}$) es

$$Z^* = \{\text{región}, \text{riego}, \text{distancia}, \text{semilla}, \text{tamaño}\},$$

ninguno de ellos descendiente de $T$. Entonces

$$P(y \mid do(T=t)) = \sum_{z} P(y \mid T=t, Z^*=z)\,P(Z^*=z), \qquad \tau_{ATE} = \mathbb{E}_{Z^*}\big[\mathbb{E}[Y\mid T=1,Z^*] - \mathbb{E}[Y\mid T=0,Z^*]\big].$$

La mano de obra es mediador y **no** se ajusta: ajustarla bloquearía parte del efecto total. El conjunto ampliado del notebook (agrega altitud, lluvia, temperatura y título) también satisface el criterio y mejora la precisión.

### 3.2 Limitación: el capital latente

Con $U_c$ en el DAG, **ningún conjunto observable** satisface el backdoor ($U_c \to T$ y $U_c \to Y$). El ATE no está identificado puntualmente. La estrategia es:

1. **Estimación bajo el supuesto backdoor** (AIPW cross-fit, SCM con `do()`), reportada como cota superior plausible. En el DGP el sesgo es de +18 % (607 frente a 515 kg/ha).
2. **Cotas de Manski** con MTR + MTS: [0, 678] kg/ha, IC de Imbens-Manski [0, 712]. Identificación parcial sin suponer ausencia de $U_c$.
3. **Sensibilidad:** E-value 2.15 y Γ* de Rosenbaum 3.7. El signo es robusto; la magnitud no.
4. **Controles negativos:** título y tamaño (z = 6.0 y 9.5) delatan la confusión latente.

### 3.3 Estrategias descartadas

| Estrategia | Motivo |
|---|---|
| Frontdoor por mano de obra | Existe efecto directo $T \to Y$ (el mediador no capta todo el efecto) |
| IV con distancia | Viola la exclusión |
| RCT | No disponible con la base observacional; se usa como **benchmark simulado** (ver §5) |
| RDD / DiD | Pendientes de la base real (posible subsidio con corte; shock de precios de la urea 2022) |

### 3.4 Validez externa

El DGP calibra niveles de rendimiento por región, pero los parámetros del efecto son supuestos. Con la base real, el efecto aplica a parcelas de maíz de la campaña observada. Extrapolar a otros cultivos, a otras campañas climáticas o a dosis distintas de la observada no está justificado. El ATU (no el ATE) es el estimando para una política de entrega.

---

## 4. Plan de datos

| Paso | Detalle | Estado |
|---|---|---|
| Base del curso | Ubicar el archivo del docente y mapear sus columnas a las 12 variables del DAG; colocarlo en `datos/raw/` | **Pendiente** |
| Auditoría | Tipos, faltantes, rangos y soporte por región × riego (la celda costa-secano es pequeña: 1.6 % en el DGP) | Código listo (notebook 02 §2.2) |
| Faltantes | Tasa por variable; si > 5 % en confusores, imputación múltiple dentro del cross-fitting y análisis de casos completos como sensibilidad | Por implementar con la base |
| Banco de pruebas | `datos/synthetic/maiz_dgp/` (observacional) y `datos/synthetic/maiz_rct/` (experimento aleatorio con las mismas parcelas y los mismos $Y(0)$, $Y(1)$) con verdad en `truth_instructor_only.csv`, incluido el CATE verdadero `cate_x` | Hecho |
| Reproducibilidad | Semilla 42 en todo; resultados por revisión en `resultados/revision_XX/` | Hecho |

---

## 5. Código esqueleto (ya implementado)

```text
proyecto_ciclo/
├── src/
│   ├── dgp_maiz.py        # DGP con verdad conocida; asignacion = "observacional" | "aleatoria"; CATE verdadero
│   ├── estimadores.py     # naive, OLS, IPW, AIPW cross-fit, IV, matching PS
│   ├── cotas.py           # Manski (sin supuestos, MTS, MTR), bootstrap, Imbens-Manski
│   ├── factibilidad.py    # overlap, ESS, MDE, celdas del CATE
│   ├── descubrimiento.py  # PC/FCI con causal-learn, capas temporales, bootstrap
│   ├── robustez.py        # E-value, Rosenbaum, placebos, mediación
│   └── scm_maiz.py        # DAG v1/v2, SCM con DoWhy, guardar/cargar, do(), RCT virtual, falsación
└── notebooks/
    ├── 01_revision1_fertilizante_maiz.ipynb
    ├── 02_bloqueI_completo_fertilizante_maiz.ipynb
    └── 03_scm_dowhy_experimento_aleatorio.ipynb
```

**Flujo del SCM (notebook 03):** DAG v2 → `gcm.StructuralCausalModel` → `assign_causal_mechanisms` + `fit` → se guarda en `resultados/revision_03/modelos/*.pkl` → se recarga → $\mathbb{E}[Y\mid do(T=1)] - \mathbb{E}[Y\mid do(T=0)]$ → RCT virtual con $do(T := \text{Bernoulli}(0.5))$ → validación (balance, Fisher, cobertura del ATE) → CATE por región × riego.

**Resultado de validación en el DGP:**

| Método | ATE (kg/ha) | Sesgo |
|---|---|---|
| Verdad | 515 | — |
| Diferencia ingenua | 1 848 | +259 % |
| AIPW (observacional) | 607 [556, 659] | +18 % |
| SCM observable, `do()` | 607 | +18 % |
| SCM oráculo (con $U$), `do()` | 520 | +1 % |
| Experimento aleatorio (DGP) | 476 [394, 558] | −8 % (el IC cubre la verdad) |

El SCM hereda los supuestos del DAG: sin $U_c$ reproduce el sesgo del AIPW. Un RCT **virtual** desde ese SCM queda balanceado, pero tampoco recupera el ATE (634 kg/ha). El balance valida la asignación, no el modelo.

---

## 6. Cronograma

| Hito | Clases del curso | Entregable del proyecto | Estado |
|---|---|---|---|
| Revisión 1 | Clase 5 (caps. 1–5) | Pregunta, DAG a priori, estimadores de Nivel 1, descarte de IV | ✅ 2026-11-04 |
| Revisión 2 | Bloque I (caps. 1–12) | Cotas de Manski, factibilidad, PC/FCI, robustez, mediación | ✅ 2026-11-25 |
| **Revisión 3 — Etapa 1: Planificación** | Clases 6–8 (caps. 13–19) | DAG v2 falsado, SCM con DoWhy guardado en archivo, `do()`, independencia T–Y, RCT validado, CATE en datos simulados, **esta propuesta** | ✅ 2026-12-02 |
| Etapa 2: Ejecución primaria | Clases 9–11 (caps. 20–25) | Base real integrada; AIPW/DML con EconML; CATE con meta-learners y causal forest; sensibilidad preliminar; reporte intermedio | Pendiente |
| Etapa 3: Finalización | Clases 12–16 | Estimación robusta, sensibilidad exhaustiva (placebo, E-value/Rosenbaum, estrés distribucional), contrafactuales (cap. 19), interpretación de política (ATU), notebook reproducible, informe LaTeX y defensa | Pendiente |

**Tareas inmediatas (Etapa 2):**

1. Integrar la base del curso en `datos/raw/` y correr los notebooks 02 y 03 con ella.
2. Ajustar el SCM observable a la base real; reportar el ATE de `do()` junto con las cotas de Manski.
3. CATE con DML (EconML `CausalForestDML`) con IC al 95 %, comparado con el CATE por celdas.
4. Sensibilidad del SCM a la fuerza de $U_c$, con un SCM oráculo calibrado por escenario.
5. Agregar `dowhy` al `environment.yml` del curso.

---

## 7. Riesgos y mitigación

| Riesgo | Impacto | Mitigación |
|---|---|---|
| La base no tiene capital del hogar | ATE no identificado puntualmente | Cotas de Manski, E-value/Rosenbaum, proxies (activos, crédito) si existen |
| Celdas pequeñas (costa en secano) | CATE ruidoso | Reportar n y error estándar por celda; agrupar o usar DML con regularización |
| Tratamiento binario esconde la dosis | Efecto promedio de dosis heterogéneas | Si la base trae kg/ha de N, extender a tratamiento continuo |
| Versionado del SCM (pickle) | El `.pkl` solo carga con la misma versión de DoWhy | Se guardan además el DAG (`.gml`, `.csv`) y la tabla de mecanismos para reconstruirlo |

---

## 8. Transparencia y uso de IA

- **Datos:** todas las cifras de esta propuesta vienen de un DGP sintético. La fuente real se declarará al integrarla.
- **IA:** se usó un asistente de código (Claude Code) para implementar módulos, notebooks y documentos. Todos los resultados se reproducen ejecutando los notebooks con semilla 42.
- **Licencia:** la del repositorio del curso (`LICENSE`, `LICENSE-CODE`).
