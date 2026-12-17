"""Modelo causal estructural (SCM) del proyecto con DoWhy (``dowhy.gcm``).

Idea (Caps. 13–18): el DAG ya escrito es la **estructura** del SCM; DoWhy le
asigna un mecanismo a cada nodo, ``X_j := f_j(PA_j, U_j)``, lo ajusta con los
datos y responde consultas intervencionales ``E[Y | do(T = t)]``.

Contenido
---------
- ``DAG_V1`` / ``DAG_V2``: DAG a priori (revisión 2) y DAG corregido, en los
  nombres de nodo de ``descubrimiento.py`` (para falsarlos con datos).
- ``dag_scm``: el DAG v2 en nombres de columna, con o sin los latentes.
- ``construir_scm``: SCM de DoWhy a partir del DAG + datos.
- ``guardar_scm`` / ``cargar_scm``: persistencia del SCM (pickle) y del DAG (GML + CSV).
- ``ate_do`` / ``cate_do``: el efecto causal preguntado al SCM con ``do()``.
- ``experimento_aleatorio``: simula un RCT con ``do(T := Bernoulli(p))``.
- ``pcorr_pvalor``, ``prueba_independencia``, ``balance``: validación del RCT.
- ``falsar_dag``: condiciones locales de Markov del DAG contra los datos.
"""

from __future__ import annotations

import pickle
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

SEED = 42
T, Y = "fertilizante", "rendimiento_kg_ha"
BINARIAS = ["titulo", "credito", "riego", "semilla_mejorada", "abono", "plaguicida", "asociado", "fertilizante"]

# ---------------------------------------------------------------------------
# DAG en nombres de descubrimiento.py (costa/selva como dummies) — para falsar
# ---------------------------------------------------------------------------
DAG_V1 = [
    ("costa", "altitud"), ("selva", "altitud"), ("costa", "riego"), ("selva", "riego"),
    ("costa", "fert"), ("selva", "fert"), ("costa", "rend"), ("selva", "rend"),
    ("altitud", "precip"), ("altitud", "temp"), ("altitud", "riego"),
    ("precip", "rend"), ("temp", "rend"),
    ("distancia", "semilla"), ("distancia", "fert"), ("distancia", "rend"),
    ("log_tamano", "titulo"), ("log_tamano", "fert"), ("log_tamano", "mano_obra"),
    ("riego", "semilla"), ("riego", "fert"), ("riego", "rend"), ("riego", "mano_obra"),
    ("semilla", "fert"), ("semilla", "rend"),
    ("fert", "mano_obra"), ("fert", "rend"), ("mano_obra", "rend"),
    ("costa", "selva"),
    *[
    # Variables de la ENA 2025 (DAG corregido con datos reales): el crédito depende del
    # título; el clima (lluvia) decide el riego; abono, plaguicida y cultivo asociado son
    # decisiones de manejo que afectan el rendimiento.
    ("titulo", "credito"), ("costa", "credito"), ("credito", "fert"),
    ("precip", "riego"),
    ("costa", "abono"), ("selva", "abono"), ("abono", "rend"),
    ("costa", "plaguicida"), ("riego", "plaguicida"), ("plaguicida", "rend"),
    ("selva", "asociado"), ("asociado", "fert"), ("asociado", "rend"),
    ],
]
# Correcciones: la precipitación depende de la región (clima), no de la altitud;
# la temperatura no entra al rendimiento una vez dados región, altitud y lluvia;
# la región determina distancia, tamaño de parcela y acceso a semilla.
QUITAR_V2 = [("altitud", "precip"), ("temp", "rend")]
AGREGAR_V2 = [("costa", "precip"), ("selva", "precip"),
              ("costa", "distancia"), ("selva", "distancia"),
              ("costa", "log_tamano"), ("selva", "log_tamano"),
              ("costa", "semilla"), ("selva", "semilla")]
DAG_V2 = [e for e in DAG_V1 if e not in QUITAR_V2] + AGREGAR_V2

