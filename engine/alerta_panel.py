"""Comparación de modelos de alerta en el panel de 30 países (sesión 29).

Se corre a mano cuando cambia el panel (son datos anuales):

    python -m engine.alerta_panel     # escribe data/panel/alerta.json y reports/alerta_panel.md

run.py solo lee data/panel/alerta.json para la sección de "Cómo se calcula" y la tarjeta de Hoy.

Por qué: la sesión 25 comparó modelos solo con Bolivia (45 años, 3 episodios): no había poder estadístico para decir
si algo anticipa una crisis. Con 30 países (data/panel/paises.json, fijados antes) hay decenas de crisis fechadas con
la misma regla (sesión 28, validada contra Laeven y Valencia). El 19-dic-2026 el usuario autorizó publicar
probabilidades. Todo lo que decide se fijó AQUÍ, el 19-dic-2026, ANTES de descargar las importaciones, la cuenta
corriente y la inflación de Estados Unidos, y antes de correr ningún modelo:

Qué se predice ("alerta temprana", como la pregunta B de la sesión 25):
  y_t = 1 si una crisis cambiaria (engine/crisis.py, regla de Laeven y Valencia, lectura "una cada 5 años") EMPIEZA
  en t+1 o t+2. Se saca el año de cada crisis y los dos siguientes (sesgo poscrisis, Bussière y Fratzscher 2006: con
  "una cada 5 años" esos años casi no pueden dar y = 1). Solo años con tipo de cambio de t-1 a t+2 (si no, no se sabe
  si hubo crisis). Sensibilidad (se publica, no decide): crisis = cambiaria O inicio de presión cambiaria extrema.

Variables del año t (cinco, las más estables en la literatura: Kaminsky, Lizondo y Reinhart 1998; Frankel y
Saravelos 2012, que encuentran que reservas y tipo de cambio real son las más repetidas):
  meses_import      ln(12 · reservas sin oro / importaciones de bienes y servicios)      riesgo si es BAJA
  var_reservas      100 · ln(reservas sin oro t / t-1)                                     riesgo si es BAJA
  apreciacion_real  100 · [Σ ln(1+π) − Σ ln(1+π EE.UU.) − ln(e_t / e_t-3)], 3 años        riesgo si es ALTA
  inflacion         100 · ln(1 + π/100)                                                    riesgo si es ALTA
  cuenta_corriente  % del PIB                                                              riesgo si es BAJA
Cada variable se recorta (winsoriza) en los percentiles 1 y 99 del entrenamiento.

Modelos:
  ingenuo  la frecuencia de y = 1 en el entrenamiento (la vara mínima).
  S        señales de Kaminsky, Lizondo y Reinhart: para cada variable, el corte (percentiles 5 a 30 de la cola de
           riesgo, de 5 en 5) que minimiza ruido/señal en el entrenamiento; peso 1/(ruido/señal) si es menor que 1,
           si no 0; índice = promedio ponderado de las señales encendidas (al menos 3 variables con dato), pasado a
           probabilidad con una logística.
  L        logit de Firth con FLIC (como la sesión 25) sobre las cinco variables estandarizadas (solo filas completas).
  P        promedio de S y L.

Validación (todas las cifras son FUERA de muestra):
  1. Dejar un país fuera: se entrena con 29 países y se predice el que quedó fuera (Bolivia nunca se ve a sí misma).
  2. Recursiva (como en tiempo real): para cada año T de 2000 a 2023 se entrena con los años t <= T-3 de todos los
     países (su respuesta ya se conocía en T-1) y se predice T.
Incertidumbre: bootstrap por países (se sortean países con reposición: los años de un país no son independientes),
2000 repeticiones, semilla fija, intervalos del 95 %.

Qué decide (fijado antes):
  - Un modelo es ÚTIL si en LAS DOS validaciones el límite inferior del intervalo de su mejora sobre el ingenuo (BSS)
    es mayor que 0 y el de su AUROC es mayor que 0,5.
  - El modelo útil con menor Brier al dejar un país fuera pasa a ser la "segunda opinión": una tarjeta de contexto en
    Hoy que NO vota (el índice no cambia antes de la revisión de junio de 2027, sesión 16). Si ninguno es útil, no
    hay tarjeta y la metodología lo dice.
  - Probabilidad para Bolivia: el modelo elegido entrenado con los otros 29 países; banda del 90 % con 200 bootstrap
    por países (reentrenando cada vez). Semáforo de la tarjeta: verde si es menor que la frecuencia del panel,
    amarillo desde esa frecuencia y rojo desde el doble.
  - Bolivia 2024 y 2025: su respuesta depende de 2026, que todavía es PROVISIONAL (engine/crisis.provisional_2026).
    Se muestran como "lo que decía el modelo antes" pero NO entran en las métricas.
Tasas base (para leer sin modelo): frecuencia de y = 1 en los país-años que cumplen cada condición (reservas de menos
de 3 meses de importaciones, caída de reservas de más de 20 %, apreciación real de más de 20 % en 3 años, inflación de
20 % o más, déficit de cuenta corriente de más de 5 % del PIB) y según cuántas cumplen a la vez.

Expectativa honesta escrita antes: en la literatura, con datos anuales, la AUROC fuera de muestra de estos modelos
anda entre 0,6 y 0,75, y la mejora sobre el ingenuo es chica (Berg y Pattillo 1999: el modelo KLR avisó mal la
crisis asiática). Los datos son la versión de hoy del Banco Mundial, no la que se conocía en cada año.
Solo biblioteca estándar.
"""
from __future__ import annotations

import json
import math
import os
import random
from datetime import date
from statistics import fmean, pstdev

from engine import crisis
from engine.evaluacion import _sig, logit_firth
from pipeline.store import RAIZ

RESULTADO = os.path.join(RAIZ, "data", "panel", "alerta.json")
INFORME = os.path.join(RAIZ, "reports", "alerta_panel.md")
VARS = ("meses_import", "var_reservas", "apreciacion_real", "inflacion", "cuenta_corriente")
RIESGO = {"meses_import": -1, "var_reservas": -1, "apreciacion_real": 1, "inflacion": 1, "cuenta_corriente": -1}
NOMBRE_VAR = {"meses_import": "Reservas en meses de importaciones", "var_reservas": "Cambio de las reservas",
              "apreciacion_real": "Apreciación real en 3 años", "inflacion": "Inflación",
              "cuenta_corriente": "Cuenta corriente (% del PIB)"}
