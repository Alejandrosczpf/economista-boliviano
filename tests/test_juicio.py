"""Ficha de juicio y registro de aciertos (sesión 31): resolución a 12 meses (igual en Python y en la página),
Brier, tasa base con Laplace, prueba fuera de muestra, registro mensual que no se reescribe y fichas publicadas."""
import json
import os
import re
import tempfile
from datetime import date, timedelta

from engine import juicio, navegacion
from tests.test_repaso import NODE, PLANTILLA, _node

LOGICA = re.search(r"// <juicio-logica>(.*?)// </juicio-logica>", PLANTILLA, re.S).group(1)


def _filas(desde="2026-01-01", dias=500, hueco=()):
    d0 = date.fromisoformat(desde)
    out = []
    for i in range(dias):
        d = d0 + timedelta(i)
        if d.isoformat() in hueco:
            continue
        est = ["calma", "vigilancia", "alerta"][(i // 100) % 3]
        out.append({"fecha": d.isoformat(), "estado": est, "votan": "6" if i % 50 else "3", "de": "9",
                    "inflacion_12m": ["0.0", "0.5", "1.0", ""][i % 4], "rin_var_12m": "0.0", "deficit_fiscal": "1.0"})
    return out


def test_historial_y_resolucion():
    filas = _filas(hueco={"2027-01-01"})
    h = juicio.historial(filas)
    assert h["inicio"] == "2026-01-01" and len(h["estados"]["indice"]) == 500
    assert h["estados"]["indice"][0] == "-", "un día con menos de la mitad de los votos no cuenta"
    assert h["estados"]["indice"][1] == "c" and h["estados"]["inflacion_12m"][3] == "-"
    hoy = date(2028, 6, 1)
    assert juicio.resolver("2026-01-05", "indice", h, date(2026, 6, 1))["estado"] == "pendiente"
    r = juicio.resolver("2026-01-05", "indice", h, hoy)
    assert r["vence"] == "2027-01-05" and r["estado"] == "resuelta"
    # el día del vencimiento falta: vale el último dato válido de los 7 anteriores
    r2 = juicio.resolver("2026-01-01", "indice", h, hoy)
    assert r2["estado"] == "resuelta"
    # vencida sin datos: espera 30 días y se anula
    assert juicio.resolver("2027-06-01", "indice", h, date(2028, 6, 5))["estado"] == "pendiente"
    assert juicio.resolver("2027-06-01", "indice", h, date(2028, 7, 15))["estado"] == "anulada"


def test_brier():
    esc = ["verde", "amarillo", "rojo"]
    assert abs(juicio.brier([0.1, 0.3, 0.6], esc, "rojo") - 0.26) < 1e-9
    assert abs(juicio.brier([0.1, 0.3, 0.6], esc, "verde") - 1.26) < 1e-9
    assert abs(juicio.brier([1 / 3] * 3, esc, "amarillo") - 2 / 3) < 1e-9
    assert juicio.brier([0, 0, 1], esc, "rojo") == 0 and juicio.brier([1, 0, 0], esc, "rojo") == 2


def test_tasa_base_y_prueba_fuera_de_muestra():
    esc = ["verde", "amarillo", "rojo"]
    pares = [("rojo", "rojo")] * 4 + [("rojo", "verde")] + [("verde", "verde")] * 3
    b = juicio.tasa_base(pares, "rojo", esc)
    assert b["condicionada"] and b["cuenta"] == [1, 0, 4] and abs(sum(b["p"]) - 1) < 1e-12
    assert abs(b["p"][1] - 1 / 8) < 1e-12, "Laplace: ningún escenario queda en 0 %"
    b2 = juicio.tasa_base(pares, "amarillo", esc)
    assert not b2["condicionada"] and b2["n"] == 8 and b2["casos_hoy"] == 0
    anual = [{"anio": a, "senales": {"inflacion_12m": 0.0 if a % 3 else 1.0}} for a in range(1980, 2026)]
    pares_hasta = juicio.transiciones(anual, "inflacion_12m", hasta=1990)
    assert len(pares_hasta) == 10, "la tasa base de un año solo usa los años anteriores"
    p = juicio.prueba_historica(anual)["inflacion_12m"]
    assert p["n"] == 36 and abs(p["brier_tercios"] - 2 / 3) < 1e-9 and p["brier_base"] < p["brier_tercios"]


def test_registro_mensual_no_se_reescribe():
    with tempfile.TemporaryDirectory() as t:
        ruta = os.path.join(t, "registro.csv")
        bases = {"indice": {"p": [0.5, 0.25, 0.25], "n": 5, "condicionada": True, "hoy": "calma"}}
        assert juicio.anotar_mes(bases, date(2026, 12, 19), ruta)
        assert not juicio.anotar_mes({"indice": {**bases["indice"], "p": [0.1, 0.1, 0.8]}}, date(2026, 12, 31), ruta)
        assert juicio.anotar_mes(bases, date(2027, 1, 2), ruta)
        filas = juicio.leer_registro(ruta)
    assert [r["fecha"] for r in filas] == ["2026-12-19", "2027-01-02"] and filas[0]["p1"] == "0.5000"


FICHA = {"pregunta": "inflacion_12m", "fecha": "2026-01-03", "hoy": "amarillo", "p": [20, 50, 30],
         "premortem": "Bajó el precio de los alimentos más de lo esperado.", "control": [True] * 6, "base": [0.3, 0.4, 0.3]}


def test_fichas_publicadas_y_guardar():
    assert juicio.validar_ficha(FICHA) == []
    assert juicio.validar_ficha({**FICHA, "p": [20, 50, 31]})
    assert juicio.validar_ficha({**FICHA, "premortem": "no sé"})
    assert juicio.validar_ficha({**FICHA, "pregunta": "otra"})
    assert juicio.validar_ficha({**FICHA, "hoy": "morado"})
    anual = [{"anio": a, "estado": "calma", "votan": 6, "de": 9, "senales": {"inflacion_12m": 0.5}} for a in range(1980, 2026)]
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "fichas"))
        with open(os.path.join(t, "fichas", "a.json"), "w", encoding="utf-8") as f:
            json.dump(FICHA, f)
        with open(os.path.join(t, "fichas", "b.json"), "w", encoding="utf-8") as f:
            json.dump({**FICHA, "p": [1, 1, 1]}, f)
        s = juicio.guardar(anual, date(2027, 2, 1), os.path.join(t, "j.json"), os.path.join(t, "j.md"),
                           filas=_filas(), registro_ruta=os.path.join(t, "r.csv"), fichas_carpeta=os.path.join(t, "fichas"))
        assert os.path.exists(os.path.join(t, "r.csv"))
    assert list(s["fichas_rechazadas"]) == ["b.json"]
    f = s["fichas"][0]
    assert f["estado"] == "resuelta" and f["vence"] == "2027-01-03" and f["brier"] is not None
    assert [p["id"] for p in s["preguntas"]] == [p["id"] for p in juicio.PREGUNTAS]
    assert len(s["registro"]) == 4 and all(r["estado"] == "pendiente" for r in s["registro"])