# ---------------------------------------------------------------------------
# DAG v2 en nombres de columna (región como un solo nodo categórico) — para el SCM
# ---------------------------------------------------------------------------
_COL = {"altitud": "altitud_msnm", "distancia": "dist_capital_km", "precip": "precip_mm",
        "temp": "temp_c", "log_tamano": "tamano_ha", "titulo": "titulo", "riego": "riego",
        "semilla": "semilla_mejorada", "fert": T, "mano_obra": "mano_obra_dias_ha", "rend": Y,
        "costa": "region", "selva": "region",
        "credito": "credito", "abono": "abono", "plaguicida": "plaguicida", "asociado": "asociado"}
LATENTES = {"u_capital": ["tamano_ha", "titulo", "credito", "riego", "semilla_mejorada",
                          "abono", "plaguicida", T, Y],
            "u_suelo": [Y]}


def dag_scm(latentes: bool = False) -> nx.DiGraph:
    """DAG v2 con ``region`` como nodo único; ``latentes=True`` agrega U_capital y U_suelo."""
    G = nx.DiGraph()
    for a, b in DAG_V2:
        a, b = _COL[a], _COL[b]
        if a != b:
            G.add_edge(a, b)
    if latentes:
        for u, hijos in LATENTES.items():
            G.add_edges_from((u, h) for h in hijos)
    assert nx.is_directed_acyclic_graph(G)
    return G


# ---------------------------------------------------------------------------
# SCM con DoWhy
# ---------------------------------------------------------------------------
def construir_scm(G: nx.DiGraph, datos: pd.DataFrame, seed: int = SEED):
    """Construye y ajusta un ``gcm.StructuralCausalModel`` sobre el DAG ``G``.

    Mecanismos elegidos por ``assign_causal_mechanisms`` (calidad GOOD):
    raíces → distribución empírica; demás nodos → modelo de ruido aditivo
    ``X := f(PA) + U`` con el regresor que mejor valida DoWhy (lineal o
    gradient boosting); los discretos (binarias) se redondean a su soporte.
    """
    from dowhy import gcm

    gcm.config.disable_progress_bars()
    gcm.util.general.set_random_seed(seed)
    datos = datos[list(G.nodes)].copy()
    scm = gcm.StructuralCausalModel(G)
    gcm.auto.assign_causal_mechanisms(scm, datos, quality=gcm.auto.AssignmentQuality.GOOD)
    gcm.fit(scm, datos)
    return scm


def mecanismos(scm) -> pd.DataFrame:
    """Tabla nodo → padres → mecanismo (para documentar el SCM)."""
    G = scm.graph
    return pd.DataFrame([{"nodo": n, "padres": ", ".join(sorted(G.predecessors(n))) or "—",
                          "mecanismo": str(scm.causal_mechanism(n))}
                         for n in nx.topological_sort(G)]).set_index("nodo")


