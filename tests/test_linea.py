"""Línea de tiempo con zoom libre (sesión 37): ventana, eje que se adapta, dirección que guarda lo que se ve."""
import json
import re

from tests.test_repaso import NODE, PLANTILLA, _node


def _logica():
    return re.search(r"// <linea-logica>(.*?)// </linea-logica>", PLANTILLA, re.S).group(1)


def test_la_pagina_trae_los_mandos_y_los_gestos():
    for pedazo in ('data-z="mas"', 'data-z="menos"', 'data-z="todo"', 'id="linea-mini"',
                   "addEventListener('wheel'", "'dblclick'", "'pointerdown'", "setPointerCapture",
                   "history.replaceState", "touch-action:pan-y"):
        assert pedazo in PLANTILLA, pedazo
    # la rueda no se apodera de la página: solo se cancela cuando de verdad acerca o aleja
    assert "{passive: false}" in PLANTILLA
    assert "if (igual(nv, LV.v))" in PLANTILLA


def test_logica_de_la_ventana():
    if not NODE:
        print("  (sin node: se omite)")
        return
    r = json.loads(_node(_logica() + r"""
const ERAS = [{k:'hiper', d:1982, h:1985}, {k:'escasez', d:2014, h:2026}];
const r = {};
r.max = LINEA_MAX;
r.acotar = [acotarVentana(1890, 1950), acotarVentana(2000, 2040), acotarVentana(1980, 1981), acotarVentana(1800, 2100)];
r.zoom = zoomVentana([1899, 2027], 0.5, 1985);
r.zoomTope = zoomVentana([1980, 1984], 0.5, 1982);
r.mover = [moverVentana([1980, 1990], 5), moverVentana([1980, 1990], -200), moverVentana([2010, 2027], 3)];
r.paso = [pasoTicks(128, 650), pasoTicks(30, 650), pasoTicks(8, 650), pasoTicks(128, 250)];
r.clave = [ventanaDeClave('1980-1990', ERAS), ventanaDeClave('hiper', ERAS), ventanaDeClave('escasez', ERAS),
           ventanaDeClave(undefined, ERAS), ventanaDeClave('raro', ERAS)];
r.deVentana = [claveDeVentana([1899, 2027]), claveDeVentana([1979.6, 1991.2]), claveDeVentana([1985.2, 1986.1])];
r.texto = [textoVentana([1980, 1991]), textoVentana([2010, 2027]), textoVentana([1985, 1986])];
r.rueda = [factorRueda(-100, 0, false) < 1, factorRueda(100, 0, false) > 1, factorRueda(-10, 0, true) < factorRueda(-10, 0, false),
           factorRueda(-3, 1, false) < 1, factorRueda(-100000, 0, false)];
r.det = [detalleLinea(2), detalleLinea(20), detalleLinea(80)];
r.oracion = [primeraOracion('Subió el dólar. Luego cayó.'), primeraOracion('Sin punto'), primeraOracion('Inflación de 1.5 % al año. Fin.')];
console.log(JSON.stringify(r));"""))
    assert r["max"] >= 2027
    a = r["acotar"]
    assert a[0] == [1899, 1959]                       # no se sale por la izquierda
    assert a[1] == [r["max"] - 40, r["max"]]          # ni por la derecha
    assert a[2] == [1978.5, 1982.5]                   # mínimo 4 años, crece desde el centro
    assert a[3] == [1899, r["max"]]                   # nunca más que toda la historia
    lo, hi = r["zoom"]
    assert abs((hi - lo) - (r["max"] - 1899) / 2) < 1e-9
    assert abs((1985 - lo) / (hi - lo) - (1985 - 1899) / (r["max"] - 1899)) < 1e-9   # 1985 queda bajo el cursor
    assert r["zoomTope"] == [1980, 1984]
    assert r["mover"][0] == [1985, 1995] and r["mover"][1] == [1899, 1909]
    assert r["mover"][2][1] == r["max"] and r["mover"][2][1] - r["mover"][2][0] == 17
    assert r["paso"] == [20, 5, 1, 50]                # décadas lejos, años sueltos de cerca
    k = r["clave"]
    assert k[0] == [1980, 1991] and k[1] == [1979, 1989] and k[2] == [2011, 2027]
    assert k[3] == [1899, r["max"]] and k[4] == [1899, r["max"]]
    assert r["deVentana"] == ["", "1980-1990", "1985-1985"]
    assert r["texto"][0] == "1980–1990" and r["texto"][2] == "1985"
    assert r["texto"][1] == ("2010–hoy" if r["max"] == 2027 else "2010–2026")
    assert r["rueda"][:4] == [True, True, True, True] and abs(r["rueda"][4] - 2.718281828 ** -0.5) < 1e-6
    d = r["det"]
    assert not d[0]["puntos"] and d[1]["puntos"] and not d[1]["valores"] and d[2]["valores"]
    assert r["oracion"] == ["Subió el dólar.", "Sin punto", "Inflación de 1.5 % al año."]


def test_las_eras_caben_en_la_ventana():
    """Cada chip de era abre una ventana válida, y la dirección la reconoce como esa era."""
    if not NODE:
        print("  (sin node: se omite)")
        return
    eras = re.search(r"const ERAS_LINEA = \[(.*?)\];", PLANTILLA, re.S).group(0)
    r = json.loads(_node(_logica() + eras + r"""
console.log(JSON.stringify(ERAS_LINEA.map(e=>{ const v = ventanaDeClave(e.k, ERAS_LINEA);
  return {k: e.k, v, vuelta: claveDeVentana(v)}; })));"""))
    for e in r:
        v0, v1 = e["v"]
        assert 1899 <= v0 < v1 and v1 - v0 >= 4, e
        assert e["vuelta"] and "-" in e["vuelta"], e
    assert len({e["vuelta"] for e in r}) == len(r)    # ninguna era se confunde con otra
