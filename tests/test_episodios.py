import copy
import json
import os
import tempfile

from engine import episodios as EP
from pipeline.store import Obs

BASE = {
    "id": "hiperinflacion-1985", "anio_inicio": 1982, "anio_fin": 1985,
    "titulo": "La hiperinflación de 1985 borró el valor del peso boliviano",
    "en_1_minuto": "Entre 1982 y 1985 los precios se multiplicaron miles de veces.",
    "en_simple": "Entre 1982 y 1985 los precios subieron sin parar. El dinero valía menos cada día.",
    "carriles": ["economico", "politico"], "que_paso": "Los precios subían cada día.",
    "causas": ["déficit fiscal financiado con emisión"], "consecuencias": ["Decreto 21060"],
    "hilos": ["inflacion", "fiscal"],
    "cifras": [{"texto": "inflación promedio de 1985", "valor": 11749.6, "unidad": "%", "anio": 1985,
                "serie": "clio_inflacion"}],
    "fuentes": [{"cita": "Sachs (1987)", "url": "https://example.org/a"},
                {"cita": "Banco Mundial", "url": "https://example.org/b"}],
    "estado": "borrador", "relacionados": [],
    "repaso": [{"pregunta": "¿Cómo se financió el déficit?", "respuesta": "Con emisión de dinero."},
               {"pregunta": "¿Qué pasó con los precios entre 1982 y 1985?", "respuesta": "Se multiplicaron miles de veces."}],
}


def test_episodio_sano():
    assert EP.validar(BASE, {"hiperinflacion-1985"}) == []


def test_cifra_con_serie_debe_coincidir():
    ep = copy.deepcopy(BASE)
    ep["cifras"][0]["valor"] = 24000
    errores = EP.validar(ep)
    assert any("la serie clio_inflacion da 11749.6" in e for e in errores)


def test_cifra_sin_serie_necesita_fuente_con_enlace():
    ep = copy.deepcopy(BASE)
    ep["cifras"] = [{"texto": "inflación dic-dic de 1985", "valor": 8170.5, "unidad": "%", "anio": 1985}]
    assert any("necesita su propia fuente" in e for e in EP.validar(ep))
    ep["cifras"][0].update(fuente="INE", url="https://www.ine.gob.bo")
    assert EP.validar(ep) == []


def test_cifra_contra_serie_del_robot():
    ep = copy.deepcopy(BASE)
    ep["cifras"] = [{"texto": "inflación de 2025", "valor": 19.5, "unidad": "%", "anio": 2025, "serie": "wb_inflacion"}]
    rec = {"wb_inflacion": [Obs("wb_inflacion", "2025-12-31", 19.517, "BM")]}
    assert EP.validar(ep, recientes=rec) == []
    assert any("no tiene dato en 2025" in e for e in EP.validar(ep, recientes={}))


def test_reglas_de_forma():
    ep = copy.deepcopy(BASE)
    ep.update(titulo="x" * 91, carriles=["economia"], hilos=["otro"], estado="listo", anio_fin=1980)
    ep["fuentes"] = ep["fuentes"][:1]
    e = " | ".join(EP.validar(ep, {"hiperinflacion-1985"}))
    for texto in ("título de 91", "carril desconocido", "hilo desconocido", "estado desconocido", "años inválidos",
                  "dos fuentes"):
        assert texto in e, texto
    ep = copy.deepcopy(BASE)
    ep["relacionados"] = ["no-existe"]
    assert EP.validar(ep, {"hiperinflacion-1985"}) == ["episodio relacionado inexistente: no-existe"]
    assert EP.validar({"id": "x"}) and "falta 'titulo'" in EP.validar({"id": "x"})


def test_series_del_grafico_deben_existir():
    ep = copy.deepcopy(BASE)
    ep["series"] = ["clio_inflacion", "wb_inflacion", "no_existe"]
    rec = {"wb_inflacion": [Obs("wb_inflacion", "2025-12-31", 19.5, "BM")]}
    assert EP.validar(ep, recientes=rec) == ["serie para el gráfico inexistente o sin datos anuales: no_existe"]


def test_coincide_tolerancia():
    assert EP.coincide(11.9, 11.5) and not EP.coincide(12.1, 11.5)  # mínimo 0,5
    assert EP.coincide(11700, 11749.6) and not EP.coincide(11000, 11749.6)  # 3 %
    assert EP.coincide(10, 11.5, tolerancia=2)


