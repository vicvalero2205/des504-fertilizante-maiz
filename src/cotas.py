"""Cotas de Manski para el ATE (identificación parcial, Cap. 11).

Cuando la ignorabilidad no se puede defender (aquí, por el capital del hogar
no observado), el ATE no está identificado puntualmente. Las cotas de Manski
responden a una pregunta más modesta: ¿qué intervalo de valores del ATE es
compatible con los datos y con supuestos cada vez más fuertes?

Escalera de supuestos implementada
----------------------------------
1. **Sin supuestos** (Manski, 1990): solo que Y está acotada en [y_min, y_max].
   El ancho del intervalo es siempre ``y_max − y_min`` y contiene al cero.
2. **MTS** — selección monótona del tratamiento (Manski y Pepper, 2000):
   quienes fertilizan tendrían rendimientos potenciales al menos tan altos
   como quienes no, ``E[Y(t)|T=1] ≥ E[Y(t)|T=0]``. Recorta la cota superior
   a la diferencia ingenua.
3. **MTR** — respuesta monótona al tratamiento (Manski, 1997):
   ``Y_i(1) ≥ Y_i(0)`` para toda parcela. Recorta la cota inferior a 0.
4. **MTR + MTS**: ATE ∈ [0, diferencia ingenua].

Todas las cotas se pueden calcular por estratos (p. ej. región × riego) y
agregar con los pesos de cada estrato: así el soporte [y_min, y_max] es el de
cada estrato y MTS se exige solo dentro del estrato, lo que estrecha el
intervalo.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm

SEED = 42
SUPUESTOS = ("Sin supuestos", "MTS", "MTR", "MTR + MTS")


def _cotas_un_estrato(y: np.ndarray, t: np.ndarray, y_min: float, y_max: float) -> dict:
    """Cotas del ATE en un estrato, para los cuatro juegos de supuestos."""
    p = t.mean()
    m1, m0 = y[t == 1].mean(), y[t == 0].mean()

    # Sin supuestos: los contrafactuales no observados toman el peor/mejor valor.
    ey1 = (p * m1 + (1 - p) * y_min, p * m1 + (1 - p) * y_max)
    ey0 = ((1 - p) * m0 + p * y_min, (1 - p) * m0 + p * y_max)
    sin = (ey1[0] - ey0[1], ey1[1] - ey0[0])

    # MTS: E[Y(1)|T=0] ≤ m1 y E[Y(0)|T=1] ≥ m0.
    mts = (sin[0], m1 - m0)
    # MTR: Y(1) ≥ Y(0) ⇒ ATE ≥ 0.
    mtr = (max(sin[0], 0.0), sin[1])
    mtr_mts = (max(mts[0], 0.0), mts[1])

    return {"n": len(y), "p": p, "y_min": y_min, "y_max": y_max,
            "naive": m1 - m0,
            **{f"{s}|inf": b[0] for s, b in zip(SUPUESTOS, (sin, mts, mtr, mtr_mts), strict=True)},
            **{f"{s}|sup": b[1] for s, b in zip(SUPUESTOS, (sin, mts, mtr, mtr_mts), strict=True)}}


def soporte(y: np.ndarray, q: float = 0.005) -> tuple[float, float]:
    """Soporte empírico [q, 1−q] del rendimiento.

    Con ``q = 0`` se usan el mínimo y el máximo muestrales. Recortar un 0.5 %
    por cola evita que un outlier autorreportado ensanche todas las cotas;
    el costo es que el soporte deja de ser un supuesto "sin supuestos" puro.
    """
    return float(np.quantile(y, q)), float(np.quantile(y, 1 - q))


def cotas_por_estrato(df: pd.DataFrame, y: str, t: str, estratos: list[str] | None = None,
                      q_soporte: float = 0.005) -> pd.DataFrame:
    """Cotas de cada estrato (una fila por estrato, columnas ``<supuesto>|inf`` y ``|sup``)."""
    grupos = [((), df)] if not estratos else list(df.groupby(estratos))
    filas = []
    for clave, g in grupos:
        yy, tt = g[y].to_numpy(float), g[t].to_numpy(int)
        if tt.min() == tt.max():
            raise ValueError(f"Estrato {clave} sin tratados o sin controles: no hay overlap.")
        fila = _cotas_un_estrato(yy, tt, *soporte(yy, q_soporte))
        fila["estrato"] = clave
        filas.append(fila)
    return pd.DataFrame(filas).set_index("estrato")


def cotas_manski(df: pd.DataFrame, y: str, t: str, estratos: list[str] | None = None,
                 q_soporte: float = 0.005) -> pd.DataFrame:
    """Cotas del ATE bajo la escalera de supuestos, global o por estratos.

    Parameters
    ----------
    df : pd.DataFrame
        Datos con resultado y tratamiento binario.
    y, t : str
        Nombres de las columnas de resultado y tratamiento.
    estratos : list[str] | None
        Variables de estratificación. Si es ``None`` se calcula sin estratos.
    q_soporte : float
        Recorte por cola para definir el soporte [y_min, y_max] de cada estrato.

    Returns
    -------
    pd.DataFrame
        Una fila por supuesto con columnas ``inf``, ``sup``, ``ancho`` y
        ``contiene_0``: promedio de las cotas de cada estrato ponderado por su
        tamaño. El detalle por estrato está en :func:`cotas_por_estrato`.
    """
    det = cotas_por_estrato(df, y, t, estratos, q_soporte)
    w = det["n"] / det["n"].sum()
    out = pd.DataFrame({
        "inf": [(w * det[f"{s}|inf"]).sum() for s in SUPUESTOS],
        "sup": [(w * det[f"{s}|sup"]).sum() for s in SUPUESTOS],
    }, index=pd.Index(SUPUESTOS, name="supuesto"))
    out["ancho"] = out["sup"] - out["inf"]
    out["contiene_0"] = (out["inf"] <= 0) & (out["sup"] >= 0)
    return out


def bootstrap_cotas(df: pd.DataFrame, y: str, t: str, estratos: list[str] | None = None,
                    B: int = 300, q_soporte: float = 0.005, seed: int = SEED) -> pd.DataFrame:
    """Errores estándar bootstrap de cada cota (remuestreo de parcelas)."""
    rng = np.random.default_rng(seed)
    n = len(df)
    inf, sup = [], []
    for _ in range(B):
        bs = df.iloc[rng.integers(0, n, n)]
        try:
            c = cotas_manski(bs, y, t, estratos, q_soporte)
        except ValueError:  # un estrato quedó sin tratados o sin controles
            continue
        inf.append(c["inf"].to_numpy())
        sup.append(c["sup"].to_numpy())
    inf, sup = np.array(inf), np.array(sup)
    return pd.DataFrame({"se_inf": inf.std(axis=0, ddof=1), "se_sup": sup.std(axis=0, ddof=1),
                         "B_efectivo": len(inf)}, index=pd.Index(SUPUESTOS, name="supuesto"))


def ic_imbens_manski(inf: float, sup: float, se_inf: float, se_sup: float,
                     nivel: float = 0.95) -> tuple[float, float]:
    """Intervalo de confianza para el ATE parcialmente identificado (Imbens y Manski, 2004).

    Cubre el **parámetro** (no todo el intervalo de identificación) con
    probabilidad ``nivel``. El valor crítico ``c`` resuelve
    Φ(c + Δ/σ) − Φ(−c) = nivel, con Δ el ancho y σ = max(se_inf, se_sup):
    si el intervalo es ancho, c → z_{nivel} unilateral (1.645 al 95 %);
    si colapsa a un punto, c → 1.96.
    """
    sigma = max(se_inf, se_sup)
    delta = max(sup - inf, 0.0)
    c = brentq(lambda c: norm.cdf(c + delta / sigma) - norm.cdf(-c) - nivel, 0, 10)
    return inf - c * se_inf, sup + c * se_sup


def cota_libro_adaptada(y: np.ndarray, t: np.ndarray, y_min: float, y_max: float,
                        z: float = 1.96) -> tuple[float, float]:
    """Cota de Manski "adaptada" del Teorema 11.1 del libro del curso.

    τ ∈ [τ_obs − Δ0(1−p) − Δ1·p − ε(n), τ_obs + Δ0(1−p) + Δ1·p + ε(n)],
    con ε(n) = C/√n0 + C/√n1. Aquí se toma C = z·sd(Y) (Paso 1 de la
    demostración A.29: C depende de la varianza de Y).

    Está centrada en la diferencia ingenua y su semiancho es Δ, por lo que es
    el doble de ancha que la cota sharp de Manski (1990). Se reporta solo
    para comparar con el texto del curso.
    """
    p = t.mean()
    n1, n0 = (t == 1).sum(), (t == 0).sum()
    tau_obs = y[t == 1].mean() - y[t == 0].mean()
    delta = y_max - y_min
    C = z * y.std(ddof=1)
    eps = C / np.sqrt(n0) + C / np.sqrt(n1)
    semiancho = delta * (1 - p) + delta * p + eps
    return tau_obs - semiancho, tau_obs + semiancho
