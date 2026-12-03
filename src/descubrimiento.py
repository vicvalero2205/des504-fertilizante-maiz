"""Descubrimiento causal con PC y FCI (``causal-learn``) para contrastar el DAG a priori.

El descubrimiento **no reemplaza** al DAG agronómico: lo pone a prueba.
Se usa conocimiento previo por capas temporales (``BackgroundKnowledge``)
para prohibir flechas imposibles (p. ej. rendimiento → riego) y se mide la
estabilidad de cada arista con bootstrap.
"""

from __future__ import annotations

import contextlib
import io
from collections import Counter

import numpy as np
import pandas as pd
from causallearn.graph.Endpoint import Endpoint
from causallearn.graph.GraphNode import GraphNode
from causallearn.search.ConstraintBased.FCI import fci
from causallearn.search.ConstraintBased.PC import pc
from causallearn.utils.PCUtils.BackgroundKnowledge import BackgroundKnowledge

SEED = 42

# Nombres cortos para los grafos (columna original → nodo).
NODOS = {
    "costa": "costa", "selva": "selva",
    "altitud_msnm": "altitud", "dist_capital_km": "distancia",
    "precip_mm": "precip", "temp_c": "temp",
    "tamano_ha": "log_tamano", "titulo": "titulo", "credito": "credito", "riego": "riego",
    "semilla_mejorada": "semilla", "abono": "abono", "plaguicida": "plaguicida",
    "asociado": "asociado", "fertilizante": "fert",
    "mano_obra_dias_ha": "mano_obra", "rendimiento_kg_ha": "rend",
}

# Capas temporales/causales: ninguna flecha puede ir de una capa mayor a una menor.
# Semilla, abono, plaguicida, cultivo asociado y fertilizante comparten capa: se deciden juntos en la siembra.
CAPAS = {
    0: ["costa", "selva", "altitud", "distancia"],
    1: ["precip", "temp"],
    2: ["log_tamano", "titulo", "credito", "riego"],
    3: ["semilla", "abono", "plaguicida", "asociado", "fert"],
    4: ["mano_obra"],
    5: ["rend"],
}

_MARCA = {Endpoint.TAIL.name: "-", Endpoint.ARROW.name: ">", Endpoint.CIRCLE.name: "o"}  # Endpoint no es hashable


def preparar(df: pd.DataFrame) -> pd.DataFrame:
    """Matriz numérica estandarizada para PC/FCI.

    Región → dummies ``costa``/``selva`` (sierra es la base); tamaño en log
    (es lognormal). Se estandariza para que ``fisherz`` trabaje en escala común.
    """
    d = df.copy()
    d["costa"] = (d["region"] == "costa").astype(float)
    d["selva"] = (d["region"] == "selva").astype(float)
    d["tamano_ha"] = np.log(d["tamano_ha"])
    d = d[list(NODOS)].rename(columns=NODOS).astype(float)
    return (d - d.mean()) / d.std(ddof=0)


def conocimiento_previo(capas: dict[int, list[str]] = CAPAS) -> BackgroundKnowledge:
    """``BackgroundKnowledge`` con una capa (tier) por bloque temporal."""
    bk = BackgroundKnowledge()
    for capa, nodos in capas.items():
        for n in nodos:
            bk.add_node_to_tier(GraphNode(n), capa)
    return bk


def _aristas(G) -> list[tuple[str, str, str]]:
    """Aristas del grafo como (A, B, tipo) con tipo en {'-->', '<->', 'o->', 'o-o', '---'}.

    Se normaliza para que la flecha, si la hay, apunte siempre a B.
    """
    out = []
    for e in G.get_graph_edges():
        a, b = e.get_node1().get_name(), e.get_node2().get_name()
        ma, mb = _MARCA[e.get_endpoint1().name], _MARCA[e.get_endpoint2().name]
        if ma == ">" and mb != ">":            # la flecha está en A: invertir
            a, b, ma, mb = b, a, mb, ma
        elif ma == mb or (ma, mb) == ("-", "o"):  # simétricas: orden alfabético
            if a > b:
                a, b, ma, mb = b, a, mb, ma
        tipo = {"->": "-->", "o>": "o->", ">>": "<->", "oo": "o-o",
                "--": "---", "-o": "-o", "o-": "o-"}[ma + mb]
        out.append((a, b, tipo))
    return sorted(out)


