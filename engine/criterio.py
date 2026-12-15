"""Criterio del economista (sesión 26): ¿alcanzan las reservas?

Reglas fijadas ANTES de ver los resultados (14-dic-2026):

1. Métrica ARA del FMI para emergentes (IMF 2016, "Guidance Note on the Assessment of Reserve Adequacy", Anexo I
   y párrafo 19, https://www.imf.org/external/np/pp/eng/2016/060316.pdf):
       ARA = a·deuda de corto plazo + b·otros pasivos + c·M2 + d·exportaciones
   Pesos con tipo de cambio fijo: 30 / 20 / 10 / 10 %. Con tipo flotante: 30 / 15 / 5 / 5 %.
   "Reserves in the range of 100-150 percent of the composite metric are considered broadly adequate".
   - "Otros pasivos" (cartera y otra inversión de la posición de inversión internacional) NO está en una fuente
     abierta que el robot lea: la métrica se rotula PARCIAL. Faltar un componente solo achica la métrica, así que
     la cobertura parcial es un TECHO: la verdadera es menor o igual.
   - Colores: verde desde 100 % (FMI); amarillo bajo 100 %; rojo bajo 50 % (corte propio, se prueba con la historia).
2. Meses de importaciones = reservas / (importaciones anuales / 12). Referente clásico: 3 meses (misma guía).
   Amarillo bajo 3; rojo bajo 1,5 (corte propio).
3. Deuda de corto plazo / reservas (regla de Greenspan-Guidotti: reservas que cubren el 100 % de la deuda de corto
   plazo, misma guía). Rojo desde 100 %; amarillo desde 50 % (corte propio).

Reservas: brutas del BCB a diciembre desde 2002 (Excel oficial); antes, reservas totales del Banco Mundial.
Control cruzado: donde están las dos, una diferencia de más de 5 % se informa con su causa probable.
Ninguna de las tres reglas vota en el índice: se muestran como contexto con su prueba histórica (sesión 15);
cualquier cambio del índice se decide en la revisión de junio de 2027 (sesión 16).
"""
from __future__ import annotations

from engine.candidatos import CRISIS, NEUTROS
from engine.historia import _a_dic

PESOS_ARA = {"fijo": {"deuda_cp": 0.30, "otros_pasivos": 0.20, "m2": 0.10, "exportaciones": 0.10},
             "flotante": {"deuda_cp": 0.30, "otros_pasivos": 0.15, "m2": 0.05, "exportaciones": 0.05}}
FUENTE_ARA = "https://www.imf.org/external/np/pp/eng/2016/060316.pdf"
DESDE_BCB = 2002
TOLERANCIA_CRUCE = 5.0

REGLAS = {
    "ara": {"titulo": "Reservas frente a la métrica del FMI (ARA, parcial)", "unidad": "% de la métrica",
            "amarillo": 100, "rojo": 50, "mayor": False,
            "por_que": "El FMI considera adecuadas las reservas entre 100 y 150 % de su métrica, que suma lo que podría "
                       "salir del país en una crisis: deuda de corto plazo, parte del dinero (M2) y parte de las exportaciones."},
    "meses_importacion": {"titulo": "Reservas en meses de importaciones", "unidad": "meses",
                          "amarillo": 3, "rojo": 1.5, "mayor": False,
                          "por_que": "Cuántos meses de compras al exterior se podrían pagar solo con las reservas. El referente clásico es 3."},
    "deuda_cp_reservas": {"titulo": "Deuda de corto plazo sobre reservas", "unidad": "%",
                          "amarillo": 50, "rojo": 100, "mayor": True,
                          "por_que": "Regla de Greenspan-Guidotti: las reservas deberían cubrir toda la deuda externa que vence en un año."},
}


def reservas(series: dict, anio: int) -> tuple[float | None, str]:
    """Reservas brutas en USD a diciembre: BCB desde 2002, Banco Mundial antes."""
    b = _a_dic(series.get("rin_brutas"), anio)
    if b and anio >= DESDE_BCB:
        return b.valor * 1e6, "BCB, reservas brutas a diciembre"
    w = _a_dic(series.get("wb_reservas"), anio)
    if w:
        return w.valor, "Banco Mundial, reservas totales"
    return None, ""


