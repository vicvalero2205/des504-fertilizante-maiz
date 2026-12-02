# Evidencias bibliográficas

**Proyecto:** Efecto causal del fertilizante químico sobre el rendimiento del maíz en el Perú
**Curso:** DES504 — Inferencia Causal Aplicada con Python (UNI 2026)
**Versión:** 2026-11-14 (Revisión 2)

Este documento reúne la literatura que sostiene tres cosas del proyecto:

1. **Las aristas del DAG**: cada flecha del DAG a priori debe tener sustento teórico o empírico (rúbrica E1, "Especificación del DAG").
2. **Los supuestos de identificación parcial** (MTR y MTS de las cotas de Manski): qué dice la evidencia sobre su plausibilidad.
3. **Los métodos**: referencias originales de cada técnica que usa el notebook.

> **Nota de verificación.** Antes de citar en el informe LaTeX, confirmar volumen, páginas y DOI en la fuente original. Las cifras de efecto se citan de forma cualitativa a propósito: no deben copiarse al informe sin revisar la tabla correspondiente del artículo.

---

## 1. Evidencia empírica sobre fertilizante y rendimiento

### 1.1 El efecto existe, pero depende de la dosis y del contexto (H1)

| Referencia | Diseño | Hallazgo relevante | Uso en el proyecto |
|---|---|---|---|
| Duflo, Kremer y Robinson (2008) | Ensayos en parcelas de agricultores de maíz en Kenia occidental | Dosis pequeñas de fertilizante de cobertura dan retornos altos; el paquete completo recomendado por el ministerio no es rentable para el agricultor promedio | Sustenta **H1** (τ > 0). Advierte que un T binario mezcla dosis distintas: queda como limitación y como motivo para estudiar dosis si la base lo permite |
| Beaman, Karlan, Thuysbaert y Udry (2013) | Experimento con fertilizante gratuito a productoras de arroz en Malí | Aumentan el uso y la producción, pero no necesariamente la ganancia; hay heterogeneidad en quién se beneficia | Distingue **efecto en rendimiento** (nuestro estimando) de **rentabilidad**. Apoya reportar CATE |
| Jayne y Rashid (2013) | Síntesis de programas de subsidio a insumos en África subsahariana | La respuesta del rendimiento en campos de agricultores suele ser menor que en estaciones experimentales | Da un **rango de plausibilidad**: un ATE observacional muy por encima de la respuesta agronómica sugiere sesgo de selección (H4) |
| Carter, Laajaj y Yang (2021) | Subsidios aleatorizados en Mozambique | Los subsidios aumentan el uso y los rendimientos; hay efectos derrame vía redes sociales | Sustenta **H1** con diseño experimental. Los derrames cuestionan **SUTVA** (ver §3) |

### 1.2 El efecto cambia con el agua y el suelo (H2, H3)

| Referencia | Diseño | Hallazgo relevante | Uso en el proyecto |
|---|---|---|---|
| Mueller, Gerber, Johnston, Ray, Ramankutty y Foley (2012) | Análisis global de brechas de rendimiento | Cerrar brechas exige manejar nutrientes **y** agua a la vez; los insumos son complementarios | Sustenta **H2** (riego modifica el efecto) y las aristas Riego → Rendimiento y Riego → Fertilizante |
| Cassman, Dobermann y Walters (2002) | Revisión agronómica sobre eficiencia de uso del nitrógeno | La eficiencia del N aplicado depende del manejo del cultivo y de la disponibilidad hídrica | Mecanismo agronómico detrás de **H2** |
| Marenya y Barrett (2009) | Datos de parcelas en Kenia occidental | La respuesta al fertilizante está condicionada por la calidad del suelo (carbono orgánico): en suelos degradados es baja | Justifica **Suelo (U) → Rendimiento** y que el suelo sea **modificador de efecto**. Explica por qué el confusor latente puede sesgar también el CATE |

### 1.3 Quién adopta y por qué (confusores del DAG)

