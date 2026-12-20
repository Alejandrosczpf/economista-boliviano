"""Laboratorio de pronósticos (sesión 30): la maquinaria detecta a un ganador cuando lo hay (serie AR sintética) y no
lo inventa en una caminata aleatoria; nada mira el futuro; Diebold-Mariano, t de Student, registro y la página."""
import json
import os
import random
import re
import tempfile
from datetime import date
from types import SimpleNamespace as O

from engine import laboratorio as L, navegacion
from tests.test_repaso import NODE, PLANTILLA, _node

OBJ = {"id": "x", "frecuencia": "anual", "transformacion": "nivel", "diferencias": False, "horizontes": [1, 2],
       "max_p": 3, "desde": "1050", "cada": 1}


def _ar(n=120, phi=0.8, semilla=1):
    rng, y, out = random.Random(semilla), 0.0, []
    for _ in range(n):
        y = phi * y + rng.gauss(0, 1)
        out.append(y)
    return [str(1000 + i) for i in range(n)], out


def _caminata(n=120, semilla=2):
    rng, y, out = random.Random(semilla), 0.0, []
    for _ in range(n):
        y += rng.gauss(0, 1)
        out.append(y)
    return [str(1000 + i) for i in range(n)], out


def test_estadistica_basica():
    assert abs(L.t_cdf(0, 10) - 0.5) < 1e-12
    assert abs(L.t_cdf(-1.812, 10) - 0.05) < 1e-3 and abs(L.t_cdf(2.228, 10) - 0.975) < 1e-3
    assert abs(L.t_cdf(-1.96, 10000) - 0.025) < 1e-3
    e = [random.Random(i).gauss(0, 1) for i in range(60)]
    assert L.diebold_mariano(e, e, 1)["p"] == 0.5
    assert L.diebold_mariano([x * 0.3 for x in e], e, 1)["p"] < 0.001
    assert L.diebold_mariano(e[:5], e[:5], 1) is None
    assert L.cuantil([1, 2, 3, 4, 5], 0.5) == 3 and L.cuantil([], 0.1) is None
    assert L.periodo_siguiente("2025", "anual", 1) == "2026"
    assert L.periodo_siguiente("2026-11", "mensual", 3) == "2027-02"
    assert L.periodo_siguiente("2026-12-18", "diaria", 30) == "2027-01-17"
    assert abs(L.destransformar(L.transformar(19.5, "log_tasa"), "log_tasa") - 19.5) < 1e-9
    assert L.transformar(-150, "log_tasa") is None and L.transformar(0, "log") is None


def test_modelos():
    _, y = _ar(400, 0.7, 3)
    m = L.ar_ajustar(y, 3)
    assert abs(m["b"][1] - 0.7) < 0.1
    f = L.ar_pronosticar([1.0], {"p": 1, "b": [0.0, 0.5]}, 3)
    assert f == [0.5, 0.25, 0.125], "el pronóstico de varios pasos se itera"
    _, rw = _caminata(300)
    assert L.ses_ajustar(rw) >= 0.8, "en una caminata aleatoria, el suavizado se acerca al ingenuo"
    ruido = [random.Random(i).gauss(0, 1) for i in range(300)]
    assert L.ses_ajustar(ruido) <= 0.2
    eqs = L.var_ajustar([[1 + 0.5 * i % 3, 2 - 0.1 * i] for i in range(20)])
    assert eqs and len(eqs) == 2 and len(eqs[0]) == 3


def test_detecta_un_ganador_real_y_no_inventa_uno():
    # con poca persistencia, "igual que hoy" erra mucho: un AR debe ganarle de forma clara
    fs, y = _ar(200, 0.3, 4)
    ev = L.evaluar_objetivo(fs, y, OBJ)
    assert "ar" in ev["horizontes"][1]["ganadores"], ev["horizontes"][1]["modelos"]["ar"]
    fs, y = _caminata(140, 5)
    ev = L.evaluar_objetivo(fs, y, OBJ)
    assert ev["horizontes"][1]["ganadores"] == [], "en una caminata aleatoria nadie le gana al ingenuo"


def test_nada_mira_el_futuro():
    fs, y = _ar(120, 0.6, 6)
    a = L.evaluar_objetivo(fs, y, OBJ)["horizontes"][1]["pares"]
    y2 = y[:80] + [v + 50 for v in y[80:]]
    b = L.evaluar_objetivo(fs, y2, OBJ)["horizontes"][1]["pares"]
    corte = fs[79]
    pa = [p for p in a if p["origen"] <= corte]
    pb = [p for p in b if p["origen"] <= corte]
    assert [{k: v for k, v in p.items() if k != "real"} for p in pa] == \
           [{k: v for k, v in p.items() if k != "real"} for p in pb], "un pronóstico no cambia si cambia lo que vino después"


def _series():
    _, pib = _ar(65, 0.4, 7)
    _, inf = _ar(66, 0.7, 8)
    _, rin = _caminata(300, 9)
    _, par = _caminata(800, 10)
    from datetime import timedelta
    d0 = date(2024, 8, 6)
    return {"wb_pib_crec": [O(fecha=f"{1961 + i}-12-31", valor=v + 3) for i, v in enumerate(pib)],
            "wb_inflacion": [O(fecha=f"{1960 + i}-12-31", valor=abs(v) * 5 + 2) for i, v in enumerate(inf)],
            "rin": [O(fecha=f"{2002 + i // 12}-{i % 12 + 1:02d}-28", valor=3000 * 2.718 ** (v / 50)) for i, v in enumerate(rin)],
            "paralelo": [O(fecha=(d0 + timedelta(i)).isoformat(), valor=12 * 2.718 ** (v / 300)) for i, v in enumerate(par)]}


