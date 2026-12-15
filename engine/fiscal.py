"""Criterio del economista (sesión 26b): deuda, dominancia fiscal y las señales del tipo de cambio fijo.

Reglas fijadas ANTES de ver los resultados (15-dic-2026). Los cortes marcados "propio" no vienen de una guía:
se prueban con la historia (reglas de la sesión 15) y, como todo el criterio del economista, NO votan en el índice.

1. Dinámica de la deuda (FMI 2022, "Staff Guidance Note on the Sovereign Risk and Debt Sustainability Framework
   for Market Access Countries", Recuadro 3; la misma descomposición de las tablas de sostenibilidad del FMI):
       Δd = i/(1+γ)·d₋₁  −  g(1+π)/(1+γ)·d₋₁  −  π/(1+γ)·d₋₁  −  pb  +  residuo
            (interés)       (crecimiento real)     (inflación)     (saldo primario)  (tipo de cambio y otros)
   con d la deuda bruta del gobierno general (% del PIB), i la tasa efectiva (intereses del año / deuda del año
   anterior), γ el crecimiento del PIB nominal, π la inflación del deflactor del PIB y g el crecimiento real.
   Saldo primario que estabiliza la deuda: pb* = (i − γ)/(1 + γ)·d₋₁ (es lo mismo que (r − g)/(1 + g)·d₋₁ en
   términos reales). Brecha fiscal = pb* − pb: si es positiva, la deuda sube.
   Colores (propios): amarillo sobre 2 puntos del PIB; rojo sobre 5.
   Datos: FMI WEO, deuda (GGXWDG_NGDP, desde 2000), saldo primario (GGXONLB_NGDP), saldo total (GGXCNL_NGDP;
   intereses = primario − total), PIB nominal (NGDP) y deflactor (NGDP_D).
   Cuidado de lectura: con inflación alta, π achica la deuda ("la licúa"): una brecha baja puede deberse a la
   inflación y no a un ajuste. Por eso se muestra la descomposición completa, no solo el color.
2. Crédito neto del sistema financiero (BCB y bancos) al gobierno central: cambio en el año, en puntos del PIB
   (Banco Mundial FS.AST.CGOV.GD.ZS, de las estadísticas financieras del FMI). Mide cuánto del gasto se financia
   con crédito interno; en Bolivia, el FMI dijo que el déficit fue "mostly financed by the central bank"
   (comunicado 25/168). Colores (propios): amarillo sobre 2 puntos; rojo sobre 5.

Correcciones tras la revisión del 15-dic-2026 (tres revisores contra las fuentes; se anotan aquí para que el cambio
de reglas quede a la vista, no escondido):
 a. Los "intereses" del WEO (saldo primario − saldo total) son NETOS (pagados − cobrados): la tasa efectiva es neta y
    el residuo incluye el ingreso por intereses y la compra o venta de activos (depósitos): se rotula "otros (ajuste
    entre flujos y saldos)", no "tipo de cambio". El "efecto inflación" parte en dos el término de tasa real del FMI
    ((i − π)/(1 + γ)·d₋₁): es una variante de su descomposición, no su "relative inflation".
 b. Brecha sin la ayuda de la inflación ALTA: licuar deuda con inflación no es ajustar. A la brecha se le devuelve
    solo la licuación que viene de la inflación por encima de 5 % (la normal: el IPC promedió 4,7 % y el deflactor
    5,4 % en 2000-2019): (π − 5 %)/(1 + γ)·d₋₁ si π > 5 %. Es continua (no salta en un corte) y con inflación normal
    es igual a la brecha medida. La tarjeta muestra y pinta ese valor; la brecha medida queda en el detalle. Como
    esta regla se agregó después de ver los datos, la prueba con la historia se publica con las dos reglas.
 c. Crédito al gobierno: la regla 2 medía el cambio del COCIENTE crédito/PIB, que con inflación alta esconde el
    financiamiento (el PIB nominal crece y achica el cociente). Ahora mide el FLUJO del año en % del PIB:
    c₁ − c₀·Y₀/Y₁ (Y = PIB nominal del WEO). Solo 2005 no se mide: la encuesta monetaria amplía su cobertura ese
    año (las series de crédito de "otros sectores" del Banco Mundial empiezan en 2005). Un flujo mayor que el déficit
    NO prueba un quiebre (el crédito interno también puede pagar deuda externa, como en 1982), así que 1993 se mide
    aunque su salto no tenga explicación documentada.
 d. Zona de seguridad: un dato que falta no cuenta como verde: hacen falta al menos 4 de las 5 señales. Además de los
    inicios de crisis, se cuenta si vino una devaluación de más de 10 % (tipo de cambio oficial promedio, como en
    Osband y Van Rijckeghem, que definen la crisis por la devaluación).
3. Apreciación real: tipo de cambio real efectivo (Banco Mundial PX.REX.REER; sube = el boliviano se aprecia)
   frente al promedio de los 5 años anteriores (filtro de un lado: solo datos ya conocidos, para que no sea una
   "postdicción", Osband y Van Rijckeghem 2000). Colores (propios): amarillo sobre 10 %; rojo sobre 20 %.

Lista de control del tipo de cambio fijo (cinco señales; Kaminsky, Lizondo y Reinhart 1998; FMI): brecha con el
paralelo, apreciación real, dinero sobre reservas (M2/reservas), caída de reservas y crédito al gobierno.

Zona de seguridad (inspirada en Osband y Van Rijckeghem 2000, "Safety from Currency Crashes", con cortes propios y no
los estimados por ellos): un año está en la zona si TODAS las señales de la lista con dato están en verde y hay al
menos cuatro con dato (corrección d). Se cuenta cuántos años de la
historia estuvieron en la zona y si alguna crisis empezó en los dos años siguientes (crisis que empiezan en
1982, 2002 y 2023, sesión 15) o vino una devaluación de más de 10 %. Desde 1986 el BCB devaluaba de a poco en el
bolsín para seguir a la inflación (minidevaluaciones; PBS, "Commanding Heights", Bolivia 1986): esas devaluaciones
anuales grandes, hechas en pasos chicos, se cuentan pero se advierten.
"""
from __future__ import annotations