| Referencia | Hallazgo relevante | Arista que sustenta |
|---|---|---|
| Foster y Rosenzweig (2010) | La adopción de tecnología agrícola depende de aprendizaje, crédito, riesgo y escala | Capital (U) → Fertilizante; Tamaño → Fertilizante; Título → acceso a crédito |
| Duflo, Kremer y Robinson (2011) | Muchos agricultores no compran fertilizante aunque sea rentable; la liquidez en el momento de la compra y el sesgo de presente importan | **Capital/liquidez (U) → Fertilizante**: el confusor latente principal |
| Suri (2011) | Los retornos al maíz híbrido con fertilizante son heterogéneos; algunos agricultores con retornos altos no adoptan por costos de acceso (infraestructura, distancia) | Distancia → Fertilizante; **efecto heterogéneo** (CATE). Cuestiona MTS (ver §2) |
| Sheahan y Barrett (2017) | En África subsahariana el uso de insumos es heterogéneo y los insumos modernos se adoptan juntos | Semilla mejorada ↔ Fertilizante como **paquete**: por eso comparten capa temporal en el descubrimiento causal |

---

## 2. Plausibilidad de los supuestos de las cotas de Manski

| Supuesto | Enunciado | Evidencia a favor | Evidencia en contra | Decisión |
|---|---|---|---|---|
| **MTR** (respuesta monótona) | Yᵢ(1) ≥ Yᵢ(0): el fertilizante no reduce el rendimiento de ninguna parcela | Duflo et al. (2008); Carter et al. (2021): el efecto medio es positivo y agronómicamente esperado | Con sobredosis, sequía o salinidad el rendimiento puede caer (Cassman et al., 2002); en la costa con suelos salinos el supuesto es más débil | Se mantiene como supuesto principal y se reporta también la cota sin MTR |
| **MTS** (selección monótona) | E[Y(t) \| T=1] ≥ E[Y(t) \| T=0]: quien fertiliza tendría mejor rendimiento potencial | Foster y Rosenzweig (2010); Duflo et al. (2011): adoptan los hogares con más capital, crédito y riego | Suri (2011): selección por **ventaja comparativa**; hay agricultores con alto rendimiento potencial que no adoptan por costos | Se usa **dentro de estratos** región × riego, donde es más defendible, y se reporta la cota sin MTS |

En el DGP sintético ambos supuestos se cumplen por construcción; el notebook lo verifica con la tabla de verdad. Con la base real no se pueden testear: son supuestos de identificación, no hipótesis.

---

## 3. Amenazas a la validez señaladas por la literatura

| Amenaza | Fuente | Cómo se trata |
|---|---|---|
| Derrames entre vecinos (viola SUTVA) | Carter et al. (2021) | Se discute como limitación; análisis por conglomerado (distrito) si la base lo permite |
| Dosis heterogénea dentro de T = 1 | Duflo et al. (2008) | T binario como primera aproximación; dosis (kg/ha) como extensión |
| Rendimiento autorreportado | Práctica de encuestas agropecuarias (INEI, ENA) | Winsorización por región; las cotas usan soporte recortado al 0.5 % |
| Selección por ventaja comparativa | Suri (2011) | CATE por región y riego; cota sin MTS como escenario conservador |
| Respuesta condicionada al suelo no observado | Marenya y Barrett (2009) | Sensibilidad (E-value) y cotas de Manski |

---

## 4. Referencias de métodos usados en el notebook

### Identificación parcial (cotas)
- Manski, C. F. (1990). Nonparametric bounds on treatment effects. *American Economic Review*, 80(2), 319–323.
- Manski, C. F. (1997). Monotone treatment response. *Econometrica*, 65(6), 1311–1334.
- Manski, C. F. y Pepper, J. V. (2000). Monotone instrumental variables: with an application to the returns to schooling. *Econometrica*, 68(4), 997–1010.
- Manski, C. F. (2003). *Partial Identification of Probability Distributions*. Springer.
- Imbens, G. W. y Manski, C. F. (2004). Confidence intervals for partially identified parameters. *Econometrica*, 72(6), 1845–1857.

### Factibilidad, overlap y potencia
- Crump, R. K., Hotz, V. J., Imbens, G. W. y Mitnik, O. A. (2009). Dealing with limited overlap in estimation of average treatment effects. *Biometrika*, 96(1), 187–199.
- Kish, L. (1965). *Survey Sampling*. Wiley. (Tamaño muestral efectivo.)
- Rosenbaum, P. R. y Rubin, D. B. (1983). The central role of the propensity score in observational studies for causal effects. *Biometrika*, 70(1), 41–55.