POSCRISIS = 2
REFERENCIA = "USA"
PCT_COLA = (5, 10, 15, 20, 25, 30)
MIN_VARS_S = 3
WINSOR = (1, 99)
DESDE_RECURSIVA, HASTA_RECURSIVA, HUECO = 2000, 2023, 3
REPETICIONES, REPS_BANDA, SEMILLA = 2000, 200, 20261219
BANDA = (5, 95)
MODELOS = ("S", "L", "P", "ingenuo")
NOMBRES = {"S": "Señales (Kaminsky, Lizondo y Reinhart)", "L": "Logit de Firth (5 variables)",
           "P": "Promedio de señales y logit", "ingenuo": "Ingenuo (frecuencia del panel)"}
CONDICIONES = (  # (variable, signo, corte, texto); signo -1: cumple si es menor; +1: si es mayor o igual
    ("meses_import", -1, math.log(3), "reservas de menos de 3 meses de importaciones"),
    ("var_reservas", -1, 100 * math.log(0.8), "reservas que cayeron más de 20 % en el año"),
    ("apreciacion_real", 1, 100 * math.log(1.2), "tipo de cambio real que se apreció más de 20 % en 3 años"),
    ("inflacion", 1, 100 * math.log(1.2), "inflación de 20 % o más"),
    ("cuenta_corriente", -1, -5.0, "déficit de cuenta corriente de más de 5 % del PIB"),
)


# ------------------------------------------------------------------ variables y objetivo
def _serie(panel: dict, s: str, iso: str) -> dict[int, float]:
    return panel.get(s, {}).get(iso, {})


def variables(panel: dict, iso: str, t: int) -> dict[str, float]:
    R, M = _serie(panel, "reservas_sin_oro", iso), _serie(panel, "importaciones", iso)
    pi, pu = _serie(panel, "inflacion", iso), _serie(panel, "inflacion", REFERENCIA)
    e, cc = _serie(panel, "tc_fin", iso), _serie(panel, "cuenta_corriente", iso)
    x = {}
    if R.get(t, 0) > 0 and M.get(t, 0) > 0:
        x["meses_import"] = math.log(12 * R[t] / M[t])
    if R.get(t, 0) > 0 and R.get(t - 1, 0) > 0:
        x["var_reservas"] = 100 * math.log(R[t] / R[t - 1])
    anios = (t - 2, t - 1, t)
    if (e.get(t, 0) > 0 and e.get(t - 3, 0) > 0 and all(a in pi and a in pu for a in anios)
            and all(pi[a] > -100 and pu[a] > -100 for a in anios)):
        x["apreciacion_real"] = 100 * (sum(math.log1p(pi[a] / 100) - math.log1p(pu[a] / 100) for a in anios)
                                       - math.log(e[t] / e[t - 3]))
    if t in pi and pi[t] > -100:
        x["inflacion"] = 100 * math.log1p(pi[t] / 100)
    if t in cc:
        x["cuenta_corriente"] = cc[t]
    return x


def fechas_crisis(panel: dict, iso: str, objetivo: str = "cambiaria") -> list[int]:
    tc = _serie(panel, "tc_fin", iso)
    c = crisis.crisis_cambiarias(tc)
    if objetivo == "con_presion":
        c = sorted(set(c) | set(crisis.inicios_presion(crisis.presion(tc, _serie(panel, "reservas_sin_oro", iso)))))
    return c


def objetivo(t: int, fechas: list[int]) -> int | None:
    if any(c <= t <= c + POSCRISIS for c in fechas):
        return None
    return 1 if (t + 1 in fechas or t + 2 in fechas) else 0


def filas(panel: dict, objetivo_: str = "cambiaria") -> list[dict]:
    out = []
    for p in crisis.paises():
        iso = p["iso3"]
        tc = _serie(panel, "tc_fin", iso)
        fechas = fechas_crisis(panel, iso, objetivo_)
        for t in sorted(tc):
            if not all(a in tc for a in (t - 1, t + 1, t + 2)):
                continue
            y = objetivo(t, fechas)
            x = variables(panel, iso, t)
            if y is not None and x:
                out.append({"pais": iso, "anio": t, "y": y, "x": x})
    return out


# ------------------------------------------------------------------ utilidades
def _pct(xs: list[float], q: float) -> float:
    """Percentil con interpolación lineal (xs ordenada)."""
    if len(xs) == 1:
        return xs[0]
    k = (len(xs) - 1) * q / 100
    i = int(k)
    return xs[i] if i + 1 >= len(xs) else xs[i] + (xs[i + 1] - xs[i]) * (k - i)


def _enciende(v: float, var: str, corte: float) -> bool:
    return v <= corte if RIESGO[var] < 0 else v >= corte