def test_logica_de_la_pagina_igual_que_python():
    if not NODE:
        print("  (sin node: se omite)")
        return
    filas = _filas(hueco={"2027-01-01"})
    h = juicio.historial(filas)
    reglas = {"horizonte": juicio.HORIZONTE, "tolerancia": juicio.TOLERANCIA, "anular_tras": juicio.ANULAR_TRAS}
    casos = [("2026-01-05", "indice", "2028-06-01"), ("2026-01-01", "indice", "2028-06-01"),
             ("2026-03-03", "inflacion_12m", "2028-06-01"), ("2026-03-04", "inflacion_12m", "2028-06-01"),
             ("2027-06-01", "indice", "2028-06-05"), ("2027-06-01", "indice", "2028-07-15"), ("2026-05-01", "rin_var_12m", "2026-12-01")]
    r = json.loads(_node(LOGICA + f"""
const H = {json.dumps(h)}, R = {json.dumps(reglas)}, r = {{}};
r.casos = {json.dumps(casos)}.map(([f,p,h])=>resolverJ(f, p, H, h, R));
r.base = [desdeBase([1/3,1/3,1/3]), desdeBase([0.375,0.25,0.375]), desdeBase([0.6129,0.2903,0.0968])];
r.brier = brierJ([0.1,0.3,0.6], ['verde','amarillo','rojo'], 'rojo');
r.val = [validarFichaJ({{p:[20,50,30], premortem:'Bajó el precio de los alimentos.'}}), validarFichaJ({{p:[20,50,31], premortem:''}}).length,
         validarFichaJ({{p:[20.5,49.5,30], premortem:'Bajó el precio de los alimentos.'}}).length];
r.avisos = [avisosFichaJ({{p:[0,50,50]}}).length, avisosFichaJ({{p:[30,40,30], base:[0.3,0.4,0.3]}}).length, avisosFichaJ({{p:[30,40,30], base:[0.2,0.4,0.4]}}).length];
const lista = [{{id:'1', fecha:'2026-01-05', pregunta:'indice', p:[100,0,0], base:[1/3,1/3,1/3]}},
               {{id:'2', fecha:'2026-01-05', pregunta:'indice', p:[0,0,100], base:[1/3,1/3,1/3]}},
               {{id:'3', fecha:'2028-01-05', pregunta:'indice', p:[30,40,30], base:[1/3,1/3,1/3]}},
               {{id:'4', fecha:'2026-01-05', pregunta:'indice', p:[30,40,30], base:[1/3,1/3,1/3], anulada:true}}];
r.resumen = resumenJuicios(lista, H, '2028-06-01', R, {{indice:['calma','vigilancia','alerta']}});
const a = {{}}, ficha = {{fecha:'2026-01-03', pregunta:'inflacion_12m', hoy:'amarillo', p:[20,50,30], base:[0.3,0.4,0.3], control:[true], premortem:'Bajó el precio de los alimentos más de lo esperado.'}};
r.mezcla = [mezclarJuicios(a, {{'x':ficha, 'y':{{...ficha, p:[1,1,1]}}, 'z':{{...ficha, pregunta:'<script>'}}, 'w':'basura'}}), mezclarJuicios(a, {{'x':{{...ficha, p:[90,5,5]}}}}), a.x.p];
r.publicable = fichaPublicable(a.x);
console.log(JSON.stringify(r));"""))
    hoy = {c: date.fromisoformat(c) for _, _, c in casos}
    py = [juicio.resolver(f, p, h, hoy[d]) for f, p, d in casos]
    assert r["casos"] == py, "la página y el robot resuelven igual"
    assert r["base"][2] == [61, 29, 10]
    assert all(sum(x) == 100 for x in r["base"])
    assert abs(r["brier"] - 0.26) < 1e-9
    assert r["val"] == [[], 2, 1]
    assert r["avisos"] == [1, 1, 0]
    s = r["resumen"]
    estado = juicio.resolver("2026-01-05", "indice", h, date(2028, 6, 1))["resultado"]
    assert s["resueltas"] == 2 and s["pendientes"] == 1 and s["anuladas"] == 1 and s["gana"] == 1, (s, estado)
    assert r["mezcla"][:2] == [1, 0] and r["mezcla"][2] == [20, 50, 30], "importar no pisa una ficha guardada"
    assert juicio.validar_ficha(r["publicable"]) == [], "lo que copia la página pasa el verificador del robot"


def test_la_vista_esta_conectada():
    assert any(k == "juicio" for k, *_ in navegacion.PRINCIPALES)
    assert "juicios:leerLS(LS_JUICIOS)" in PLANTILLA and "mezclarJuicios(ju, d.juicios)" in PLANTILLA
    assert "'juicio'" in PLANTILLA.split("const VISTAS = [")[1].split("]")[0]
