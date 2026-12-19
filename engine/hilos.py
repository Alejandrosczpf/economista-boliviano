"""Lo que arrastramos (sesión 22): hilos que cruzan la historia económica de Bolivia.

Cada hilo es un archivo data/hilos/<id>.json (el id es uno de los hilos con que se etiquetan los episodios,
engine/episodios.HILOS). La IA lo redacta como borrador; una persona lo revisa y cambia "estado" a "revisado".

Qué trae cada hilo:
- su historia: los episodios del catálogo etiquetados con ese hilo, en orden (se arma sola);
- gráficos de largo plazo (series de data/historico/ o del robot);
- cómo está hoy: indicadores y tarjetas de contexto del Pulso, con su valor y su color del día;
- qué lo empeoraría y qué lo mejoraría: condiciones, cada una enlazada a un indicador del Pulso cuando lo hay.

Reglas que el revisor hace cumplir:
- los textos NO llevan cifras, salvo años: las cifras salen de los gráficos y del Pulso, que se actualizan solos
  (así un hilo nunca queda con un número viejo);
- al menos dos fuentes con enlace; series e indicadores que existan.
Lo que dicen los textos tiene que poder comprobarse en los episodios del hilo o en sus gráficos.
"""
from __future__ import annotations

import json
import os
import re

from engine import episodios, largo_plazo
from engine.motor import PESOS

RAIZ = os.path.join(largo_plazo._BASE, "data", "hilos")
SALIDA = os.path.join(largo_plazo._BASE, "site", "hilos.json")
OBLIGATORIOS = ("id", "titulo", "en_1_minuto", "empeora", "mejora", "fuentes", "estado")
ESTADOS = ("borrador", "revisado")
MAX_TITULO, MAX_MINUTO, MAX_CONDICION = 90, 800, 160
# Tarjetas de contexto de Hoy (no votan): candidatos.py, criterio.py y fiscal.py
CONTEXTO = {"m2_reservas", "exportaciones_var", "ara", "brecha_fiscal", "credito_gobierno"}
INDICADORES = set(PESOS["fijo"]) | set(PESOS["flotante"])
_NUM = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)*")


def cifras_no_permitidas(texto: str) -> list[str]:
    """Números que no son años (1800-2100)."""
    return [m for m in _NUM.findall(texto or "") if not (re.fullmatch(r"\d{4}", m) and 1800 <= int(m) <= 2100)]


def _textos(h: dict) -> list[tuple[str, str]]:
    out = [("título", h.get("titulo", "")), ("en 1 minuto", h.get("en_1_minuto", ""))]
    for campo in ("empeora", "mejora"):
        out += [(campo, c.get("texto", "")) for c in h.get(campo) or [] if isinstance(c, dict)]
    return out


def validar(h: dict, recientes: dict | None = None) -> list[str]:
    e = [f"falta '{c}'" for c in OBLIGATORIOS if h.get(c) in (None, "", [])]
    if e:
        return e
    if h["id"] not in episodios.HILOS:
        e.append(f"hilo desconocido: {h['id']} (debe ser uno de engine/episodios.HILOS)")
    if h["estado"] not in ESTADOS:
        e.append(f"estado desconocido: {h['estado']}")
    if len(h["titulo"]) > MAX_TITULO:
        e.append(f"título de {len(h['titulo'])} caracteres (máximo {MAX_TITULO})")
    if len(h["en_1_minuto"]) > MAX_MINUTO:
        e.append(f"'en 1 minuto' de {len(h['en_1_minuto'])} caracteres (máximo {MAX_MINUTO})")
    for donde, texto in _textos(h):
        malas = cifras_no_permitidas(texto)
        if malas:
            e.append(f"{donde}: cifras que no son años ({', '.join(malas)}); las cifras van en gráficos e indicadores")
    for campo in ("empeora", "mejora"):
        conds = h[campo]
        if not isinstance(conds, list) or not 2 <= len(conds) <= 4:
            e.append(f"'{campo}' necesita de 2 a 4 condiciones")
            continue
        for i, c in enumerate(conds, 1):
            if not isinstance(c, dict) or not c.get("texto"):
                e.append(f"{campo} {i}: falta el texto")
                continue
            if len(c["texto"]) > MAX_CONDICION:
                e.append(f"{campo} {i}: {len(c['texto'])} caracteres (máximo {MAX_CONDICION})")
            if c.get("indicador") and c["indicador"] not in INDICADORES | CONTEXTO:
                e.append(f"{campo} {i}: indicador desconocido {c['indicador']}")
    e += [f"indicador de 'hoy' desconocido: {i}" for i in h.get("hoy", []) if i not in INDICADORES | CONTEXTO]
    for sid in h.get("series", []):
        existe = largo_plazo.leer_serie(sid) or (recientes is not None and largo_plazo.anual(recientes.get(sid)))
        if not existe:
            e.append(f"serie para el gráfico inexistente o sin datos anuales: {sid}")
    fuentes = [f for f in h["fuentes"] if isinstance(f, dict) and f.get("cita") and episodios._es_url(f.get("url"))]
    if len(fuentes) < 2:
        e.append("hacen falta al menos dos fuentes con cita y enlace")
    return e


def cargar(raiz: str = RAIZ) -> list[dict]:
    if not os.path.isdir(raiz):
        return []
    out = []
    for nombre in sorted(os.listdir(raiz)):
        if nombre.endswith(".json"):
            with open(os.path.join(raiz, nombre), encoding="utf-8") as fh:
                h = json.load(fh)
            h["_archivo"] = nombre
            out.append(h)
    orden = list(episodios.HILOS)
    return sorted(out, key=lambda h: orden.index(h["id"]) if h.get("id") in orden else len(orden))


def revisar(raiz: str = RAIZ, recientes: dict | None = None) -> dict[str, list[str]]:
    out = {}
    for h in cargar(raiz):
        err = validar(h, recientes)
        if h["_archivo"] != f"{h.get('id')}.json":
            err.append(f"el archivo debe llamarse {h.get('id')}.json")
        out[h.get("id") or h["_archivo"]] = err
    return out


def guardar(hilos: list[dict], eps: list[dict], ruta: str = SALIDA, recientes: dict | None = None,
            contratos: dict | None = None) -> None:
    """site/hilos.json: los hilos sanos, con los episodios de cada uno en orden y los datos de sus gráficos."""
    limpios = []
    for h in hilos:
        h = {k: v for k, v in h.items() if not k.startswith("_")}
        h["nombre"] = episodios.HILOS[h["id"]]
        h["episodios"] = [ep["id"] for ep in sorted(eps, key=lambda x: (x["anio_inicio"], x["id"]))
                          if h["id"] in ep.get("hilos", [])]
        limpios.append(h)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump({"_nota": "Lo que arrastramos. 'borrador' = redactado por IA, aún sin revisión humana.",
                   "hilos": limpios, "series": episodios.series_para(limpios, recientes, contratos)},
                  fh, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    import sys
    from pipeline import store
    res = revisar(recientes=store.por_serie(store.leer()))
    for k, v in res.items():
        print(("✅ " if not v else "❌ ") + k + ("" if not v else "\n   - " + "\n   - ".join(v)))
    sys.exit(1 if any(res.values()) else 0)
