"""Tests de estructura del repositorio y de los DAGs del proyecto."""

from __future__ import annotations

import json
from pathlib import Path

import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
DAGS_PATH = ROOT / "identificacion causal" / "dags.json"


def cargar_dags() -> list[dict]:
    return json.loads(DAGS_PATH.read_text(encoding="utf-8"))["dags"]


def construir_grafo(dag: dict) -> nx.DiGraph:
    G = nx.DiGraph()
    G.add_nodes_from(dag["nodos"])
    G.add_edges_from(tuple(e) for e in dag["aristas"])
    return G


def test_archivos_base_existen() -> None:
    for nombre in [
        "README.md",
        "LICENSE",
        "CONTRIBUTING.md",
        "CODE_OF_CONDUCT.md",
        "SECURITY.md",
        "CHANGELOG.md",
        "CITATION.cff",
        "requirements.txt",
    ]:
        assert (ROOT / nombre).is_file(), nombre


def test_dags_json_existe_y_es_valido() -> None:
    assert DAGS_PATH.is_file()
    datos = json.loads(DAGS_PATH.read_text(encoding="utf-8"))
    assert "meta" in datos
    assert "dags" in datos


def test_al_menos_diez_dags() -> None:
    assert len(cargar_dags()) >= 10


def test_ids_unicos() -> None:
    ids = [d["id"] for d in cargar_dags()]
    assert len(ids) == len(set(ids))


def test_todos_los_grafos_son_aciclicos() -> None:
    for dag in cargar_dags():
        assert nx.is_directed_acyclic_graph(construir_grafo(dag)), dag["id"]


def test_tratamiento_y_resultado_en_el_grafo() -> None:
    for dag in cargar_dags():
        G = construir_grafo(dag)
        assert dag["tratamiento"] in G, dag["id"]
        assert dag["resultado"] in G, dag["id"]


def test_ajuste_no_contiene_descendientes_del_tratamiento() -> None:
    for dag in cargar_dags():
        G = construir_grafo(dag)
        descendientes = nx.descendants(G, dag["tratamiento"])
        assert not set(dag["ajuste"]) & descendientes, dag["id"]


def test_backdoor_en_dags_estimables_y_causales() -> None:
    for dag in cargar_dags():
        if not (dag["estimable"] and dag["causal"]):
            continue
        G = construir_grafo(dag)
        G_do = G.copy()
        G_do.remove_edges_from(list(G_do.out_edges(dag["tratamiento"])))
        assert nx.is_d_separator(
            G_do,
            {dag["tratamiento"]},
            {dag["resultado"]},
            set(dag["ajuste"]),
        ), dag["id"]


def test_confusores_latentes_declarados() -> None:
    for dag in cargar_dags():
        if dag["tipo"] in {"confusor_latente", "frontdoor"}:
            assert dag["latentes"], dag["id"]


def test_script_y_readme_del_proyecto() -> None:
    proyecto = ROOT / "identificacion causal"
    assert (proyecto / "script.py").is_file()
    assert (proyecto / "README.md").is_file()