from engine.candidatos import CANDIDATOS, CRISIS, NEUTROS, senal_candidato, valores_candidatos
from engine.historia import _a_dic, indicadores_anio
from engine.motor import senal as senal_indice

INICIOS = (1982, 2002, 2023)
INFLACION_NORMAL = 5.0          # % anual del deflactor (corrección b)
QUIEBRES_CREDITO = {2005: "la encuesta monetaria amplía su cobertura (el flujo medido, 17,7 puntos, sería ocho veces "
                          "el déficit total, 2,0)"}
MINIDEVALUACIONES = (1986, 1991)  # años de devaluación gradual en el bolsín (corrección d)
MIN_SENALES_ZONA = 4
DEVALUACION_CRISIS = 10.0       # % anual del tipo de cambio oficial promedio (corrección d)
REGLAS = {
    "brecha_fiscal": {"titulo": "Brecha fiscal sin la ayuda de la inflación alta", "unidad": "puntos del PIB",
                      "amarillo": 2, "rojo": 5, "mayor": True,
                      "por_que": "Cuánto le falta al saldo primario (ingresos menos gastos sin intereses) para que la deuda no "
                                 "suba como proporción del PIB, sin contar la ayuda de una inflación de más de 5 %: licuar "
                                 "la deuda con inflación no es ajustar. Si es positiva, la deuda sube."},
    "credito_gobierno": {"titulo": "Crédito interno al gobierno (BCB y bancos): flujo del año", "unidad": "puntos del PIB",
                         "amarillo": 2, "rojo": 5, "mayor": True,
                         "por_que": "Cuánto crédito neto nuevo dieron en el año el BCB y los bancos al gobierno central. Si el "
                                    "déficit se paga así, sobre todo con dinero del BCB, presiona la inflación y las reservas."},
    "apreciacion_real": {"titulo": "Apreciación real frente a los 5 años previos", "unidad": "%",
                         "amarillo": 10, "rojo": 20, "mayor": True,
                         "por_que": "Si el boliviano se encarece frente a los socios comerciales, se exporta menos y se "
                                    "importa más: es una señal clásica de que el tipo fijo se vuelve difícil de sostener."},
}


def _v(series: dict, sid: str, anio: int) -> float | None:
    o = _a_dic(series.get(sid), anio)
    return o.valor if o else None


