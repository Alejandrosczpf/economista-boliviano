"""Nuestras fechas de crisis y el panel de países (sesión 28).

Reglas fijadas ANTES de calcular (19-dic-2026). Datos: data/panel/ (collectors/panel.py), 30 países fijados antes en
data/panel/paises.json.

1. Crisis cambiaria (Laeven y Valencia 2012 y 2018, IMF WP/18/206, sección de crisis cambiarias): depreciación del
   tipo de cambio de FIN de período frente al dólar de al menos 30 % en el año Y al menos 10 puntos más que la del
   año anterior. Si varios años seguidos cumplen, se fecha el primero de cada ventana de cinco años. Tipo de cambio:
   FMI, Exchange Rates (EOP_RT), el mismo que ellos (del WEO).
2. Crisis de inflación (Reinhart y Rogoff 2011, "From Financial Crash to Debt Crisis", AER): inflación anual de 20 %
   o más. Un episodio son los años seguidos sobre 20 %.
3. Presión cambiaria (para tipo fijo, donde la crisis se ve en la caída de reservas y no en el precio del dólar;
   Eichengreen, Rose y Wyplosz 1996; Kaminsky y Reinhart 1999, sin tasas de interés porque no hay series largas):
       EMP_t = Δln(tipo de cambio)_t − (σ_e / σ_r)·Δln(reservas sin oro)_t
   con medias y desvíos del propio país calculados SOLO con años anteriores (al menos 10), para no usar el futuro.
   Hay presión extrema si EMP_t supera la media en más de 2 desvíos (corte propio: Kaminsky y Reinhart usan 3 con datos
   mensuales; con datos anuales hay menos ruido). Un episodio empieza en un año marcado sin marca el año anterior.
4. Comparación con Laeven y Valencia (2018), 1970-2017, solo crisis cambiarias (la única que fechamos con la misma
   regla): coincide si nuestra fecha está a un año o menos de la suya. Decisión fijada antes: si recuperamos al menos
   80 % de sus fechas en el panel, la regla queda validada y publicamos nuestras fechas desde 2018 (donde ellos no
   llegan); si no, se investiga la diferencia antes de usarlas. Las crisis bancarias y de deuda NO las fechamos (piden
   juicio sobre quiebras y reestructuraciones): se muestran las de Laeven y Valencia, citadas.
   Lectura de la ventana, elegida DESPUÉS de comparar (19-dic-2026) y anotada aquí: el texto admite dos lecturas.
   "Literal" (solo dentro de una racha de años seguidos se toma el primero de cada ventana de 5) recupera 90 % de sus
   fechas, pero solo 63 % de las nuestras están en su lista: sobran fechas a 2-4 años de otra (Bolivia 1984 tras
   1982). "Una cada 5 años" (no se fecha una crisis nueva a menos de 5 años de la anterior) recupera 85 % y 81 % de
   las nuestras están en su lista. Se adopta la segunda porque reproduce mejor su método; las dos pasan el 80 %
   fijado antes y el informe publica ambas.
5. 2026 en Bolivia: el año no cerró. Con el tipo oficial del BCB más reciente frente al de fin de 2025 se calcula la
   depreciación del año hasta hoy y se rotula PROVISIONAL.
Nada de esto cambia el índice ni sus períodos de crisis (sesión 15): eso se decide en la revisión de junio de 2027.
"""
from __future__ import annotations

import json
import math
import os
import statistics

from pipeline.store import RAIZ

DIR = os.path.join(RAIZ, "data", "panel")
DEP_MIN, DEP_SALTO, VENTANA = 30.0, 10.0, 5
INFLACION_CRISIS = 20.0
EMP_DESVIOS, EMP_MIN_ANIOS = 2.0, 10
LV_DESDE, LV_HASTA, TOLERANCIA = 1970, 2017, 1
UMBRAL_VALIDA = 80.0


def _json(nombre: str) -> dict:
    with open(os.path.join(DIR, nombre), encoding="utf-8") as f:
        return json.load(f)


def paises() -> list[dict]:
    return _json("paises.json")["paises"]


