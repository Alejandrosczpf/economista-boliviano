"""Bolivia y el mundo (sesión 23): reglas de incidencia con datos sintéticos, bootstrap reproducible, correlación
parcial, el verificador de sucesos y los archivos reales de data/mundo/."""
import json
import os
import random
import re
import tempfile
from types import SimpleNamespace as O

from engine import largo_plazo, mundo
from tests.test_repaso import NODE, PLANTILLA, _node

ANIOS = range(1979, 2025)


def _ruido(semilla):
    rng = random.Random(semilla)
    return {a: rng.gauss(0, 3) for a in ANIOS}


def test_correlacion_bootstrap_y_parcial():
    assert abs(mundo.correlacion([1, 2, 3, 4], [2, 4, 6, 8]) - 1) < 1e-12
    assert mundo.correlacion([1, 1, 1], [1, 2, 3]) is None
    pares = [(x, x + random.Random(x).gauss(0, 1)) for x in range(40)]
    a, b = mundo.bootstrap(pares, b=300), mundo.bootstrap(pares, b=300)
    assert a == b, "con la misma semilla, el mismo intervalo"
    assert a[0][0] > 0.9 and a[1][0] > 0.8
    assert mundo.bootstrap(pares[:5]) is None, "muy pocos años para bloques de 4"
    # x e y se mueven juntas solo porque las dos siguen a z: la parcial lo descuenta
    z, e1, e2 = _ruido(1), _ruido(2), _ruido(3)
    x = {a: 3 * z[a] + e1[a] for a in ANIOS}
    y = {a: 3 * z[a] + e2[a] for a in ANIOS}
    bruta = mundo.correlacion([x[a] for a in ANIOS], [y[a] for a in ANIOS])
    assert bruta > 0.8 and abs(mundo.parcial(x, y, z)) < 0.4


def test_regla_de_las_dos_mitades():
    z = _ruido(4)
    # misma dirección solo en la segunda mitad: una correlación de una sola época no cuenta
    y = {a: (z[a] if a > mundo.CORTE else -z[a]) + 0.1 * _ruido(5)[a] for a in ANIOS}
    r = mundo.relacion(z, y)
    assert not r["se_mueve"] and r["r_primera"] < 0 < r["r_segunda"]
    r2 = mundo.relacion(z, {a: z[a] + 0.3 * _ruido(6)[a] for a in ANIOS})
    assert r2["se_mueve"] and r2["ic"][0] > 0


def _sinteticos():
    bol = _ruido(10)
    crec = {"GRA": _ruido(11), "CHI": {a: bol[a] + 0.5 * _ruido(12)[a] for a in ANIOS}, "OTR": _ruido(13),
            "WLD": _ruido(14)}
    comercio = []
    for a in ANIOS:
        comercio += [(a, "GRA", 80.0, 40.0), (a, "CHI", 1.0, 1.0), (a, "OTR", 2.0, 1.0), (a, "RES", 30.0, 30.0)]
    precio = {1978: 100.0}
    for a in ANIOS:
        precio[a] = precio[a - 1] * (1 + _ruido(15)[a] / 50)
    exportaciones = {1978: 1000.0}
    for a in ANIOS:
        exportaciones[a] = exportaciones[a - 1] * (1 + (precio[a] / precio[a - 1] - 1) * 1.5 + _ruido(16)[a] / 400)
    datos = {"precios": {"cobre": precio, "papel": {a: 50 + _ruido(17)[a] for a in ANIOS}},
             "crecimiento": crec, "comercio": comercio, "fichas": {}}
    defs = {"cobre": ("Cobre", "USD", "minerales"), "papel": ("Papel", "USD", "otros")}
    grupos = {"minerales": {a: 1.0 for a in ANIOS}, "otros": {a: 2.0 for a in ANIOS}}
    return datos, bol, exportaciones, grupos, defs