# ------------------------------------------------------------------ modelos
def ajustar(train: list[dict]) -> dict:
    """Ajusta los modelos con el entrenamiento; devuelve funciones x -> probabilidad (o None) y la frecuencia."""
    ys = [r["y"] for r in train]
    base = fmean(ys)
    lim = {}
    for v in VARS:
        xs = sorted(r["x"][v] for r in train if v in r["x"])
        if len(xs) >= 10:
            lim[v] = (_pct(xs, WINSOR[0]), _pct(xs, WINSOR[1]))
    clip = lambda v, a: min(max(a, lim[v][0]), lim[v][1])
    m = {"ingenuo": lambda x: base, "_base": base}

    # S: señales con corte de mínimo ruido/señal y peso 1/(ruido/señal)
    señales = {}
    pos, neg = [r for r in train if r["y"] == 1], [r for r in train if r["y"] == 0]
    for v in lim:
        xs = sorted(r["x"][v] for r in train if v in r["x"])
        mejor = None
        for q in PCT_COLA:
            corte = _pct(xs, q if RIESGO[v] < 0 else 100 - q)
            p_ = [r for r in pos if v in r["x"]]
            n_ = [r for r in neg if v in r["x"]]
            if not p_ or not n_:
                continue
            acierta = sum(_enciende(r["x"][v], v, corte) for r in p_) / len(p_)
            falsa = sum(_enciende(r["x"][v], v, corte) for r in n_) / len(n_)
            if acierta == 0:
                continue
            ns = max(falsa / acierta, 0.1)
            if mejor is None or ns < mejor[1]:
                mejor = (corte, ns)
        if mejor and mejor[1] < 1:
            señales[v] = {"corte": mejor[0], "ruido_senal": mejor[1], "peso": 1 / mejor[1]}

    def puntaje(x):
        disp = [v for v in VARS if v in x]
        if len(disp) < MIN_VARS_S or not señales:
            return None
        usadas = [v for v in señales if v in x]
        den = sum(señales[v]["peso"] for v in usadas)
        if not den:
            return 0.0
        return sum(señales[v]["peso"] * _enciende(x[v], v, señales[v]["corte"]) for v in usadas) / den

    ts = [(puntaje(r["x"]), r["y"]) for r in train]
    ts = [(s, y) for s, y in ts if s is not None]
    if ts and len({y for _, y in ts}) == 2:
        bs = logit_firth([[1.0, s] for s, _ in ts], [y for _, y in ts])
        m["S"] = lambda x, b=bs: (None if puntaje(x) is None else _sig(b[0] + b[1] * puntaje(x)))
    else:
        m["S"] = lambda x: None
    m["_senales"] = señales

    # L: logit de Firth con las cinco variables estandarizadas
    comp = [r for r in train if all(v in r["x"] for v in VARS) and all(v in lim for v in VARS)]
    if len(comp) > 20 and len({r["y"] for r in comp}) == 2:
        med = {v: fmean(clip(v, r["x"][v]) for r in comp) for v in VARS}
        de = {v: max(1e-9, pstdev([clip(v, r["x"][v]) for r in comp])) for v in VARS}
        z = lambda x: [1.0] + [(clip(v, x[v]) - med[v]) / de[v] for v in VARS]
        bl = logit_firth([z(r["x"]) for r in comp], [r["y"] for r in comp])
        m["L"] = lambda x, b=bl: (None if not all(v in x for v in VARS)
                                  else _sig(sum(bi * xi for bi, xi in zip(b, z(x)))))
        m["_coef"] = dict(zip(("constante",) + VARS, bl))
    else:
        m["L"] = lambda x: None
        m["_coef"] = {}

    def promedio(x):
        a, b = m["S"](x), m["L"](x)
        return None if a is None or b is None else (a + b) / 2
    m["P"] = promedio
    return m


def _predecir(train: list[dict], test: list[dict]) -> list[dict]:
    m = ajustar(train)
    return [{"pais": r["pais"], "anio": r["anio"], "y": r["y"], "p": {k: m[k](r["x"]) for k in MODELOS}}
            for r in test]


def dejar_pais_fuera(fs: list[dict]) -> list[dict]:
    out = []
    for iso in sorted({r["pais"] for r in fs}):
        test = [r for r in fs if r["pais"] == iso]
        train = [r for r in fs if r["pais"] != iso]
        if len({r["y"] for r in train}) == 2:
            out += _predecir(train, test)
    return out


def recursiva(fs: list[dict], desde: int = DESDE_RECURSIVA, hasta: int = HASTA_RECURSIVA) -> list[dict]:
    out = []
    for T in range(desde, hasta + 1):
        test = [r for r in fs if r["anio"] == T]
        train = [r for r in fs if r["anio"] <= T - HUECO]
        if test and len({r["y"] for r in train}) == 2:
            out += _predecir(train, test)
    return out


# ------------------------------------------------------------------ métricas
def auroc(p: list[float], y: list[int]) -> float | None:
    """AUROC por rangos (Mann-Whitney), con empates a la mitad."""
    n1 = sum(y)
    n0 = len(y) - n1
    if not n1 or not n0:
        return None
    orden = sorted(range(len(p)), key=lambda i: p[i])
    rangos = [0.0] * len(p)
    i = 0
    while i < len(orden):
        j = i
        while j + 1 < len(orden) and p[orden[j + 1]] == p[orden[i]]:
            j += 1
        for k in range(i, j + 1):
            rangos[orden[k]] = (i + j) / 2 + 1
        i = j + 1
    suma = sum(r for r, yy in zip(rangos, y) if yy == 1)
    return (suma - n1 * (n1 + 1) / 2) / (n1 * n0)


def _brier(xs: list[dict], k: str) -> float:
    return fmean((x["p"][k] - x["y"]) ** 2 for x in xs)


def _comunes(preds: list[dict]) -> list[dict]:
    return [x for x in preds if all(v is not None for v in x["p"].values())]


def metricas(preds: list[dict], reps: int = REPETICIONES, semilla: int = SEMILLA) -> dict:
    """Brier, BSS y AUROC de cada modelo en las filas donde todos predicen, con IC 95 % por bootstrap de países."""
    com = _comunes(preds)
    if not com or len({x["y"] for x in com}) < 2:
        return {"n": len(com)}
    por_pais: dict[str, list[dict]] = {}
    for x in com:
        por_pais.setdefault(x["pais"], []).append(x)
    claves = sorted(por_pais)

    def calc(xs):
        y = [x["y"] for x in xs]
        bi = _brier(xs, "ingenuo")
        out = {}
        for k in MODELOS:
            b = _brier(xs, k)
            out[k] = (b, 1 - b / bi if bi else None, auroc([x["p"][k] for x in xs], y) if k != "ingenuo" else None)
        return out

    obs = calc(com)
    rng = random.Random(semilla)
    sims = []
    for _ in range(reps):
        xs = [x for c in (rng.choice(claves) for _ in claves) for x in por_pais[c]]
        if len({x["y"] for x in xs}) == 2:
            sims.append(calc(xs))

    def ic(k, j):
        v = sorted(s[k][j] for s in sims if s[k][j] is not None)
        return (_pct(v, 2.5), _pct(v, 97.5)) if v else (None, None)

    res = {"n": len(com), "positivos": sum(x["y"] for x in com), "paises": len(claves), "modelos": {}}
    for k in MODELOS:
        b, bss, au = obs[k]
        res["modelos"][k] = {"brier": b, "bss": bss, "bss_ic": ic(k, 1) if k != "ingenuo" else (None, None),
                             "auroc": au, "auroc_ic": ic(k, 2) if k != "ingenuo" else (None, None)}
    return res


