"""Lo que arrastramos (sesión 22): formato y revisión de los hilos."""
import copy
import json
import os
import tempfile

from engine import candidatos, criterio, episodios, fiscal
from engine import hilos as HI
from pipeline import store

SERIES = store.por_serie(store.leer())

BASE = {
    "id": "dolares", "titulo": "Sin reservas, el dólar fijo terminó en devaluación",
    "en_1_minuto": "Cuando dejaron de entrar dólares, el tipo oficial subió de golpe en 1982.",
    "series": ["clio_tc_usd"], "hoy": ["brecha", "ara"],
    "empeora": [{"texto": "Reservas que caen", "indicador": "rin_var_12m"}, {"texto": "Un paralelo que se aleja"}],
    "mejora": [{"texto": "Más exportaciones", "indicador": "exportaciones_var"}, {"texto": "Un tipo de cambio sin saltos"}],
    "fuentes": [{"cita": "A", "url": "https://example.org/a"}, {"cita": "B", "url": "https://example.org/b"}],
    "estado": "borrador",
}


def test_hilo_sano_y_reglas():
    assert HI.validar(BASE, SERIES) == []
    h = copy.deepcopy(BASE)
    h["en_1_minuto"] = "Las reservas cayeron 80 % entre 2014 y 2023."
    h["mejora"][0]["texto"] = "Una inflación a 12 meses que baja"
    err = HI.validar(h, SERIES)
    assert any("en 1 minuto: cifras que no son años (80)" in e for e in err)
    assert any("mejora: cifras que no son años (12)" in e for e in err)
    h = copy.deepcopy(BASE)
    h["id"], h["hoy"], h["series"] = "otro", ["inventado"], ["no_existe"]
    h["empeora"] = [{"texto": "solo una", "indicador": "tampoco"}]
    h["fuentes"] = h["fuentes"][:1]
    err = HI.validar(h, SERIES)
    for parte in ("hilo desconocido", "'empeora' necesita de 2 a 4", "indicador de 'hoy' desconocido: inventado",
                  "serie para el gráfico inexistente", "al menos dos fuentes"):
        assert any(parte in e for e in err), parte


def test_cifras_permitidas_solo_anios():
    assert HI.cifras_no_permitidas("Entre 1982 y 1985, el índice Polity2 y la Ley 3058") == ["3058"]
    assert HI.cifras_no_permitidas("casi quince años, 2026") == []
    assert HI.cifras_no_permitidas("6,96 bolivianos") == ["6,96"]


def test_todos_los_hilos_existen_y_pasan_la_revision():
    res = HI.revisar(recientes=SERIES)
    assert set(res) == set(episodios.HILOS), "cada hilo de los episodios necesita su archivo en data/hilos/"
    assert {k: v for k, v in res.items() if v} == {}


def test_tarjetas_de_contexto_conocidas():
    ids = {c["id"] for c in candidatos.contexto(SERIES) + criterio.contexto(SERIES) + fiscal.contexto(SERIES)}
    assert ids <= HI.CONTEXTO, ids - HI.CONTEXTO


def test_guardar_ordena_los_episodios_y_trae_las_series():
    eps = [{"id": "b", "anio_inicio": 1985, "hilos": ["dolares"]}, {"id": "a", "anio_inicio": 1972, "hilos": ["dolares"]},
           {"id": "c", "anio_inicio": 1990, "hilos": ["fiscal"]}]
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "hilos.json")
        HI.guardar([dict(BASE, _archivo="x")], eps, ruta, recientes=SERIES)
        with open(ruta, encoding="utf-8") as f:
            out = json.load(f)
    h = out["hilos"][0]
    assert h["episodios"] == ["a", "b"] and h["nombre"] == episodios.HILOS["dolares"] and "_archivo" not in h
    assert out["series"]["clio_tc_usd"]["puntos"]