def correr(datos: pd.DataFrame, metodo: str = "fci", alpha: float = 0.01,
           test: str = "fisherz", bk: BackgroundKnowledge | None = None) -> list[tuple[str, str, str]]:
    """Ejecuta PC o FCI y devuelve la lista de aristas normalizada."""
    X, nombres = datos.to_numpy(), list(datos.columns)
    with contextlib.redirect_stdout(io.StringIO()):  # causal-learn imprime la orientación por BK
        return _correr(X, nombres, metodo, alpha, test, bk)


def _correr(X, nombres, metodo, alpha, test, bk):
    if metodo == "pc":
        cg = pc(X, alpha=alpha, indep_test=test, background_knowledge=bk,
                node_names=nombres, show_progress=False)
        return _aristas(cg.G)
    if metodo == "fci":
        G, _ = fci(X, independence_test_method=test, alpha=alpha, background_knowledge=bk,
                   node_names=nombres, show_progress=False, verbose=False)
        return _aristas(G)
    raise ValueError("metodo debe ser 'pc' o 'fci'")


def tabla_aristas(aristas: list[tuple[str, str, str]]) -> pd.DataFrame:
    return pd.DataFrame(aristas, columns=["A", "B", "tipo"])


def bootstrap(datos: pd.DataFrame, metodo: str = "fci", alpha: float = 0.01, B: int = 50,
              n_sub: int | None = None, bk: BackgroundKnowledge | None = None,
              seed: int = SEED) -> pd.DataFrame:
    """Frecuencia de cada adyacencia y de su orientación más común en ``B`` remuestras.

    ``n_sub`` permite submuestrear (sin reemplazo dentro de cada remuestra)
    para reducir el tiempo de cómputo.
    """
    rng = np.random.default_rng(seed)
    n = len(datos)
    m = n if n_sub is None else min(n_sub, n)
    adj, tipo = Counter(), Counter()
    for _ in range(B):
        bs = datos.iloc[rng.integers(0, n, m)].reset_index(drop=True)
        for a, b, t in correr(bs, metodo, alpha, bk=bk):
            par = tuple(sorted((a, b)))
            adj[par] += 1
            tipo[(par, f"{a} {t} {b}")] += 1
    filas = []
    for par, c in adj.items():
        orient = max(((k[1], v) for k, v in tipo.items() if k[0] == par), key=lambda kv: kv[1])
        filas.append({"par": f"{par[0]} — {par[1]}", "frec_adyacencia": c / B,
                      "orientacion_modal": orient[0], "frec_orientacion": orient[1] / B})
    return (pd.DataFrame(filas).sort_values("frec_adyacencia", ascending=False)
              .reset_index(drop=True))


def comparar_esqueleto(aristas: list[tuple[str, str, str]],
                       referencia: list[tuple[str, str]]) -> dict:
    """Compara el esqueleto aprendido con el de un DAG de referencia.

    Devuelve precisión, exhaustividad (recall), aristas sobrantes y faltantes
    y el SHD de esqueleto (sobrantes + faltantes).
    """
    apr = {frozenset((a, b)) for a, b, _ in aristas}
    ref = {frozenset(e) for e in referencia}
    tp = apr & ref
    sobran, faltan = apr - ref, ref - apr
    fmt = lambda s: sorted(" — ".join(sorted(p)) for p in s)
    return {"aprendidas": len(apr), "referencia": len(ref), "coinciden": len(tp),
            "precision": len(tp) / max(len(apr), 1), "recall": len(tp) / max(len(ref), 1),
            "SHD_esqueleto": len(sobran) + len(faltan),
            "sobran": fmt(sobran), "faltan": fmt(faltan)}


def comparar_orientacion(aristas: list[tuple[str, str, str]],
                         referencia: list[tuple[str, str]]) -> pd.DataFrame:
    """Para cada arista aprendida que existe en la referencia, ¿la marca es compatible?

    Una arista ``A --> B`` o ``A o-> B`` es compatible con ``A → B`` del DAG;
    ``<->`` señala un confusor latente (compatible con la arista solo si además
    hay un latente común en la referencia); ``o-o`` y ``---`` no orientan.
    """
    ref = set(referencia)
    filas = []
    for a, b, t in aristas:
        if (a, b) in ref:
            estado = "compatible" if t in ("-->", "o->") else "sin orientar" if t in ("o-o", "---", "-o", "o-") else "latente (<->)"
        elif (b, a) in ref:
            estado = "invertida" if t in ("-->", "o->") else "sin orientar" if t in ("o-o", "---", "-o", "o-") else "latente (<->)"
        else:
            estado = "no está en el DAG"
        filas.append({"arista": f"{a} {t} {b}", "estado": estado})
    return pd.DataFrame(filas)
