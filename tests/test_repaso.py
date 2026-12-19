"""Repasar (sesión 27): la lógica del calendario vive en la plantilla (JavaScript, sin dependencias); aquí se prueba
con node si está instalado (lo está en GitHub Actions). También se revisa que el script de la aplicación compile y
que las preguntas de repaso de los episodios pasen el revisor."""
import json
import os
import re
import shutil
import subprocess
import tempfile

from engine import episodios as E
from pipeline.store import RAIZ

PLANTILLA = open(os.path.join(RAIZ, "site", "plantilla.html"), encoding="utf-8").read()
NODE = shutil.which("node")


def _node(codigo: str) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(codigo)
        ruta = f.name
    try:
        r = subprocess.run([NODE, ruta], capture_output=True, text=True, encoding="utf-8", timeout=60)
    finally:
        os.unlink(ruta)
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_calendario_1_7_30_y_vuelta_a_empezar():
    if not NODE:
        print("  (sin node: se omite)")
        return
    logica = re.search(r"// <repaso-logica>(.*?)// </repaso-logica>", PLANTILLA, re.S).group(1)
    salida = _node(logica + r"""
const r = {};
const est = {};
const ids = tarjetasDe({id:'x', repaso:[{pregunta:'¿a?', respuesta:'b'}, {pregunta:'¿c?', respuesta:'d'}]}).map(t=>t.id);
r.ids = ids;
r.sembradas = sembrar(est, ids, '2026-12-30');
r.resembrar = sembrar(est, ids, '2026-12-31');              // no duplica ni reinicia
r.prox0 = est['x#0'].proxima;                               // 1 día (cruza el año)
r.hoy0 = pendientes(est, '2026-12-30').length;              // todavía nada
r.man = pendientes(est, '2026-12-31');
calificar(est, 'x#0', true, '2026-12-31'); r.paso1 = [est['x#0'].paso, est['x#0'].proxima];   // +7
calificar(est, 'x#0', true, '2027-01-07'); r.paso2 = [est['x#0'].paso, est['x#0'].proxima];   // +30
calificar(est, 'x#0', true, '2027-02-06'); r.paso3 = [est['x#0'].paso, est['x#0'].proxima];   // aprendida
calificar(est, 'x#1', false, '2026-12-31'); r.falla = [est['x#1'].paso, est['x#1'].proxima, est['x#1'].fallos];
calificar(est, 'x#1', true, '2027-01-01'); calificar(est, 'x#1', false, '2027-01-08'); r.falla2 = [est['x#1'].paso, est['x#1'].proxima, est['x#1'].fallos];
r.proximo = proximoRepaso(est, '2027-01-08');
r.quitar = quitar(est, ids); r.quedan = Object.keys(est);   // la aprendida se queda
r.validos = pendientes({a:{paso:0, proxima:'2027-01-01'}, b:{paso:0, proxima:'2026-01-01'}}, '2027-01-01', new Set(['a','b','c']));
r.filtra = pendientes({a:{paso:0, proxima:'2027-01-01'}}, '2027-01-01', new Set(['z']));
const a = {p:{paso:1, proxima:'2027-01-08', ultima:'2027-01-01', fallos:0}};
r.mezcla = mezclarRepaso(a, {p:{paso:0, proxima:'2027-01-02', ultima:'2026-12-31'}, q:{paso:2, proxima:null, ultima:'2027-01-05'},
  malo:{paso:9, proxima:'x'}, peor:'texto', nuevo:{paso:1, proxima:'2027-01-09', ultima:'2027-01-02', fallos:1}});
r.mezclado = a;
r.mezclaBasura = [mezclarRepaso({}, null), mezclarRepaso({}, [1,2]), mezclarRepaso({}, 'x')];
console.log(JSON.stringify(r));
""")
    r = json.loads(salida)
    assert r["ids"] == ["x#0", "x#1"] and r["sembradas"] == 2 and r["resembrar"] == 0
    assert r["prox0"] == "2026-12-31" and r["hoy0"] == 0 and r["man"] == ["x#0", "x#1"]
    assert r["paso1"] == [1, "2027-01-07"] and r["paso2"] == [2, "2027-02-06"] and r["paso3"] == [3, None]
    assert r["falla"] == [0, "2027-01-01", 1] and r["falla2"] == [0, "2027-01-09", 2]
    assert r["proximo"] == {"fecha": "2027-01-09", "n": 1}
    assert r["quitar"] == 1 and r["quedan"] == ["x#0"]
    assert r["validos"] == ["b", "a"] and r["filtra"] == []
    assert r["mezcla"] == 2 and r["mezclado"]["p"]["paso"] == 1          # el repaso más reciente gana
    assert r["mezclado"]["q"] == {"paso": 2, "proxima": None, "fallos": 0, "ultima": "2027-01-05"}
    assert "malo" not in r["mezclado"] and "peor" not in r["mezclado"] and r["mezclaBasura"] == [0, 0, 0]


def test_el_script_de_la_aplicacion_compila():
    if not NODE:
        print("  (sin node: se omite)")
        return
    script = re.search(r"<script>\n(.*?)</script>\s*</body>", PLANTILLA, re.S).group(1)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
        f.write(script)
        ruta = f.name
    try:
        r = subprocess.run([NODE, "--check", ruta], capture_output=True, text=True, encoding="utf-8", timeout=60)
    finally:
        os.unlink(ruta)
    assert r.returncode == 0, r.stderr


def test_preguntas_de_repaso_en_todos_los_episodios_y_sin_datos_nuevos():
    eps = E.cargar()
    assert eps and all(2 <= len(ep["repaso"]) <= 3 for ep in eps)
    assert all(not E.validar_repaso(ep) for ep in eps)
    ep = {"titulo": "Inflación de 179 % en 1956", "en_1_minuto": "", "cifras": [{"texto": "x", "valor": 82.66, "anio": 2005}],
          "anio_inicio": 1956, "anio_fin": 1958,
          "repaso": [{"pregunta": "¿Cuánto?", "respuesta": "179 % en 1956 y 82,7 % en 2005."},
                     {"pregunta": "¿Y luego?", "respuesta": "Bajó a 3 % en 1958."}]}
    assert E.validar_repaso(ep) == ["repaso 2: el número 3 de la respuesta no está en el episodio"]
    ep["repaso"][1] = {"pregunta": "Sin signos", "respuesta": "Algo."}
    assert E.validar_repaso(ep) == ["repaso 2: la pregunta debe llevar ¿...?"]
    ep["repaso"] = ep["repaso"][:1]
    assert E.validar_repaso(ep) == ["hacen falta de 2 a 3 preguntas de repaso"]
    assert E.numeros("De 8.171 % a 65 %, Bs 6,96") == [(8171.0, 0), (65.0, 0), (6.96, 2)]