def test_entra_quien_cumple_la_regla_aunque_no_parezca_importante():
    datos, bol, exp, grupos, defs = _sinteticos()
    res = mundo.incidencia(datos, bol, exp, grupos, {"GRA": "Grande", "CHI": "Chico", "OTR": "Otro"}, defs)
    s = {x["id"]: x for x in res["socios"]}
    assert s["GRA"]["pesa"] and s["GRA"]["entra"], "pesa en el comercio: entra aunque no se mueva con Bolivia"
    assert not s["GRA"]["relacion"]["se_mueve"]
    assert not s["CHI"]["pesa"] and s["CHI"]["relacion"]["se_mueve"] and s["CHI"]["entra"], \
        "comercio mínimo, pero su crecimiento va con el de Bolivia: entra"
    assert not s["OTR"]["entra"]
    assert [x["id"] for x in res["socios"]] == ["GRA", "OTR", "CHI"], "ordenados por peso en el comercio"
    m = {x["id"]: x for x in res["materias"]}
    assert m["cobre"]["entra"] and not m["cobre"]["pesa"] and m["cobre"]["relacion"]["se_mueve"]
    assert not m["papel"]["entra"]
    t = mundo.titulo(res)
    assert "Grande" in t and "Cobre".lower() in t.lower() and "Otro" not in t


SUCESO = {"id": "x-2008", "anio": 2008, "titulo": "Crisis en 2008", "en_1_minuto": "Cayeron los precios en 2008.",
          "canales": ["precios"], "cadena": ["Recesión", "Bajan los precios"], "series": ["precio_petroleo"],
          "episodio": "ep", "estado": "borrador",
          "fuentes": [{"cita": "A", "url": "https://a.org"}, {"cita": "B", "url": "https://b.org"}]}


def test_verificador_de_sucesos():
    ok = lambda s: mundo.validar_suceso(s, {"precio_petroleo"}, {"ep"})  # noqa: E731
    assert ok(SUCESO) == []
    assert any("cifras" in e for e in ok({**SUCESO, "en_1_minuto": "Cayó 40 % en 2008."}))
    assert any("canal" in e for e in ok({**SUCESO, "canales": ["magia"]}))
    assert any("pasos" in e for e in ok({**SUCESO, "cadena": ["solo uno"]}))
    assert any("fuentes" in e for e in ok({**SUCESO, "fuentes": SUCESO["fuentes"][:1]}))
    assert any("serie" in e for e in ok({**SUCESO, "series": ["inventada"]}))
    assert any("episodio" in e for e in ok({**SUCESO, "episodio": "otro"}))
    assert any("falta" in e for e in ok({k: v for k, v in SUCESO.items() if k != "cadena"}))


def test_datos_y_sucesos_reales():
    d = mundo.leer()
    assert d, "faltan data/mundo/ (python -m collectors.mundo)"
    assert len(d["precios"]) == 8 and all(min(s) <= 1960 for s in d["precios"].values())
    assert {"comercio", "crecimiento"} <= set(d["fichas"]) and all(f.get("licencia") for f in d["fichas"].values())
    assert {"USA", "CHN", "BRA", "ARG", "CHL", "PER", "WLD"} <= set(d["crecimiento"])
    eps = {n[:-5] for n in os.listdir(os.path.join(mundo.RAIZ, "data", "episodios")) if n.endswith(".json")}
    validas = {f"precio_{k}" for k in d["precios"]} | set(largo_plazo.cargar())
    sucesos = mundo.cargar_sucesos()
    assert {s["anio"] for s in sucesos} >= {1929, 1973, 1982, 2008, 2014, 2020, 2022}
    for s in sucesos:
        assert mundo.validar_suceso(s, validas, eps) == [], s["id"]


def test_guardar_mundo_json():
    datos, bol, exp, _, _ = _sinteticos()
    datos["precios"] = {"petroleo": datos["precios"]["cobre"]}
    datos["fichas"] = {"comercio": {"fuente": "Atlas"}}
    series = {"wb_pib_crec": [O(fecha=f"{a}-12-31", valor=v) for a, v in bol.items()],
              "wb_exportaciones": [O(fecha=f"{a}-12-31", valor=v) for a, v in exp.items()]}
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "s"))
        with open(os.path.join(t, "s", "a.json"), "w", encoding="utf-8") as f:
            json.dump({**SUCESO, "series": ["precio_petroleo", "clio_estano"], "episodio": None}, f)
        with open(os.path.join(t, "s", "b.json"), "w", encoding="utf-8") as f:
            json.dump({**SUCESO, "id": "malo", "canales": ["magia"]}, f)
        try:
            mundo.guardar(series, [], os.path.join(t, "m.json"), os.path.join(t, "m.md"), datos=datos,
                          raiz_sucesos=os.path.join(t, "s"))
        except Exception as e:  # noqa: BLE001
            raise AssertionError(f"guardar falló: {e}")
        with open(os.path.join(t, "m.json"), encoding="utf-8") as f:
            m = json.load(f)
    assert [s["id"] for s in m["sucesos"]] == ["x-2008"], "el suceso que no pasa el verificador no se publica"
    assert "clio_estano" in m["historicas"] and m["historicas"]["clio_estano"]["puntos"]
    assert m["precios"]["precio_petroleo"]["origen"]["tipo"] == "internacional"
    assert m["titulo"] and set(m["participacion_exportaciones"]["series"]) == {
        s["id"] for s in m["incidencia"]["socios"] if s["entra"]}