def test_guardar_y_registro():
    s = _series()
    with tempfile.TemporaryDirectory() as t:
        reg = os.path.join(t, "r.csv")
        out = L.guardar(s, date(2026, 12, 19), os.path.join(t, "l.json"), os.path.join(t, "l.md"), reg)
        assert not L.anotar_mes({}, date(2026, 12, 30), reg), "una vez por mes"
        filas = L.leer_registro(reg)
        with open(os.path.join(t, "l.md"), encoding="utf-8") as f:
            md = f.read()
    assert len(out["marcador"]) == 7 and out["titulo"]
    assert {f["objetivo"] for f in filas} == {"pib", "inflacion", "rin", "paralelo"}
    assert all(f["modelo"] in L.MODELOS for f in filas)
    assert "VAR(1)" in md
    pib = next(o for o in out["objetivos"] if o["id"] == "pib")
    assert "var" in pib["horizontes_eval"][1]["modelos"], "el VAR entra en el par anual"
    r = L.resolver_registro([{"fecha": "2026-12-19", "objetivo": "pib", "h": "1", "periodo": "2026", "modelo": "ingenuo",
                              "valor": "2.0", "lo": "1.0", "hi": "3.0"}], {"pib": {"2026": 2.5}})
    assert abs(r[0]["error"] - 0.5) < 1e-9 and r[0]["dentro"] is True


def test_logica_de_la_pagina():
    if not NODE:
        print("  (sin node: se omite)")
        return
    logica = re.search(r"// <laboratorio-logica>(.*?)// </laboratorio-logica>", PLANTILLA, re.S).group(1)
    r = json.loads(_node(logica + r"""
const r = {};
r.v = [veredicto({n:30, ganadores:['ar'], razon_mejor:0.8}).texto, veredicto({n:30, ganadores:[], razon_mejor:1.0}).texto,
       veredicto({n:30, ganadores:[], razon_mejor:0.9}).texto, veredicto({n:30, ganadores:[], razon_mejor:1.2}).texto, veredicto({n:0}).texto];
const o = {proximo:{'1':{periodo:'2026', modelos:{ingenuo:{valor:1, banda:[0,2]}, ar:{valor:3, banda:[2,4]}, ses:{valor:5, banda:null}}}},
           horizontes_eval:{'1':{modelos:{ingenuo:{mae:1}, ar:{mae:0.5}, ses:{mae:0.4}}}}};
r.m = [mejorPronostico(o, 1, []).modelo, mejorPronostico(o, 1, ['ar','ses']).modelo, mejorPronostico(o, 2, []) ];
r.d = [destransf(5, 'nivel'), Math.round(destransf(100*Math.log(1.195), 'log_tasa')*1000)/1000, Math.round(destransf(100*Math.log(12), 'log')*1000)/1000];
console.log(JSON.stringify(r));"""))
    assert r["v"][0] == "sí" and r["v"][1].startswith("no: el mejor modelo termina copiando")
    assert "azar" in r["v"][2] and "todos erraron" in r["v"][3] and r["v"][4] == "sin datos"
    assert r["m"] == ["ingenuo", "ses", None], "si nadie le gana, se muestra el ingenuo"
    assert r["d"] == [5, 19.5, 12]


def test_conectado():
    assert any(k == "laboratorio" for k, *_ in navegacion.PRINCIPALES)
    assert "mostrarLaboratorio(r.id)" in PLANTILLA


def test_inflacion_mensual_desde_el_indice_y_completada_con_el_ine():
    from collectors import fuentes
    cuerpo = json.dumps([{"page": 1}, [{"date": "2025M02", "value": 100.0}, {"date": "2026M02", "value": 110.0},
                                        {"date": "2025M01", "value": 99.0}, {"date": "2026M01", "value": 108.9},
                                        {"date": "2026", "value": 5.0}, {"date": "2026M03", "value": None}]])
    obs = fuentes.parsear_gem("gem_ipc", cuerpo)
    assert [o.fecha for o in obs] == ["2025-01-31", "2025-02-28", "2026-01-31", "2026-02-28"], "solo meses; fin de mes"
    obj = next(o for o in L.OBJETIVOS if o["id"] == "inflacion_12m")
    ine = [O(fecha="2026-02-28", valor=99.0), O(fecha="2026-03-31", valor=12.5)]
    fs, ys = L.preparar(obs, obj, ine)
    assert fs == ["2026-01", "2026-02", "2026-03"]
    v = [round(L.destransformar(y, "log_tasa"), 6) for y in ys]
    assert v == [10.0, 10.0, 12.5], "el índice manda donde existe; el INE solo completa los meses que faltan al final"
    assert set(fuentes.GEM) <= {s["id"] for s in json.load(open(os.path.join(L.RAIZ, "config", "series.json"), encoding="utf-8"))["series"]}
