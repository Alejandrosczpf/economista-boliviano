"""¿Qué tan grave es el índice de hoy? (sesión 34): termómetro, años parecidos y otros países."""
import json
import re

from engine import comparar as K
from pipeline.store import Obs
from tests.test_repaso import NODE, PLANTILLA, _node

HIST = [{"anio": a, "indice": v, "estado": "x", "episodio": e} for a, v, e in
        [(1985, 87.0, "hiperinflación"), (2003, 23.0, None), (2012, 0.0, None), (2018, 27.0, None), (2019, 42.0, None),
         (2020, 69.0, None), (2021, 46.0, None), (2022, 58.0, None), (2023, 69.0, None), (2024, 71.0, None),
         (2025, 76.5, "inflación más alta en 36 años")]]


def test_termometro_usa_los_anios_fijados_y_el_ultimo():
    T = K.termometro(HIST, 43.5)
    # ordenadas de menor a mayor índice: 2012 (0), 2003 (23), 2020 (69), 2025 (76,5), 1985 (87)
    assert [m["anio"] for m in T["marcas"]] == [2012, 2003, 2020, 2025, 1985]
    assert T["hoy"] == 43.5
    assert next(m for m in T["marcas"] if m["anio"] == 2025)["etiqueta"] == "inflación más alta en 36 años"


def test_parecidos_cuenta_los_que_llegaron_a_alerta():
    R = K.parecidos(HIST, 43.5)
    # 2019 (42) → 2020: 69 sí; 2021 (46) → 2023: 69 sí; 2022 (58) queda fuera de la banda de 10; 2024-2025 sin dos años después
    assert [f["anio"] for f in R["anios"]] == [2019, 2021]
    assert R["n"] == 2 and R["alerta"] == 2
    assert all(f["anio_max"] in (f["anio"] + 1, f["anio"] + 2) for f in R["anios"])


def _panel():
    años = range(2010, 2026)
    p = {"reservas_sin_oro": {}, "importaciones": {}, "inflacion": {}, "crecimiento": {}, "cuenta_corriente": {}, "tc_fin": {}}
    for iso in ("BOL", "PER", "CHL", "PRY", "BRA", "ARG"):
        p["reservas_sin_oro"][iso] = {a: 6e9 for a in años}
        p["importaciones"][iso] = {a: 12e9 for a in años if not (iso == "BOL" and a == 2025)}
        p["inflacion"][iso] = {a: 4.0 for a in años}
        p["crecimiento"][iso] = {a: 3.0 for a in años}
        p["cuenta_corriente"][iso] = {a: -1.0 for a in años}
        p["tc_fin"][iso] = {a: 1.0 for a in años}
    p["inflacion"]["ARG"][2020] = 40.0                         # Argentina: inflación alta en la ventana → no es "sana"
    p["tc_fin"]["ARG"].update({2017: 1.0, 2018: 2.0})          # y una crisis cambiaria en 2018
    return p


def test_valores_y_aviso_cuando_falta_la_importacion_del_anio():
    v = K.valores(_panel(), "BOL")
    assert v["meses"] == {"v": 6.0, "anio": 2025, "aviso": "importaciones de 2024"}
    assert v["inflacion"]["v"] == 4.0 and v["cuenta"]["anio"] == 2025


def test_vecinos_sanos_y_casos_de_crisis_salen_de_las_reglas():
    p = _panel()
    sanos = [s["iso"] for s in K.vecinos_sanos(p)]
    assert "ARG" not in sanos and {"PER", "CHL", "PRY", "BRA"} <= set(sanos)
    casos = K.casos_crisis(p)
    assert all(c["iso"] != "BOL" and c["anio"] == c["crisis"] - 1 and c["crisis"] >= K.CRISIS_DESDE for c in casos)


def test_bolivia_hoy_usa_los_datos_del_dia():
    p = _panel()
    series = {"rin_divisas": [Obs("rin_divisas", "2026-11-30", 600.0, "BCB", "")],
              "wb_importaciones": [Obs("wb_importaciones", "2024-12-31", 12e9, "Banco Mundial", "")],
              "inflacion_12m": [Obs("inflacion_12m", "2026-11-30", 7.8, "INE", "")]}
    pul = {"indice": 43.5, "historia_anual": HIST, "tarjetas": [{"id": "pib_proy", "valor": -3.1, "fecha": "2026-10-13"}]}
    r = K.calcular(pul, p, series)
    hoy = r["paises"]["principales"][0]
    assert hoy["id"] == "hoy" and hoy["valores"]["meses"]["v"] == 0.6           # 12 · 600 M / 12.000 M
    assert hoy["valores"]["inflacion"]["v"] == 7.8 and hoy["valores"]["crecimiento"]["v"] == -3.1
    ids = [f["id"] for f in r["paises"]["principales"]]
    assert ids == ["hoy", "bolivia", "bonanza", "crisis", "sanos"]               # se publican las dos versiones de Bolivia
    assert all(f.get("corto") for f in r["paises"]["principales"])


def test_sin_panel_igual_hay_termometro():
    r = K.calcular({"indice": 50.0, "historia_anual": HIST}, None)
    assert "paises" not in r and r["termometro"]["hoy"] == 50.0


def test_la_portada_dibuja_el_bloque():
    assert 'id="grave"' in PLANTILLA and "dibujarGrave();" in PLANTILLA
    # va justo después de "En pocas palabras"
    assert PLANTILLA.index('id="resumen"') < PLANTILLA.index('id="grave"') < PLANTILLA.index('id="novedades"')


def test_logica_de_la_pagina():
    if not NODE:
        print("  (sin node: se omite)")
        return
    logica = re.search(r"// <comparar-logica>(.*?)// </comparar-logica>", PLANTILLA, re.S).group(1)
    r = json.loads(_node(logica + r"""
const nfx = (v, d) => String(d ? v.toFixed(d) : Math.round(v));
const T = {hoy: 44, marcas: [{anio: 2012, indice: 0, etiqueta: 'bonanza'}, {anio: 1985, indice: 87, etiqueta: 'hiperinflación'},
                             {anio: 2020, indice: 69, etiqueta: 'pandemia'}]};
const r = {};
r.frase = fraseTermometro(T, nfx);
r.filas = filasEtiquetas([10, 20, 300, 305], [60, 60, 60, 60], 3);
r.rango = rangoBarras([0.7, 13.7, -2], 3);
const q = {id: 'meses', unidad: 'meses', dec: 1};
r.lee = fraseComparar(q, [{id: 'hoy', valores: {meses: {v: 0.66}}}, {id: 'crisis', valores: {meses: {v: 5.12}}},
                          {id: 'sanos', valores: {}}], nfx);
r.lista = [listaY([]), listaY(['a']), listaY(['a', 'b', 'c'])];
console.log(JSON.stringify(r));"""))
    assert r["frase"] == "más alto que en 2012 (bonanza: 0), y más bajo que en 2020 (pandemia: 69) y 1985 (hiperinflación: 87)"
    assert r["filas"][0] != r["filas"][1] and r["filas"][2] != r["filas"][3]   # las que chocan van en filas distintas
    lo, hi = r["rango"]
    assert lo == -2 and hi > 13.7
    assert r["lee"] == "Bolivia hoy: 0.7 meses. Los países que después tuvieron una crisis tenían 5.1 meses un año antes."
    assert r["lista"] == ["", "a", "a, b y c"]