def util(m: dict) -> bool:
    lo_b, lo_a = m["bss_ic"][0], m["auroc_ic"][0]
    return lo_b is not None and lo_b > 0 and lo_a is not None and lo_a > 0.5


def decidir(loco: dict, rec: dict) -> dict:
    utiles = [k for k in ("S", "L", "P") if "modelos" in loco and "modelos" in rec
              and util(loco["modelos"][k]) and util(rec["modelos"][k])]
    elegido = min(utiles, key=lambda k: loco["modelos"][k]["brier"]) if utiles else None
    return {"utiles": utiles, "elegido": elegido}


# ------------------------------------------------------------------ tasas base
def _cumple(x: dict, cond: tuple) -> bool | None:
    v, signo, corte, _ = cond
    if v not in x:
        return None
    return x[v] < corte if signo < 0 else x[v] >= corte


def tasas_base(fs: list[dict], reps: int = REPETICIONES, semilla: int = SEMILLA) -> dict:
    """Frecuencia de y = 1 con y sin cada condición, y según cuántas se cumplen a la vez (filas completas)."""
    por_pais: dict[str, list[dict]] = {}
    for r in fs:
        por_pais.setdefault(r["pais"], []).append(r)
    claves = sorted(por_pais)
    rng = random.Random(semilla)
    muestras = [[r for c in (rng.choice(claves) for _ in claves) for r in por_pais[c]] for _ in range(reps)]

    def freq(rows, pred):
        sel = [r["y"] for r in rows if pred(r)]
        return (fmean(sel), len(sel), sum(sel)) if sel else (None, 0, 0)

    def con_ic(pred):
        f, n, k = freq(fs, pred)
        sims = sorted(v for v in (freq(s, pred)[0] for s in muestras) if v is not None)
        return {"frecuencia": f, "n": n, "crisis": k, "ic": (_pct(sims, 2.5), _pct(sims, 97.5)) if sims else (None, None)}

    out = {"total": con_ic(lambda r: True), "condiciones": [], "cuantas": []}
    for c in CONDICIONES:
        out["condiciones"].append({"variable": c[0], "texto": c[3],
                                   "si": con_ic(lambda r, c=c: _cumple(r["x"], c) is True),
                                   "no": con_ic(lambda r, c=c: _cumple(r["x"], c) is False)})
    completa = lambda r: all(v in r["x"] for v in VARS)
    cuenta = lambda r: sum(bool(_cumple(r["x"], c)) for c in CONDICIONES)
    for etiqueta, f in (("0", lambda n: n == 0), ("1", lambda n: n == 1), ("2 o más", lambda n: n >= 2)):
        out["cuantas"].append({"cuantas": etiqueta, **con_ic(lambda r, f=f: completa(r) and f(cuenta(r)))})
    return out


# ------------------------------------------------------------------ Bolivia
def bolivia_en_tiempo_real(panel: dict, fs: list[dict], modelo: str, anios: tuple = (2024, 2025),
                           reps: int = REPS_BANDA, semilla: int = SEMILLA) -> list[dict]:
    """Probabilidad para años de Bolivia que no entran en la evaluación, con el modelo entrenado sin Bolivia."""
    train = [r for r in fs if r["pais"] != "BOL"]
    xs = {a: variables(panel, "BOL", a) for a in anios}
    m = ajustar(train)
    por_pais: dict[str, list[dict]] = {}
    for r in train:
        por_pais.setdefault(r["pais"], []).append(r)
    claves = sorted(por_pais)
    rng = random.Random(semilla)
    sims = {a: [] for a in anios}
    for _ in range(reps):
        muestra = [r for c in (rng.choice(claves) for _ in claves) for r in por_pais[c]]
        if len({r["y"] for r in muestra}) < 2:
            continue
        mb = ajustar(muestra)
        for a in anios:
            p = mb[modelo](xs[a])
            if p is not None:
                sims[a].append(p)
    out = []
    for a in anios:
        p = m[modelo](xs[a])
        s = sorted(sims[a])
        out.append({"anio": a, "p": p, "banda": (_pct(s, BANDA[0]), _pct(s, BANDA[1])) if s else (None, None),
                    "x": xs[a], "faltan": [v for v in VARS if v not in xs[a]],
                    "condiciones": [c[3] for c in CONDICIONES if _cumple(xs[a], c)]})
    return out


def senales_bolivia(m: dict, x: dict) -> list[str]:
    return [NOMBRE_VAR[v] for v, s in m["_senales"].items() if v in x and _enciende(x[v], v, s["corte"])]


# ------------------------------------------------------------------ todo
def evaluar(panel: dict, reps: int = REPETICIONES, reps_banda: int = REPS_BANDA) -> dict:
    fs = filas(panel)
    loco_p, rec_p = dejar_pais_fuera(fs), recursiva(fs)
    loco, rec = metricas(loco_p, reps), metricas(rec_p, reps)
    dec = decidir(loco, rec)
    fs2 = filas(panel, "con_presion")
    sens = {"loco": metricas(dejar_pais_fuera(fs2), reps), "recursiva": metricas(recursiva(fs2), reps)}
    m_todo = ajustar(fs)
    modelo = dec["elegido"] or "P"
    tr = bolivia_en_tiempo_real(panel, fs, modelo, reps=reps_banda)
    m_sin_bol = ajustar([r for r in fs if r["pais"] != "BOL"])
    for x in tr:
        x["senales"] = senales_bolivia(m_sin_bol, x["x"])
    bol = [{"anio": x["anio"], "y": x["y"], "p": x["p"][modelo]} for x in loco_p if x["pais"] == "BOL"]
    return {"fecha": date.today().isoformat(), "filas": len(fs), "positivos": sum(r["y"] for r in fs),
            "paises": len({r["pais"] for r in fs}), "frecuencia": fmean(r["y"] for r in fs),
            "dejar_pais_fuera": loco, "recursiva": rec, "decision": dec, "sensibilidad": sens,
            "modelo_bolivia": modelo, "bolivia_historia": bol, "bolivia_tiempo_real": tr,
            "crisis_bolivia": fechas_crisis(panel, "BOL"),
            "senales": {v: s for v, s in m_todo["_senales"].items()}, "coeficientes": m_todo["_coef"],
            "tasas_base": tasas_base(fs, reps)}


