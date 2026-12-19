"""Novedades del día (sesión 21b): lo que cambió desde la corrida anterior, para leer y marcar como visto.

Cada corrida del robot compara una "foto" de hoy con la de la corrida anterior y agrega SOLO cambios
(no un aviso repetido cada día, para no causar fatiga de alarmas):

  1. el índice cambió de estado (calma / vigilancia / alerta);
  2. un indicador cambió de semáforo;
  3. un indicador entró en la zona "a un paso" de cambiar de color;
  4. se publicó un informe semanal;
  5. llegaron datos nuevos que no cambian ningún semáforo (se agrupan en una sola novedad por día);
  6. se publicó, se revisó o se corrigió un episodio del catálogo.

Cada novedad tiene un id estable (el mismo en cada corrida), así el navegador recuerda cuál ya vio.
El archivo site/novedades.json guarda los últimos DIAS días y la foto de la última corrida.
La primera vez (sin archivo previo) se reconstruye la historia con las fichas de hechos de data/hechos/.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import date, timedelta

from engine.motor import es, fe
from pipeline.store import RAIZ

SALIDA = os.path.join(RAIZ, "site", "novedades.json")
HECHOS = os.path.join(RAIZ, "data", "hechos")
DIAS = 90
PRIORIDAD = {"estado": 1, "semaforo": 2, "cerca": 3, "informe": 4, "datos": 5, "episodio": 6}
COLOR = {"verde": "verde", "amarillo": "amarillo", "rojo": "rojo", "gris": "gris (sin dato reciente)"}
MIN_DIAS_DATO = 7  # un dato nuevo cuenta si llega más de una semana después del anterior (series mensuales o anuales)
MAX_EPISODIOS_SUELTOS = 3  # más que esto en un mismo día se agrupan en una sola novedad


def _huella(ep: dict) -> str:
    """Huella del contenido de un episodio: cambia si se corrige algo (para avisar "episodio corregido").

    Las preguntas de repaso (sesión 27) no cuentan: son material para estudiar, no un cambio de lo que se leyó."""
    limpio = {k: v for k, v in ep.items() if not k.startswith("_") and k != "repaso"}
    return hashlib.sha1(json.dumps(limpio, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:10]


def _dias(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def _num(v: float, unidad: str = "") -> str:
    txt = es(v, 0 if abs(v) >= 100 else (2 if abs(v) < 10 else 1))
    return f"{txt} {unidad}".strip() if unidad else txt


def foto(pul: dict | None = None, eps: list[dict] | None = None, hechos: dict | None = None) -> dict:
    """Lo que hace falta recordar de una corrida para compararla con la siguiente.

    Con un pulso se tiene todo; con una ficha de hechos (reconstrucción) solo estado, valores y fechas:
    las claves que faltan se tratan como "desconocido" y no generan novedades."""
    f: dict = {}
    if pul:
        f["fecha"] = pul["generado"]
        f["estado"] = pul["estado"]
        f["indice"] = pul["indice"]
        f["datos"] = {t["id"]: {"fecha": t.get("fecha"), "valor": t.get("valor")} for t in pul["tarjetas"]}
        f["semaforos"] = {t["id"]: t["semaforo"] for t in pul["tarjetas"]}
        # contexto (candidatos y criterio del economista): su cambio de color también es noticia
        f["semaforos"].update({c["id"]: c["semaforo"] for c in pul.get("contexto", [])})
        f["datos"].update({c["id"]: {"fecha": f"{c['anio']}-12-31", "valor": c.get("valor")} for c in pul.get("contexto", [])})
        f["cerca"] = sorted(c["id"] for c in pul.get("a_un_paso", []) if c.get("cerca"))
        if pul.get("informe"):
            f["informe"] = pul["informe"].get("fecha")
    elif hechos:
        f["fecha"] = hechos["fecha"]
        f["estado"] = hechos.get("estado")
        ind = next((h for h in hechos["hechos"] if h["id"] == "indice"), None)
        if ind:
            f["indice"] = ind["valor"]
        f["datos"] = {h["id"]: {"fecha": h.get("fecha"), "valor": h.get("valor")} for h in hechos["hechos"]
                      if h.get("fecha") and h["id"] != "indice"}
    if eps is not None:
        f["episodios"] = {e["id"]: {"huella": _huella(e), "estado": e.get("estado")} for e in eps}
    return f


def comparar(antes: dict, hoy: dict, tarjetas: dict, eps: dict, a_un_paso: dict, informe: dict | None) -> list[dict]:
    """Novedades entre dos fotos. tarjetas/eps/a_un_paso: por id, para títulos y textos."""
    d = hoy["fecha"]
    out = []

    def nov(id_, tipo, titulo, por_que, enlace, **extra):
        out.append(dict(id=id_, tipo=tipo, prioridad=PRIORIDAD[tipo], fecha=d, titulo=titulo,
                        por_que=por_que, enlace=enlace, **extra))

    # 1. estado del índice
    if antes.get("estado") and hoy.get("estado") and antes["estado"] != hoy["estado"]:
        nov(f"estado:{d}", "estado",
            f"El índice pasó de {antes['estado']} a {hoy['estado']} ({es(hoy.get('indice', 0), 0)} de 100)",
            "Cambió el estado del índice de riesgo: es lo más importante que puede pasar en el tablero.",
            "#/hoy", valor_texto=f"{es(hoy.get('indice', 0), 0)}/100")

    # 2. semáforos (solo si las dos fotos los conocen)
    cambiaron = set()
    sa, sh = antes.get("semaforos"), hoy.get("semaforos")
    if sa and sh:
        for i, c in sh.items():
            if i in sa and sa[i] != c and i in tarjetas:
                t = tarjetas[i]
                cambiaron.add(i)
                v = _num(t["valor"], t.get("unidad", "")) if t.get("valor") is not None else ""
                nov(f"semaforo:{i}:{d}", "semaforo",
                    f"{t['titulo']} pasó de {COLOR.get(sa[i], sa[i])} a {COLOR.get(c, c)}" + (f": {v}" if v else ""),
                    "Cambió de color un dato de contexto (no vota en el índice)." if t.get("contexto")
                    else "Cambió de color un indicador que vota en el índice.", "#/hoy", serie=i,
                    valor_texto=v, fuente=t.get("fuente", ""), dato_fecha=t.get("fecha"))

    # 3. entra en "a un paso" (el día de la transición, no todos los días que sigue ahí)
    if "cerca" in antes and "cerca" in hoy:
        for i in sorted(set(hoy["cerca"]) - set(antes["cerca"])):
            c = a_un_paso.get(i)
            if not c or i in cambiaron:
                continue
            unidad = c.get("unidad", "")
            nov(f"cerca:{i}:{d}", "cerca",
                f"{c['titulo']} quedó a un paso de pasar a {c['pasaria_a']}: {_num(c['valor'], unidad)} "
                f"(el límite es {_num(c['umbral'], unidad)})",
                f"Entró en la zona cercana a su límite. Si lo cruza, el índice iría a {es(c['indice_si_cambia'], 0)} "
                f"de 100 ({c['estado_si_cambia']}). No es una predicción.", "#/hoy", serie=i,
                valor_texto=_num(c["valor"], unidad))

    # 4. informe semanal nuevo
    if informe and informe.get("fecha") and informe.get("fecha") != antes.get("informe"):
        nov(f"informe:{informe['fecha']}", "informe", f"Informe de la semana ({fe(informe['fecha'])})",
            "Salió el informe semanal; todas sus cifras pasaron el verificador.", "#/hoy/informe")

    # 5. datos nuevos sin cambio de semáforo: una sola novedad por día
    da, dh = antes.get("datos") or {}, hoy.get("datos") or {}
    # Las series diarias o semanales (brecha, dólar oficial) no cuentan: un dato cada día no es noticia;
    # entran solo si cambian de color o quedan a un paso (puntos 2 y 3).
    nuevos = []
    for i, x in dh.items():
        fa, fh = (da.get(i) or {}).get("fecha"), x.get("fecha")
        if i in tarjetas and i not in cambiaron and fa and fh and fh != fa and _dias(fa, fh) > MIN_DIAS_DATO:
            t = tarjetas[i]
            nuevos.append((t["titulo"], f"{t['titulo']}: {_num(x['valor'], t.get('unidad', ''))} ({fe(fh)})", i))
    nuevos.sort()
    # "series": los indicadores del aviso, para que quien silenció todos ellos no lo vea (sesión 33)
    if len(nuevos) == 1:
        nov(f"datos:{d}", "datos", f"Dato nuevo: {nuevos[0][1]}; no cambia su semáforo",
            "Llegó una cifra más reciente de una fuente oficial.", "#/hoy", series=[nuevos[0][2]])
    elif nuevos:
        nombres = ", ".join(n.lower() if k else n for k, (n, _, _) in enumerate(nuevos[:3]))
        nov(f"datos:{d}", "datos",
            f"{len(nuevos)} datos nuevos ({nombres}{'…' if len(nuevos) > 3 else ''}); ninguno cambia el semáforo",
            "Llegaron cifras más recientes de las fuentes oficiales.", "#/hoy", detalle=[t for _, t, _ in nuevos],
            series=[i for _, _, i in nuevos])

    # 6. episodios publicados, revisados o corregidos
    ea, eh = antes.get("episodios"), hoy.get("episodios")
    if ea is not None and eh is not None:
        publicados = [i for i in eh if i not in ea]
        for i, x in eh.items():
            if i not in ea or i not in eps:
                continue
            e = eps[i]
            if ea[i].get("estado") != "revisado" and x.get("estado") == "revisado":
                nov(f"episodio:{i}:revisado", "episodio", f"Episodio revisado: {e['titulo']}",
                    "Una persona revisó este episodio: ya no es borrador.", f"#/episodio/{i}", episodio=i)
            elif ea[i].get("huella") != x.get("huella"):
                nov(f"episodio:{i}@{x['huella']}", "episodio", f"Episodio corregido: {e['titulo']}",
                    "Cambió el contenido de un episodio que quizá ya vio.", f"#/episodio/{i}", episodio=i)
        if len(publicados) > MAX_EPISODIOS_SUELTOS:
            nov(f"episodios:{d}", "episodio", f"{len(publicados)} episodios nuevos en el catálogo",
                "Se publicaron episodios de la historia económica de Bolivia.", "#/episodios",
                detalle=[eps[i]["titulo"] for i in publicados if i in eps])
        else:
            for i in publicados:
                if i in eps:
                    nov(f"episodio:{i}", "episodio", f"Episodio nuevo: {eps[i]['titulo']}",
                        "Se publicó un episodio de la historia económica de Bolivia.", f"#/episodio/{i}", episodio=i)
    return out


def _fichas_hechos(carpeta: str = HECHOS) -> list[dict]:
    out = []
    if os.path.isdir(carpeta):
        for n in sorted(os.listdir(carpeta)):
            if n[:4].isdigit() and n.endswith(".json"):
                try:
                    with open(os.path.join(carpeta, n), encoding="utf-8") as fh:
                        out.append(json.load(fh))
                except (OSError, ValueError):
                    pass
    return out


def actualizar(pul: dict, eps: list[dict], anterior: dict | None, hoy: date | None = None,
               fichas: list[dict] | None = None) -> dict:
    """Devuelve el nuevo novedades.json: las novedades anteriores (últimos DIAS días) más las de hoy."""
    hoy = hoy or date.fromisoformat(pul["generado"])
    tarjetas = {t["id"]: t for t in pul["tarjetas"]}
    for c in pul.get("contexto", []):
        tarjetas.setdefault(c["id"], dict(c, fecha=f"{c['anio']}-12-31", contexto=True))
    por_id = {e["id"]: e for e in eps}
    cerca = {c["id"]: c for c in pul.get("a_un_paso", [])}
    actual = foto(pul, eps)
    items = list((anterior or {}).get("items", []))
    antes = (anterior or {}).get("foto")
    if antes is None:
        # Primera vez: reconstruir con las fichas de hechos (estado y datos nuevos día por día)
        previas = [foto(hechos=h) for h in (fichas if fichas is not None else _fichas_hechos())
                   if h.get("fecha", "") < actual["fecha"]]
        for a, b in zip(previas, previas[1:]):
            items += comparar(a, b, tarjetas, por_id, {}, None)
        antes = previas[-1] if previas else {}
        # el catálogo de episodios que ya existe se presenta una sola vez, agrupado
        antes = dict(antes, episodios={})
    items += comparar(antes, actual, tarjetas, por_id, cerca, pul.get("informe"))
    # sin duplicados (el último gana) y solo los últimos DIAS días
    corte = (hoy - timedelta(days=DIAS)).isoformat()
    unicos = {}
    for it in items:
        if it["fecha"] >= corte:
            unicos[it["id"]] = it
    orden = sorted(unicos.values(), key=lambda it: (-int(it["fecha"].replace("-", "")), it["prioridad"], it["id"]))
    return {"_nota": "Novedades del robot: solo cambios. El navegador recuerda cuáles ya vio (nada se envía).",
            "generado": actual["fecha"], "dias": DIAS, "foto": actual, "items": orden}


def leer(ruta: str = SALIDA) -> dict | None:
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def guardar(nov: dict, ruta: str = SALIDA) -> None:
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(nov, fh, ensure_ascii=False, separators=(",", ":"))