def guardar_scm(scm, carpeta: str | Path, nombre: str) -> dict[str, Path]:
    """Guarda el SCM ajustado (``.pkl``), su DAG (``.gml`` + aristas ``.csv``) y sus mecanismos."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = {"scm": carpeta / f"{nombre}.pkl", "dag_gml": carpeta / f"{nombre}_dag.gml",
             "dag_csv": carpeta / f"{nombre}_aristas.csv", "mecanismos": carpeta / f"{nombre}_mecanismos.csv"}
    with open(rutas["scm"], "wb") as f:
        pickle.dump(scm, f)
    nx.write_gml(nx.DiGraph(list(scm.graph.edges)), rutas["dag_gml"])  # solo la estructura
    pd.DataFrame(list(scm.graph.edges), columns=["origen", "destino"]).to_csv(rutas["dag_csv"], index=False)
    mecanismos(scm).to_csv(rutas["mecanismos"])
    return rutas


def cargar_scm(ruta: str | Path):
    """Carga un SCM guardado con ``guardar_scm`` (requiere la misma versión de DoWhy)."""
    with open(ruta, "rb") as f:
        return pickle.load(f)


def ate_do(scm, n: int = 20_000, seed: int = SEED, datos: pd.DataFrame | None = None) -> float:
    """E[Y | do(T=1)] − E[Y | do(T=0)] preguntado al SCM.

    Con ``datos`` el promedio es sobre esas unidades (sus no-descendientes de T
    quedan fijos): así se obtiene el CATE de un subgrupo.
    """
    from dowhy import gcm

    gcm.util.general.set_random_seed(seed)
    kw = {"observed_data": datos[list(scm.graph.nodes)]} if datos is not None else {"num_samples_to_draw": n}
    return float(gcm.average_causal_effect(scm, Y, interventions_alternative={T: lambda x: 1},
                                           interventions_reference={T: lambda x: 0}, **kw))


def cate_do(scm, datos: pd.DataFrame, por: list[str], seed: int = SEED) -> pd.Series:
    """CATE por subgrupo con ``do()`` sobre las unidades observadas de cada celda."""
    celdas = {k: ate_do(scm, datos=g, seed=seed) for k, g in datos.groupby(por)}
    return pd.Series(celdas, name="cate_do").rename_axis(por)


def experimento_aleatorio(scm, n: int = 5000, p: float = 0.5, seed: int = SEED) -> pd.DataFrame:
    """Simula un RCT desde el SCM: ``do(T := Bernoulli(p))`` (corta las flechas que entran a T)."""
    from dowhy import gcm

    gcm.util.general.set_random_seed(seed)
    rng = np.random.default_rng(seed)
    return gcm.interventional_samples(scm, {T: lambda x: rng.binomial(1, p)}, num_samples_to_draw=n)


# ---------------------------------------------------------------------------
# Independencia y balance
# ---------------------------------------------------------------------------
def pcorr_pvalor(x, y, z=None) -> float:
    """p-valor de la correlación parcial de x e y dado z (z=None → marginal)."""
    x = np.asarray(x, float).reshape(len(x), -1)[:, 0]
    y = np.asarray(y, float).reshape(len(y), -1)[:, 0]
    if z is not None:
        Z = np.column_stack([np.ones(len(x)), np.asarray(z, float).reshape(len(x), -1)])
        x = x - Z @ np.linalg.lstsq(Z, x, rcond=None)[0]
        y = y - Z @ np.linalg.lstsq(Z, y, rcond=None)[0]
    return float(stats.pearsonr(x, y).pvalue)


def prueba_independencia(t: np.ndarray, v: np.ndarray, nombre: str) -> dict:
    """¿T ⊥ V? Diferencia de medias (Welch), Kolmogorov-Smirnov y correlación."""
    t = np.asarray(t).astype(int)
    v = np.asarray(v, float)
    a, b = v[t == 1], v[t == 0]
    return {"variable": nombre, "media_T1": a.mean(), "media_T0": b.mean(), "diferencia": a.mean() - b.mean(),
            "p_welch": stats.ttest_ind(a, b, equal_var=False).pvalue,
            "p_ks": stats.ks_2samp(a, b).pvalue, "corr": np.corrcoef(t, v)[0, 1]}


def balance(datos: pd.DataFrame, t: str = T, covariables: list[str] | None = None) -> pd.Series:
    """Diferencia estandarizada de medias (SMD) de cada covariable entre T=1 y T=0."""
    X = pd.get_dummies(datos[covariables], dtype=float) if covariables else datos.drop(columns=[t])
    tt = datos[t].to_numpy().astype(int)
    a, b = X[tt == 1], X[tt == 0]
    return ((a.mean() - b.mean()) / np.sqrt((a.var() + b.var()) / 2)).rename("SMD")


def falsar_dag(aristas: list[tuple[str, str]], datos: pd.DataFrame, n_permutaciones: int = 30,
               seed: int = SEED):
    """Falsación del DAG con DoWhy: ¿cuántas condiciones locales de Markov viola?

    Usa correlación parcial (rápida; los datos de ``descubrimiento.preparar``
    están estandarizados) y compara contra DAGs con nodos permutados.
    """
    from dowhy import gcm
    from dowhy.gcm.falsify import falsify_graph

    gcm.util.general.set_random_seed(seed)
    return falsify_graph(nx.DiGraph(aristas), datos, independence_test=pcorr_pvalor,
                         conditional_independence_test=pcorr_pvalor,
                         n_permutations=n_permutaciones, show_progress_bar=False)
