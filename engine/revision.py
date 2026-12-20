"""Sesión 16, PREINSCRITA el 20-dic-2026: revisión de los umbrales del régimen flotante.

El plan pide revisar, con 12 meses de flotación, si los umbrales de depreciación, brecha y reservas siguen siendo
razonables, y decidir la propuesta pendiente de la sesión 15 "con los datos nuevos de dic-2026 a jun-2027, que no se
usaron para diseñar la propuesta". Esos datos todavía no existen. Por eso las reglas quedan fijadas AQUÍ, antes de
verlos, y el robot hace la revisión solo cuando se cumple el plazo. Hasta entonces el informe dice cuánto falta.

Reglas (no se cambian después de ver la ventana; si alguna se corrige, se anota aquí y se publican las dos):

1. Ventana de evaluación: del 21-dic-2026 al 30-jun-2027 (datos nuevos). La revisión corre desde el 31-jul-2027,
   cuando ya se publicaron las reservas y la inflación de junio. Se usa la memoria del índice (data/indice.csv): lo
   que el sistema dijo cada día, y los valores de cada indicador con los datos ya publicados ese día.
2. Se revisan los tres umbrales que dependen del régimen: depreciación a 30 días, brecha cambiaria y variación de las
   reservas a 12 meses.
3. Cobertura: un indicador que votó menos del 80 % de los días de la ventana no tiene evidencia suficiente. Su
   umbral no se toca.
4. ¿Discrimina? Un umbral que dejó al indicador 95 % o más de los días en un mismo color no distingue tiempos
   buenos de malos. Solo entonces se calcula un umbral candidato.
5. Candidato, al estilo de Kaminsky, Lizondo y Reinhart (1998): umbrales en percentiles de la propia ventana, de
   modo que la señal se encienda en una minoría de días. Para "más es peor": amarillo en el percentil 80 y rojo en
   el 90. Para "menos es peor": amarillo en el 20 y rojo en el 10. El candidato se propone solo si deja entre 5 % y
   25 % de los días en rojo.
6. Un cambio aceptado vale solo para el régimen flotante (los umbrales del régimen fijo y la prueba desde 1980 no
   cambian) y se aplica a mano, con commit propio y la prueba histórica en verde. El robot propone; no cambia nada.
7. Propuesta de la sesión 15 (M2/reservas y exportaciones con peso según su calidad): la calidad de una señal se
   mide contra episodios de tensión. Si en la ventana no hubo ninguno (índice en "alerta" 30 días seguidos o más),
   no se puede medir y la propuesta se posterga otro año. Si lo hubo, el informe lo marca para decidir con él.
"""
from __future__ import annotations

import os
from datetime import date, timedelta

from engine.memoria import conocido_en
from engine.motor import UMBRALES, indicadores_actuales

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFORME = os.path.join(_BASE, "reports", "revision_umbrales.md")

REGISTRADO = date(2026, 12, 20)
INICIO_VENTANA = date(2026, 12, 21)
FIN_VENTANA = date(2027, 6, 30)
LISTA_DESDE = date(2027, 7, 31)
REVISADOS = ("depreciacion_30d", "brecha", "rin_var_12m")
MIN_COBERTURA = 0.80
MAX_UN_COLOR = 0.95
PERCENTILES = {True: (80, 90), False: (20, 10)}   # mayor=True: (amarillo, rojo)
ROJO_ACEPTABLE = (0.05, 0.25)
TENSION_DIAS = 30
NOMBRES = {"depreciacion_30d": "Depreciación a 30 días", "brecha": "Brecha cambiaria",
           "rin_var_12m": "Reservas: variación a 12 meses"}


def percentil(xs: list[float], p: float) -> float:
    """Percentil con interpolación lineal (el mismo método que numpy por omisión)."""
    s = sorted(xs)
    if not s:
        raise ValueError("sin datos")
    k = (len(s) - 1) * p / 100
    i = int(k)
    return s[i] if i + 1 >= len(s) else s[i] + (s[i + 1] - s[i]) * (k - i)


def color(valor: float, amarillo: float, rojo: float, mayor: bool) -> str:
    if mayor:
        return "rojo" if valor >= rojo else "amarillo" if valor >= amarillo else "verde"
    return "rojo" if valor <= rojo else "amarillo" if valor <= amarillo else "verde"


def revisar_indicador(ind: str, valores: list[float | None]) -> dict:
    """Aplica las reglas 3 a 5 a los valores diarios de un indicador en la ventana (None = no votó)."""
    u = UMBRALES[ind]
    dias = len(valores)
    vs = [v for v in valores if v is not None]
    out = {"indicador": ind, "dias": dias, "votos": len(vs), "cobertura": len(vs) / dias if dias else 0.0,
           "umbral": {"amarillo": u["amarillo"], "rojo": u["rojo"]}}
    if not dias or out["cobertura"] < MIN_COBERTURA:
        out["veredicto"] = "sin evidencia"
        return out
    colores = [color(v, u["amarillo"], u["rojo"], u["mayor"]) for v in vs]
    reparto = {c: colores.count(c) / len(vs) for c in ("verde", "amarillo", "rojo")}
    out["reparto"] = reparto
    if max(reparto.values()) < MAX_UN_COLOR:
        out["veredicto"] = "discrimina"
        return out
    pa, pr = PERCENTILES[u["mayor"]]
    cand = {"amarillo": round(percentil(vs, pa), 2), "rojo": round(percentil(vs, pr), 2)}
    rojos = sum(color(v, cand["amarillo"], cand["rojo"], u["mayor"]) == "rojo" for v in vs) / len(vs)
    out["candidato"], out["rojo_candidato"] = cand, rojos
    out["veredicto"] = ("proponer cambio" if ROJO_ACEPTABLE[0] <= rojos <= ROJO_ACEPTABLE[1]
                        else "no discrimina, sin candidato válido")
    return out