# ------------------------------------------------------------------ 1. dinámica de la deuda
def dinamica_deuda(series: dict, anio: int) -> dict | None:
    d0, d1 = _v(series, "fmi_weo_deuda", anio - 1), _v(series, "fmi_weo_deuda", anio)
    pb, bal = _v(series, "fmi_weo_balance_primario", anio), _v(series, "fmi_weo_balance", anio)
    y0, y1 = _v(series, "fmi_weo_pib_nominal", anio - 1), _v(series, "fmi_weo_pib_nominal", anio)
    p0, p1 = _v(series, "fmi_weo_deflactor", anio - 1), _v(series, "fmi_weo_deflactor", anio)
    if None in (d0, d1, pb, bal, y0, y1, p0, p1) or not (d0 > 0 and y0 > 0 and p0 > 0 and y1 > 0 and p1 > 0):
        return None
    intereses = pb - bal                                   # intereses NETOS, % del PIB del año (corrección a)
    i = (intereses / 100 * y1) / (d0 / 100 * y0)          # tasa efectiva neta
    gam = y1 / y0 - 1                                      # crecimiento nominal
    pi = p1 / p0 - 1                                       # inflación del deflactor
    g = (1 + gam) / (1 + pi) - 1                           # crecimiento real
    ef_int = i / (1 + gam) * d0
    ef_crec = -g * (1 + pi) / (1 + gam) * d0
    ef_inf = -pi / (1 + gam) * d0
    pb_est = (i - gam) / (1 + gam) * d0
    explicado = ef_int + ef_crec + ef_inf - pb
    return {"anio": anio, "deuda_previa": d0, "deuda": d1, "cambio_deuda": d1 - d0, "saldo_primario": pb,
            "intereses": intereses, "tasa_efectiva": 100 * i, "crec_nominal": 100 * gam, "inflacion_deflactor": 100 * pi,
            "crec_real": 100 * g, "efecto_interes": ef_int, "efecto_crecimiento": ef_crec, "efecto_inflacion": ef_inf,
            "efecto_primario": -pb, "residuo": (d1 - d0) - explicado, "pb_estabiliza": pb_est, "brecha": pb_est - pb,
            "licuacion_alta": -max(0.0, pi - INFLACION_NORMAL / 100) / (1 + gam) * d0}


def brecha_color(dd: dict) -> float:
    """Brecha sin la ayuda de la inflación alta (corrección b): lo que se muestra y se pinta."""
    return dd["brecha"] - dd["licuacion_alta"]


# ------------------------------------------------------------------ 2 y 3. crédito al gobierno y apreciación real
def credito_gobierno(series: dict, anio: int) -> float | None:
    """Flujo de crédito neto al gobierno en el año, en % del PIB del año: c₁ − c₀·Y₀/Y₁ (corrección c)."""
    if anio in QUIEBRES_CREDITO:
        return None
    a, b = _v(series, "wb_credito_gobierno_pib", anio - 1), _v(series, "wb_credito_gobierno_pib", anio)
    y0, y1 = _v(series, "fmi_weo_pib_nominal", anio - 1), _v(series, "fmi_weo_pib_nominal", anio)
    if None in (a, b, y0, y1) or not (y0 > 0 and y1 > 0):
        return None
    return b - a * y0 / y1


def apreciacion_real(series: dict, anio: int) -> float | None:
    hoy = _v(series, "wb_tcr", anio)
    previos = [_v(series, "wb_tcr", a) for a in range(anio - 5, anio)]
    if hoy is None or any(p is None for p in previos) or sum(previos) <= 0:
        return None
    return 100 * (hoy / (sum(previos) / 5) - 1)


def valores(series: dict, anio: int, original: bool = False) -> dict:
    """Las tres reglas en un año. original=True: la brecha medida, como se fijó antes de ver los datos."""
    v = {}
    dd = dinamica_deuda(series, anio)
    if dd:
        v["brecha_fiscal"] = dd["brecha"] if original else brecha_color(dd)
    c = credito_gobierno(series, anio)
    if c is not None:
        v["credito_gobierno"] = c
    a = apreciacion_real(series, anio)
    if a is not None:
        v["apreciacion_real"] = a
    return v


def senal(regla: str, valor: float | None) -> float | None:
    if valor is None:
        return None
    u = REGLAS[regla]
    return 1.0 if valor >= u["rojo"] else 0.5 if valor >= u["amarillo"] else 0.0


def prueba_historica(series: dict, regla: str, desde: int = 1980, hasta: int = 2025, original: bool = False) -> dict:
    cri = cri_r = cal = cal_r = 0
    primero, rojos_neutros = None, []
    for a in range(desde, hasta + 1):
        s = senal(regla, valores(series, a, original).get(regla))
        if s is None:
            continue
        primero = primero or a
        if a in NEUTROS:
            if s == 1.0:
                rojos_neutros.append(a)
            continue
        if a in CRISIS:
            cri, cri_r = cri + 1, cri_r + (s == 1.0)
        else:
            cal, cal_r = cal + 1, cal_r + (s == 1.0)
    buena, falsa = (cri_r / cri if cri else 0), (cal_r / cal if cal else 0)
    return {"anios_crisis": cri, "rojos_en_crisis": cri_r, "anios_calma": cal, "rojos_en_calma": cal_r,
            "ruido_senal": round(falsa / buena, 2) if buena else None, "desde": primero, "rojos_neutros": rojos_neutros}