def laeven_valencia() -> dict:
    return _json("laeven_valencia_2018.json")


# ------------------------------------------------------------------ 1. crisis cambiaria
def depreciaciones(tc: dict[int, float]) -> dict[int, float]:
    """% de depreciación de fin de año a fin de año (moneda local por dólar: sube = se deprecia)."""
    return {a: 100 * (tc[a] / tc[a - 1] - 1) for a in sorted(tc) if a - 1 in tc and tc[a - 1] > 0}


def anios_que_cumplen(tc: dict[int, float]) -> list[int]:
    dep = depreciaciones(tc)
    return [a for a in sorted(dep) if dep[a] >= DEP_MIN and a - 1 in dep and dep[a] - dep[a - 1] >= DEP_SALTO]


def crisis_cambiarias(tc: dict[int, float], lectura: str = "una_cada_5") -> list[int]:
    cumple = anios_que_cumplen(tc)
    if lectura == "una_cada_5":
        fechas = []
        for a in cumple:
            if not fechas or a - fechas[-1] >= VENTANA:
                fechas.append(a)
        return fechas
    fechas, inicio_racha, anterior = [], None, None
    for a in cumple:
        if anterior is None or a != anterior + 1:          # empieza una racha nueva
            inicio_racha = a
            fechas.append(a)
        elif (a - inicio_racha) % VENTANA == 0:              # misma racha: primer año de cada ventana de 5
            fechas.append(a)
        anterior = a
    return fechas


# ------------------------------------------------------------------ 2. inflación
def episodios_inflacion(inf: dict[int, float]) -> list[tuple[int, int, float]]:
    """(inicio, fin, máximo) de cada racha de años con inflación de 20 % o más."""
    out, act = [], None
    for a in sorted(inf):
        if inf[a] >= INFLACION_CRISIS:
            if act and a == act[1] + 1:
                act = (act[0], a, max(act[2], inf[a]))
            else:
                if act:
                    out.append(act)
                act = (a, a, inf[a])
        elif act:
            out.append(act)
            act = None
    if act:
        out.append(act)
    return out


# ------------------------------------------------------------------ 3. presión cambiaria
def presion(tc: dict[int, float], res: dict[int, float]) -> dict[int, dict]:
    """EMP por año con su umbral calculado solo con años anteriores."""
    de = {a: math.log(tc[a] / tc[a - 1]) for a in tc if a - 1 in tc and tc[a] > 0 and tc[a - 1] > 0}
    dr = {a: math.log(res[a] / res[a - 1]) for a in res if a - 1 in res and res[a] > 0 and res[a - 1] > 0}
    anios = sorted(set(de) & set(dr))
    out = {}
    for i, a in enumerate(anios):
        prev = anios[:i]
        if len(prev) < EMP_MIN_ANIOS:
            continue
        se, sr = statistics.pstdev([de[p] for p in prev]), statistics.pstdev([dr[p] for p in prev])
        if sr == 0:
            continue
        w = se / sr if se > 0 else 1.0
        hist = [de[p] - w * dr[p] for p in prev]
        mu, sd = statistics.fmean(hist), statistics.pstdev(hist)
        emp = de[a] - w * dr[a]
        out[a] = {"emp": emp, "umbral": mu + EMP_DESVIOS * sd, "marca": sd > 0 and emp > mu + EMP_DESVIOS * sd}
    return out


def inicios_presion(p: dict[int, dict]) -> list[int]:
    return [a for a in sorted(p) if p[a]["marca"] and not p.get(a - 1, {}).get("marca")]


# ------------------------------------------------------------------ todo junto
def fechar(panel: dict, iso: str) -> dict:
    tc = panel.get("tc_fin", {}).get(iso, {})
    inf = panel.get("inflacion", {}).get(iso, {})
    res = panel.get("reservas_sin_oro", {}).get(iso, {})
    p = presion(tc, res)
    return {"cambiaria": crisis_cambiarias(tc), "inflacion": episodios_inflacion(inf), "presion": inicios_presion(p),
            "inflacion_desde": min(inf) if inf else None, "presion_desde": min(p) if p else None,
            "presion_anios": [a for a in sorted(p) if p[a]["marca"]], "depreciacion": depreciaciones(tc),
            "desde": min(tc) if tc else None, "hasta": max(tc) if tc else None}


