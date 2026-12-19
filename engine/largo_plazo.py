"""Series de largo plazo de Bolivia (1900 -> hoy), cada una con su procedencia.

Dónde viven:
- data/historico/fuentes.json: una ficha por serie (fuente, cita, licencia, URL de descarga, fecha de descarga,
  unidad, contrato min/max, notas). Sin ficha completa la serie no se usa.
- data/historico/<id>.csv: columnas anio,valor,nota. Un año sin dato no está (no se interpola nunca).

Empalme con las series recientes (Banco Mundial desde 1960, FMI WEO desde 1980, BCB/INE):
- modo "tasa" (inflación, crecimiento, % del PIB): donde hay dato reciente manda el reciente; antes, el largo.
- modo "nivel" (PIB por habitante, exportaciones en USD): el largo se reescala para que coincida con el reciente
  en el primer año en que ambos existen; luego manda el reciente. Así la forma histórica se conserva y no hay salto.
Cada año devuelto dice de dónde salió, para que la página pueda citarlo.
"""
from __future__ import annotations

import csv
import json
import os
from statistics import median

from engine import biblioteca

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ = os.path.join(_BASE, "data", "historico")
SALIDA = os.path.join(_BASE, "site", "historico.json")
FICHAS = os.path.join(RAIZ, "fuentes.json")

CAMPOS_FICHA = ("id", "nombre", "unidad", "fuente", "cita", "licencia", "licencia_url", "url_descarga",
                "descargado", "min", "max")

# Redenominaciones:
# - D.S. 06161 del 13-jul-1962 (art. 12: vigente el 1-ene-1963): 1 peso boliviano ($b) = 1.000 bolivianos antiguos.
# - Ley 901 del 28-nov-1986 (art. 1: vigente el 1-ene-1987; www.bcb.gob.bo/webdocs/normativa/leyes/1986/LEY901.pdf):
#   1 boliviano (Bs) = 1.000.000 de pesos bolivianos.
# 1 peso boliviano = 1.000 bolivianos antiguos; 1 boliviano = 1.000.000 de pesos bolivianos.
REDENOMINACIONES = ((1963, 1_000), (1987, 1_000_000))


def factor_a_bolivianos_actuales(anio: int) -> float:
    """Cuántos bolivianos de hoy vale una unidad de la moneda que circulaba en `anio`."""
    f = 1.0
    for desde, divisor in REDENOMINACIONES:
        if anio < desde:
            f /= divisor
    return f


def leer_fichas(ruta: str = FICHAS) -> dict:
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as fh:
        return {s["id"]: s for s in json.load(fh).get("series", [])}


def leer_serie(id_: str, raiz: str = RAIZ) -> dict[int, float]:
    ruta = os.path.join(raiz, f"{id_}.csv")
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8", newline="") as fh:
        return {int(r["anio"]): float(r["valor"]) for r in csv.DictReader(fh) if r["valor"].strip()}


def validar(ficha: dict, datos: dict[int, float]) -> list[str]:
    """Errores de la serie frente a su ficha (lista vacía si está sana)."""
    errores = [f"falta '{c}' en la ficha" for c in CAMPOS_FICHA if ficha.get(c) in (None, "")]
    if not datos:
        errores.append("sin datos")
    for anio, v in sorted(datos.items()):
        if not 1800 <= anio <= 2100:
            errores.append(f"año fuera de rango: {anio}")
        lo, hi = ficha.get("min"), ficha.get("max")
        if lo is not None and v < lo or hi is not None and v > hi:
            errores.append(f"{anio}: {v} fuera de [{lo}, {hi}]")
    return errores


def cargar(raiz: str = RAIZ) -> dict:
    """{id: {"ficha": ..., "datos": {anio: valor}, "errores": [...]}} de todas las series con ficha."""
    out = {}
    for id_, ficha in leer_fichas(os.path.join(raiz, "fuentes.json")).items():
        datos = leer_serie(id_, raiz)
        out[id_] = {"ficha": ficha, "datos": datos, "errores": validar(ficha, datos)}
    return out