def test_revisar_catalogo_detecta_ids_y_nombres():
    with tempfile.TemporaryDirectory() as d:
        for nombre in ("hiperinflacion-1985.json", "otro-nombre.json"):
            with open(os.path.join(d, nombre), "w", encoding="utf-8") as fh:
                json.dump(BASE, fh)
        r = EP.revisar(d)
        errores = r["hiperinflacion-1985"]
        assert "id repetido" in errores
        assert "el archivo debe llamarse hiperinflacion-1985.json" in errores


def test_catalogo_del_repositorio_esta_sano():
    from pipeline import store
    res = EP.revisar(recientes=store.por_serie(store.leer()))
    malos = {k: v for k, v in res.items() if v}
    assert not malos, malos


def test_markdown_legible():
    ep = copy.deepcopy(BASE)
    ep["cifras"].append({"texto": "inflación dic-dic", "valor": 8170.5, "unidad": "%", "anio": 1985,
                         "fuente": "INE", "url": "https://www.ine.gob.bo"})
    md = EP.markdown([ep], {"hiperinflacion-1985": []})
    assert "## 1982–1985: La hiperinflación de 1985" in md
    assert "**11.749,6 %** — serie `clio_inflacion`" in md and "[INE](https://www.ine.gob.bo)" in md
    assert "| ✅ |" in md and "Inflación y confianza en la moneda" in md


def test_series_para_graficos_mezcla_historico_y_robot():
    eps = [{"series": ["maddison_pib_pc"]}, {"series": ["inflacion_12m", "no_existe"]}]
    rec = {"inflacion_12m": [Obs("inflacion_12m", "2024-12-31", 9.97, "INE"), Obs("inflacion_12m", "2025-12-31", 20.0, "INE")]}
    s = EP.series_para(eps, recientes=rec, contratos={"inflacion_12m": {"nombre": "Inflación", "unidad": "%"}})
    assert set(s) == {"maddison_pib_pc", "inflacion_12m"}
    assert s["maddison_pib_pc"]["puntos"][0][0] <= 1900 and s["maddison_pib_pc"]["fuente"]
    assert s["inflacion_12m"]["puntos"] == [[2024, 9.97], [2025, 20.0]]
    assert s["inflacion_12m"]["nombre"] == "Inflación"


def test_eras_de_la_linea_arrancan_en_episodios_que_existen():
    import re
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(raiz, "site", "plantilla.html"), encoding="utf-8") as fh:
        html = fh.read()
    bloque = html[html.index("const ERAS_LINEA"):html.index("];", html.index("const ERAS_LINEA"))]
    eras = re.findall(r"\{k:'(\w+)', d:(\d{4}), h:(\d{4}), t:'[^']+', ep:'([\w-]+)'\}", bloque)
    assert len(eras) >= 5
    ids = {ep["id"]: ep for ep in EP.cargar()}
    previo = None
    for k, d, h, ep in eras:
        assert ep in ids, f"la era {k} arranca en un episodio que no existe: {ep}"
        assert abs(ids[ep]["anio_inicio"] - int(d)) <= 3, f"la era {k} no coincide con el año de {ep}"
        assert previo is None or int(d) == previo + 1, f"hay un hueco o un cruce antes de la era {k}"
        previo = int(h)


def test_en_simple_se_lee_facil_y_no_trae_datos_nuevos():
    """Sesión 36: la versión para quien lee con esfuerzo pasa por la medida de legibilidad y no inventa cifras."""
    ep = copy.deepcopy(BASE)
    ep["en_simple"] = ("La hiperinflación boliviana, consecuencia de la financiación monetaria del déficit gubernamental "
                       "acumulado durante la administración democrática, deterioró extraordinariamente la capacidad "
                       "adquisitiva de la población trabajadora entre 1982 y 1985.")
    assert any("se lee con dificultad" in e and "INFLESZ" in e for e in EP.validar(ep, {"hiperinflacion-1985"}))
    ep["en_simple"] = "En 1985 los precios subieron 24.000 %. El dinero no valía nada."
    assert any("24000 no está en el episodio" in e for e in EP.validar(ep, {"hiperinflacion-1985"}))
    del ep["en_simple"]
    assert "falta 'en_simple'" in EP.validar(ep, {"hiperinflacion-1985"})


def test_los_episodios_del_catalogo_se_leen_facil():
    from engine import legibilidad as L
    for ep in EP.cargar():
        assert L.medir(ep["en_simple"])["inflesz"] >= L.MINIMO, (ep["id"], L.linea(ep["en_simple"]))
