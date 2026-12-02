"""Estimadores de Nivel 1 (clases 2–5) usados en el proyecto.

Todos devuelven un ``dict`` con la estimación y, cuando aplica, su error
estándar, para poder apilarlos en una sola tabla comparativa.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.model_selection import KFold

SEED = 42
CLIP = (0.01, 0.99)


def diseno(df: pd.DataFrame, covariables: list[str]) -> pd.DataFrame:
    """Matriz de covariables con dummies para las categóricas (base omitida)."""
    return pd.get_dummies(df[covariables], drop_first=True, dtype=float)


def naive(y: np.ndarray, t: np.ndarray) -> dict:
    """Diferencia de medias tratados − controles (Cap. 2)."""
    d = y[t == 1].mean() - y[t == 0].mean()
    se = np.sqrt(y[t == 1].var(ddof=1) / (t == 1).sum() + y[t == 0].var(ddof=1) / (t == 0).sum())
    return {"metodo": "Naive (dif. de medias)", "ate": d, "se": se}


def ols_ajustado(y: np.ndarray, t: np.ndarray, X: pd.DataFrame) -> dict:
    """Coeficiente de T en OLS con covariables y errores HC1."""
    Z = sm.add_constant(np.column_stack([t, X.values]))
    fit = sm.OLS(y, Z).fit(cov_type="HC1")
    return {"metodo": "OLS ajustado", "ate": fit.params[1], "se": fit.bse[1]}


def propensity(t: np.ndarray, X: pd.DataFrame, seed: int = SEED) -> np.ndarray:
    """Propensity score ê(X) con gradient boosting (sin cross-fitting, para diagnóstico)."""
    m = GradientBoostingClassifier(random_state=seed).fit(X, t)
    return m.predict_proba(X)[:, 1]


def ipw_hajek(y: np.ndarray, t: np.ndarray, e: np.ndarray) -> dict:
    """IPW estabilizado (Hájek) con ê recortado a ``CLIP`` (Cap. 4)."""
    e = np.clip(e, *CLIP)
    w1, w0 = t / e, (1 - t) / (1 - e)
    ate = np.sum(w1 * y) / w1.sum() - np.sum(w0 * y) / w0.sum()
    return {"metodo": "IPW (Hájek)", "ate": ate, "se": np.nan}


def aipw_crossfit(y: np.ndarray, t: np.ndarray, X: pd.DataFrame,
                  k: int = 5, seed: int = SEED) -> dict:
    """AIPW con cross-fitting de ``k`` pliegues y SE por función de influencia (Cap. 4).

    Además del ATE devuelve ``psi``: la puntuación ortogonal por unidad, que
    permite promediar en subgrupos para obtener CATE por región o riego.
    """
    n = len(y)
    mu0, mu1, e = np.zeros(n), np.zeros(n), np.zeros(n)
    Xv = X.values
    for tr, te in KFold(k, shuffle=True, random_state=seed).split(Xv):
        ps = GradientBoostingClassifier(random_state=seed).fit(Xv[tr], t[tr])
        e[te] = ps.predict_proba(Xv[te])[:, 1]
        for d, mu in ((0, mu0), (1, mu1)):
            idx = tr[t[tr] == d]
            mu[te] = GradientBoostingRegressor(random_state=seed).fit(Xv[idx], y[idx]).predict(Xv[te])
    e = np.clip(e, *CLIP)
    psi = mu1 - mu0 + t * (y - mu1) / e - (1 - t) * (y - mu0) / (1 - e)
    return {"metodo": f"AIPW cross-fit (k={k})", "ate": psi.mean(),
            "se": psi.std(ddof=1) / np.sqrt(n), "psi": psi, "e": e}


def wald_iv(y: np.ndarray, t: np.ndarray, z: np.ndarray) -> dict:
    """Estimador de Wald Cov(Z,Y)/Cov(Z,T) y F de la primera etapa (Cap. 5)."""
    beta = np.cov(z, y)[0, 1] / np.cov(z, t)[0, 1]
    fs = sm.OLS(t, sm.add_constant(z)).fit(cov_type="HC1")
    return {"metodo": "IV Wald (Z = distancia)", "ate": beta, "se": np.nan,
            "F_primera_etapa": float(fs.tvalues[1] ** 2)}


def iv_2sls(y: np.ndarray, t: np.ndarray, z: np.ndarray, X: pd.DataFrame) -> dict:
    """2SLS manual con controles ``X`` (Cap. 5, Teorema 5.4).

    El SE de la segunda etapa ingenua no es válido, así que se reporta solo
    la estimación puntual y el F de la primera etapa condicional.
    """
    W = sm.add_constant(X.values)
    fs = sm.OLS(t, np.column_stack([W, z])).fit(cov_type="HC1")
    t_hat = fs.fittedvalues
    ss = sm.OLS(y, np.column_stack([W, t_hat])).fit()
    return {"metodo": "IV 2SLS con controles", "ate": ss.params[-1], "se": np.nan,
            "F_primera_etapa": float(fs.tvalues[-1] ** 2)}


def tabla(resultados: list[dict], verdad: float | None = None) -> pd.DataFrame:
    """Apila resultados; agrega IC95 % y sesgo si se conoce la verdad."""
    filas = [{k: v for k, v in r.items() if k in ("metodo", "ate", "se")} for r in resultados]
    out = pd.DataFrame(filas).set_index("metodo")
    out["ic95_inf"] = out["ate"] - 1.96 * out["se"]
    out["ic95_sup"] = out["ate"] + 1.96 * out["se"]
    if verdad is not None:
        out["sesgo"] = out["ate"] - verdad
        out["sesgo_%"] = 100 * out["sesgo"] / verdad
    return out.round(1)


def matching_ps(y: np.ndarray, t: np.ndarray, e: np.ndarray, caliper_sd: float = 0.2) -> dict:
    """Matching 1:1 por vecino más cercano en logit(ê), con reemplazo y caliper (Cap. 3).

    Estima el ATT: cada parcela tratada se empareja con el control de logit(ê)
    más cercano; se descartan los pares a más de ``caliper_sd`` desviaciones
    estándar del logit. El SE ignora la incertidumbre de ê y la reutilización
    de controles (es orientativo; Abadie e Imbens, 2006, dan el SE correcto).
    Devuelve también las diferencias por par para el análisis de Rosenbaum.
    """
    from sklearn.neighbors import NearestNeighbors

    e = np.clip(e, *CLIP)
    lg = np.log(e / (1 - e))
    i1, i0 = np.where(t == 1)[0], np.where(t == 0)[0]
    nn = NearestNeighbors(n_neighbors=1).fit(lg[i0].reshape(-1, 1))
    dist, idx = nn.kneighbors(lg[i1].reshape(-1, 1))
    ok = dist[:, 0] <= caliper_sd * lg.std()
    d = y[i1[ok]] - y[i0[idx[ok, 0]]]
    return {"metodo": "Matching PS 1:1 (ATT)", "ate": d.mean(), "se": d.std(ddof=1) / np.sqrt(len(d)),
            "diferencias": d, "pares": int(ok.sum()), "descartados": int((~ok).sum()),
            "controles_unicos": int(len(np.unique(idx[ok, 0])))}
