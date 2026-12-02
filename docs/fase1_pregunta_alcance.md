# Fase 1 — Pregunta y alcance

## Tema

**Efecto causal del fertilizante químico sobre el rendimiento del maíz en el Perú: descubrimiento estructural con PC/FCI, identificación por backdoor y redes bayesianas intervencionales.**

## Encaje en la guía de proyectos

- Se presenta como la **Cat. 2, propuesta #1** ("Descubrimiento estructural + estimación heterogénea bajo confusión latente": FCI → ADMG → backdoor/frontdoor → DML/CATE → política), aplicada a datos reales peruanos.
- Hay que confirmarlo con el docente (asunto `[ICA2026-PROYECTO]`).
- La rúbrica pesa Formulación, DAG e Identificación con 20 % cada una en la Etapa 1. Por eso el descubrimiento causal y la red bayesiana **sirven a un estimando**; no son el producto final.

## Pregunta

¿Cuánto aumenta el rendimiento (kg/ha) usar fertilizante químico, y cómo cambia ese efecto con el riego y la región natural?

| Elemento | Definición |
|---|---|
| Tratamiento T | Uso de fertilizante químico en la parcela (0/1) |
| Resultado Y | Rendimiento de maíz (kg/ha) en la campaña |
| Estimando principal | τ_ATE = E[Y(1) − Y(0)] — Nivel 1 GCE |
| Estimando secundario | τ(x) = E[Y(1) − Y(0) \| riego, región] — CATE |
| Extensión | P(Y \| do(T=1)) frente a P(Y \| do(T=0)) con la red bayesiana — Nivel 2 GCE (forma) |
| Identificación | Backdoor con X = {región, altitud, distancia, clima, tamaño, título, riego, semilla} + sensibilidad al confusor latente |

## Hipótesis

- **H1:** τ_ATE > 0.
- **H2:** τ(riego = 1) > τ(secano). Sin agua disponible, la respuesta al nitrógeno se limita.
- **H3:** el efecto difiere por región natural (costa, sierra, selva). Hay que definir si se reporta en kg/ha o en logaritmo.
- **H4:** la diferencia ingenua de medias sobrestima el ATE, por selección positiva vía riego, tamaño y capital del hogar.
- **H5:** queda confusión latente (suelo, capital del hogar). FCI debería mostrar aristas `↔` u `o→` entre fertilizante y rendimiento.
- **H6 (Nivel 2):** las distribuciones intervencionales difieren en forma, no solo en media; por ejemplo, el fertilizante reduce la cola baja.

## Preguntas descartadas y por qué

| Pregunta | Motivo del descarte |
|---|---|
| "¿El efecto del fertilizante está mediado por el riego?" | Dirección causal errónea: el riego es infraestructura previa, es decir, **confusor y modificador**, no mediador. |
| Semilla mejorada → rendimiento, mediado por fertilizante (NDE/NIE) | Semilla y fertilizante se adoptan en paquete; el orden temporal no es defendible. |
| IV con distancia al mercado | Viola la exclusión: la distancia afecta Y por precios y por la semilla. El notebook de la revisión 1 lo demuestra con F ≈ 81 y un sesgo de +120 %. |

## Riesgos identificados

1. **Positividad en la costa:** la adopción de fertilizante es muy alta. Una opción es restringir el análisis a sierra y selva, o al soporte común.
2. **Confusor latente (capital del hogar):** el chequeo backdoor confirma que con lo observable el camino queda abierto. Se mitiga con proxies, análisis de sensibilidad (E-value, Γ de Rosenbaum) y FCI.
3. **Mano de obra es post-tratamiento:** no debe entrar en el conjunto de ajuste.
4. **Rendimiento autorreportado:** outliers, heaping y unidades locales. Se trata en la Fase 2.
