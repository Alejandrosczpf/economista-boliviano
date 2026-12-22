"""Explicaciones al pasar el ratón (sesión 35): glosario en palabras simples y comparaciones con la historia."""
import json
import re

from engine import glosario as G
from engine.pulso import EXPLICA
from tests.test_repaso import NODE, PLANTILLA, _node


def _oraciones(t):
    return [o for o in re.split(r"(?<=[.!?])\s+", t.strip()) if o]


def test_cada_palabra_trae_sus_cuatro_partes():
    claves = [t["clave"] for t in G.TERMINOS]
    assert len(claves) == len(set(claves))
    formas = [f.lower() for t in G.TERMINOS for f in t["buscar"]]
    assert len(formas) == len(set(formas)), "una forma no puede llevar a dos palabras"
    for t in G.TERMINOS:
        for campo in ("termino", "que", "importa", "bolsillo"):
            assert t[campo].strip(), (t["clave"], campo)
        assert t["buscar"], t["clave"]


def test_frases_cortas():
    # para quien lee con esfuerzo: como mucho dos oraciones por parte, y ninguna de más de 25 palabras
    for t in G.TERMINOS:
        for campo in ("que", "importa", "bolsillo"):
            os_ = _oraciones(t[campo])
            assert len(os_) <= 2, (t["clave"], campo, os_)
            for o in os_:
                assert len(o.split()) <= 25, (t["clave"], campo, o)


def test_los_numeros_de_los_ejemplos_dicen_que_son_ejemplos():
    # ninguna cifra del país sale del glosario: con bolivianos o porcentajes, tiene que decir "Ejemplo"
    for t in G.TERMINOS:
        for campo in ("que", "importa"):
            assert not re.search(r"\d", t[campo].replace("1 %", "").replace("0 a 100", "")), (t["clave"], campo)
        b = t["bolsillo"]
        if re.search(r"\d", b) and ("Bs" in b or "%" in b):
            assert "Ejemplo" in b, (t["clave"], b)


def test_todas_las_tarjetas_tienen_su_palabra():
    con_palabra = {i for t in G.TERMINOS for i in t.get("indicadores", [])}
    assert set(EXPLICA) <= con_palabra, set(EXPLICA) - con_palabra
    assert con_palabra <= set(EXPLICA)


def test_va_en_la_pagina_y_en_como_se_calcula():
    assert G.para_pagina()[0].keys() >= {"clave", "termino", "buscar", "que", "importa", "bolsillo", "indicadores"}
    h = G.html_metodologia()
    assert 'id="glosario"' in h and h.count("<dt>") == len(G.TERMINOS)
    from engine import paginas
    assert 'id="glosario"' in paginas.metodologia({}, [])
    assert 'id="glosa"' in PLANTILLA and "marcarTerminos(" in PLANTILLA
    assert '<b>Con qué compararlo</b>' in PLANTILLA and '<b>Por qué importa</b>' in PLANTILLA


def test_logica_de_la_pagina():
    if not NODE:
        print("  (sin node: se omite)")
        return
    logica = re.search(r"// <glosario-logica>(.*?)// </glosario-logica>", PLANTILLA, re.S).group(1)
    G_js = json.dumps(G.para_pagina(), ensure_ascii=False)
    r = json.loads(_node(logica + "const G = " + G_js + ";\n" + r"""
const F = frasesGlosario(G);
const r = {};
const marca = (t, ya = new Set()) => buscarTerminos(t, F, ya).map(h => [t.slice(h.i, h.j), h.k]);
r.a = marca('Las reservas internacionales del BCB cayeron y la inflación subió; las reservas y la inflación preocupan.');
r.b = marca('La deuda creció; el endeudamiento también. El PIB cayó.');
r.c = marca('El pib no es sigla aquí.');
r.d = marca('La inflación subió.', new Set(['inflacion']));
const A = [{anio: 1984, valores: {x: 1281}}, {anio: 1985, valores: {x: 8170}}, {anio: 2007, valores: {x: 11.7}},
           {anio: 2019, valores: {x: 1.5}}, {anio: 2024, valores: {x: 9.97}}, {anio: 2025, valores: {}}];
r.h = comoEnHistoria(A, 'x', 7.83, true);
r.hf = fraseHistoria(r.h, '%', v => String(v));
r.h0 = fraseHistoria(comoEnHistoria(A, 'x', 9000, true), '%', v => String(v));
r.nada = comoEnHistoria(A, 'y', 3, true);
const s = [5, 6, 7, 8, 9, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 2, 3, 4, 5, 6, 11];
r.d1 = desdeCuando(s, 20);                 // el más alto de toda la serie
r.d2 = desdeCuando(s, 14);                 // el más bajo de toda la serie
r.d3 = desdeCuando(s, 18);                 // 5: el último igual o más alto fue el de la posición 10
r.d4 = desdeCuando(s, 1);                  // muy al principio: no es noticia
r.f1 = fraseDesde(r.d1, k => 2000 + k, k => s[k], 2000);
r.f3 = fraseDesde(r.d3, k => 2000 + k, k => s[k], 2000);
console.log(JSON.stringify(r));"""))
    assert r["a"] == [["reservas internacionales", "reservas"], ["BCB", "banco_central"], ["inflación", "inflacion"]]
    assert r["b"] == [["deuda", "deuda"], ["PIB", "pib"]]          # "endeudamiento" no es "deuda"
    assert r["c"] == []                                             # las siglas solo en mayúsculas
    assert r["d"] == []                                             # ya marcada en esta sección
    h = r["h"]
    assert h["parecido"] == [2024, 9.97] and h["peor"] == [1985, 8170] and h["peores"] == 4 and h["n"] == 5
    assert r["hf"] == "Parecido a 2024 (9.97 %). De 5 años desde 1984, 4 estuvieron peor que hoy; el peor fue 1985 (8170 %)."
    assert r["h0"].endswith("Ningún año desde 1984 estuvo peor que hoy.")
    assert r["nada"] is None
    assert r["d1"] == {"tipo": "alto", "j": -1, "todo": True}
    assert r["d2"] == {"tipo": "bajo", "j": -1, "todo": True}
    assert r["d3"]["tipo"] == "alto" and r["d3"]["j"] == 10
    assert r["d4"] is None
    assert r["f1"] == "El más alto de toda la serie (desde 2000)."
    assert r["f3"] == "No estaba tan alto desde 2010 (5)."
