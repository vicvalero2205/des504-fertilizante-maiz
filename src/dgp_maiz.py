"""DGP sintético de parcelas de maíz en Perú con verdad conocida.

Es el banco de pruebas del proyecto: reproduce el DAG corregido con las
variables de la ENA 2025 (confusores observados, crédito, abono, plaguicida y
cultivo asociado; clima que afecta al riego y al rendimiento; dos confusores
latentes; un mediador post-tratamiento y una distancia que viola la exclusión)
y guarda los resultados potenciales en una tabla aparte, al estilo de
``truth_instructor_only.csv`` de los notebooks del curso. Las tasas de las
variables nuevas se calibran con la ENA 2025 (crédito ≈ 10 %, abono ≈ 55 %,
plaguicida ≈ 42 %, cultivo asociado ≈ 5 %).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42

REGIONES = np.array(["costa", "sierra", "selva"])
P_REGION = np.array([0.20, 0.60, 0.20])

# Rendimiento base Y(0) por región (kg/ha) y efecto del fertilizante por región.
BASE_REGION = {"costa": 4000.0, "sierra": 1300.0, "selva": 2200.0}
TAU_REGION = {"costa": 500.0, "sierra": 300.0, "selva": 250.0}
TAU_RIEGO = 300.0          # modificación del efecto por riego (H2)
EF_MANO_OBRA = 5.0         # kg/ha por día/ha adicional (canal mediado)
EF_DIST_DIRECTO = -2.0     # kg/ha por km: viola la exclusión de la distancia
EF_ABONO = 150.0           # kg/ha por usar abono orgánico
EF_PLAGUICIDA = 200.0      # kg/ha por usar plaguicidas
EF_ASOCIADO = -300.0       # kg/ha de maíz si el cultivo es asociado (comparte la parcela)


def _logit(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def cate_estructural(region: np.ndarray, riego: np.ndarray) -> np.ndarray:
    """CATE verdadero τ(región, riego) implícito en las ecuaciones del DGP.

    Efecto directo por región, más la modificación por riego, más el canal
    mediado por mano de obra (+15 días/ha × 5 kg/ha). Ignora los recortes
    ``clip`` del DGP, que casi nunca se activan.
    """
    tau_dir = np.vectorize(TAU_REGION.get)(np.asarray(region)) + TAU_RIEGO * np.asarray(riego)
    return tau_dir + EF_MANO_OBRA * 15.0


def simular_parcelas(n: int = 5000, seed: int = SEED, asignacion: str = "observacional",
                     p_aleatoria: float = 0.5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Simula ``n`` parcelas de maíz de una campaña.

    Parameters
    ----------
    n : int
        Número de parcelas.
    seed : int
        Semilla del generador (canónica del curso: 42).
    asignacion : {"observacional", "aleatoria"}
        ``"observacional"``: el productor decide fertilizar según riego, semilla,
        crédito, cultivo asociado, capital, distancia, tamaño y región (hay confusión).
        ``"aleatoria"``: experimento aleatorio, ``T ~ Bernoulli(p_aleatoria)``
        independiente de todo lo demás, es decir ``do(T := moneda)``. Con la
        misma semilla, las parcelas, los latentes y los resultados potenciales
        son **idénticos** a los observacionales; solo cambia quién recibe T.
    p_aleatoria : float
        Probabilidad de tratamiento en el experimento aleatorio.

    Returns
    -------
    obs : pd.DataFrame
        Variables observables (lo que tendría una encuesta tipo ENA).
    truth : pd.DataFrame
        Confusores latentes, resultados potenciales ``y0``, ``y1``, ``tau`` y
        ``cate_x`` (CATE verdadero por región × riego).
    """
    rng = np.random.default_rng(seed)

    # --- Exógenas: geografía y latentes ---
    region = rng.choice(REGIONES, size=n, p=P_REGION)
    es_costa, es_sierra, es_selva = (region == r for r in REGIONES)

    altitud = np.where(es_costa, rng.uniform(0, 800, n),
              np.where(es_sierra, rng.uniform(2300, 3900, n), rng.uniform(150, 1500, n)))
    dist = rng.lognormal(mean=np.where(es_sierra, 3.4, 2.9), sigma=0.6)  # km a capital de provincia

    precip = np.where(es_costa, rng.gamma(2.0, 40.0, n),
             np.where(es_sierra, rng.normal(650, 150, n), rng.normal(1800, 400, n))).clip(5)
    temp = 27.0 - 0.0055 * altitud + rng.normal(0, 1.0, n)
    precip_z = (precip - np.where(es_costa, 80, np.where(es_sierra, 650, 1800))) / 150  # lluvia anómala

    u_capital = rng.normal(0, 1, n)   # capital/liquidez del hogar (no observado)
    u_suelo = rng.normal(0, 1, n)     # fertilidad del suelo (no observado)

    # --- Parcela y manejo previo al tratamiento ---
    tamano = rng.lognormal(mean=0.0 + 0.3 * u_capital + 0.8 * es_costa, sigma=0.7)
    titulo = rng.binomial(1, _logit(-0.3 + 0.8 * u_capital + 0.3 * np.log(tamano)))
    credito = rng.binomial(1, _logit(-2.6 + 0.7 * u_capital + 0.8 * titulo + 0.4 * es_costa))
    riego = rng.binomial(1, _logit(-1.2 + 3.5 * es_costa - 0.0003 * (altitud - 2000)
                                   + 0.5 * u_capital - 0.4 * precip_z))   # clima → riego
    semilla = rng.binomial(1, _logit(-1.5 + 0.9 * riego + 0.6 * u_capital
                                     - 0.012 * dist + 1.0 * es_costa))
    abono = rng.binomial(1, _logit(0.1 + 0.4 * u_capital + 0.6 * es_sierra - 0.8 * es_costa))
    plaguicida = rng.binomial(1, _logit(-0.9 + 0.5 * u_capital + 1.2 * es_costa + 0.5 * riego))
    asociado = rng.binomial(1, _logit(-3.0 + 0.6 * es_selva))

    # --- Tratamiento: fertilizante químico ---
    p_fert = _logit(-0.6 + 1.1 * riego + 0.8 * semilla + 0.8 * u_capital
                    - 0.015 * dist + 0.3 * np.log(tamano)
                    + 0.7 * credito - 0.6 * asociado
                    + 1.3 * es_costa - 0.5 * es_selva)
    if asignacion == "observacional":
        fert = rng.binomial(1, p_fert)
    elif asignacion == "aleatoria":
        fert = rng.binomial(1, np.full(n, p_aleatoria))  # misma cantidad de sorteos
    else:
        raise ValueError("asignacion debe ser 'observacional' o 'aleatoria'")

    # --- Mediador post-tratamiento: mano de obra (días/ha) ---
    eps_mo = rng.normal(0, 6, n)
    def mano_obra(t: int) -> np.ndarray:
        return (40 + 15 * t + 10 * riego - 5 * np.log(tamano) + eps_mo).clip(5)
    mo0, mo1 = mano_obra(0), mano_obra(1)

    # --- Resultados potenciales ---
    base = np.vectorize(BASE_REGION.get)(region)
    tau_dir = np.vectorize(TAU_REGION.get)(region) + TAU_RIEGO * riego
    eps_y = rng.normal(0, 0.20 * base, n)

    def y_pot(t: int, mo: np.ndarray) -> np.ndarray:
        return (base + 400 * riego + 250 * semilla
                + EF_ABONO * abono + EF_PLAGUICIDA * plaguicida + EF_ASOCIADO * asociado
                - 60 * precip_z ** 2
                + 200 * u_suelo + 150 * u_capital
                + EF_DIST_DIRECTO * dist
                + EF_MANO_OBRA * (mo - 40)
                + tau_dir * t + eps_y).clip(50)

    y0, y1 = y_pot(0, mo0), y_pot(1, mo1)
    y = np.where(fert == 1, y1, y0)

    obs = pd.DataFrame({
        "region": region,
        "altitud_msnm": altitud.round(0),
        "dist_capital_km": dist.round(1),
        "precip_mm": precip.round(0),
        "temp_c": temp.round(1),
        "tamano_ha": tamano.round(2),
        "titulo": titulo,
        "credito": credito,
        "riego": riego,
        "semilla_mejorada": semilla,
        "abono": abono,
        "plaguicida": plaguicida,
        "asociado": asociado,
        "fertilizante": fert,
        "mano_obra_dias_ha": np.where(fert == 1, mo1, mo0).round(1),
        "rendimiento_kg_ha": y.round(0),
    })
    truth = pd.DataFrame({
        "u_capital": u_capital, "u_suelo": u_suelo,
        "p_fert": p_fert if asignacion == "observacional" else np.full(n, p_aleatoria),
        "y0": y0, "y1": y1, "tau": y1 - y0,
        "cate_x": cate_estructural(region, riego),
    })
    return obs, truth


def guardar(obs: pd.DataFrame, truth: pd.DataFrame, carpeta: str | Path) -> Path:
    """Guarda ``student.csv`` y ``truth_instructor_only.csv`` en ``carpeta``."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    obs.to_csv(carpeta / "student.csv", index=False)
    truth.to_csv(carpeta / "truth_instructor_only.csv", index=False)
    return carpeta


def cargar(carpeta: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lee ``student.csv`` y ``truth_instructor_only.csv`` que escribió :func:`guardar`."""
    carpeta = Path(carpeta)
    return (pd.read_csv(carpeta / "student.csv"),
            pd.read_csv(carpeta / "truth_instructor_only.csv"))
