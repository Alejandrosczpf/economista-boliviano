"""Pulido estilo YouTube (sesión 33). La lógica pura vive en la plantilla, entre las marcas <pulido-logica>, y se
prueba con node (está en la PC y en GitHub Actions). Se comprueba lo que pide el plan: cada estado se conserva al
exportar e importar (y al recargar: se guarda en localStorage con su clave), y un indicador silenciado no genera
novedades."""
import copy
import json
import re

from engine import navegacion, novedades
from tests.test_repaso import NODE, PLANTILLA, _node

LOGICA = re.search(r"// <pulido-logica>(.*?)// </pulido-logica>", PLANTILLA, re.S).group(1)


def _correr(codigo: str) -> dict:
    return json.loads(_node(LOGICA + codigo + "\nconsole.log(JSON.stringify(r));"))


def test_progreso_modos_y_vecinos():
    if not NODE:
        print("  (sin node: se omite)")
        return
    r = _correr(r"""
const r = {};
const prog = {};
registrarPaso(prog, 'a', 'minuto', 8); registrarPaso(prog, 'a', 'minuto', 8); registrarPaso(prog, 'a', 'cifras', 8);
r.prog = [progreso(prog.a, false), progreso(prog.a, true), progreso(undefined, false), progreso({pasos:['x'], total:0}, false)];
r.lleno = progreso({pasos:['a','b','c'], total:2}, false);
r.modos = [modoDe({}, 'hilos'), modoDe({hilos:'oculto'}, 'hilos'), modoDe({hilos:'raro'}, 'hilos'), modoDe(null, 'linea')];
r.vecinos = [vecino(['a','b','c'], 'b', 1), vecino(['a','b','c'], 'b', -1), vecino(['a','b','c'], 'c', 1),
             vecino(['a','b','c'], 'a', -1), vecino(['a','b','c'], null, 1), vecino(['a','b','c'], 'zz', -1), vecino([], 'a', 1)];
""")
    assert r["prog"] == [0.25, 1, 0, 0]
    assert r["lleno"] == 1
    assert r["modos"] == ["atenuado", "oculto", "atenuado", "atenuado"]
    assert r["vecinos"] == ["c", "a", None, None, "a", "c", None]


def test_silenciar_y_marcar_lo_anterior():
    if not NODE:
        return
    r = _correr(r"""
const r = {};
const sil = {embi:true, brecha:true};
r.s = [silenciada({serie:'embi'}, sil), silenciada({serie:'ara'}, sil), silenciada({tipo:'estado'}, sil),
       silenciada({series:['embi','brecha']}, sil), silenciada({series:['embi','rin_var_12m']}, sil), silenciada({serie:'embi'}, null)];
const items = [{id:'a', fecha:'2026-12-01'}, {id:'b', fecha:'2026-12-10'}, {id:'c', fecha:'2026-12-15'}];
r.antes = [anterioresA(items, '2026-12-11'), anterioresA(items, '2026-12-11', {a:'2026-12-02'}), anterioresA(items, 'ayer'),
           anterioresA(items, '2026-12-01')];
""")
    assert r["s"] == [True, False, False, True, False, False]
    assert r["antes"] == [["a", "b"], ["b"], [], []]


def test_recordatorio_de_exportar():
    if not NODE:
        return
    r = _correr(r"""
const r = {};
r.casos = [
  recordarExportar({anterior:'2026-12-01'}, '2026-12-08', false, true),     // 7 días: recordar
  recordarExportar({anterior:'2026-12-02'}, '2026-12-08', false, true),     // 6 días: todavía no
  recordarExportar({anterior:'2026-12-01'}, '2026-12-08', true, true),      // el navegador prometió guardar
  recordarExportar({anterior:'2026-12-01'}, '2026-12-08', false, false),    // nada que perder
  recordarExportar({anterior:'2026-12-01', exportado:'2026-12-01'}, '2026-12-08', false, true),  // exportó después
  recordarExportar({anterior:'2026-12-01', exportado:'2026-11-20'}, '2026-12-08', false, true),
  recordarExportar({}, '2026-12-08', false, true)];
const u1 = registrarVisita({}, '2026-12-01'), u2 = registrarVisita(u1, '2026-12-01'), u3 = registrarVisita(u2, '2026-12-09');
r.visitas = [u1, u2, u3];
""")
    assert r["casos"] == [True, False, False, False, False, True, False]
    assert r["visitas"][0] == {"ultima": "2026-12-01"}
    assert r["visitas"][1] == {"ultima": "2026-12-01"}
    assert r["visitas"][2] == {"ultima": "2026-12-09", "anterior": "2026-12-01"}