def texto_prueba(ph: dict) -> str:
    """La prueba en una frase, con el primer año con dato y los rojos en años neutros (que no cuentan)."""
    t = (f"desde {ph['desde'] or '—'}: rojo en {ph['rojos_en_crisis']} de {ph['anios_crisis']} años de crisis y en "
         f"{ph['rojos_en_calma']} de {ph['anios_calma']} de calma")
    if ph["ruido_senal"] is not None:
        t += (f" (ruido/señal {_n(ph['ruido_senal'], 2)}"
              + (": ninguna falsa alarma en años de calma)" if ph["ruido_senal"] == 0 else ")"))
    if ph["rojos_neutros"]:
        t += f"; también rojo en {_lista_frase(ph['rojos_neutros'])}, años neutros que no cuentan"
    return t


# ------------------------------------------------------------------ lista de control y zona de seguridad
LISTA = ("brecha", "apreciacion_real", "m2_reservas", "rin_var_12m", "credito_gobierno")
NOMBRES_LISTA = {"brecha": "Brecha con el dólar paralelo", "apreciacion_real": "Apreciación real",
                 "m2_reservas": "Dinero (M2) sobre reservas", "rin_var_12m": "Reservas: cambio en el año",
                 "credito_gobierno": "Crédito al gobierno"}


def lista_control(series: dict, anio: int) -> dict:
    """Color (0 verde, 0,5 amarillo, 1 rojo) de cada señal con dato en el año."""
    base, _ = indicadores_anio(series, anio)
    cand = valores_candidatos(series, anio)
    fis = valores(series, anio)
    out = {}
    for k in LISTA:
        if k in ("brecha", "rin_var_12m"):
            s, v = senal_indice(k, base.get(k)), base.get(k)
        elif k == "m2_reservas":
            s, v = senal_candidato(k, cand.get(k)), cand.get(k)
        else:
            s, v = senal(k, fis.get(k)), fis.get(k)
        if s is not None:
            out[k] = {"senal": s, "valor": v}
    return out


def en_zona_segura(lista: dict) -> bool:
    return len(lista) >= MIN_SENALES_ZONA and all(x["senal"] == 0.0 for x in lista.values())


def devaluaciones(series: dict, desde: int = 1980, hasta: int = 2025) -> list[int]:
    """Años con devaluación de más de 10 % del tipo de cambio oficial promedio (Banco Mundial PA.NUS.FCRF)."""
    out = []
    for a in range(desde, hasta + 1):
        t0, t1 = _v(series, "wb_tc_oficial", a - 1), _v(series, "wb_tc_oficial", a)
        if t0 and t1 and t0 > 0 and 100 * (t1 / t0 - 1) > DEVALUACION_CRISIS:
            out.append(a)
    return out


def zona_segura(series: dict, desde: int = 1980, hasta: int = 2025) -> dict:
    """Años en la zona de seguridad y qué vino en los dos años siguientes: inicio de crisis o devaluación grande."""
    devs = devaluaciones(series, desde, hasta + 2)
    anios, con_crisis, con_deval, en_crisis, inflacion_alta = [], [], [], [], []
    primero = None
    for a in range(desde, hasta + 1):
        lc = lista_control(series, a)
        if len(lc) >= MIN_SENALES_ZONA and primero is None:
            primero = a
        if en_zona_segura(lc):
            anios.append(a)
            inf = _v(series, "wb_inflacion", a)
            if inf is not None and inf > 50:
                inflacion_alta.append((a, inf))
            if any(a < c <= a + 2 for c in INICIOS):
                con_crisis.append(a)
            if any(a < d <= a + 2 for d in devs):
                con_deval.append(a)
            if a in CRISIS:
                en_crisis.append(a)   # la lista mira el tipo de cambio: no ve, por ejemplo, la inflación
    solo_mini = bool(con_deval) and all(
        all(MINIDEVALUACIONES[0] <= d <= MINIDEVALUACIONES[1] for d in devs if a < d <= a + 2) for a in con_deval)
    return {"anios": anios, "seguidos_de_crisis": con_crisis, "seguidos_de_devaluacion": con_deval,
            "ya_en_crisis": en_crisis, "devaluaciones": devs, "desde": primero, "inflacion_alta": inflacion_alta,
            "solo_minidevaluaciones": solo_mini}


# ------------------------------------------------------------------ salidas
def _n(v: float, d: int = 1) -> str:
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _ultimo_anio(series: dict, regla: str, desde: int = 2030) -> int | None:
    return next((a for a in range(desde, 1979, -1) if regla in valores(series, a)), None)