def comparar_lv(nuestras: list[int], suyas: list[int], desde: int = LV_DESDE, hasta: int = LV_HASTA,
                datos_desde: int | None = None) -> dict:
    """Coincidencias a ±1 año en 1970-2017 (desde que hay datos nuestros)."""
    d0 = max(desde, (datos_desde or desde) + 1)
    n = [a for a in nuestras if d0 <= a <= hasta]
    s = [a for a in suyas if d0 <= a <= hasta]
    rec = [a for a in s if any(abs(a - b) <= TOLERANCIA for b in n)]
    pre = [b for b in n if any(abs(a - b) <= TOLERANCIA for a in s)]
    return {"nuestras": n, "suyas": s, "recuperadas": rec, "confirmadas": pre,
            "faltan": [a for a in s if a not in rec], "sobran": [b for b in n if b not in pre]}


def panel_completo(panel: dict, lectura: str = "una_cada_5") -> dict:
    lv = laeven_valencia()["paises"]
    filas, tot_s, tot_rec, tot_n, tot_pre = [], 0, 0, 0, 0
    for p in paises():
        f = fechar(panel, p["iso3"])
        if lectura != "una_cada_5":
            f["cambiaria"] = crisis_cambiarias(panel.get("tc_fin", {}).get(p["iso3"], {}), lectura)
        c = comparar_lv(f["cambiaria"], lv.get(p["iso3"], {}).get("cambiaria", []), datos_desde=f["desde"])
        tot_s, tot_rec = tot_s + len(c["suyas"]), tot_rec + len(c["recuperadas"])
        tot_n, tot_pre = tot_n + len(c["nuestras"]), tot_pre + len(c["confirmadas"])
        filas.append({**p, "fechas": f, "lv": lv.get(p["iso3"], {}), "comparacion": c})
    recall = 100 * tot_rec / tot_s if tot_s else None
    return {"filas": filas, "suyas": tot_s, "recuperadas": tot_rec, "nuestras": tot_n, "confirmadas": tot_pre,
            "recuperacion": recall, "precision": 100 * tot_pre / tot_n if tot_n else None,
            "validada": recall is not None and recall >= UMBRAL_VALIDA}


def provisional_2026(series: dict, panel: dict, anio: int = 2026) -> dict | None:
    """Depreciación del año en curso con el tipo oficial del BCB (serie tco) frente al cierre del año anterior."""
    tco = series.get("tco") or []
    cierre = [o for o in tco if o.fecha <= f"{anio - 1}-12-31"]
    ahora = [o for o in tco if o.fecha.startswith(str(anio))]
    tc_fmi = panel.get("tc_fin", {}).get("BOL", {})
    if not ahora or anio in tc_fmi:
        return None                                   # sin dato del año, o el FMI ya publicó el cierre
    if cierre:
        desde, tc0 = cierre[-1].fecha, cierre[-1].valor
    elif anio - 1 in tc_fmi:                          # el BCB empezó a publicarse después: cierre del FMI
        desde, tc0 = f"{anio - 1}-12-31 (FMI)", tc_fmi[anio - 1]
    else:
        return None
    h = ahora[-1]
    dep = 100 * (h.valor / tc0 - 1)
    prev = depreciaciones(tc_fmi).get(anio - 1)
    return {"anio": anio, "desde": desde, "tc_desde": tc0, "hasta": h.fecha, "tc_hasta": h.valor,
            "depreciacion": dep, "dep_anterior": prev,
            "cumple": dep >= DEP_MIN and prev is not None and dep - prev >= DEP_SALTO}


