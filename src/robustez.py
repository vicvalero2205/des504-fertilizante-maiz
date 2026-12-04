"""Robustez y mediación del Bloque I (Caps. 10 y 11).

- E-value para un resultado continuo (VanderWeele y Ding, 2017).
- Pruebas placebo: tratamiento permutado y resultado de control negativo.
- Mediación por la fórmula de Pearl con modelos lineales (NDE / NIE).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

SEED = 42


def e_value_continuo(ate: float, se: float, sd_y: float) -> dict:
    """E-value de un efecto en escala continua.

    Se pasa el efecto a diferencia estandarizada d = ATE / sd(Y) y luego a
    razón de riesgos aproximada RR ≈ exp(0.91·d) (VanderWeele y Ding, 2017).
    E = RR + √(RR·(RR − 1)). Se reporta también el E-value del límite del
    IC 95 % más cercano al nulo.
    """
    def _e(rr: float) -> float:
        rr = rr if rr >= 1 else 1 / rr
        return float(rr + np.sqrt(rr * (rr - 1)))

    d = ate / sd_y
    lim = ate - 1.96 * se if ate > 0 else ate + 1.96 * se
    d_lim = lim / sd_y
    rr, rr_lim = np.exp(0.91 * d), np.exp(0.91 * d_lim)
    e_lim = 1.0 if np.sign(lim) != np.sign(ate) else _e(rr_lim)
    return {"d_estandarizada": d, "RR_aprox": rr, "E_value": _e(rr), "E_value_IC": e_lim}


def clasificar_e_value(e: float) -> str:
    """Escala del Teorema 11.3 del libro del curso."""
    return "frágil" if e < 1.5 else "moderadamente robusta" if e < 2.5 else "robusta"


def placebo_permutado(estimador, y: np.ndarray, t: np.ndarray, X: pd.DataFrame,
                      R: int = 20, seed: int = SEED) -> pd.DataFrame:
    """Aplica ``estimador(y, t_perm, X)`` con el tratamiento permutado ``R`` veces.

    Si el estimador está bien calibrado, el "efecto" debe rondar 0 y el IC
    debe contener al 0 en ≈ 95 % de las réplicas.
    """
    rng = np.random.default_rng(seed)
    filas = []
    for r in range(R):
        res = estimador(y, rng.permutation(t), X)
        filas.append({"replica": r, "ate": res["ate"], "se": res["se"]})
    out = pd.DataFrame(filas)
    out["ic_contiene_0"] = (out["ate"] - 1.96 * out["se"] <= 0) & (out["ate"] + 1.96 * out["se"] >= 0)
    return out


def mediacion_lineal(df: pd.DataFrame, y: str, t: str, m: str, X: pd.DataFrame,
                     interaccion: bool = True) -> dict:
    """NDE y NIE por la fórmula de mediación de Pearl con modelos lineales (Cap. 10).

    M = α0 + α1·T + α'X + ε_M
    Y = β0 + β1·T + β2·M + β3·T·M + β'X + ε_Y
    NDE = β1 + β3·E[M(0)],   NIE = (β2 + β3)·α1,   TE = NDE + NIE.

    Identificación: ignorabilidad secuencial. Hereda el sesgo del confusor
    latente T–Y (capital del hogar) igual que el ATE.
    """
    Xv = X.to_numpy(float)
    T, M, Y = (df[c].to_numpy(float) for c in (t, m, y))
    fm = sm.OLS(M, sm.add_constant(np.column_stack([T, Xv]))).fit(cov_type="HC1")
    cols = [T, M] + ([T * M] if interaccion else []) + [Xv]
    fy = sm.OLS(Y, sm.add_constant(np.column_stack(cols))).fit(cov_type="HC1")
    a1 = fm.params[1]
    b1, b2 = fy.params[1], fy.params[2]
    b3 = fy.params[3] if interaccion else 0.0
    m0 = fm.predict(sm.add_constant(np.column_stack([np.zeros_like(T), Xv]), has_constant="add")).mean()
    nde = b1 + b3 * m0
    nie = (b2 + b3) * a1
    return {"NDE": nde, "NIE": nie, "TE": nde + nie, "prop_mediada": nie / (nde + nie),
            "alpha_T_sobre_M": a1, "beta_M_sobre_Y": b2, "beta_TxM": b3}


def rosenbaum_wilcoxon(diferencias: np.ndarray, gammas=(1, 1.5, 2, 3, 4, 5, 6, 8)) -> pd.DataFrame:
    """Cota superior del p-valor del test de rangos con signo de Wilcoxon bajo Γ (Cap. 11).

    Bajo un sesgo oculto de magnitud Γ, la probabilidad de que la diferencia
    de un par sea positiva está acotada por p⁺ = Γ/(1+Γ). Con aproximación
    normal: E = p⁺·n(n+1)/2, Var = p⁺(1−p⁺)·n(n+1)(2n+1)/6.
    """
    from scipy.stats import norm, rankdata

    d = diferencias[diferencias != 0]
    n = len(d)
    T = rankdata(np.abs(d))[d > 0].sum()
    filas = []
    for g in gammas:
        p = g / (1 + g)
        mu = p * n * (n + 1) / 2
        var = p * (1 - p) * n * (n + 1) * (2 * n + 1) / 6
        filas.append({"Gamma": g, "p_valor_max": float(1 - norm.cdf((T - mu) / np.sqrt(var)))})
    return pd.DataFrame(filas)


def gamma_critico(diferencias: np.ndarray, alpha: float = 0.05, hasta: float = 50.0) -> float:
    """Γ* = menor Γ para el que el p-valor máximo de Wilcoxon supera ``alpha``."""
    from scipy.optimize import brentq

    def f(g: float) -> float:
        return rosenbaum_wilcoxon(diferencias, [g])["p_valor_max"].iloc[0] - alpha

    if f(1.0) > 0:
        return 1.0
    if f(hasta) < 0:
        return float("inf")
    return float(brentq(f, 1.0, hasta))