# ------------------------------------------------------------------ salidas
def _n(v, d: int = 2) -> str:
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _min(s: str) -> str:
    """Primera letra en minúscula (sin tocar nombres propios como Firth)."""
    return s[:1].lower() + s[1:]


def _pc(v, d: int = 0) -> str:
    return "—" if v is None else _n(100 * v, d) + " %"


def informe(res: dict) -> str:
    L = ["# Alerta temprana con 30 países", "",
         "Generado a mano con `python -m engine.alerta_panel` (" + res["fecha"] + "). Reglas fijadas antes de correr los "
         "modelos (ver el código). Todas las cifras son **fuera de muestra**.", "",
         f"Pregunta: ¿empieza una crisis cambiaria en uno o dos años? {res['filas']} país-años de {res['paises']} países, "
         f"{res['positivos']} con una crisis por delante ({_pc(res['frecuencia'], 1)}, la tasa base).", ""]
    for clave, titulo in (("dejar_pais_fuera", "Dejando un país fuera"), ("recursiva", "Recursiva 2000-2023 (como en tiempo real)")):
        d = res[clave]
        if "modelos" not in d:
            L += [f"## {titulo}", "", "Sin datos suficientes.", ""]
            continue
        L += [f"## {titulo}", "", f"{d['n']} país-años donde todos los modelos predicen; {d['positivos']} positivos; "
              f"{d['paises']} países.", "",
              "| Modelo | Brier | Mejora sobre el ingenuo (BSS) [IC 95 %] | AUROC [IC 95 %] |", "|---|---|---|---|"]
        for k in MODELOS:
            m = d["modelos"][k]
            bss = "—" if k == "ingenuo" else f"{_n(m['bss'])} [{_n(m['bss_ic'][0])}; {_n(m['bss_ic'][1])}]"
            au = "no aplica" if m["auroc"] is None else f"{_n(m['auroc'])} [{_n(m['auroc_ic'][0])}; {_n(m['auroc_ic'][1])}]"
            L.append(f"| {NOMBRES[k]} | {_n(m['brier'], 4)} | {bss} | {au} |")
        L.append("")
    dec = res["decision"]
    L += ["## Decisión (regla fijada antes)", "",
          ("Útiles en las dos validaciones: " + ", ".join(NOMBRES[k] for k in dec["utiles"]) + f". **Segunda opinión: "
           f"{NOMBRES[dec['elegido']]}.**") if dec["elegido"] else
          "**Ningún modelo es útil en las dos validaciones**: no hay tarjeta de segunda opinión.", ""]
    s = res["sensibilidad"]
    L += ["## Sensibilidad: crisis cambiaria o presión cambiaria extrema", "",
          "| Modelo | BSS (dejar un país fuera) | AUROC (dejar un país fuera) | BSS (recursiva) | AUROC (recursiva) |",
          "|---|---|---|---|---|"]
    for k in ("S", "L", "P"):
        a, b = s["loco"].get("modelos", {}).get(k, {}), s["recursiva"].get("modelos", {}).get(k, {})
        L.append(f"| {NOMBRES[k]} | {_n(a.get('bss'))} | {_n(a.get('auroc'))} | {_n(b.get('bss'))} | {_n(b.get('auroc'))} |")
    tb = res["tasas_base"]
    L += ["", "## Tasas base: ¿con qué frecuencia vino una crisis en 1-2 años?", "",
          f"En todos los país-años: {_pc(tb['total']['frecuencia'], 1)} ({tb['total']['crisis']} de {tb['total']['n']}).", "",
          "| Condición en el año | Si se cumple | Si no se cumple |", "|---|---|---|"]
    for c in tb["condiciones"]:
        f = lambda z: f"{_pc(z['frecuencia'], 1)} [{_pc(z['ic'][0])}; {_pc(z['ic'][1])}] ({z['crisis']} de {z['n']})"
        L.append(f"| {c['texto'][0].upper() + c['texto'][1:]} | {f(c['si'])} | {f(c['no'])} |")
    L += ["", "| Condiciones cumplidas a la vez | Frecuencia [IC 95 %] |", "|---|---|"]
    for c in tb["cuantas"]:
        L.append(f"| {c['cuantas']} | {_pc(c['frecuencia'], 1)} [{_pc(c['ic'][0])}; {_pc(c['ic'][1])}] ({c['crisis']} de {c['n']}) |")
    L += ["", f"## Bolivia (modelo: {NOMBRES[res['modelo_bolivia']]}, entrenado sin Bolivia)", "",
          "Crisis cambiarias fechadas: " + ", ".join(map(str, res["crisis_bolivia"])) + ".", "",
          "| Año | Probabilidad de crisis en 1-2 años | ¿Vino? |", "|---|---|---|"]
    for x in res["bolivia_historia"]:
        if x["p"] is not None:
            L.append(f"| {x['anio']} | {_pc(x['p'])} | {'sí' if x['y'] else 'no'} |")
    L += ["", "Antes de 2026 (no entra en las métricas: 2026 es provisional):", ""]
    for x in res["bolivia_tiempo_real"]:
        L.append(f"- Con los datos de {x['anio']}: {_pc(x['p'])} [banda del 90 %: {_pc(x['banda'][0])} a "
                 f"{_pc(x['banda'][1])}]" + (f"; condiciones: {', '.join(x['condiciones'])}" if x["condiciones"] else "")
                 + (f"; sin dato de {', '.join(_min(NOMBRE_VAR[v]) for v in x['faltan'])}" if x["faltan"] else "") + ".")
    L += ["", "## Cómo leer esto", "",
          "- **Brier**: error cuadrático de la probabilidad (0 = perfecto). **BSS** > 0: le gana a decir siempre la tasa base.",
          "- **AUROC**: probabilidad de que un país-año con crisis por delante reciba más riesgo que uno sin ella (0,5 = azar).",
          "- Los intervalos sortean países enteros, porque los años de un mismo país se parecen entre sí.",
          "- Los datos son los de hoy del Banco Mundial y del FMI, no los que se conocían en cada año.", ""]
    return "\n".join(L)