def test_para_video_y_exportar_importar_conservan_el_estado():
    if not NODE:
        return
    r = _correr(r"""
const r = {};
const v = {};
r.alt = [alternarVideo(v, 'episodio', 'decreto-21060', '2026-12-19'), alternarVideo(v, 'hilo', 'dolares', '2026-12-19')];
r.v1 = JSON.parse(JSON.stringify(v));
r.quitar = alternarVideo(v, 'hilo', 'dolares', '2026-12-20'); r.v2 = Object.keys(v);
// exportar = JSON del estado; importar en un navegador limpio devuelve lo mismo
const estado = {modos:{hilos:'oculto', linea:'normal'}, silenciados:{embi:true}, video:r.v1,
                progreso:{'decreto-21060':{pasos:['minuto','cifras'], total:9}}};
const archivo = JSON.parse(JSON.stringify(estado));
const limpio = {modos:{}, silenciados:{}, video:{}, progreso:{}};
r.n = [mezclarModos(limpio.modos, archivo.modos), mezclarSilenciados(limpio.silenciados, archivo.silenciados),
       mezclarVideo(limpio.video, archivo.video), mezclarProgreso(limpio.progreso, archivo.progreso)];
r.igual = JSON.stringify(limpio) === JSON.stringify(estado);
// importar dos veces no cambia nada
r.n2 = [mezclarModos(limpio.modos, archivo.modos), mezclarSilenciados(limpio.silenciados, archivo.silenciados),
        mezclarVideo(limpio.video, archivo.video), mezclarProgreso(limpio.progreso, archivo.progreso)];
r.igual2 = JSON.stringify(limpio) === JSON.stringify(estado);
// basura: se ignora
const b = {modos:{}, silenciados:{}, video:{}, progreso:{}};
r.basura = [mezclarModos(b.modos, {hilos:'borrar', x:'oculto'}), mezclarModos(b.modos, [1]), mezclarSilenciados(b.silenciados, {a:'si', ['']:true}),
            mezclarVideo(b.video, {'episodio:x':{tipo:'episodio', id:'y', fecha:'2026-12-19'}, 'otro:x':{tipo:'otro', id:'x', fecha:'2026-12-19'},
                                   'hilo:z':{tipo:'hilo', id:'z', fecha:'ayer'}}),
            mezclarProgreso(b.progreso, {a:{pasos:'x', total:3}, c:{pasos:['m'], total:500}}), mezclarVideo(b.video, null)];
r.b = b;
// progreso importado se une al que ya había
const p = {e:{pasos:['minuto'], total:9}}; mezclarProgreso(p, {e:{pasos:['cifras','minuto'], total:9}}); r.union = p.e.pasos;
""")
    assert r["alt"] == [True, True]
    assert set(r["v1"]) == {"episodio:decreto-21060", "hilo:dolares"}
    assert r["quitar"] is False and r["v2"] == ["episodio:decreto-21060"]
    assert r["n"] == [2, 1, 2, 1] and r["igual"]
    assert r["n2"] == [2, 0, 0, 0] and r["igual2"]
    assert r["basura"] == [0, 0, 0, 0, 0, 0]
    assert r["b"] == {"modos": {}, "silenciados": {}, "video": {}, "progreso": {}}
    assert r["union"] == ["minuto", "cifras"]


def test_la_aplicacion_guarda_y_exporta_cada_estado():
    """Cada estado nuevo tiene su clave de localStorage, entra en el archivo exportado y se mezcla al importar."""
    for clave, campo, mezcla in (("LS_MODOS", "modos", "mezclarModos"), ("LS_SIL", "silenciados", "mezclarSilenciados"),
                                 ("LS_VIDEO", "video", "mezclarVideo"), ("LS_PROG", "progreso", "mezclarProgreso")):
        assert re.search(rf"{clave} = 'eb\.v1\.", PLANTILLA), clave
        assert f"{campo}:leerLS({clave})" in PLANTILLA, campo
        assert re.search(rf"{mezcla}\(\w+, d\.{campo}\)", PLANTILLA), mezcla
    for vista in ("video", "ajustes"):
        assert f'data-vista="{vista}"' in PLANTILLA and f"'{vista}'" in PLANTILLA
    claves = [c for c, *_ in navegacion.PRINCIPALES] + [c for c, *_ in navegacion.SECUNDARIAS]
    assert "video" in claves and "ajustes" in claves
    for paso in ("minuto", "que_paso", "causas", "cifras", "fuentes"):
        assert f'data-paso="{paso}"' in PLANTILLA


def test_novedades_de_datos_dicen_sus_indicadores():
    """Para poder silenciarlas: una novedad de datos lleva la lista de sus indicadores."""
    from tests.test_novedades import EPS, T, pulso
    n1 = novedades.actualizar(pulso(), EPS, None, fichas=[])
    t = copy.deepcopy(T)
    for x in t:
        x["fecha"] = "2026-12-31"
    n2 = novedades.actualizar(pulso("2027-01-10", tarjetas=t), EPS, n1)
    datos = [i for i in n2["items"] if i["tipo"] == "datos" and i["fecha"] == "2027-01-10"]
    assert len(datos) == 1 and datos[0]["series"] == ["inflacion_12m", "rin_var_12m"]
    t[0]["fecha"] = "2027-01-31"
    n3 = novedades.actualizar(pulso("2027-02-10", tarjetas=t), EPS, n2)
    uno = [i for i in n3["items"] if i["tipo"] == "datos" and i["fecha"] == "2027-02-10"]
    assert len(uno) == 1 and uno[0]["series"] == ["inflacion_12m"]