def ara(series: dict, anio: int, regimen: str = "fijo") -> dict | None:
    """Métrica ARA (sin "otros pasivos") y cobertura. None si falta algún componente disponible."""
    res, fuente_res = reservas(series, anio)
    cp = _a_dic(series.get("wb_deuda_cp"), anio)
    m2, tc = _a_dic(series.get("wb_m2_bs"), anio), _a_dic(series.get("wb_tc_oficial"), anio)
    ex = _a_dic(series.get("wb_exportaciones"), anio)
    if not (res and cp and m2 and tc and ex) or tc.valor <= 0:
        return None
    w = PESOS_ARA[regimen]
    comp = {"deuda_cp": w["deuda_cp"] * cp.valor, "m2": w["m2"] * m2.valor / tc.valor,
            "exportaciones": w["exportaciones"] * ex.valor}
    metrica = sum(comp.values())
    return {"anio": anio, "regimen": regimen, "reservas": res, "fuente_reservas": fuente_res, "componentes": comp,
            "metrica": metrica, "cobertura": 100 * res / metrica, "parcial": True,
            "quiebre_m2": anio >= 2020}  # salto de cobertura de M2 en el Banco Mundial (config/series.json)


def valores(series: dict, anio: int) -> dict:
    """Las tres reglas en un año (solo las que tienen datos)."""
    v = {}
    a = ara(series, anio)
    if a:
        v["ara"] = a["cobertura"]
    res, _ = reservas(series, anio)
    imp = _a_dic(series.get("wb_importaciones"), anio)
    if res and imp and imp.valor > 0:
        v["meses_importacion"] = res / (imp.valor / 12)
    cp = _a_dic(series.get("wb_deuda_cp"), anio)
    if res and cp and res > 0:
        v["deuda_cp_reservas"] = 100 * cp.valor / res
    return v


def senal(regla: str, valor: float | None) -> float | None:
    if valor is None:
        return None
    u = REGLAS[regla]
    if u["mayor"]:
        return 1.0 if valor >= u["rojo"] else 0.5 if valor >= u["amarillo"] else 0.0
    return 1.0 if valor <= u["rojo"] else 0.5 if valor <= u["amarillo"] else 0.0


def prueba_historica(series: dict, regla: str, desde: int = 1980, hasta: int = 2025) -> dict:
    """Ruido/señal de la regla sola (señal = rojo), con los períodos de la sesión 15."""
    cri = cri_r = cal = cal_r = 0
    cri_a = cal_a = 0
    anios = {}
    for a in range(desde, hasta + 1):
        s = senal(regla, valores(series, a).get(regla))
        if s is None:
            continue
        anios[a] = s
        if a in NEUTROS:
            continue
        if a in CRISIS:
            cri, cri_r, cri_a = cri + 1, cri_r + (s == 1.0), cri_a + (s >= 0.5)
        else:
            cal, cal_r, cal_a = cal + 1, cal_r + (s == 1.0), cal_a + (s >= 0.5)
    buena, falsa = (cri_r / cri if cri else 0), (cal_r / cal if cal else 0)
    return {"anios_crisis": cri, "rojos_en_crisis": cri_r, "avisos_en_crisis": cri_a,
            "anios_calma": cal, "rojos_en_calma": cal_r, "avisos_en_calma": cal_a,
            "ruido_senal": round(falsa / buena, 2) if buena else None, "senales": anios}


def cruce_reservas(series: dict, desde: int = DESDE_BCB, hasta: int = 2030) -> list[dict]:
    """Banco Mundial frente al BCB (brutas a diciembre). Devuelve los años que difieren más de 5 %."""
    out = []
    for a in range(desde, hasta + 1):
        b, w = _a_dic(series.get("rin_brutas"), a), _a_dic(series.get("wb_reservas"), a)
        if not (b and w) or b.valor <= 0:
            continue
        bcb, bm = b.valor * 1e6, w.valor
        dif = 100 * (bm / bcb - 1)
        if abs(dif) > TOLERANCIA_CRUCE:
            so = _a_dic(series.get("wb_reservas_sin_oro"), a)
            causa = ("el Banco Mundial registra el oro en cero (sus reservas totales son iguales a las reservas sin oro)"
                     if so and abs(so.valor - bm) <= 0.01 * bm else "sin causa identificada")
            out.append({"anio": a, "bcb": bcb, "banco_mundial": bm, "diferencia_pct": round(dif, 1), "causa": causa})
    return out