def _grafico_tasas(tb: dict) -> str:
    """Puntos con intervalo: frecuencia de crisis con y sin cada condición, y la tasa de todo el panel."""
    W, izq, der, fila = 640, 12, 70, 46
    filas_ = tb["condiciones"]
    H = 34 + fila * len(filas_)
    xmax = 0.45
    X = lambda v: izq + (W - izq - der) * min(v, xmax) / xmax
    base = tb["total"]["frecuencia"]
    g = [f'<line class="ap-grid" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="22" y2="{H - 4}"/>'
         f'<text class="ap-eje" x="{X(v):.1f}" y="14" text-anchor="middle">{int(v * 100)} %</text>' for v in (0, .1, .2, .3, .4)]
    g.append(f'<line class="ap-base" x1="{X(base):.1f}" x2="{X(base):.1f}" y1="22" y2="{H - 4}"/>')
    for i, c in enumerate(filas_):
        y0 = 34 + fila * i
        yd = y0 + 20
        g.append(f'<text class="ap-etq" x="{izq}" y="{y0 + 4}">{c["texto"][0].upper() + c["texto"][1:]}</text>')
        si, no = c["si"], c["no"]
        if si["frecuencia"] is None or no["frecuencia"] is None:
            continue
        g.append(f'<line class="ap-une" x1="{X(no["frecuencia"]):.1f}" x2="{X(si["frecuencia"]):.1f}" y1="{yd}" y2="{yd}"/>')
        for z, cl in ((no, "ap-no"), (si, "ap-si")):
            lo, hi = z["ic"]
            if lo is not None:
                g.append(f'<line class="ap-ic {cl}" x1="{X(lo):.1f}" x2="{X(hi):.1f}" y1="{yd}" y2="{yd}"/>')
            quien = "Cuando se cumple" if cl == "ap-si" else "Cuando no se cumple"
            g.append(f'<circle class="{cl}" cx="{X(z["frecuencia"]):.1f}" cy="{yd}" r="5"><title>{quien}: '
                     f'{_pc(z["frecuencia"], 1)} ({z["crisis"]} de {z["n"]} país-años; IC 95 %: {_pc(lo)} a {_pc(hi)})</title></circle>')
        g.append(f'<text class="ap-val" x="{X(max(si["frecuencia"], si["ic"][1] or 0)) + 6:.1f}" y="{yd + 4}">'
                 f'{_pc(si["frecuencia"], 0)}</text>')
    return (f'<svg class="ap-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="ap-t1">'
            f'<title id="ap-t1">Frecuencia con que empezó una crisis cambiaria en uno o dos años, con y sin cada condición</title>'
            + "".join(g) + "</svg>")