def test_logica_de_la_vista():
    if not NODE:
        print("  (sin node: se omite)")
        return
    logica = re.search(r"// <mundo-logica>(.*?)// </mundo-logica>", PLANTILLA, re.S).group(1)
    r = json.loads(_node(logica + r"""
const r = {};
r.razon = [razonEntra({pesa:true, relacion:{se_mueve:true}}), razonEntra({pesa:true}), razonEntra({relacion:{se_mueve:true}}), razonEntra({})];
r.filas = filasIC([{id:'a', nombre:'A', relacion:{r:0.1, ic:[-0.2,0.4]}}, {id:'b', nombre:'B', relacion:null},
                   {id:'c', nombre:'C', relacion:{r:0.6, ic:[0.2,0.8], se_mueve:true}, entra:true}]).map(f=>[f.id, f.mueve, f.lo]);
r.ventana = [ventanaSuceso([[1960,1],[2025,2]], 1973), ventanaSuceso([[1960,1],[2025,2]], 2022), ventanaSuceso([[1960,1],[1970,2]], 1990), ventanaSuceso([], 2000)];
r.serie = serieSuceso({precios:{p:1}, historicas:{h:2}}, 'h');
r.puntos = puntosDe({'2001': 2, '1999': 1, 'x': 5, '2000': null});
r.etiq = [etiquetaCabe('Emiratos Árabes Unidos', 98), etiquetaCabe('Emiratos Árabes Unidos', 160), etiquetaCabe('Perú', 30), etiquetaCabe(null, 50), etiquetaCabe('Estados Unidos', 80, t => t.length * 5)];
console.log(JSON.stringify(r));"""))
    assert r["razon"] == ["pesa en el comercio y se mueve con Bolivia", "pesa en el comercio", "se mueve con Bolivia", "no entra"]
    assert r["filas"] == [["c", True, 0.2], ["a", False, -0.2], ["b", False, None]]
    assert r["ventana"] == [[1963, 1983], [2012, 2025], None, None]
    assert r["serie"] == 2 and r["puntos"] == [[1999, 1], [2001, 2]]
    # en celular el nombre largo se corta con "…" en vez de salirse del gráfico por la izquierda
    assert r["etiq"] == ["Emiratos Árabe…", "Emiratos Árabes Unidos", "Perú", "", "Estados Unidos"]


def test_la_vista_ya_no_es_proxima():
    from engine import navegacion
    assert "mostrarMundo" in PLANTILLA and "mundo:" not in PLANTILLA.split("const PROXIMAS = {")[1].split("}")[0]
    assert all(s is None for k, _, _, s in navegacion.PRINCIPALES if k == "mundo")


def test_anio_parcial_de_los_precios():
    # 22-dic-2026: el año sin precio anual se muestra con los meses publicados, marcado como parcial
    from engine.mundo import anio_parcial
    mensual = {"2025-12": 60.0, "2026-01": 60.0, "2026-02": 70.0, "2026-03": 80.0}
    p = anio_parcial(mensual, {2024: 80.0, 2025: 69.0})
    assert p["anio"] == 2026 and p["valor"] == 70.0 and p["meses"] == 3 and p["hasta"] == "2026-03"
    assert p["faltan"][0] == "abril" and len(p["faltan"]) == 9 and "faltan abril" in p["nota"]
    uno = anio_parcial({f"2026-{m:02d}": 1.0 for m in range(1, 12)}, {2025: 1.0})
    assert "falta diciembre" in uno["nota"]
    assert anio_parcial(mensual, {2026: 70.0}) is None          # si ya hay precio anual, no hay parcial
    assert anio_parcial({}, {2025: 1.0}) is None


def test_el_parcial_no_entra_en_la_incidencia():
    import json as J
    import os
    M = J.load(open(os.path.join(os.path.dirname(__file__), "..", "site", "mundo.json"), encoding="utf-8"))
    p = M["precios"]["precio_petroleo"]
    assert all(a < p["parcial"]["anio"] for a, _ in p["puntos"]) if p.get("parcial") else True
