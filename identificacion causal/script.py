#!/usr/bin/env python3
"""Identificación causal del efecto del riego sobre la cosecha de maíz.

Este script lee ``dags.json``, valida cada DAG, construye un SCM con DoWhy
(``dowhy.gcm``) para los DAGs estimables y estima el efecto causal del riego
sobre el rendimiento con ``do(riego)``.

Datos
-----
El script busca primero un CSV real en ``datos/raw/``, luego en ``datos/real/``
y en ``datos/``. Si no encuentra ninguno, usa el banco sintético
``datos/synthetic/maiz_dgp/student.csv`` y lo advierte. Las columnas se mapean
con los alias declarados en ``dags.json``.

Uso
---
    python "identificacion causal/script.py" --list
    python "identificacion causal/script.py" --no-fit
    python "identificacion causal/script.py" --only dag_01_backdoor_completo
    python "identificacion causal/script.py" --data datos/raw/mi_base.csv
    python "identificacion causal/script.py" --plots

Salidas (en ``identificacion causal/resultados/``)
--------------------------------------------------
- ``resumen.json``: validación y estimaciones de todos los DAGs.
- ``ate_scm.csv``: tabla comparativa de ATE SCM, ingenuo y lineal ajustado.
- ``scm/<dag>_mecanismos.csv``: mecanismos aprendidos por el SCM.
- ``figuras/<dag>.png``: DAG (si se usa ``--plots``).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import warnings
from pathlib import Path
from typing import Any

import networkx as nx
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
DEFAULT_DAGS = ROOT / "dags.json"
DEFAULT_OUT = ROOT / "resultados"

BINARIAS = ("titulo", "riego", "semilla_mejorada", "fertilizante")
NUMERICAS = (
    "altitud_msnm", "dist_capital_km", "precip_mm", "temp_c", "tamano_ha",
    "mano_obra_dias_ha", "rendimiento_kg_ha", "riego_x_fertilizante",
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def norm(texto: str) -> str:
    """Normaliza un nombre de columna: minúsculas, sin acentos y con ``_``."""
    plano = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"[^0-9a-zA-Z]+", "_", plano).strip("_").lower()


def cargar_config(ruta: Path) -> dict[str, Any]:
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def resolver_datos(ruta: str | None, cfg: dict[str, Any], requerir_real: bool) -> Path:
    """Devuelve la ruta del CSV de datos, priorizando datos reales."""
    if ruta:
        p = Path(ruta)
        if not p.is_absolute():
            p = REPO / p
        if not p.exists():
            raise FileNotFoundError(f"No existe el archivo indicado: {p}")
        return p

    for patron in cfg["meta"]["datos"]["busqueda"]:
        for p in sorted(REPO.glob(patron)):
            if p.is_file() and p.suffix.lower() == ".csv" and "truth" not in p.name.lower():
                return p

    if requerir_real:
        raise FileNotFoundError(
            "No se encontraron datos reales en datos/raw/, datos/real/ ni datos/. "
            "Coloca un CSV o usa --data RUTA."
        )

    p = REPO / cfg["meta"]["datos"]["fallback"]
    print("ADVERTENCIA: no hay datos reales; se usará el banco sintético:")
    print(f"  {p}")
    return p


def a_binaria(serie: pd.Series) -> pd.Series:
    """Convierte una columna a 0/1 aceptando números y etiquetas habituales."""
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce")

    valores = serie.astype(str).map(norm)
    positivos = {"1", "si", "s", "true", "yes", "y", "con", "con_riego", "riego", "positivo"}
    negativos = {"0", "no", "n", "false", "sin", "sin_riego", "secano", "negativo"}

    def convertir(v: str) -> float:
        if v in positivos:
            return 1.0
        if v in negativos:
            return 0.0
        try:
            return float(v)
        except ValueError:
            return np.nan

    return valores.map(convertir)


def normalizar_columnas(df: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    """Renombra columnas según los alias de ``dags.json`` y fuerza tipos."""
    alias: dict[str, str] = {}
    for canonica, opciones in cfg["meta"]["columnas"].items():
        for opcion in opciones:
            alias[norm(opcion)] = canonica

    renombrar: dict[str, str] = {}
    usadas: set[str] = set(df.columns)
    for col in df.columns:
        canonica = alias.get(norm(col))
        if canonica and canonica not in usadas:
            renombrar[col] = canonica
            usadas.add(canonica)

    if renombrar:
        df = df.rename(columns=renombrar)
        print("Columnas mapeadas:", ", ".join(f"{k}→{v}" for k, v in renombrar.items()))

    for col in BINARIAS:
        if col in df.columns:
            df[col] = a_binaria(df[col])
    for col in NUMERICAS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "region" in df.columns:
        df["region"] = df["region"].astype(str).str.strip().str.lower().replace({"nan": np.nan})
    return df


def columnas_derivadas(df: pd.DataFrame, dag: dict[str, Any]) -> pd.DataFrame:
    """Añade nodos derivados declarados en el DAG (por ahora, productos)."""
    df = df.copy()
    for espec in dag.get("derivadas", []):
        if espec.get("tipo") != "producto":
            raise ValueError(f"Tipo de columna derivada no soportado: {espec}")
        c1, c2 = espec["columnas"]
        if c1 in df.columns and c2 in df.columns:
            df[espec["nombre"]] = df[c1] * df[c2]
    return df


# ---------------------------------------------------------------------------
# Validación del DAG
# ---------------------------------------------------------------------------
def construir_grafo(dag: dict[str, Any]) -> nx.DiGraph:
    G = nx.DiGraph()
    G.add_nodes_from(dag["nodos"])
    G.add_edges_from(tuple(e) for e in dag["aristas"])
    return G


def validar_dag(dag: dict[str, Any], df: pd.DataFrame) -> dict[str, Any]:
    """Comprueba columnas, aciclicidad, tratamiento/resultado y backdoor."""
    datos = columnas_derivadas(df, dag)
    latentes = set(dag.get("latentes", []))
    nodos_obs = [n for n in dag["nodos"] if n not in latentes]
    faltantes = [n for n in nodos_obs if n not in datos.columns]

    rep: dict[str, Any] = {
        "id": dag["id"],
        "nombre": dag["nombre"],
        "estimable": bool(dag["estimable"]),
        "causal": bool(dag["causal"]),
        "faltantes": faltantes,
        "n": 0,
        "valido": False,
        "identificable": None,
        "backdoor": None,
        "ajuste": list(dag.get("ajuste", [])),
        "ajuste_descendiente": [],
        "latentes": sorted(latentes),
    }
    if faltantes:
        return rep

    sub = datos[nodos_obs].dropna().copy()
    rep["n"] = len(sub)

    G = construir_grafo(dag)
    aciclico = nx.is_directed_acyclic_graph(G)
    t, y = dag["tratamiento"], dag["resultado"]
    en_grafo = t in G and y in G
    ajuste = set(dag.get("ajuste", []))
    ajuste_faltante = sorted(ajuste - set(dag["nodos"]))
    descendientes = nx.descendants(G, t) if t in G else set()
    ajuste_desc = sorted(ajuste & descendientes)

    backdoor: bool | None = None
    if en_grafo and not ajuste_faltante:
        # Criterio backdoor: se eliminan las aristas SALIENTES de T y se
        # comprueba que Z d-separa T de Y.
        G_do = G.copy()
        G_do.remove_edges_from(list(G_do.out_edges(t)))
        backdoor = bool(nx.is_d_separator(G_do, {t}, {y}, ajuste))

    identificable = bool(backdoor) and not ajuste_desc if backdoor is not None else None
    valido = bool(aciclico and en_grafo and not ajuste_faltante and not ajuste_desc and len(sub) > 0)
    if dag["causal"] and dag["estimable"]:
        valido = valido and bool(identificable)

    rep.update({
        "valido": bool(valido),
        "aciclico": bool(aciclico),
        "tratamiento_y_resultado_en_grafo": bool(en_grafo),
        "ajuste_faltante": ajuste_faltante,
        "identificable": identificable,
        "backdoor": backdoor,
        "ajuste_descendiente": ajuste_desc,
        "datos": sub,
        "grafo": G,
    })
    return rep


# ---------------------------------------------------------------------------
# SCM con DoWhy
# ---------------------------------------------------------------------------
def ate_lineal_ajustado(datos: pd.DataFrame, t: str, y: str, ajuste: list[str]) -> float:
    """ATE por regresión lineal con el conjunto de ajuste (comparación rápida)."""
    X = datos[[t]].astype(float)
    if ajuste:
        Z = pd.get_dummies(datos[ajuste], drop_first=True, dtype=float)
        X = pd.concat([X, Z], axis=1)
    diseno = np.column_stack([np.ones(len(X)), X.to_numpy(dtype=float)])
    beta = np.linalg.lstsq(diseno, datos[y].to_numpy(dtype=float), rcond=None)[0]
    return float(beta[1])


def estimar_scm(dag: dict[str, Any], rep: dict[str, Any], seed: int,
                n_samples: int, better: bool) -> dict[str, Any]:
    """Ajusta el SCM del DAG observable y estima E[Y|do(T=1)]-E[Y|do(T=0)]."""
    from dowhy import gcm

    latentes = set(dag.get("latentes", []))
    nodos_obs = [n for n in dag["nodos"] if n not in latentes]
    G = rep["grafo"].subgraph(nodos_obs).copy()
    datos = rep["datos"][nodos_obs].copy()
    t, y = dag["tratamiento"], dag["resultado"]

    gcm.config.disable_progress_bars()
    gcm.util.general.set_random_seed(seed)
    scm = gcm.StructuralCausalModel(G)
    calidad = gcm.auto.AssignmentQuality.BETTER if better else gcm.auto.AssignmentQuality.GOOD
    gcm.auto.assign_causal_mechanisms(scm, datos, quality=calidad)
    gcm.fit(scm, datos)

    ate = float(gcm.average_causal_effect(
        scm, y,
        interventions_alternative={t: lambda x: 1},
        interventions_reference={t: lambda x: 0},
        num_samples_to_draw=n_samples,
    ))
    ingenuo = float(datos.loc[datos[t] == 1, y].mean() - datos.loc[datos[t] == 0, y].mean())
    lineal = ate_lineal_ajustado(datos, t, y, list(dag.get("ajuste", [])))

    mecanismos = pd.DataFrame([
        {
            "nodo": n,
            "padres": ", ".join(sorted(G.predecessors(n))) or "—",
            "mecanismo": str(scm.causal_mechanism(n)),
        }
        for n in nx.topological_sort(G)
    ])
    return {
        "ate_scm": ate,
        "ate_ingenuo": ingenuo,
        "ate_lineal_ajustado": lineal,
        "n": len(datos),
        "mecanismos": mecanismos,
    }


# ---------------------------------------------------------------------------
# Figuras
# ---------------------------------------------------------------------------
def graficar_dag(dag: dict[str, Any], G: nx.DiGraph, ruta: Path, seed: int) -> None:
    """Dibuja un DAG por capas topológicas, con una PNG independiente por DAG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    latentes = set(dag.get("latentes", []))
    t, y = dag["tratamiento"], dag["resultado"]
    cortos = {
        "rendimiento_kg_ha": "rendimiento",
        "mano_obra_dias_ha": "mano de obra",
        "semilla_mejorada": "semilla",
        "dist_capital_km": "distancia",
        "altitud_msnm": "altitud",
        "precip_mm": "precip.",
        "temp_c": "temp.",
        "tamano_ha": "tamaño",
        "riego_x_fertilizante": "riego×fert",
        "u_capital": "U capital",
        "u_suelo": "U suelo",
    }
    etiquetas = {n: cortos.get(n, n) for n in G.nodes}

    generaciones = [list(g) for g in nx.topological_generations(G)]
    pos: dict[str, tuple[float, float]] = {}
    for i, gen in enumerate(generaciones):
        def baricentro(n: str) -> float:
            previos = [pos[p][1] for p in G.predecessors(n) if p in pos]
            return float(np.mean(previos)) if previos else 0.0

        orden = sorted(gen, key=lambda n: (baricentro(n), n))
        for j, n in enumerate(orden):
            pos[n] = (float(i), j - (len(orden) - 1) / 2.0)

    colores = []
    for n in G.nodes:
        if n == t:
            colores.append("#DC2626")
        elif n == y:
            colores.append("#2563EB")
        elif n in latentes:
            colores.append("#9CA3AF")
        else:
            colores.append("#BFDBFE")

    ancho = max(12.0, 2.2 * len(generaciones) + 2)
    alto = max(7.0, 1.1 * max(len(g) for g in generaciones) + 3)
    fig, ax = plt.subplots(figsize=(ancho, alto))
    nx.draw_networkx_edges(G, pos, ax=ax, arrows=True, arrowsize=14,
                           edge_color="#6B7280", width=1.1,
                           connectionstyle="arc3,rad=0.04")
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=colores,
                           node_size=4800, edgecolors="#374151", linewidths=1.0)
    nx.draw_networkx_labels(G, pos, labels=etiquetas, ax=ax, font_size=9)
    ax.set_title(dag["nombre"], fontsize=13, pad=12)
    ax.set_axis_off()
    ax.margins(0.12)
    leyenda = [
        Patch(facecolor="#DC2626", edgecolor="#374151", label="Tratamiento (riego)"),
        Patch(facecolor="#2563EB", edgecolor="#374151", label="Resultado (cosecha)"),
        Patch(facecolor="#BFDBFE", edgecolor="#374151", label="Observado"),
        Patch(facecolor="#9CA3AF", edgecolor="#374151", label="Latente"),
    ]
    ax.legend(handles=leyenda, loc="lower center", bbox_to_anchor=(0.5, -0.04),
              ncol=4, frameon=False)
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=200, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dags", default=str(DEFAULT_DAGS), help="Ruta del JSON de DAGs.")
    p.add_argument("--data", default=None, help="CSV de datos reales (opcional).")
    p.add_argument("--out", default=str(DEFAULT_OUT), help="Carpeta de resultados.")
    p.add_argument("--seed", type=int, default=42, help="Semilla (por defecto 42).")
    p.add_argument("--n-samples", type=int, default=20_000, help="Muestras para do() en el SCM.")
    p.add_argument("--better", action="store_true",
                   help="Mecanismos BETTER de DoWhy (más lentos y exhaustivos).")
    p.add_argument("--no-fit", action="store_true", help="Solo valida los DAGs, sin ajustar SCM.")
    p.add_argument("--only", nargs="+", default=None, help="IDs de DAGs a procesar.")
    p.add_argument("--list", action="store_true", help="Lista los DAGs y termina.")
    p.add_argument("--plots", action="store_true", help="Guarda una figura por DAG.")
    p.add_argument("--require-real", action="store_true", help="Falla si no hay datos reales.")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    cfg = cargar_config(Path(args.dags).expanduser())
    dags = cfg["dags"]

    if args.only:
        pedidos = set(args.only)
        dags = [d for d in dags if d["id"] in pedidos]
        if not dags:
            print("No se encontró ningún DAG con esos IDs.", file=sys.stderr)
            return 2

    if args.list:
        print(f"{'ID':38s} {'Estimable':9s} {'Causal':6s}  Nombre")
        for d in dags:
            print(f"{d['id']:38s} {d['estimable']!s:9s} {d['causal']!s:6s}  {d['nombre']}")
        return 0

    ruta_datos = resolver_datos(args.data, cfg, args.require_real)
    print(f"Datos: {ruta_datos}")
    df = normalizar_columnas(pd.read_csv(ruta_datos), cfg)
    print(f"Filas: {len(df)} · columnas: {len(df.columns)}")
    if args.data is None and "synthetic" in ruta_datos.parts:
        print("Nota: los resultados con datos sintéticos no son evidencia empírica sobre el Perú.\n")

    salida = Path(args.out)
    if not salida.is_absolute():
        salida = ROOT / salida
    (salida / "scm").mkdir(parents=True, exist_ok=True)
    if args.plots:
        (salida / "figuras").mkdir(parents=True, exist_ok=True)

    resultados: list[dict[str, Any]] = []
    for dag in dags:
        print(f"\n=== {dag['id']} · {dag['nombre']} ===")
        rep = validar_dag(dag, df)
        print(f"  n={rep['n']} · válido={rep['valido']} · backdoor={rep['backdoor']} "
              f"· identificable={rep['identificable']}")

        fila: dict[str, Any] = {
            "id": dag["id"],
            "nombre": dag["nombre"],
            "tipo": dag["tipo"],
            "estimable": dag["estimable"],
            "causal": dag["causal"],
            "n": rep["n"],
            "valido": rep["valido"],
            "backdoor": rep["backdoor"],
            "identificable": rep["identificable"],
            "ajuste": ", ".join(dag.get("ajuste", [])),
            "latentes": ", ".join(dag.get("latentes", [])),
            "estado": "",
            "ate_scm": np.nan,
            "ate_ingenuo": np.nan,
            "ate_lineal_ajustado": np.nan,
            "error": "",
        }

        if rep["faltantes"]:
            fila["estado"] = "faltan_columnas"
            fila["error"] = "faltan: " + ", ".join(rep["faltantes"])
        elif not rep["valido"]:
            fila["estado"] = "invalido"
        elif not dag["estimable"]:
            fila["estado"] = "no_estimable"
        elif args.no_fit:
            fila["estado"] = "validado"
        else:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    est = estimar_scm(dag, rep, args.seed, args.n_samples, args.better)
                fila.update({
                    "estado": "estimado",
                    "ate_scm": est["ate_scm"],
                    "ate_ingenuo": est["ate_ingenuo"],
                    "ate_lineal_ajustado": est["ate_lineal_ajustado"],
                })
                est["mecanismos"].to_csv(salida / "scm" / f"{dag['id']}_mecanismos.csv")
                print(f"  ATE SCM={est['ate_scm']:.1f} · ingenuo={est['ate_ingenuo']:.1f} "
                      f"· lineal ajustado={est['ate_lineal_ajustado']:.1f} kg/ha")
            except Exception as exc:  # noqa: BLE001
                fila["estado"] = "error_fit"
                fila["error"] = f"{type(exc).__name__}: {exc}"
                print(f"  ERROR al ajustar el SCM: {fila['error']}")

        if fila["estado"] not in {"estimado", "validado"}:
            print(f"  estado: {fila['estado']}" + (f" ({fila['error']})" if fila["error"] else ""))

        if args.plots:
            graficar_dag(dag, rep["grafo"], salida / "figuras" / f"{dag['id']}.png", args.seed)

        resultados.append(fila)

    tabla = pd.DataFrame(resultados)
    tabla.to_csv(salida / "ate_scm.csv", index=False)
    resultados_json = [
        {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in fila.items()}
        for fila in resultados
    ]
    with open(salida / "resumen.json", "w", encoding="utf-8") as f:
        json.dump({
            "meta": cfg["meta"],
            "datos": str(ruta_datos),
            "filas": len(df),
            "resultados": resultados_json,
        }, f, ensure_ascii=False, indent=2, default=str)

    print("\n=== Resumen ===")
    columnas = ["id", "estado", "n", "ate_scm", "ate_ingenuo", "ate_lineal_ajustado"]
    print(tabla[columnas].to_string(index=False, float_format=lambda x: f"{x:,.1f}"))
    print(f"\nResultados guardados en: {salida}")

    errores = tabla["estado"].isin(["invalido", "error_fit", "faltan_columnas"]).sum()
    return 1 if errores else 0


if __name__ == "__main__":
    raise SystemExit(main())