def _grafico_bolivia(res: dict, vino_2026: bool) -> str:
    """Probabilidad que daba el modelo (sin ver a Bolivia), año por año, con las crisis marcadas."""
    W, H, izq, der, arr, aba = 640, 230, 34, 14, 14, 40
    a0, a1, ymax = 1974, 2027, 0.6
    X = lambda a: izq + (W - izq - der) * (a - a0) / (a1 - a0)
    Y = lambda v: arr + (H - arr - aba) * (1 - min(v, ymax) / ymax)
    pts = [x for x in res["bolivia_historia"] if x["p"] is not None]
    g = []
    for v in (0, .2, .4, .6):
        g.append(f'<line class="ap-grid" x1="{izq}" x2="{W - der}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                 f'<text class="ap-eje" x="{izq - 4}" y="{Y(v) + 4:.1f}" text-anchor="end">{int(v * 100)}</text>')
    for a in range(1980, 2030, 10):
        g.append(f'<text class="ap-eje" x="{X(a):.1f}" y="{H - aba + 16}" text-anchor="middle">{a}</text>')
    base = res["frecuencia"]
    g.append(f'<line class="ap-base" x1="{izq}" x2="{W - der}" y1="{Y(base):.1f}" y2="{Y(base):.1f}"/>'
             f'<text class="ap-eje" x="{izq + 4}" y="{Y(base) - 5:.1f}">tasa base {_pc(base, 0)}</text>')
    for c in res["crisis_bolivia"]:
        if a0 <= c <= a1:
            g.append(f'<rect class="crisis-ap" x="{X(c) - 4:.1f}" y="{H - aba + 22}" width="8" height="10" rx="2">'
                     f'<title>Crisis cambiaria de {c}</title></rect>')
    if vino_2026:
        g.append(f'<rect class="crisis-ap prov" x="{X(2026) - 4:.1f}" y="{H - aba + 22}" width="8" height="10" rx="2">'
                 f'<title>2026: crisis cambiaria provisional (el año no cerró)</title></rect>')
    tramos, act = [], []
    for x in pts:
        if act and x["anio"] != act[-1]["anio"] + 1:
            tramos.append(act)
            act = []
        act.append(x)
    if act:
        tramos.append(act)
    for tr in tramos:
        d = " ".join(f'{"M" if i == 0 else "L"}{X(x["anio"]):.1f},{Y(x["p"]):.1f}' for i, x in enumerate(tr))
        g.append(f'<path class="ap-linea" d="{d}"/>')
    for x in pts:
        g.append(f'<circle class="ap-hit" cx="{X(x["anio"]):.1f}" cy="{Y(x["p"]):.1f}" r="7"><title>Con los datos de '
                 f'{x["anio"]}: {_pc(x["p"])} de crisis en {x["anio"] + 1}-{x["anio"] + 2}'
                 f'{" (vino)" if x["y"] else ""}</title></circle>')
    for x in res["bolivia_tiempo_real"]:
        if x["p"] is None:
            continue
        lo, hi = x["banda"]
        g.append(f'<line class="ap-ic ap-si" x1="{X(x["anio"]):.1f}" x2="{X(x["anio"]):.1f}" y1="{Y(lo):.1f}" y2="{Y(hi):.1f}"/>'
                 f'<circle class="ap-si" cx="{X(x["anio"]):.1f}" cy="{Y(x["p"]):.1f}" r="4.5"><title>Con los datos de '
                 f'{x["anio"]}: {_pc(x["p"])} (banda del 90 %: {_pc(lo)} a {_pc(hi)})</title></circle>'
                 f'<text class="ap-val" x="{X(x["anio"]) - 8:.1f}" y="{Y(hi) - 6:.1f}" text-anchor="end">'
                 f'{x["anio"]}: {_pc(x["p"])}</text>')
    pico = max((x for x in pts if x["y"]), key=lambda x: x["p"], default=None)
    if pico:
        g.append(f'<text class="ap-val" x="{X(pico["anio"]) + 7:.1f}" y="{Y(pico["p"]) - 4:.1f}">'
                 f'{pico["anio"]}: {_pc(pico["p"])}</text>')
    return (f'<svg class="ap-svg" viewBox="0 0 {W} {H}" role="img" aria-labelledby="ap-t2">'
            f'<title id="ap-t2">Bolivia: probabilidad de una crisis cambiaria en uno o dos años según el modelo de 30 países</title>'
            + "".join(g) + "</svg>")


ESTILO = """<style>
.ap-svg{width:100%;max-width:680px;height:auto;display:block;margin:.6rem 0}
.ap-svg text{font-size:12px;fill:var(--text-secondary);paint-order:stroke;stroke:var(--bg);stroke-width:4px;stroke-linejoin:round} .ap-svg .ap-eje{fill:var(--text-muted);font-size:11px}
.ap-svg .ap-val{fill:var(--text-primary);font-weight:600}
.ap-grid{stroke:var(--line);stroke-width:1} .ap-base{stroke:var(--text-muted);stroke-width:1.5;stroke-dasharray:4 3}
.ap-une{stroke:var(--line);stroke-width:2} .ap-ic{stroke-width:2;stroke-linecap:round;opacity:.45}
circle.ap-si{fill:var(--series-1);stroke:var(--surface-1);stroke-width:2} line.ap-si{stroke:var(--series-1)}
circle.ap-no{fill:var(--none);stroke:var(--surface-1);stroke-width:2} line.ap-no{stroke:var(--none)}
.ap-linea{fill:none;stroke:var(--series-1);stroke-width:2;stroke-linejoin:round}
.ap-hit{fill:transparent} .ap-hit:hover{fill:var(--series-1);opacity:.35}
.crisis-ap{fill:var(--critical)} .crisis-ap.prov{fill:transparent;stroke:var(--critical);stroke-width:1.5;stroke-dasharray:3 2}
.ap-leyenda{display:flex;gap:1rem;flex-wrap:wrap;font-size:.85rem;color:var(--text-secondary);margin:.2rem 0}
.ap-leyenda i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:.35rem;vertical-align:-1px}
</style>"""


def html(res: dict | None, provisional: dict | None = None, enlace_informe: str = "") -> str:
    """Sección "¿Se puede anticipar una crisis?" para "Cómo se calcula"."""
    from html import escape as E
    if not res or "modelos" not in res.get("dejar_pais_fuera", {}):
        return ""
    lo, rc, dec, tb = res["dejar_pais_fuera"]["modelos"], res["recursiva"]["modelos"], res["decision"], res["tasas_base"]
    vino = bool(provisional and provisional.get("cumple")) or 2026 in res["crisis_bolivia"]
    mejor = max(("S", "L", "P"), key=lambda k: lo[k]["auroc"] or 0)
    if dec["elegido"]:
        veredicto = (f"<b>{E(NOMBRES[dec['elegido']])} pasa la prueba en las dos validaciones</b>: es la segunda opinión "
                     "que aparece en Hoy (no vota en el índice).")
    else:
        veredicto = ("<b>Ninguno pasa la prueba fijada de antemano.</b> Para pasar, un modelo tenía que ganarle a la "
                     "tasa base con un margen que no pudiera deberse al azar, y ordenar los casos mejor que una moneda, "
                     f"tanto al dejar un país fuera como en tiempo real. El mejor, {E(_min(NOMBRES[mejor]))}, ordena "
                     f"bien al dejar un país fuera (AUROC {_n(lo[mejor]['auroc'])}, donde 0,5 es azar), pero su mejora "
                     f"sobre la tasa base podría ser cero, y en tiempo real (2000-2023) baja a {_n(rc[mejor]['auroc'])}. "
                     "Por eso <b>no hay tarjeta de \"segunda opinión\"</b> en Hoy.")
    filas_t = "".join(
        f"<tr><td>{E(NOMBRES[k])}</td><td class=\"n\">{_n(lo[k]['bss'])} <span class=\"sub\">[{_n(lo[k]['bss_ic'][0])}; "
        f"{_n(lo[k]['bss_ic'][1])}]</span></td><td class=\"n\">{_n(lo[k]['auroc'])} <span class=\"sub\">[{_n(lo[k]['auroc_ic'][0])}; "
        f"{_n(lo[k]['auroc_ic'][1])}]</span></td><td class=\"n\">{_n(rc[k]['bss'])}</td><td class=\"n\">{_n(rc[k]['auroc'])}</td></tr>"
        for k in ("S", "L", "P"))
    cond = {c["variable"]: c for c in tb["condiciones"]}
    inf, res_ = cond["inflacion"], cond["var_reservas"]
    cu = {c["cuantas"]: c for c in tb["cuantas"]}
    tr = [x for x in res["bolivia_tiempo_real"] if x["p"] is not None]
    faltan = [x for x in res["bolivia_tiempo_real"] if x["p"] is None]
    hist = {x["anio"]: x for x in res["bolivia_historia"]}
    frase_bol = ""
    if 1980 in hist and hist[1980]["p"] is not None:
        frase_bol += (f"Antes de la crisis de 1982, con los datos de 1980 daba {_pc(hist[1980]['p'])}, más del doble de la "
                      "tasa base. ")
    for x in tr:
        frase_bol += (f"Con los datos de {x['anio']} daba <b>{_pc(x['p'])}</b> (banda del 90 %: {_pc(x['banda'][0])} a "
                      f"{_pc(x['banda'][1])}), con {', '.join(x['condiciones']) or 'ninguna condición'}"
                      + (": la crisis llegó en 2026 (provisional). " if vino else ". "))
    for x in faltan:
        frase_bol += (f"Con los datos de {x['anio']} todavía no se puede calcular: al Banco Mundial le faltan datos de ese "
                      f"año para {' y '.join(_min(NOMBRE_VAR[v]) for v in x['faltan'])}. ")
    altas = [x["anio"] for x in res["bolivia_historia"] if x["p"] is not None and x["p"] > 0.5 and not x["y"]]
    nota_altas = ""
    if altas and set(altas) <= {1984, 1985, 1986}:
        nota_altas = (f" Con los datos de {' y '.join(map(str, altas))} el modelo daba más de 50 % por la hiperinflación, y no "
                      "vino una crisis cambiaria en los dos años siguientes: la estabilización de agosto de 1985 frenó el dólar.")
    elif altas:
        nota_altas = f" Falsas alarmas de más de 50 %: {', '.join(map(str, altas))}."
    tabla_tb = "".join(
        f"<tr><td>{E(c['texto'][0].upper() + c['texto'][1:])}</td><td class=\"n\">{_pc(c['si']['frecuencia'], 1)} "
        f"<span class=\"sub\">({c['si']['crisis']} de {c['si']['n']})</span></td><td class=\"n\">{_pc(c['no']['frecuencia'], 1)} "
        f"<span class=\"sub\">({c['no']['crisis']} de {c['no']['n']})</span></td></tr>" for c in tb["condiciones"])
    tabla_bol = "".join(f"<tr><td>{x['anio']}</td><td class=\"n\">{_pc(x['p'])}</td><td>{'sí' if x['y'] else 'no'}</td></tr>"
                        for x in res["bolivia_historia"] if x["p"] is not None)
    return f"""{ESTILO}
<h2 id="alerta">¿Se puede anticipar una crisis cambiaria? La prueba con 30 países</h2>
<p>Con Bolivia sola hay muy pocas crisis para saber si un modelo avisa de verdad. Por eso probamos tres modelos de
alerta temprana en {res['paises']} países ({res['filas']} país-años), con las crisis fechadas por nuestra regla. La pregunta:
<b>¿empieza una crisis cambiaria en uno o dos años?</b> Las variables son cinco: las reservas en meses de importaciones,
su cambio en el año, la apreciación real del tipo de cambio en tres años, la inflación y la cuenta corriente. Cada país
se predice con un modelo que nunca lo vio, y las reglas que deciden se fijaron <b>antes</b> de ver los resultados.</p>
<p>{veredicto}</p>
<details><summary>Ver la tabla de los modelos</summary>
<table><thead><tr><th>Modelo</th><th>Mejora sobre la tasa base, dejando un país fuera [IC 95 %]</th><th>AUROC, dejando un país fuera [IC 95 %]</th>
<th>Mejora, en tiempo real</th><th>AUROC, en tiempo real</th></tr></thead><tbody>{filas_t}</tbody></table></details>
<h3>Lo que sí se aprende: las tasas base</h3>
<p>En el {_pc(tb['total']['frecuencia'], 0)} de los país-años empezó una crisis cambiaria en uno o dos años. Con
inflación de 20 % o más fue el <b>{_pc(inf['si']['frecuencia'], 0)}</b> (sin ella, {_pc(inf['no']['frecuencia'], 0)}); con
reservas que cayeron más de 20 % en el año, el <b>{_pc(res_['si']['frecuencia'], 0)}</b>. Con dos o más de estas condiciones a
la vez, el {_pc(cu['2 o más']['frecuencia'], 0)}; con ninguna, el {_pc(cu['0']['frecuencia'], 0)}. Son frecuencias del
pasado, no probabilidades para el año que viene: incluso con las peores condiciones, la mayoría de las veces la crisis
no llegó en esos dos años.</p>
<div class="ap-leyenda"><span><i style="background:var(--series-1)"></i>Cuando se cumple la condición</span>
<span><i style="background:var(--none)"></i>Cuando no se cumple</span><span>– – tasa de todo el panel</span></div>
{_grafico_tasas(tb)}
<details><summary>Ver la tabla de tasas base</summary><table><thead><tr><th>Condición en el año</th><th>Si se cumple</th>
<th>Si no se cumple</th></tr></thead><tbody>{tabla_tb}</tbody></table></details>
<h3>¿Qué decía de Bolivia?</h3>
<p>El modelo ({E(_min(NOMBRES[res['modelo_bolivia']]))}) se entrenó con los otros 29 países, sin ver a Bolivia.
{frase_bol}No es una prueba del modelo: es un solo caso, y el modelo no pasó la prueba general.</p>
{_grafico_bolivia(res, vino)}
<p class="sub">Línea: probabilidad que daba cada año. Marcas rojas abajo: crisis cambiarias (2026 con borde punteado: provisional).
Faltan los años de crisis y los dos siguientes, y los años sin datos.{nota_altas}</p>
<details><summary>Ver la tabla de Bolivia</summary><table><thead><tr><th>Datos de</th><th>Probabilidad de crisis en 1-2 años</th>
<th>¿Vino?</th></tr></thead><tbody>{tabla_bol}</tbody></table></details>
<p class="sub">Los datos son los de hoy del Banco Mundial y del FMI, no los que se conocían en cada año. Los intervalos
sortean países enteros, porque los años de un mismo país se parecen. El índice no cambia con esto: se revisa en junio de 2027.
{f'<a href="{E(enlace_informe)}">Informe completo</a>.' if enlace_informe else ''}</p>
"""


def leer(ruta: str = RESULTADO) -> dict | None:
    if not os.path.exists(ruta):
        return None
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar(res: dict, ruta: str = RESULTADO, ruta_informe: str = INFORME) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    with open(ruta_informe, "w", encoding="utf-8") as f:
        f.write(informe(res))


if __name__ == "__main__":
    from collectors import panel as panel_paises
    import time
    t0 = time.time()
    res = evaluar(panel_paises.leer())
    guardar(res)
    print(f"listo en {time.time() - t0:.0f} s: {RESULTADO}")