def notas_lista(series: dict, anio: int, lc: dict) -> dict:
    """Advertencias de lectura de la lista de control (lo que un verde o un amarillo puede esconder)."""
    from engine.criterio import reservas
    notas = {}
    r0, r1 = reservas(series, anio - 1)[0], reservas(series, anio)[0]
    if "rin_var_12m" in lc and None not in (r0, r1) and r1 > r0:
        div0, div1 = _v(series, "rin_divisas", anio - 1), _v(series, "rin_divisas", anio)   # BCB, millones
        if None not in (div0, div1):
            d0, d1, quien = div0 * 1e6, div1 * 1e6, "las divisas pasaron de {a} a {b} millones de dólares (BCB)"
        else:
            d0, d1 = _v(series, "wb_reservas_sin_oro", anio - 1), _v(series, "wb_reservas_sin_oro", anio)
            quien = "las reservas sin oro pasaron de {a} a {b} millones de dólares (Banco Mundial)"
        if None not in (d0, d1) and (d1 - d0) < 0.5 * (r1 - r0):
            notas["rin_var_12m"] = ("engaña: casi toda la subida de las reservas brutas es oro; "
                                    + quien.format(a=_n(d0 / 1e6, 0), b=_n(d1 / 1e6, 0)))
    if "apreciacion_real" in lc and lc.get("brecha", {}).get("senal") == 1.0:
        notas["apreciacion_real"] = ("medida con el tipo de cambio oficial; al tipo paralelo, al que se hicieron muchas "
                                     "compras, el boliviano se depreció")
    return notas


def _aportes(dd: dict) -> str:
    """Qué subió y qué bajó la deuda, en palabras (con el signo ya interpretado)."""
    partes = [("déficit primario" if dd["efecto_primario"] > 0 else "superávit primario", dd["efecto_primario"]),
              ("intereses netos (pagados menos cobrados)", dd["efecto_interes"]),
              ("caída del PIB real" if dd["efecto_crecimiento"] > 0 else "crecimiento del PIB real", dd["efecto_crecimiento"]),
              ("inflación", dd["efecto_inflacion"]),
              ("otros (lo que el déficit no explica: tipo de cambio, uso de depósitos, alivios)", dd["residuo"])]
    sube = [f"{k} {_n(v)}" for k, v in partes if v >= 0.05]
    baja = [f"{k} {_n(-v)}" for k, v in partes if v <= -0.05]
    t = []
    if sube:
        t.append("la subieron: " + "; ".join(sube))
    if baja:
        t.append(("La bajaron: " if sube else "la bajaron: ") + "; ".join(baja))
    return (f"Deuda del gobierno general (sin empresas públicas): de {_n(dd['deuda_previa'])} % a {_n(dd['deuda'])} % del "
            f"PIB. En puntos del PIB, " + ". ".join(t) + ".")