def empalmar(largo: dict[int, float], reciente: dict[int, float], modo: str = "tasa",
             nombre_largo: str = "largo", nombre_reciente: str = "reciente") -> list[tuple[int, float, str]]:
    """Une dos series anuales. Devuelve [(anio, valor, origen)] ordenado."""
    if modo not in ("tasa", "nivel"):
        raise ValueError(f"modo desconocido: {modo}")
    comunes = sorted(set(largo) & set(reciente))
    escala, origen_largo = 1.0, nombre_largo
    if modo == "nivel" and comunes:
        a = comunes[0]
        if largo[a]:
            escala = reciente[a] / largo[a]
            origen_largo = f"{nombre_largo} (reescalado a {nombre_reciente} en {a})"
    out = {a: (v * escala, origen_largo) for a, v in largo.items()}
    out.update({a: (v, nombre_reciente) for a, v in reciente.items()})
    return [(a, v, o) for a, (v, o) in sorted(out.items())]


def comparar(largo: dict[int, float], reciente: dict[int, float], en_puntos: bool = False,
             tolerancia: float | None = None) -> dict | None:
    """Cuánto coinciden dos fuentes en los años que comparten. None si no se solapan.
    Tasas (inflación, % del PIB): diferencia en puntos, tolerancia 2. Niveles: en % del valor reciente, tolerancia 5."""
    comunes = sorted(set(largo) & set(reciente))
    if not comunes:
        return None
    tol = tolerancia if tolerancia is not None else (2.0 if en_puntos else 5.0)
    difs, discrepan = [], []
    for a in comunes:
        d = abs(largo[a] - reciente[a])
        if not en_puntos:
            d = d / abs(reciente[a]) * 100 if abs(reciente[a]) > 1e-12 else (0.0 if d == 0 else float("inf"))
        difs.append(d)
        if d > tol:
            discrepan.append(a)
    return {"desde": comunes[0], "hasta": comunes[-1], "anios": len(comunes), "unidad": "puntos" if en_puntos else "%",
            "dif_mediana": round(median(difs), 2), "discrepan": discrepan}


def anual(obs: list) -> dict[int, float]:
    """Observaciones anuales del almacén (fecha AAAA-12-31) -> {anio: valor}."""
    return {int(o.fecha[:4]): o.valor for o in obs or [] if o.fecha.endswith("-12-31")}


def exportar(recientes: dict, raiz: str = RAIZ) -> dict:
    """Lo que la página necesita: cada serie larga con su ficha, empalmada con la reciente si la ficha lo pide."""
    out = {}
    for id_, s in cargar(raiz).items():
        if s["errores"]:
            continue
        f, emp = s["ficha"], s["ficha"].get("empalme") or {}
        con, modo = emp.get("con"), emp.get("modo", "tasa")
        rec = anual(recientes.get(con)) if con else {}
        if rec:
            puntos = empalmar(s["datos"], rec, modo, f["fuente"], f"Banco Mundial ({con})")
        else:
            puntos = [(a, v, f["fuente"]) for a, v in sorted(s["datos"].items())]
        out[id_] = {"nombre": f["nombre"], "unidad": f["unidad"], "cita": f["cita"], "fuente": f["fuente"],
                    "descargado": f["descargado"], "desde": min(s["datos"]), "hasta": max(s["datos"]),
                    "anios": len(s["datos"]),
                    "licencia": f["licencia"].split(":")[0], "licencia_url": f["licencia_url"],
                    "nota": f.get("nota", ""), "con": con, "origen": biblioteca.origen(f["fuente"]),
                    "coincidencia": comparar(s["datos"], rec, en_puntos=(modo == "tasa" and "%" in f["unidad"]))
                    if rec else None,
                    "puntos": [[a, float(f"{v:.6g}"), o] for a, v, o in puntos]}
    return out


def guardar(datos: dict, ruta: str = SALIDA, crisis: dict | None = None) -> None:
    """site/historico.json: lo que lee la línea de tiempo (sesión 20). crisis: fechas de engine/crisis.py (sesión 28)."""
    salida = {"_nota": "Series de largo plazo de Bolivia, empalmadas. Fuente y licencia en cada serie.", "series": datos}
    if crisis:
        salida["crisis"] = crisis
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=False, separators=(",", ":"))
