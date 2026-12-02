"""Genera las figuras de la presentación de avance a partir del DGP del proyecto.

Uso (desde proyecto_ciclo/presentacion/):
    python generar_figuras.py
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "src"))
from dgp_maiz import simular_parcelas  # noqa: E402
from estimadores import (aipw_crossfit, diseno, iv_2sls, ipw_hajek, naive,  # noqa: E402
                         ols_ajustado, propensity, tabla)

SEED = 42
AZUL, ROJO, GRIS = "#1E3A8A", "#A85750", "#9CA3AF"
FIG = AQUI / "figuras"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

COV = ["region", "altitud_msnm", "dist_capital_km", "precip_mm", "temp_c",
       "tamano_ha", "titulo", "riego", "semilla_mejorada"]


def fig_dag() -> None:
    aristas = [
        ("Región", "Altitud"), ("Región", "Riego"), ("Región", "Fertilizante"), ("Región", "Rendimiento"),
        ("Altitud", "Clima"), ("Altitud", "Riego"), ("Clima", "Rendimiento"),
        ("Distancia", "Semilla"), ("Distancia", "Fertilizante"), ("Distancia", "Rendimiento"),
        ("Capital (U)", "Tamaño"), ("Capital (U)", "Título"), ("Capital (U)", "Riego"),
        ("Capital (U)", "Semilla"), ("Capital (U)", "Fertilizante"), ("Capital (U)", "Rendimiento"),
        ("Suelo (U)", "Rendimiento"),
        ("Tamaño", "Título"), ("Tamaño", "Fertilizante"), ("Tamaño", "Mano de obra"),
        ("Riego", "Semilla"), ("Riego", "Fertilizante"), ("Riego", "Rendimiento"), ("Riego", "Mano de obra"),
        ("Semilla", "Fertilizante"), ("Semilla", "Rendimiento"),
        ("Fertilizante", "Mano de obra"), ("Fertilizante", "Rendimiento"),
        ("Mano de obra", "Rendimiento"),
    ]
    G = nx.DiGraph(aristas)
    capas = {"Región": 0, "Distancia": 0, "Capital (U)": 0, "Suelo (U)": 0,
             "Altitud": 1, "Tamaño": 1, "Clima": 2, "Título": 2, "Riego": 2,
             "Semilla": 3, "Fertilizante": 4, "Mano de obra": 5, "Rendimiento": 6}
    nx.set_node_attributes(G, capas, "capa")
    pos = nx.multipartite_layout(G, subset_key="capa", align="vertical", scale=2)
    lat = {"Capital (U)", "Suelo (U)"}
    col = ["#E5E7EB" if n in lat else ROJO if n == "Fertilizante"
           else AZUL if n == "Rendimiento" else "#BFDBFE" for n in G]
    fcol = {n: "white" if n in ("Fertilizante", "Rendimiento") else "#111827" for n in G}
    fig, ax = plt.subplots(figsize=(10, 4.4))
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=GRIS, arrowsize=13,
                           node_size=3200, connectionstyle="arc3,rad=0.06")
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=col, node_size=3200,
                           edgecolors=[GRIS if n in lat else "none" for n in G], linewidths=1.2)
    for n, (x, y) in pos.items():
        etiqueta = (n.replace(" (U)", "\n(U)").replace("Mano de obra", "Mano\nde obra")
                     .replace("Fertilizante", "Fertili-\nzante").replace("Rendimiento", "Rendi-\nmiento"))
        ax.text(x, y, etiqueta, ha="center", va="center", fontsize=10, color=fcol[n])
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / "dag_apriori.pdf")
    plt.close(fig)


def fig_estimaciones(df: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    X = diseno(df, COV)
    y = df["rendimiento_kg_ha"].to_numpy(float)
    t = df["fertilizante"].to_numpy(int)
    ate = truth["tau"].mean()
    aipw = aipw_crossfit(y, t, X, seed=SEED)
    orac = aipw_crossfit(y, t, pd.concat([X, truth[["u_capital", "u_suelo"]]], axis=1), seed=SEED)
    orac["metodo"] = "AIPW oráculo (ve U)"
    z = df["dist_capital_km"].to_numpy(float)
    iv = iv_2sls(y, t, z, diseno(df, [c for c in COV if c != "dist_capital_km"]))
    res = [naive(y, t), ols_ajustado(y, t, X), ipw_hajek(y, t, propensity(t, X, SEED)),
           aipw, orac, iv]
    tab = tabla(res, ate)

    fig, ax = plt.subplots(figsize=(8, 3.6))
    yy = np.arange(len(tab))
    colores = [ROJO if "IV" in m or "Naive" in m else AZUL for m in tab.index]
    ax.scatter(tab["ate"], yy, color=colores, zorder=3, s=40)
    ax.errorbar(tab["ate"], yy, xerr=1.96 * tab["se"].fillna(0), fmt="none",
                ecolor=GRIS, capsize=3, zorder=2)
    ax.axvline(ate, color=ROJO, ls="--", lw=1.2)
    ax.text(ate, -0.9, f"ATE verdadero = {ate:.0f}", color=ROJO, ha="center", fontsize=9)
    ax.set_yticks(yy, tab.index)
    ax.invert_yaxis()
    ax.set_xlabel("ATE estimado (kg/ha)")
    fig.tight_layout()
    fig.savefig(FIG / "estimaciones.pdf")
    plt.close(fig)

    # CATE por región × riego
    sub = df[["region", "riego"]].assign(psi=aipw["psi"], tau=truth["tau"].to_numpy())
    cate = sub.groupby(["region", "riego"]).agg(
        cate=("psi", "mean"), se=("psi", lambda s: s.std(ddof=1) / np.sqrt(len(s))),
        verdad=("tau", "mean"), n=("psi", "size")).reset_index()
    fig, ax = plt.subplots(figsize=(7, 3.4))
    regiones = ["costa", "sierra", "selva"]
    for j, (r, lab, c) in enumerate([(0, "Secano", GRIS), (1, "Riego", AZUL)]):
        d = cate[cate["riego"] == r].set_index("region").loc[regiones]
        x = np.arange(3) + (j - 0.5) * 0.36
        ax.bar(x, d["cate"], width=0.34, color=c, label=lab)
        ax.errorbar(x, d["cate"], yerr=1.96 * d["se"], fmt="none", ecolor="#374151", capsize=3)
        ax.scatter(x, d["verdad"], marker="_", s=300, color=ROJO, zorder=4,
                   label="CATE verdadero" if j == 1 else None)
    ax.set_xticks(np.arange(3), [r.capitalize() for r in regiones])
    ax.set_ylabel("CATE (kg/ha)")
    ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG / "cate.pdf")
    plt.close(fig)
    return tab


if __name__ == "__main__":
    df, truth = simular_parcelas(n=5000, seed=SEED)
    fig_dag()
    print(fig_estimaciones(df, truth))