def contexto(series: dict) -> list[dict]:
    """Tarjetas para el contexto de Hoy (no votan). Valor y color usan la misma medida."""
    out = []
    for k in ("brecha_fiscal", "credito_gobierno"):
        a = _ultimo_anio(series, k)
        if a is None:
            continue
        r = REGLAS[k]
        ph = prueba_historica(series, k)
        v = valores(series, a)[k]
        detalle = []
        no_vota = f"Es un criterio del economista (sesión 26b), no un indicador del índice; los cortes de color son propios. " \
                  f"Prueba con la historia {texto_prueba(ph)}."
        if k == "brecha_fiscal":
            dd = dinamica_deuda(series, a)
            if dd["licuacion_alta"] < -0.05:
                detalle.append(f"Medida tal cual, la brecha es {_n(dd['brecha'])}: la deuda casi no cambió como proporción "
                               f"del PIB. Pero no fue por un ajuste: la inflación de {_n(dd['inflacion_deflactor'])} % la "
                               f"achicó {_n(-dd['efecto_inflacion'])} puntos. Sin la parte de esa inflación que pasa de "
                               f"{_n(INFLACION_NORMAL, 0)} %, para que la deuda no suba faltarían {_n(v)} puntos del PIB.")
            detalle.append(_aportes(dd))
            if a <= 2026:
                detalle.append("Ojo: desde la flotación (jun-2026) el boliviano vale menos, así que la deuda en dólares pesa "
                               "más en bolivianos; eso aparecerá en \"otros\".")
            po = prueba_historica(series, k, original=True)
            no_vota += (f" Con la regla original, sin descontar la inflación alta (fijada antes de ver los datos): rojo en "
                        f"{po['rojos_en_crisis']} de {po['anios_crisis']} años de crisis y en {po['rojos_en_calma']} de "
                        f"{po['anios_calma']} de calma.")
            fuente = "FMI WEO (deuda, saldos, PIB nominal y deflactor); fórmula: variante de la descomposición del FMI (2022)"
        else:
            detalle = ["Es neto de los depósitos del gobierno: también sube cuando el gobierno gasta sus ahorros en el "
                       "sistema financiero. No incluye el crédito del BCB a empresas públicas (YPFB, ENDE).",
                       "Mezcla el BCB y los bancos: solo el crédito del BCB crea dinero nuevo."]
            bal = _v(series, "fmi_weo_balance", a)
            if bal is not None and bal < -0.5:
                detalle.insert(0, f"Para dar la escala: el déficit total del gobierno fue {_n(-bal)} % del PIB (FMI WEO); "
                                  f"este crédito equivale a {_n(100 * v / -bal, 0)} % de ese déficit.")
            fuente = "Banco Mundial FS.AST.CGOV.GD.ZS (estadísticas financieras del FMI) y PIB nominal del FMI WEO"
        out.append({"id": k, "titulo": r["titulo"], "unidad": r["unidad"], "anio": a, "valor": round(v, 1),
                    "semaforo": {0.0: "verde", 0.5: "amarillo", 1.0: "rojo"}[senal(k, v)], "por_que": r["por_que"],
                    "amarillo": r["amarillo"], "rojo": r["rojo"], "mayor": True, "fuente": fuente,
                    "ruido_senal": ph["ruido_senal"], "no_vota": no_vota, "detalle": detalle})
    return out


