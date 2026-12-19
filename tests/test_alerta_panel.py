import math
import random

from engine import alerta_panel as AP

ISOS = ("BOL", "ARG", "BRA", "CHL", "COL", "PER", "URY", "MEX")


def panel_sintetico(semilla: int = 7) -> dict:
    """Panel inventado donde las crisis vienen después de reservas que caen e inflación alta."""
    rng = random.Random(semilla)
    P = {s: {} for s in ("tc_fin", "reservas_sin_oro", "importaciones", "inflacion", "cuenta_corriente")}
    P["inflacion"]["USA"] = {a: 2.0 for a in range(1960, 2026)}
    for k, iso in enumerate(ISOS):
        tc, R = 1.0, 1000.0
        crisis = {1975 + 3 * k, 1990 + 2 * k, 2008 + k}
        for a in range(1965, 2026):
            antes = (a + 1) in crisis or (a + 2) in crisis
            pi = 40 + rng.random() * 20 if antes else 3 + rng.random() * 6
            R *= 0.6 if antes else 1.05 + rng.random() * 0.05
            tc *= 1.8 if a in crisis else 1.02
            P["tc_fin"].setdefault(iso, {})[a] = tc
            P["reservas_sin_oro"].setdefault(iso, {})[a] = R
            P["importaciones"].setdefault(iso, {})[a] = 3000.0
            P["inflacion"].setdefault(iso, {})[a] = pi
            P["cuenta_corriente"].setdefault(iso, {})[a] = -6.0 if antes else rng.uniform(-3, 2)
    return P


def test_variables_del_anio():
    P = {"reservas_sin_oro": {"BOL": {2023: 500.0, 2024: 250.0}}, "importaciones": {"BOL": {2024: 3000.0}},
         "inflacion": {"BOL": {2022: 10.0, 2023: 10.0, 2024: 10.0}, "USA": {2022: 0.0, 2023: 0.0, 2024: 0.0}},
         "tc_fin": {"BOL": {2021: 6.96, 2024: 6.96}}, "cuenta_corriente": {"BOL": {2024: -4.0}}}
    x = AP.variables(P, "BOL", 2024)
    assert math.isclose(x["meses_import"], math.log(1.0))                 # 250 / 3000 * 12 = 1 mes
    assert math.isclose(x["var_reservas"], 100 * math.log(0.5))
    assert math.isclose(x["apreciacion_real"], 300 * math.log(1.1))       # precios suben 10 % al año con tipo fijo
    assert math.isclose(x["inflacion"], 100 * math.log(1.1))
    assert x["cuenta_corriente"] == -4.0
    assert "apreciacion_real" not in AP.variables(P, "BOL", 2023)         # falta el tipo de cambio de 2020


def test_objetivo_saca_la_crisis_y_los_dos_anios_siguientes():
    f = [2000]
    assert [AP.objetivo(t, f) for t in range(1997, 2005)] == [0, 1, 1, None, None, None, 0, 0]


def test_auroc_por_rangos_igual_a_la_cuenta_directa():
    rng = random.Random(3)
    p = [round(rng.random(), 1) for _ in range(60)]                      # con empates
    y = [int(rng.random() < 0.3) for _ in range(60)]
    pos = [a for a, b in zip(p, y) if b]
    neg = [a for a, b in zip(p, y) if not b]
    directa = sum(1.0 if a > c else 0.5 if a == c else 0.0 for a in pos for c in neg) / (len(pos) * len(neg))
    assert math.isclose(AP.auroc(p, y), directa)
    assert AP.auroc([0.1, 0.2], [0, 0]) is None


def test_modelos_ven_el_riesgo_y_nunca_entrenan_con_lo_que_predicen(monkeypatch=None):
    P = panel_sintetico()
    fs = AP.filas(P)
    assert {r["pais"] for r in fs} == set(ISOS) and sum(r["y"] for r in fs) > 20
    m = AP.ajustar(fs)
    riesgo = {"meses_import": -1.0, "var_reservas": -50.0, "apreciacion_real": 60.0, "inflacion": 40.0, "cuenta_corriente": -6.0}
    calma = {"meses_import": 1.5, "var_reservas": 7.0, "apreciacion_real": 5.0, "inflacion": 5.0, "cuenta_corriente": 0.0}
    for k in ("S", "L", "P"):
        assert m[k](riesgo) > m[k](calma), k
    assert m["S"]({"inflacion": 40.0}) is None and m["L"]({"inflacion": 40.0}) is None   # pocas variables
    vistos = []
    original = AP.ajustar
    AP.ajustar = lambda train: (vistos.append(train), original(train))[1]
    try:
        loco = AP.dejar_pais_fuera(fs)
        for train, iso in zip(vistos, sorted(ISOS)):
            assert iso not in {r["pais"] for r in train}
        vistos.clear()
        rec = AP.recursiva(fs, 2010, 2012)
        for train, T in zip(vistos, range(2010, 2013)):
            assert max(r["anio"] for r in train) <= T - AP.HUECO
    finally:
        AP.ajustar = original
    assert len(loco) == len(fs) and {x["anio"] for x in rec} <= {2010, 2011, 2012}
    res = AP.metricas(loco, reps=50)
    assert res["modelos"]["L"]["auroc"] > 0.8 and res["modelos"]["L"]["bss"] > 0


def test_regla_de_decision():
    bueno = {"bss_ic": (0.01, 0.2), "auroc_ic": (0.55, 0.8), "brier": 0.09}
    flojo = {"bss_ic": (-0.01, 0.2), "auroc_ic": (0.6, 0.8), "brier": 0.08}
    azar = {"bss_ic": (0.01, 0.2), "auroc_ic": (0.45, 0.8), "brier": 0.07}
    loco = {"modelos": {"S": bueno, "L": flojo, "P": {**bueno, "brier": 0.085}}}
    rec = {"modelos": {"S": bueno, "L": bueno, "P": azar}}
    assert AP.decidir(loco, rec) == {"utiles": ["S"], "elegido": "S"}    # P falla en tiempo real; L al dejar un país fuera
    assert AP.decidir(loco, {"modelos": {"S": azar, "L": azar, "P": azar}})["elegido"] is None


def test_tasas_base_cuentan_bien():
    fs = [{"pais": "A", "anio": 1, "y": 1, "x": {"inflacion": 30.0}},
          {"pais": "A", "anio": 2, "y": 0, "x": {"inflacion": 30.0}},
          {"pais": "B", "anio": 1, "y": 0, "x": {"inflacion": 5.0}},
          {"pais": "B", "anio": 2, "y": 0, "x": {}}]
    tb = AP.tasas_base(fs, reps=20)
    assert tb["total"]["n"] == 4 and tb["total"]["crisis"] == 1
    inf = next(c for c in tb["condiciones"] if c["variable"] == "inflacion")
    assert (inf["si"]["n"], inf["si"]["crisis"], inf["no"]["n"]) == (2, 1, 1)


def test_evaluar_informe_y_html():
    res = AP.evaluar(panel_sintetico(), reps=30, reps_banda=5)
    assert res["paises"] == len(ISOS) and len(res["bolivia_tiempo_real"]) == 2
    md = AP.informe(res)
    assert "fuera de muestra" in md and "None" not in md
    h = AP.html(res, {"cumple": True})
    assert 'id="alerta"' in h and h.count("<svg") == 2 and "None" not in h and "nan" not in h
    assert "llegó en 2026" in h
    assert ("Ninguno pasa la prueba" in h) == (res["decision"]["elegido"] is None)
    assert AP.html(None) == ""
