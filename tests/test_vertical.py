"""Modo vertical 9:16 (sesión 24). La lógica pura vive en la plantilla, entre las marcas <vertical-logica>, y se
prueba con node. Se comprueba lo que pide el plan: la misma presentación de un episodio o un hilo (todas sus partes,
en orden), en diapositivas que caben con letra grande, y avance con el teclado."""
import glob
import json
import os
import re

from tests.test_repaso import NODE, PLANTILLA, RAIZ, _node

LOGICA = re.search(r"// <vertical-logica>(.*?)// </vertical-logica>", PLANTILLA, re.S).group(1)


def _correr(codigo: str):
    return json.loads(_node(LOGICA + codigo + "\nconsole.log(JSON.stringify(r));"))


def _todos(carpeta: str) -> list[dict]:
    return [json.load(open(f, encoding="utf-8")) for f in sorted(glob.glob(os.path.join(RAIZ, "data", carpeta, "*.json")))]


def test_partir_texto_por_frases_sin_perder_nada():
    if not NODE:
        print("  (sin node: se omite)")
        return
    r = _correr(r"""
const largo = Array.from({length: 12}, (_, i) => `Frase número ${i} con algo de texto para llenar.`).join(' ');
const r = {corto: partirTexto('Uno.\n\nDos.'), largo: partirTexto(largo, 120), vacio: partirTexto(''), junto: largo};
""")
    assert r["corto"] == ["Uno.", "Dos."]
    assert r["vacio"] == []
    assert all(len(t) <= 120 for t in r["largo"]) and len(r["largo"]) > 3
    assert " ".join(r["largo"]) == r["junto"]  # no se pierde ni se repite texto


def test_teclas_y_escala():
    if not NODE:
        print("  (sin node: se omite)")
        return
    r = _correr(r"""
const r = ['ArrowRight',' ','j','ArrowLeft','k','Home','End','Escape','f','h','x'].map(t=>teclaVertical(t, 3, 8));
r.push(teclaVertical('ArrowRight', 7, 8), teclaVertical('ArrowLeft', 0, 8));
r.push(escalaVertical(1920, 1080), escalaVertical(1080, 1920), escalaVertical(390, 844));
""")
    assert r[:11] == [{"i": 4}, {"i": 4}, {"i": 4}, {"i": 2}, {"i": 2}, {"i": 0}, {"i": 7},
                      {"accion": "salir"}, {"accion": "pantalla"}, {"accion": "limpio"}, None]
    assert r[11:13] == [{"i": 7}, {"i": 0}]  # no se sale de los bordes
    assert r[13] == 1.125 and r[14] == 2 and abs(r[15] - 390 / 540) < 1e-9


def test_cada_episodio_entero_y_en_orden():
    if not NODE:
        print("  (sin node: se omite)")
        return
    eps = _todos("episodios")
    r = _correr("const eps = " + json.dumps(eps, ensure_ascii=False) + ";\n"
                "const r = eps.map(e=>diapositivasEpisodio(e, e.series||[]));")
    for e, d in zip(eps, r):
        tipos = [x["tipo"] for x in d]
        assert tipos[0] == "portada" and tipos[-1] == "cierre", e["id"]
        # todo el texto del episodio está, sin cortes ni repeticiones
        assert " ".join(x["texto"] for x in d if x.get("rotulo") == "Qué pasó") == " ".join(
            p.strip() for p in re.split(r"\n\s*\n+", e["que_paso"]) if p.strip()), e["id"]
        assert [x["serie"] for x in d if x["tipo"] == "grafico"] == e.get("series", []), e["id"]
        if e.get("pregunta") and e.get("series"):
            assert tipos.index("pregunta") < tipos.index("grafico"), e["id"]  # predecir antes de ver
        # letra grande: cada diapositiva de texto cabe (una frase muy larga puede pasarse un poco)
        assert all(len(x["texto"]) <= 300 for x in d if x["tipo"] == "texto"), e["id"]
        assert len(d) <= 32, (e["id"], len(d))
        # la respuesta de cada pregunta para recordar llega en la diapositiva siguiente, no antes
        for i, x in enumerate(d):
            if x.get("respuesta"):
                assert d[i - 1]["texto"] == x["texto"] and not d[i - 1].get("respuesta")


def test_cada_hilo_entero():
    if not NODE:
        print("  (sin node: se omite)")
        return
    eps = {e["id"]: e for e in _todos("episodios")}
    hilos = _todos("hilos")
    r = _correr("const hs = " + json.dumps([[h, [eps[i] for i in h.get("episodios", []) if i in eps]] for h in hilos],
                                           ensure_ascii=False) + ";\nconst r = hs.map(([h, e])=>diapositivasHilo(h, e, h.series||[]));")
    for (h, d) in zip(hilos, r):
        listados = [i for x in d if x.get("rotulo") == "La historia, episodio por episodio" for i in x["items"]]
        assert len(listados) == len([i for i in h.get("episodios", []) if i in eps]), h["id"]
        ordenadas = [x for x in d if x["tipo"] == "lista" and x.get("ordenada")]
        assert all(len(x["items"]) <= 4 for x in ordenadas)
        assert [x["inicio"] for x in ordenadas] == [1 + 4 * k for k in range(len(ordenadas))]  # la numeración sigue
        assert [x["items"] for x in d if x.get("rotulo") == "Lo empeoraría"] == [[c["texto"] for c in h["empeora"]]]
        assert d[0]["tipo"] == "portada" and d[-1]["tipo"] == "cierre"


def test_conectado_en_la_pagina():
    assert "'vertical'" in PLANTILLA.split("const VISTAS = [")[1].split("]")[0]
    assert 'data-vista="vertical"' in PLANTILLA
    assert "botonVertical('episodio', e.id)" in PLANTILLA and "botonVertical('hilo', h.id)" in PLANTILLA
    assert "#/vertical/${x.v.tipo}/" in PLANTILLA  # desde «Para video»