def ultimo(series: dict, desde: int = 2030) -> dict | None:
    """El año más reciente con la métrica ARA completa (en sus componentes disponibles)."""
    for a in range(desde, 1979, -1):
        if ara(series, a):
            return {"anio": a, "fijo": ara(series, a, "fijo"), "flotante": ara(series, a, "flotante"),
                    "valores": valores(series, a)}
    return None


def _n(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def contexto(series: dict) -> list[dict]:
    """Tarjeta "¿Alcanzan las reservas?" para la sección de contexto de Hoy (no vota)."""
    u = ultimo(series)
    if not u:
        return []
    f, fl, v = u["fijo"], u["flotante"], u["valores"]
    r = REGLAS["ara"]
    s = senal("ara", f["cobertura"])
    ph = prueba_historica(series, "ara")
    extra = []
    if "meses_importacion" in v:
        extra.append(f"{_n(v['meses_importacion'])} meses de importaciones (referente: 3)")
    if "deuda_cp_reservas" in v:
        extra.append(f"deuda de corto plazo = {_n(v['deuda_cp_reservas'], 0)} % de las reservas (referente: menos de 100 %)")
    return [{"id": "ara", "titulo": "¿Alcanzan las reservas? (métrica del FMI)", "unidad": "% de la métrica",
             "anio": u["anio"], "valor": round(f["cobertura"], 1),
             "semaforo": {0.0: "verde", 0.5: "amarillo", 1.0: "rojo"}[s], "por_que": r["por_que"],
             "amarillo": r["amarillo"], "rojo": r["rojo"], "mayor": r["mayor"],
             "fuente": f"FMI 2016 (fórmula); {f['fuente_reservas']}; Banco Mundial (deuda de corto plazo, M2, exportaciones)",
             "ruido_senal": ph["ruido_senal"],
             "no_vota": ("Es un criterio del economista (sesión 26), no un indicador del índice: el índice solo cambia en "
                         "la revisión de junio de 2027. Métrica PARCIAL: falta \"otros pasivos\", así que la cobertura "
                         "real es igual o menor."),
             "detalle": [f"Con los pesos de tipo flotante (régimen desde jun-2026): {_n(fl['cobertura'])} %. "
                         "El cambio de régimen reduce la necesidad medida de reservas; no es una mejora de las reservas."]
                        + extra}]


def informe(series: dict) -> str:
    L = ["# Criterio del economista: ¿alcanzan las reservas?", "",
         "Generado por `engine/criterio.py`. Reglas fijadas antes de ver los resultados (ver el código).", "",
         f"Fórmula: FMI 2016, métrica ARA para emergentes ({FUENTE_ARA}). **Parcial**: falta \"otros pasivos\", "
         "así que la cobertura real es igual o menor que la de esta tabla.", "",
         "| Año | Reservas (mill. USD) | Métrica ARA, tipo fijo (mill. USD) | Cobertura fijo | Cobertura flotante | "
         "Meses de importaciones | Deuda CP / reservas | Fuente de reservas |",
         "|---|---|---|---|---|---|---|---|"]
    for a in range(1980, 2031):
        f = ara(series, a)
        v = valores(series, a)
        if not v:
            continue
        fl = ara(series, a, "flotante")
        res, fr = reservas(series, a)
        L.append(f"| {a}{' (M2 con quiebre)' if a >= 2020 and f else ''} | {_n(res / 1e6, 0) if res else '—'} | "
                 f"{_n(f['metrica'] / 1e6, 0) if f else '—'} | {_n(f['cobertura']) + ' %' if f else '—'} | "
                 f"{_n(fl['cobertura']) + ' %' if fl else '—'} | {_n(v['meses_importacion']) if 'meses_importacion' in v else '—'} | "
                 f"{_n(v['deuda_cp_reservas'], 0) + ' %' if 'deuda_cp_reservas' in v else '—'} | {fr} |")
    L += ["", "## Prueba con la historia (reglas de la sesión 15)", "",
          "| Regla | Años de crisis con rojo | Años de calma con rojo | Ruido/señal (menos de 1 = informa) |",
          "|---|---|---|---|"]
    for k, r in REGLAS.items():
        ph = prueba_historica(series, k)
        L.append(f"| {r['titulo']} | {ph['rojos_en_crisis']} de {ph['anios_crisis']} | {ph['rojos_en_calma']} de "
                 f"{ph['anios_calma']} | {'—' if ph['ruido_senal'] is None else _n(ph['ruido_senal'], 2)} |")
    cruce = cruce_reservas(series)
    L += ["", "## Control cruzado de reservas: Banco Mundial frente al BCB", ""]
    if cruce:
        L += ["| Año | BCB (mill. USD) | Banco Mundial (mill. USD) | Diferencia | Causa probable |", "|---|---|---|---|---|"]
        L += [f"| {c['anio']} | {_n(c['bcb'] / 1e6, 0)} | {_n(c['banco_mundial'] / 1e6, 0)} | {_n(c['diferencia_pct'])} % | {c['causa']} |"
              for c in cruce]
    else:
        L.append("Coinciden (diferencia de 5 % o menos) en todos los años con las dos fuentes.")
    L += ["", "Por eso, desde 2002 las reglas usan las reservas del BCB.", ""]
    return "\n".join(L)


def html(series: dict, enlace_informe: str = "") -> str:
    """Sección "Criterio del economista" para la página de metodología."""
    from html import escape as E
    filas = []
    for a in range(2014, 2031):
        f, v = ara(series, a), valores(series, a)
        if not v:
            continue
        fl = ara(series, a, "flotante")
        filas.append(f"<tr><td>{a}</td><td class=\"n\">{_n(f['cobertura']) + ' %' if f else '—'}</td>"
                     f"<td class=\"n\">{_n(fl['cobertura']) + ' %' if fl else '—'}</td>"
                     f"<td class=\"n\">{_n(v['meses_importacion']) if 'meses_importacion' in v else '—'}</td>"
                     f"<td class=\"n\">{_n(v['deuda_cp_reservas'], 0) + ' %' if 'deuda_cp_reservas' in v else '—'}</td></tr>")
    pruebas = []
    for k, r in REGLAS.items():
        ph = prueba_historica(series, k)
        pruebas.append(f"<li><b>{E(r['titulo'])}</b>: rojo en {ph['rojos_en_crisis']} de {ph['anios_crisis']} años de crisis "
                       f"y en {ph['rojos_en_calma']} de {ph['anios_calma']} de calma"
                       f"{'' if ph['ruido_senal'] is None else ' (ruido/señal ' + _n(ph['ruido_senal'], 2) + ')'}.</li>")
    cruce = cruce_reservas(series)
    nota_cruce = ("".join(f"<li>{c['anio']}: el BCB da {_n(c['bcb'] / 1e6, 0)} millones de dólares y el Banco Mundial "
                          f"{_n(c['banco_mundial'] / 1e6, 0)} ({_n(c['diferencia_pct'])} %): {E(c['causa'])}.</li>" for c in cruce))
    return f"""
<h2 id="criterio">Criterio del economista: ¿alcanzan las reservas?</h2>
<p>Además de las señales, un economista pregunta si las reservas alcanzan para lo que podría salir del país en una
crisis. Usamos la métrica del FMI para emergentes (<a href="{FUENTE_ARA}">guía de 2016</a>): 30 % de la deuda externa de
corto plazo, 10 % del dinero (M2) y 10 % de las exportaciones con tipo de cambio fijo (30, 5 y 5 % con tipo flotante).
Entre 100 y 150 % se considera adecuado. Nos falta un componente ("otros pasivos"), así que nuestra cifra es un
<b>techo</b>: la verdadera es igual o menor (el FMI calculó 23 % para 2024 con todos los componentes).</p>
<table><thead><tr><th>Año</th><th>Cobertura (pesos de tipo fijo)</th><th>Cobertura (pesos de tipo flotante)</th>
<th>Meses de importaciones</th><th>Deuda de corto plazo / reservas</th></tr></thead><tbody>{''.join(filas)}</tbody></table>
<p class="sub">El paso a la flotación reduce la necesidad medida de reservas: la columna de tipo flotante no es una mejora de
las reservas. M2 del Banco Mundial tiene un salto de cobertura en 2020.</p>
<p><b>Prueba con la historia desde 1980</b> (no vota en el índice; se muestra como contexto):</p><ul>{''.join(pruebas)}</ul>
{f'<p><b>Control cruzado de reservas</b> (desde 2002 se usan las del BCB):</p><ul>{nota_cruce}</ul>' if cruce else ''}
{f'<p class="sub"><a href="{E(enlace_informe)}">Tabla completa desde 1980</a>.</p>' if enlace_informe else ''}
"""