# ------------------------------------------------------------------ salidas
def _n(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _anios(xs) -> str:
    xs = [str(x) for x in xs]
    return ", ".join(xs[:-1]) + " y " + xs[-1] if len(xs) > 1 else (xs[0] if xs else "ninguna")


def _ep(e: tuple) -> str:
    return f"{e[0]}" if e[0] == e[1] else f"{e[0]}-{e[1]}"


def bolivia(panel: dict, series: dict | None = None) -> dict:
    """Fechas de Bolivia para la línea de tiempo y la metodología."""
    f = fechar(panel, "BOL")
    lv = laeven_valencia()["paises"]["BOL"]
    return {"cambiaria": f["cambiaria"], "inflacion": [list(e[:2]) for e in f["inflacion"]], "presion": f["presion_anios"],
            "lv_banca": lv["banca"], "lv_deuda": sorted(set(lv["deuda"] + lv["reestructura"])),
            "lv_cambiaria": lv["cambiaria"], "provisional": provisional_2026(series or {}, panel)}


def informe(panel: dict, series: dict | None = None) -> str:
    pc, lit = panel_completo(panel), panel_completo(panel, "literal")
    b = next(f for f in pc["filas"] if f["iso3"] == "BOL")
    prov = provisional_2026(series or {}, panel)
    L = ["# Nuestras fechas de crisis y el panel de países", "",
         "Generado por `engine/crisis.py`. Reglas fijadas antes de calcular (ver el código); 30 países fijados antes en "
         "`data/panel/paises.json`. Datos: FMI (tipo de cambio de fin de año) y Banco Mundial (inflación, reservas sin oro).",
         "", "## ¿Reproducimos a Laeven y Valencia (2018)?", "",
         f"Crisis cambiarias de 1970 a 2017 (a un año o menos): recuperamos {pc['recuperadas']} de sus {pc['suyas']} fechas "
         f"({_n(pc['recuperacion'] or 0)} %); de nuestras {pc['nuestras']} fechas, {pc['confirmadas']} están en su lista "
         f"({_n(pc['precision'] or 0)} %). Con la lectura literal de la ventana: recuperamos {lit['recuperadas']} de "
         f"{lit['suyas']} ({_n(lit['recuperacion'] or 0)} %) y {lit['confirmadas']} de {lit['nuestras']} están en su lista "
         f"({_n(lit['precision'] or 0)} %). Decisión fijada antes (80 % o más): "
         + ("**la regla queda validada** y publicamos fechas desde 2018." if pc["validada"]
            else "**no alcanza**: hay que investigar la diferencia antes de usar las fechas."), "",
         "| País | Laeven y Valencia | Nuestras (1970-2017) | Faltan | Sobran | Nuestras desde 2018 |",
         "|---|---|---|---|---|---|"]
    for f in pc["filas"]:
        c = f["comparacion"]
        nuevas = [a for a in f["fechas"]["cambiaria"] if a > LV_HASTA]
        L.append(f"| {f['nombre']} | {', '.join(map(str, c['suyas'])) or '—'} | {', '.join(map(str, c['nuestras'])) or '—'} | "
                 f"{', '.join(map(str, c['faltan'])) or '—'} | {', '.join(map(str, c['sobran'])) or '—'} | "
                 f"{', '.join(map(str, nuevas)) or '—'} |")
    L += ["", "## Bolivia", "",
          f"- Crisis cambiarias (nuestra regla): {_anios(b['fechas']['cambiaria'])}.",
          f"- Inflación de 20 % o más: {_anios([_ep(e) for e in b['fechas']['inflacion']])}.",
          f"- Presión cambiaria extrema (reservas que caen con el tipo fijo): {_anios(b['fechas']['presion_anios'])}.",
          f"- Laeven y Valencia (citadas): bancarias {_anios(b['lv']['banca'])}; impago de deuda {_anios(b['lv']['deuda'])}; "
          f"reestructuración {_anios(b['lv']['reestructura'])}."]
    if prov:
        L.append(f"- {prov['anio']}, PROVISIONAL: el tipo oficial pasó de {_n(prov['tc_desde'], 2)} ({prov['desde']}) a "
                 f"{_n(prov['tc_hasta'], 2)} ({prov['hasta']}), {_n(prov['depreciacion'])} % en el año: "
                 + ("cumple la regla de crisis cambiaria si el año cierra así." if prov["cumple"] else "no cumple la regla."))
    L += ["", "## Panel: inflación de 20 % o más y presión cambiaria extrema", "",
          "| País | Episodios de inflación ≥ 20 % | Presión cambiaria extrema (inicios) |", "|---|---|---|"]
    for f in pc["filas"]:
        L.append(f"| {f['nombre']} | {', '.join(_ep(e) for e in f['fechas']['inflacion']) or '—'} | "
                 f"{', '.join(map(str, f['fechas']['presion'])) or '—'} |")
    L.append("")
    return "\n".join(L)


def html(panel: dict, series: dict | None = None, enlace_informe: str = "") -> str:
    from html import escape as E
    pc = panel_completo(panel)
    b = next(f for f in pc["filas"] if f["iso3"] == "BOL")
    prov = provisional_2026(series or {}, panel)
    nuevas = [(f["nombre"], [a for a in f["fechas"]["cambiaria"] if a > LV_HASTA]) for f in pc["filas"]]
    nuevas = [(n, a) for n, a in nuevas if a]
    return f"""
<h2 id="crisis">Nuestras fechas de crisis</h2>
<p>Para saber si un indicador "avisa", primero hay que fechar las crisis con una regla fija, la misma para todos los
países. Usamos la de Laeven y Valencia (FMI, 2018) para las crisis cambiarias: el dólar sube 30 % o más en el año
<b>y</b> 10 puntos más que el año anterior. Para la inflación, la de Reinhart y Rogoff: 20 % o más al año. Y como con
tipo de cambio fijo la crisis no se ve en el precio del dólar sino en las reservas, medimos también la <b>presión
cambiaria</b>: cuánto subió el dólar más cuánto cayeron las reservas, comparado con la historia previa del país.</p>
<p><b>¿La regla funciona?</b> En 30 países parecidos a Bolivia (lista fijada antes), de 1970 a 2017 recuperamos
{pc['recuperadas']} de las {pc['suyas']} crisis cambiarias de Laeven y Valencia ({_n(pc['recuperacion'] or 0, 0)} %), y
{pc['confirmadas']} de nuestras {pc['nuestras']} fechas están en su lista ({_n(pc['precision'] or 0, 0)} %).
{'Pasa el 80 % fijado antes: publicamos nuestras fechas desde 2018, donde ellos no llegan.' if pc['validada'] else 'No llega al 80 % fijado antes: las fechas nuevas quedan en revisión.'}</p>
<p><b>Bolivia</b>: crisis cambiarias en {_anios(b['fechas']['cambiaria'])} (tipo de cambio desde {b['fechas']['desde']});
inflación de 20 % o más en {_anios([_ep(e) for e in b['fechas']['inflacion']])} (datos desde {b['fechas']['inflacion_desde']}:
la inflación de los años 50 no está en la serie); presión cambiaria extrema en {_anios(b['fechas']['presion_anios'])}
(medible desde {b['fechas']['presion_desde']}).
Laeven y Valencia fechan además crisis bancarias en {_anios(b['lv']['banca'])}, el impago de la deuda en
{_anios(b['lv']['deuda'])} y su reestructuración en {_anios(b['lv']['reestructura'])}.{'' if not prov else
f" En {prov['anio']} (provisional, el año no cerró) el dólar oficial pasó de {_n(prov['tc_desde'], 2)} a {_n(prov['tc_hasta'], 2)} bolivianos, {_n(prov['depreciacion'], 0)} % más: " + ('cumple la regla de crisis cambiaria.' if prov['cumple'] else 'no cumple la regla.')}</p>
{'<p><b>Desde 2018</b> (fechas nuevas, con nuestra regla): ' + E('; '.join(f'{n} {_anios(a)}' for n, a in nuevas)) + '.</p>' if nuevas else ''}
<p class="sub">Estas fechas no cambian el índice ni los períodos de crisis con que se lo prueba: eso se revisa en junio de
2027. Las crisis bancarias y de deuda no las fechamos nosotros (piden juicio sobre quiebras y reestructuraciones).</p>
{f'<p class="sub"><a href="{E(enlace_informe)}">Tabla completa por país</a>.</p>' if enlace_informe else ''}
"""
