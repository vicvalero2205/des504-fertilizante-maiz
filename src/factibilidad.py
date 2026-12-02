"""Diagnósticos de factibilidad del diseño (Caps. 2, 3, 4, 11 y 12).

Antes de estimar hay que saber si la base permite responder la pregunta:
¿hay overlap?, ¿cuánta información efectiva queda tras ponderar?, ¿qué
efecto mínimo se puede detectar?, ¿qué celdas del CATE tienen datos?
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm


def resumen_overlap(e: np.ndarray, t: np.ndarray, grupos: pd.Series | None = None,
                    lim: tuple[float, float] = (0.05, 0.95)) -> pd.DataFrame:
    """Fracción de unidades con ê(X) fuera de ``lim`` y rango de ê por grupo de tratamiento.

    Si ``grupos`` se entrega (p. ej. la región), el resumen se hace por grupo.
    """
    d = pd.DataFrame({"e": e, "t": t, "g": "Total" if grupos is None else np.asarray(grupos)})
    filas = []
    for g, s in list(d.groupby("g")) + ([("Total", d)] if grupos is not None else []):
        filas.append({
            "grupo": g, "n": len(s),
            "adopcion": s["t"].mean(),
            "e_min_tratados": s.loc[s.t == 1, "e"].min(),
            "e_max_controles": s.loc[s.t == 0, "e"].max(),
            f"%_fuera_[{lim[0]},{lim[1]}]": 100 * ((s.e < lim[0]) | (s.e > lim[1])).mean(),
        })
    return pd.DataFrame(filas).set_index("grupo").round(3)


def tamano_efectivo(e: np.ndarray, t: np.ndarray, clip: tuple[float, float] = (0.01, 0.99)) -> dict:
    """Tamaño muestral efectivo de Kish de los pesos IPW, por brazo.

    ESS = (Σw)² / Σw². Si el ESS es mucho menor que n, unas pocas parcelas
    con ê extremo dominan la estimación (síntoma de overlap débil, Cap. 4).
    """
    e = np.clip(e, *clip)
    out = {}
    for d, w in ((1, 1 / e), (0, 1 / (1 - e))):
        w = w[t == d]
        out[f"n_T{d}"] = int((t == d).sum())
        out[f"ESS_T{d}"] = float(w.sum() ** 2 / (w ** 2).sum())
        out[f"ESS/n_T{d}"] = out[f"ESS_T{d}"] / out[f"n_T{d}"]
    return out


def efecto_minimo_detectable(sd: float, n1: int, n0: int, alpha: float = 0.05,
                             potencia: float = 0.80, r2: float = 0.0) -> float:
    """MDE de una diferencia de medias, en las unidades de Y.

    MDE = (z_{1−α/2} + z_{potencia}) · sd · √(1−R²) · √(1/n1 + 1/n0).
    ``r2`` es la fracción de varianza de Y que explican las covariables
    (ajustar por X reduce el MDE).
    """
    z = norm.ppf(1 - alpha / 2) + norm.ppf(potencia)
    return float(z * sd * np.sqrt(1 - r2) * np.sqrt(1 / n1 + 1 / n0))


def potencia_placebo(delta_sd: float, n: int, alpha: float = 0.05) -> float:
    """Potencia aproximada de un test placebo (Teorema 11.4 del libro).

    Potencia ≈ Φ(δ√n/σ − z_{1−α}), con ``delta_sd`` = δ/σ.
    """
    return float(norm.cdf(delta_sd * np.sqrt(n) - norm.ppf(1 - alpha)))


def celdas_cate(df: pd.DataFrame, t: str, por: list[str], minimo: int = 30) -> pd.DataFrame:
    """Tratados y controles por celda del CATE; marca las celdas con menos de ``minimo``."""
    tab = df.groupby(por)[t].agg(n="size", tratados="sum")
    tab["controles"] = tab["n"] - tab["tratados"]
    tab["adopcion"] = (tab["tratados"] / tab["n"]).round(3)
    tab["suficiente"] = (tab[["tratados", "controles"]].min(axis=1) >= minimo)
    return tab