def informe(series: dict) -> str:
    L = ["# Criterio del economista: deuda, dominancia fiscal y tipo de cambio", "",
         "Generado por `engine/fiscal.py`. Reglas fijadas antes de ver los resultados; las correcciones de la revisión "
         "del 15-dic-2026 están anotadas en el código y la brecha fiscal se prueba con las dos reglas.", "",
         "## Dinámica de la deuda del gobierno general (FMI WEO, % del PIB)", "",
         "Variante de la descomposición del FMI (2022): el término de tasa real del FMI se separa en intereses netos y "
         "licuación por inflación. Gobierno general: no incluye las empresas públicas (el FMI estimó en mayo de 2025 una "
         "deuda de 95 % del PIB para 2024 contando todo el sector público no financiero, comunicado 25/168).", "",
         "| Año | Deuda | Cambio | Intereses netos | Crecimiento real | Inflación | Déficit primario | Otros (no explicado) | "
         "Saldo primario que la estabiliza | Brecha fiscal medida | Sin la inflación alta |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a in range(1980, 2031):
        dd = dinamica_deuda(series, a)
        if dd:
            L.append(f"| {a} | {_n(dd['deuda'])} | {_n(dd['cambio_deuda'])} | {_n(dd['efecto_interes'])} | "
                     f"{_n(dd['efecto_crecimiento'])} | {_n(dd['efecto_inflacion'])} | {_n(dd['efecto_primario'])} | "
                     f"{_n(dd['residuo'])} | {_n(dd['pb_estabiliza'])} | {_n(dd['brecha'])} | {_n(brecha_color(dd))} |")
    L += ["", "Lectura: las columnas de intereses a \"otros\" suman el cambio de la deuda; un número negativo la achica. "
          "Intereses netos = pagados menos cobrados. \"Crecimiento real\" positivo = el PIB real cayó. \"Déficit primario\" "
          "negativo = superávit. \"Otros\" es lo que el déficit no explica: compra o venta de activos (depósitos del "
          "gobierno), tipo de cambio y alivios de deuda. La brecha medida es la suma de las cuatro primeras columnas (sin "
          "\"otros\"): positiva = la deuda sube. \"Sin la inflación alta\" le devuelve la licuación de la inflación que "
          f"pasa de {_n(INFLACION_NORMAL, 0)} %; es la que se pinta.", "",
          "## Prueba con la historia (reglas de la sesión 15)", "",
          "| Regla | Desde | Años de crisis con rojo | Años de calma con rojo | Ruido/señal (menos de 1 = informa) | "
          "Rojo en años neutros (no cuentan) |", "|---|---|---|---|---|---|"]
    filas = [(r["titulo"], prueba_historica(series, k)) for k, r in REGLAS.items()]
    filas.insert(1, ("Brecha fiscal medida (regla original)", prueba_historica(series, "brecha_fiscal", original=True)))
    for titulo, ph in filas:
        L.append(f"| {titulo} | {ph['desde'] or '—'} | {ph['rojos_en_crisis']} de {ph['anios_crisis']} | "
                 f"{ph['rojos_en_calma']} de {ph['anios_calma']} | "
                 f"{'—' if ph['ruido_senal'] is None else _n(ph['ruido_senal'], 2)} | "
                 f"{', '.join(map(str, ph['rojos_neutros'])) or '—'} |")
    L += ["", "Años sin medir el crédito al gobierno: " + "; ".join(f"{a}, {m}" for a, m in QUIEBRES_CREDITO.items()) + ".",
          "", "## Lista de control del tipo de cambio fijo, año por año", "",
          "| Año | " + " | ".join(NOMBRES_LISTA[k] for k in LISTA) + " | ¿Zona de seguridad? |",
          "|---|" + "---|" * (len(LISTA) + 1)]
    color = {0.0: "verde", 0.5: "amarillo", 1.0: "rojo"}
    for a in range(1980, 2031):
        lc = lista_control(series, a)
        if not lc:
            continue
        zona = "sí" if en_zona_segura(lc) else ("no" if len(lc) >= MIN_SENALES_ZONA else "— (faltan datos)")
        L.append(f"| {a} | " + " | ".join(color[lc[k]["senal"]] if k in lc else "—" for k in LISTA) + f" | {zona} |")
    z = zona_segura(series)
    L += ["", f"**Zona de seguridad** (todas las señales con dato en verde, al menos {MIN_SENALES_ZONA} de 5; se puede "
          f"evaluar desde {z['desde'] or '—'}): {len(z['anios'])} años ({', '.join(map(str, z['anios'])) or 'ninguno'}). "
          f"Seguidos de un inicio de crisis en los dos años siguientes: {', '.join(map(str, z['seguidos_de_crisis'])) or 'ninguno'}. "
          f"Seguidos de una devaluación de más de {_n(DEVALUACION_CRISIS, 0)} %: "
          f"{', '.join(map(str, z['seguidos_de_devaluacion'])) or 'ninguno'} (devaluaciones: "
          f"{', '.join(map(str, z['devaluaciones'])) or 'ninguna'}; las de {MINIDEVALUACIONES[0]}-{MINIDEVALUACIONES[1]} "
          "fueron minidevaluaciones graduales en el bolsín). Años en la zona que ya estaban en crisis: "
          f"{', '.join(map(str, z['ya_en_crisis'])) or 'ninguno'}; con inflación de más de 50 %: "
          f"{', '.join(f'{a} ({_n(i, 0)} %)' for a, i in z['inflacion_alta']) or 'ninguno'} (la lista mira el tipo de "
          "cambio fijo; no ve la inflación ni la deuda).", ""]
    return "\n".join(L)


def _lista_frase(anios: list) -> str:
    anios = [str(a) for a in anios]
    return ", ".join(anios[:-1]) + " y " + anios[-1] if len(anios) > 1 else (anios[0] if anios else "")


def html(series: dict, enlace_informe: str = "") -> str:
    """Sección para "Cómo se calcula"."""
    from html import escape as E
    filas = []
    for a in range(2014, 2031):
        dd = dinamica_deuda(series, a)
        if dd:
            filas.append(f"<tr><td>{a}</td><td class=\"n\">{_n(dd['deuda'])}</td><td class=\"n\">{_n(dd['efecto_interes'])}</td>"
                         f"<td class=\"n\">{_n(dd['efecto_crecimiento'])}</td><td class=\"n\">{_n(dd['efecto_inflacion'])}</td>"
                         f"<td class=\"n\">{_n(dd['efecto_primario'])}</td><td class=\"n\">{_n(dd['residuo'])}</td>"
                         f"<td class=\"n\">{_n(dd['brecha'])}</td><td class=\"n\"><b>{_n(brecha_color(dd))}</b></td></tr>")
    color = {0.0: "verde", 0.5: "amarillo", 1.0: "rojo"}
    ult = next((a for a in range(2030, 1979, -1) if lista_control(series, a)), None)
    lc = lista_control(series, ult) if ult else {}
    notas = notas_lista(series, ult, lc) if ult else {}
    lista = "".join(f"<li>{E(NOMBRES_LISTA[k])}: <b>{color[lc[k]['senal']] if k in lc else 'sin dato'}</b>"
                    f"{' (' + E(notas[k]) + ')' if k in notas else ''}</li>" for k in LISTA)
    pruebas = "".join(f"<li><b>{E(r['titulo'])}</b>, {E(texto_prueba(prueba_historica(series, k)))}.</li>"
                      for k, r in REGLAS.items())
    po = prueba_historica(series, "brecha_fiscal", original=True)
    z = zona_segura(series)
    ya, alta = z["ya_en_crisis"], z["inflacion_alta"]
    ojo = []
    if ya:
        ojo.append(f"{_lista_frase(ya)} {'estaba' if len(ya) == 1 else 'estaban'} en la zona en plena crisis")
    if alta:
        ojo.append(_lista_frase([f"{a} (con inflación de {_n(i, 0)} %)" for a, i in alta])
                   + (" estaba" if len(alta) == 1 else " estaban") + " en la zona")
    deval = ""
    if z["seguidos_de_devaluacion"]:
        deval = (f" {_lista_frase(z['seguidos_de_devaluacion'])} {'fue seguido' if len(z['seguidos_de_devaluacion']) == 1 else 'fueron seguidos'} "
                 f"de una devaluación de más de {_n(DEVALUACION_CRISIS, 0)} %"
                 + (": desde 1986 el BCB devaluaba de a poco en el bolsín (minidevaluaciones) para seguir a la inflación, "
                    "y una devaluación anual grande hecha en pasos chicos no es una crisis." if z["solo_minidevaluaciones"] else "."))
    return f"""
<h2 id="deuda">Criterio del economista: deuda, dominancia fiscal y tipo de cambio fijo</h2>
<p>Hay <b>dominancia fiscal</b> cuando el banco central termina financiando al gobierno y la política monetaria queda al
servicio del déficit: el dinero que se crea para pagarlo presiona la inflación y las reservas.</p>
<p><b>¿Qué movió la deuda?</b> Una variante de la descomposición del FMI separa el cambio de la deuda (en puntos del PIB)
en lo que suman los intereses netos (pagados menos cobrados), lo que suma o resta el crecimiento, lo que "licúa" la
inflación, lo que agrega el déficit primario y lo que el déficit no explica ("otros": depósitos del gobierno, tipo de
cambio, alivios de deuda). La <b>brecha fiscal medida</b> es la diferencia entre el saldo primario que habría mantenido
estable la deuda y el que hubo: si es positiva, la deuda sube (sin contar "otros"). Como licuar deuda con inflación no
es ajustar, la tarjeta usa la brecha <b>sin la inflación alta</b>: le devuelve la licuación de la inflación que pasa de
{_n(INFLACION_NORMAL, 0)} %.</p>
<table><thead><tr><th>Año</th><th>Deuda (% PIB)</th><th>Intereses netos</th><th>Crecimiento real</th><th>Inflación</th>
<th>Déficit primario</th><th>Otros (no explicado)</th><th>Brecha medida</th><th>Sin la inflación alta</th></tr></thead>
<tbody>{''.join(filas)}</tbody></table>
<p class="sub">FMI WEO, gobierno general (sin empresas públicas; el FMI estimó en mayo de 2025 una deuda de 95 % del PIB
para 2024 con todo el sector público no financiero). "Crecimiento real" positivo = el PIB real cayó; "déficit primario"
negativo = superávit.</p>
<p><b>Lista de control del tipo de cambio fijo ({ult})</b>: las cinco señales clásicas de que una paridad se vuelve
difícil de sostener.</p><ul>{lista}</ul>
<p><b>Zona de seguridad</b> (inspirada en Osband y Van Rijckeghem, 2000, con cortes propios): desde {z['desde'] or '—'}
(antes hay menos de {MIN_SENALES_ZONA} señales con dato) hubo {len(z['anios'])} años con todas las señales en verde. En
{'ninguno' if not z['seguidos_de_crisis'] else _lista_frase(z['seguidos_de_crisis'])} empezó una crisis en los dos años
siguientes.{deval}{(' Ojo: ' + '; '.join(ojo) + ', porque la lista mira el tipo de cambio y no la inflación ni la deuda.') if ojo else ''}
Una zona de seguridad no es una garantía.</p>
<p><b>Prueba con la historia</b> (cortes de color propios; no vota en el índice):</p><ul>{pruebas}
<li>La brecha medida, sin descontar la inflación alta (la regla fijada antes de ver los datos): rojo en
{po['rojos_en_crisis']} de {po['anios_crisis']} años de crisis y en {po['rojos_en_calma']} de {po['anios_calma']} de calma.</li></ul>
<p class="sub">El crédito al gobierno no se mide en {_lista_frase(sorted(QUIEBRES_CREDITO))}: la serie cambia de cobertura.</p>
{f'<p class="sub"><a href="{E(enlace_informe)}">Tabla completa y lista de control año por año</a>.</p>' if enlace_informe else ''}
"""