### Descubrimiento causal
- Spirtes, P., Glymour, C. y Scheines, R. (2000). *Causation, Prediction, and Search* (2.ª ed.). MIT Press.
- Meek, C. (1995). Causal inference and causal explanation with background knowledge. *Proceedings of the 11th Conference on Uncertainty in Artificial Intelligence*, 403–410.
- Zhang, J. (2008). On the completeness of orientation rules for causal discovery in the presence of latent confounders and selection bias. *Artificial Intelligence*, 172(16–17), 1873–1896.
- Colombo, D. y Maathuis, M. H. (2014). Order-independent constraint-based causal structure learning. *Journal of Machine Learning Research*, 15, 3741–3782. (PC estable.)
- Kalisch, M. y Bühlmann, P. (2007). Estimating high-dimensional directed acyclic graphs with the PC-algorithm. *Journal of Machine Learning Research*, 8, 613–636.

### Robustez y mediación
- VanderWeele, T. J. y Ding, P. (2017). Sensitivity analysis in observational research: introducing the E-value. *Annals of Internal Medicine*, 167(4), 268–274.
- Rosenbaum, P. R. (2002). *Observational Studies* (2.ª ed.). Springer.
- Cinelli, C. y Hazlett, C. (2020). Making sense of sensitivity: extending omitted variable bias. *Journal of the Royal Statistical Society: Series B*, 82(1), 39–67.
- Lipsitch, M., Tchetgen Tchetgen, E. y Cohen, T. (2010). Negative controls: a tool for detecting confounding and bias in observational studies. *Epidemiology*, 21(3), 383–388.
- Pearl, J. (2001). Direct and indirect effects. *Proceedings of the 17th Conference on Uncertainty in Artificial Intelligence*, 411–420.
- Imai, K., Keele, L. y Tingley, D. (2010). A general approach to causal mediation analysis. *Psychological Methods*, 15(4), 309–334.

---

## 5. Referencias empíricas (agronomía y economía agrícola)

- Beaman, L., Karlan, D., Thuysbaert, B. y Udry, C. (2013). Profitability of fertilizer: experimental evidence from female rice farmers in Mali. *American Economic Review*, 103(3), 381–386.
- Carter, M., Laajaj, R. y Yang, D. (2021). Subsidies and the African Green Revolution: direct effects and social network spillovers of randomized input subsidies in Mozambique. *American Economic Journal: Applied Economics*, 13(2), 206–229.
- Cassman, K. G., Dobermann, A. y Walters, D. T. (2002). Agroecosystems, nitrogen-use efficiency, and nitrogen management. *Ambio*, 31(2), 132–140.
- Duflo, E., Kremer, M. y Robinson, J. (2008). How high are rates of return to fertilizer? Evidence from field experiments in Kenya. *American Economic Review*, 98(2), 482–488.
- Duflo, E., Kremer, M. y Robinson, J. (2011). Nudging farmers to use fertilizer: theory and experimental evidence from Kenya. *American Economic Review*, 101(6), 2350–2390.
- Foster, A. D. y Rosenzweig, M. R. (2010). Microeconomics of technology adoption. *Annual Review of Economics*, 2, 395–424.
- Jayne, T. S. y Rashid, S. (2013). Input subsidy programs in sub-Saharan Africa: a synthesis of recent evidence. *Agricultural Economics*, 44(6), 547–562.
- Marenya, P. P. y Barrett, C. B. (2009). State-conditional fertilizer yield response on western Kenyan farms. *American Journal of Agricultural Economics*, 91(4), 991–1006.
- Mueller, N. D., Gerber, J. S., Johnston, M., Ray, D. K., Ramankutty, N. y Foley, J. A. (2012). Closing yield gaps through nutrient and water management. *Nature*, 490, 254–257.
- Sheahan, M. y Barrett, C. B. (2017). Ten striking facts about agricultural input use in Sub-Saharan Africa. *Food Policy*, 67, 12–25.
- Suri, T. (2011). Selection and comparative advantage in technology adoption. *Econometrica*, 79(1), 159–209.

### Pendiente: evidencia peruana

La literatura citada es mayoritariamente africana, porque ahí están los experimentos de referencia. Para la Etapa 3 hace falta evidencia del Perú:

- [ ] Documentación metodológica de la ENA (INEI): definición de uso de fertilizante y de rendimiento.
- [ ] Estudios de MIDAGRI o del INIA sobre respuesta del maíz amarillo duro (costa y selva) y amiláceo (sierra) al nitrógeno.
- [ ] Normativa y cobertura del apoyo a la compra de fertilizantes de 2022–2023 (alza de la urea). Es un posible experimento natural para DiD o IV; hay que verificar la norma exacta y la focalización antes de usarlo.