def racha_alerta(filas: list[dict]) -> int:
    """La racha más larga de días seguidos en 'alerta' dentro de la ventana."""
    mejor = actual = 0
    for f in sorted(filas, key=lambda f: f["fecha"]):
        actual = actual + 1 if f.get("estado") == "alerta" else 0
        mejor = max(mejor, actual)
    return mejor


def en_ventana(filas: list[dict]) -> list[dict]:
    return [f for f in filas if INICIO_VENTANA.isoformat() <= f["fecha"] <= FIN_VENTANA.isoformat()]


def valores_diarios(series: dict, contratos: dict) -> dict[str, list[float | None]]:
    """Valor de cada indicador revisado, día por día, con los datos ya publicados ese día (sin mirar al futuro)."""
    out = {i: [] for i in REVISADOS}
    d = INICIO_VENTANA
    while d <= FIN_VENTANA:
        v, _ = indicadores_actuales(conocido_en(series, contratos, d), contratos, d)
        for i in REVISADOS:
            out[i].append(v.get(i))
        d += timedelta(days=1)
    return out


def calcular(series: dict, contratos: dict, filas: list[dict], hoy: date) -> dict:
    if hoy < LISTA_DESDE:
        return {"lista": False, "faltan_dias": (LISTA_DESDE - hoy).days}
    vals = valores_diarios(series, contratos)
    racha = racha_alerta(en_ventana(filas))
    return {"lista": True, "indicadores": [revisar_indicador(i, vals[i]) for i in REVISADOS],
            "racha_alerta": racha,
            "sesion15": "decidir con el episodio de tensión" if racha >= TENSION_DIAS else "postergada"}


def _pct(x: float) -> str:
    return f"{x * 100:.0f} %".replace(".", ",")


def _num(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def informe(r: dict) -> str:
    cab = ["# Revisión de umbrales del régimen flotante (sesión 16)", "",
           f"Reglas preinscritas el {REGISTRADO:%d-%m-%Y}, antes de ver los datos: ver el docstring de "
           "`engine/revision.py`. Ventana de evaluación: 21-dic-2026 a 30-jun-2027.", ""]
    if not r["lista"]:
        return "\n".join(cab + [f"**Todavía no.** La revisión corre sola desde el 31-jul-2027 (faltan {r['faltan_dias']} "
                                "días): necesita los datos de junio de 2027 ya publicados. Hasta entonces, ningún umbral "
                                "cambia.", ""])
    filas = ["| Indicador | Umbral (amarillo / rojo) | Votó | Verde / amarillo / rojo | Veredicto | Candidato |",
             "|---|---|---|---|---|---|"]
    for x in r["indicadores"]:
        rep = x.get("reparto")
        cand = x.get("candidato")
        filas.append(f"| {NOMBRES[x['indicador']]} | {_num(x['umbral']['amarillo'])} / {_num(x['umbral']['rojo'])} | "
                     f"{_pct(x['cobertura'])} | "
                     f"{' / '.join(_pct(rep[c]) for c in ('verde', 'amarillo', 'rojo')) if rep else '—'} | {x['veredicto']} | "
                     f"{f'{_num(cand['amarillo'])} / {_num(cand['rojo'])} ({_pct(x['rojo_candidato'])} en rojo)' if cand else '—'} |")
    pie = ["", f"Racha más larga en alerta dentro de la ventana: {r['racha_alerta']} días. Propuesta de la sesión 15: "
               f"**{r['sesion15']}**.", "",
           "Un candidato no se aplica solo: se cambia a mano, solo para el régimen flotante, con la prueba histórica en "
           "verde (regla 6).", ""]
    return "\n".join(cab + filas + pie)


def guardar(series: dict, contratos: dict, filas: list[dict], hoy: date, ruta: str = INFORME) -> dict:
    r = calcular(series, contratos, filas, hoy)
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write(informe(r))
    return r


DIAS_AVISO = 30


def aviso(r: dict, hoy: date):
    """Cuando la revisión está lista, un aviso (issue) para que una persona decida, durante 30 días (después el
    issue se cierra solo; el informe queda). None antes del plazo."""
    if not r.get("lista") or (hoy - LISTA_DESDE).days > DIAS_AVISO:
        return None
    from pipeline.avisos import Aviso
    propuestas = [NOMBRES[x["indicador"]] for x in r["indicadores"] if x["veredicto"] == "proponer cambio"]
    return Aviso("revision:2027", "revision", "Revisión de umbrales lista (sesión 16)",
                 "La revisión preinscrita de los umbrales del régimen flotante ya corrió con los datos de "
                 "dic-2026 a jun-2027. Ver `reports/revision_umbrales.md`.\n\n"
                 + (f"Propone cambiar: {', '.join(propuestas)}." if propuestas else "No propone cambios.")
                 + f" Propuesta de la sesión 15: {r['sesion15']}.")
