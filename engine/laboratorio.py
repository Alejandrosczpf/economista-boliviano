"""Laboratorio de pronósticos frente al ingenuo (sesión 30).

Pregunta: ¿algún modelo simple pronostica mejor que el ingenuo ("mañana igual que hoy")? En economía la respuesta
suele ser "no", y conviene saberlo antes de creerle a un pronóstico. Autorizado por el usuario el 19-dic-2026:
pronósticos con su banda, fuera de muestra y con registro de aciertos.

Reglas fijadas ANTES de calcular (19-dic-2026). Si se cambian después, anotarlo aquí y publicar las dos versiones.

Objetivos (OBJETIVOS), con la escala en que se pronostica y se mide el error:
 - Crecimiento del PIB real (Banco Mundial, anual desde 1961), en %; horizonte 1 año.
 - Inflación (Banco Mundial, anual desde 1960), como 100 × ln(1 + inflación/100): así la hiperinflación de 1985 no
   se come todo el promedio; horizonte 1 año.
 - Reservas internacionales del BCB (mensual desde 2002), como 100 × ln(RIN); horizontes 1, 3 y 12 meses.
 - Dólar paralelo (diario desde ago-2024), como 100 × ln(precio); horizontes 1 y 30 días.

En reservas y paralelo, un error de 1 equivale a cerca de 1 %.

Modelos:
 - Ingenuo: el último valor.
 - Suavizado exponencial simple: alfa de 0,05 a 1 (de a 0,05) que minimiza el error de un paso en el entrenamiento.
 - AR(p): con constante, por mínimos cuadrados; p por AIC (hasta 3 en anuales, 6 en mensuales y 7 en diarios), con
   la misma muestra para comparar. En reservas y paralelo se modela el cambio (la serie tiene tendencia) y se suma.
   Pronóstico de varios pasos: se itera.
 - VAR(1): solo para el par anual PIB e inflación (las otras series no tienen pareja con la misma frecuencia y
   largo).
 - Promedio: media simple de los modelos anteriores, sin el ingenuo.

Prueba fuera de muestra: ventana que crece; en cada origen se usan solo los datos hasta ese día. Primer origen:
1990 en las anuales, dic-2009 en reservas y el día 366 en el paralelo. Los parámetros se reestiman en cada origen en
las anuales, cada 6 orígenes en reservas y cada 30 en el paralelo (por tiempo de cálculo).

Medidas: MASE (error absoluto medio dividido por el error absoluto medio del ingenuo de un paso en el primer
entrenamiento; menor es mejor) y la razón de errores frente al ingenuo del mismo horizonte.
Un modelo LE GANA al ingenuo si su error absoluto medio es menor Y la prueba de Diebold-Mariano (pérdida absoluta,
varianza de Newey-West con h-1 rezagos y corrección de Harvey, Leybourne y Newbold) da p < 0,05 de un lado.

Banda: del 80 %, con los cuantiles 10 y 90 de los errores fuera de muestra de ese modelo y horizonte.
Registro: el robot anota una vez por mes el próximo pronóstico de cada modelo (data/laboratorio/registro.csv, nunca
se reescribe) y, cuando llega el dato, su error.

Agregado el 20-dic-2026, ANTES de calcularlo (no cambia nada de lo anterior): la inflación a 12 meses MENSUAL desde
1988, calculada con el índice de precios del INE que publica el Banco Mundial (Global Economic Monitor, CC BY 4.0;
coincide con la cifra del INE en todos los meses que se pueden comparar). Como 100 × ln(1 + inflación/100);
horizontes 1, 3 y 12 meses; AR hasta 6 rezagos sobre la tasa (no sobre su cambio); primer origen ene-2000;
parámetros cada 6 orígenes. El 19-dic solo había 11 meses de esa serie; ahora hay casi 40 años de datos reales.
Los meses que el GEM todavía no publica se completan con la inflación a 12 meses del INE que lee el robot
(inflacion_12m): es la misma cifra (comprobado mes a mes donde se superponen).
"""
from __future__ import annotations

import csv
import json
import math
import os
from datetime import date, timedelta
from types import SimpleNamespace

from engine.evaluacion import _resolver
from pipeline.store import RAIZ

CARPETA = os.path.join(RAIZ, "data", "laboratorio")
REGISTRO = os.path.join(CARPETA, "registro.csv")
SALIDA = os.path.join(RAIZ, "site", "laboratorio.json")
INFORME = os.path.join(RAIZ, "reports", "laboratorio.md")

ALFAS = [round(0.05 * i, 2) for i in range(1, 21)]
NIVEL = 0.05
OBJETIVOS = [
    {"id": "pib", "serie": "wb_pib_crec", "nombre": "Crecimiento del PIB real", "unidad": "%", "frecuencia": "anual",
     "transformacion": "nivel", "diferencias": False, "horizontes": [1], "max_p": 3, "desde": "1990", "cada": 1,
     "fuente": "Banco Mundial NY.GDP.MKTP.KD.ZG"},
    {"id": "inflacion", "serie": "wb_inflacion", "nombre": "Inflación", "unidad": "%", "frecuencia": "anual",
     "transformacion": "log_tasa", "diferencias": False, "horizontes": [1], "max_p": 3, "desde": "1990", "cada": 1,
     "fuente": "Banco Mundial FP.CPI.TOTL.ZG"},
    {"id": "rin", "serie": "rin", "nombre": "Reservas internacionales del BCB", "unidad": "millones de USD",
     "frecuencia": "mensual", "transformacion": "log", "diferencias": True, "horizontes": [1, 3, 12], "max_p": 6,
     "desde": "2009-12", "cada": 6, "fuente": "BCB"},
    {"id": "paralelo", "serie": "paralelo", "nombre": "Dólar paralelo", "unidad": "Bs por dólar",
     "frecuencia": "diaria", "transformacion": "log", "diferencias": True, "horizontes": [1, 30], "max_p": 7,
     "desde": 366, "cada": 30, "fuente": "paralelo.bo"},
    {"id": "inflacion_12m", "serie": "gem_ipc", "derivar": "tasa_12m", "nombre": "Inflación a 12 meses (mensual)",
     "unidad": "%", "frecuencia": "mensual", "transformacion": "log_tasa", "diferencias": False,
     "horizontes": [1, 3, 12], "max_p": 6, "desde": "2000-01", "cada": 6, "completar": "inflacion_12m",
     "fuente": "INE, vía Banco Mundial GEM CPTOTNSXN (y el INE para los últimos meses)"},
]
MODELOS = {"ingenuo": "Ingenuo (el último valor)", "ses": "Suavizado exponencial", "ar": "AR(p)", "var": "VAR(1)",
           "promedio": "Promedio de modelos"}


# ---------- transformaciones ----------

def transformar(v: float, t: str) -> float | None:
    if t == "nivel":
        return v
    if t == "log_tasa":
        return 100 * math.log(1 + v / 100) if v > -100 else None
    return 100 * math.log(v) if v > 0 else None


def destransformar(y: float, t: str) -> float:
    if t == "nivel":
        return y
    if t == "log_tasa":
        return 100 * (math.exp(y / 100) - 1)
    return math.exp(y / 100)


def preparar(obs: list, obj: dict, extra: list | None = None) -> tuple[list[str], list[float]]:
    """Fechas y valores transformados, en orden; las anuales se rotulan con el año.
    extra: la serie con que se completan los meses que faltan al final (obj['completar'])."""
    fs, ys = [], []
    if obj.get("derivar") == "tasa_12m":   # de un índice mensual a la variación de 12 meses
        idx = {o.fecha[:7]: o.valor for o in obs or []}
        tasas = {f: 100 * (v / idx[f"{int(f[:4]) - 1}{f[4:]}"] - 1)
                 for f, v in sorted(idx.items()) if idx.get(f"{int(f[:4]) - 1}{f[4:]}")}
        if tasas:
            ultimo = max(tasas)
            for o in extra or []:
                if o.fecha[:7] > ultimo:
                    tasas[o.fecha[:7]] = o.valor
        obs = [SimpleNamespace(fecha=f + "-28", valor=v) for f, v in sorted(tasas.items())]
    for o in sorted(obs or [], key=lambda o: o.fecha):
        y = transformar(o.valor, obj["transformacion"])
        if y is None:
            continue
        fs.append(o.fecha[:4] if obj["frecuencia"] == "anual" else o.fecha[:7] if obj["frecuencia"] == "mensual" else o.fecha)
        ys.append(y)
    return fs, ys


# ---------- modelos ----------

def ses_ajustar(y: list[float]) -> float:
    mejor, alfa_m = None, 1.0
    for a in ALFAS:
        l, sse = y[0], 0.0
        for v in y[1:]:
            sse += (v - l) ** 2
            l = a * v + (1 - a) * l
        if mejor is None or sse < mejor - 1e-12:
            mejor, alfa_m = sse, a
    return alfa_m


def ses_nivel(y: list[float], a: float) -> float:
    l = y[0]
    for v in y[1:]:
        l = a * v + (1 - a) * l
    return l


def _ols(X: list[list[float]], y: list[float]) -> tuple[list[float], float] | None:
    k = len(X[0])
    if len(X) <= k + 1:
        return None
    XtX = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    Xty = [sum(r[i] * v for r, v in zip(X, y)) for i in range(k)]
    try:
        b = _resolver(XtX, Xty)
    except (ZeroDivisionError, ValueError):
        return None
    ssr = sum((v - sum(bi * xi for bi, xi in zip(b, r))) ** 2 for r, v in zip(X, y))
    return b, ssr


def ar_ajustar(z: list[float], max_p: int) -> dict | None:
    """AR(p) con constante; p por AIC con la misma muestra (la que deja max_p rezagos)."""
    mejor = None
    for p in range(1, max_p + 1):
        X = [[1.0] + [z[t - i] for i in range(1, p + 1)] for t in range(max_p, len(z))]
        r = _ols(X, z[max_p:])
        if not r:
            continue
        n = len(X)
        aic = n * math.log(max(r[1], 1e-12) / n) + 2 * (p + 1)
        if mejor is None or aic < mejor["aic"]:
            mejor = {"p": p, "b": r[0], "aic": aic}
    return mejor


def ar_pronosticar(z: list[float], m: dict, h: int) -> list[float]:
    hist, out = list(z), []
    for _ in range(h):
        v = m["b"][0] + sum(m["b"][i] * hist[-i] for i in range(1, m["p"] + 1))
        out.append(v)
        hist.append(v)
    return out


def var_ajustar(Z: list[list[float]]) -> list[list[float]] | None:
    """VAR(1) con constante: una ecuación por variable."""
    X = [[1.0] + Z[t - 1] for t in range(1, len(Z))]
    eqs = []
    for j in range(len(Z[0])):
        r = _ols(X, [Z[t][j] for t in range(1, len(Z))])
        if not r:
            return None
        eqs.append(r[0])
    return eqs


def var_pronosticar(Z: list[list[float]], eqs: list[list[float]], h: int) -> list[list[float]]:
    z, out = Z[-1], []
    for _ in range(h):
        z = [b[0] + sum(bi * zi for bi, zi in zip(b[1:], z)) for b in eqs]
        out.append(z)
    return out


# ---------- estadística ----------

def _betacf(a: float, b: float, x: float) -> float:
    qab, qap, qam, c, d = a + b, a + 1, a - 1, 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        dl = d * c
        h *= dl
        if abs(dl - 1) < 3e-14:
            break
    return h


def _beta_inc(a: float, b: float, x: float) -> float:
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_cdf(t: float, gl: int) -> float:
    cola = 0.5 * _beta_inc(gl / 2, 0.5, gl / (gl + t * t))
    return 1 - cola if t > 0 else cola


def diebold_mariano(e_mod: list[float], e_ing: list[float], h: int) -> dict | None:
    """Pérdida absoluta. p de un lado: que el modelo tenga MENOS error que el ingenuo. Corrección HLN."""
    d = [abs(a) - abs(b) for a, b in zip(e_mod, e_ing)]
    n = len(d)
    if n < 8:
        return None
    m = sum(d) / n
    g = [sum((d[t] - m) * (d[t - k] - m) for t in range(k, n)) / n for k in range(h)]
    v = g[0] + 2 * sum(g[1:])
    if v <= 0:
        v = g[0]
    if v <= 0:
        return {"estadistico": 0.0, "p": 0.5, "n": n}
    hln = math.sqrt(max((n + 1 - 2 * h + h * (h - 1) / n) / n, 1e-12))
    est = m / math.sqrt(v / n) * hln
    return {"estadistico": est, "p": t_cdf(est, n - 1), "n": n}


def cuantil(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    pos = q * (len(s) - 1)
    i = int(pos)
    return s[i] + (s[min(i + 1, len(s) - 1)] - s[i]) * (pos - i)


# ---------- prueba fuera de muestra ----------

def _primer_origen(fs: list[str], desde) -> int:
    if isinstance(desde, int):
        return desde - 1
    return next((i for i, f in enumerate(fs) if f >= desde), len(fs))


def pronosticos(y: list[float], obj: dict, ajuste: dict | None, h: int, extra: dict | None = None) -> dict:
    """Pronóstico a h pasos desde el último dato de y, con los parámetros de `ajuste` (de este u otro origen)."""
    out = {"ingenuo": y[-1]}
    if ajuste:
        out["ses"] = ses_nivel(y, ajuste["alfa"])
        if ajuste.get("ar"):
            z = [b - a for a, b in zip(y, y[1:])] if obj["diferencias"] else y
            if len(z) > ajuste["ar"]["p"]:
                f = ar_pronosticar(z, ajuste["ar"], h)
                out["ar"] = y[-1] + sum(f) if obj["diferencias"] else f[-1]
    if extra is not None:
        out["var"] = extra
    otros = [v for k, v in out.items() if k != "ingenuo"]
    if otros:
        out["promedio"] = sum(otros) / len(otros)
    return out


def ajustar(y: list[float], obj: dict) -> dict:
    z = [b - a for a, b in zip(y, y[1:])] if obj["diferencias"] else y
    return {"alfa": ses_ajustar(y), "ar": ar_ajustar(z, obj["max_p"])}


def evaluar_objetivo(fs: list[str], ys: list[float], obj: dict, par: tuple[list[str], list[float]] | None = None) -> dict:
    """par: la otra serie del VAR (fechas y valores transformados), solo en las anuales."""
    t0 = _primer_origen(fs, obj["desde"])
    escala_base = ys[: t0 + 1]
    escala = sum(abs(b - a) for a, b in zip(escala_base, escala_base[1:])) / max(1, len(escala_base) - 1)
    pz = dict(zip(*par)) if par else {}
    errores = {h: {} for h in obj["horizontes"]}
    pares = {h: [] for h in obj["horizontes"]}
    ajuste, var_eqs = None, None
    for t in range(t0, len(ys)):
        if (t - t0) % obj["cada"] == 0:
            ajuste = ajustar(ys[: t + 1], obj)
            if par:
                Z = [[ys[i], pz[fs[i]]] for i in range(t + 1) if fs[i] in pz]
                var_eqs = var_ajustar(Z) if len(Z) > 6 else None
        for h in obj["horizontes"]:
            if t + h >= len(ys):
                continue
            extra = None
            if var_eqs:
                Z = [[ys[i], pz[fs[i]]] for i in range(t + 1) if fs[i] in pz]
                if Z and fs[t] in pz:
                    extra = var_pronosticar(Z, var_eqs, h)[-1][0]
            f = pronosticos(ys[: t + 1], obj, ajuste, h, extra)
            real = ys[t + h]
            for k, v in f.items():
                errores[h].setdefault(k, []).append(real - v)
            pares[h].append({"origen": fs[t], "objetivo": fs[t + h], "real": real, **{k: f[k] for k in f}})
    res = {}
    for h, em in errores.items():
        ing = em.get("ingenuo", [])
        mae_ing = sum(map(abs, ing)) / len(ing) if ing else None
        filas = {}
        for k, e in em.items():
            if len(e) != len(ing):
                continue  # el VAR puede faltar en algún origen: solo se compara con la misma muestra
            mae = sum(map(abs, e)) / len(e)
            dm = None if k == "ingenuo" else diebold_mariano(e, ing, h)
            filas[k] = {"mae": mae, "mase": mae / escala if escala else None,
                        "razon": mae / mae_ing if mae_ing else None, "dm": dm, "n": len(e),
                        "gana": bool(k != "ingenuo" and dm and mae < mae_ing and dm["p"] < NIVEL),
                        "banda": [cuantil(e, 0.10), cuantil(e, 0.90)]}
        res[h] = {"modelos": filas, "pares": pares[h], "ganadores": [k for k, f in filas.items() if f["gana"]]}
    return {"escala": escala, "primer_origen": fs[t0] if t0 < len(fs) else None, "horizontes": res}


def proximo(fs: list[str], ys: list[float], obj: dict, ev: dict, par=None) -> dict:
    """Pronóstico de cada modelo desde el último dato, con su banda del 80 % (errores fuera de muestra)."""
    aj = ajustar(ys, obj)
    pz = dict(zip(*par)) if par else {}
    out = {}
    for h in obj["horizontes"]:
        extra = None
        if par and fs[-1] in pz:
            Z = [[ys[i], pz[fs[i]]] for i in range(len(ys)) if fs[i] in pz]
            eqs = var_ajustar(Z)
            extra = var_pronosticar(Z, eqs, h)[-1][0] if eqs else None
        f = pronosticos(ys, obj, aj, h, extra)
        mods = ev["horizontes"][h]["modelos"]
        out[h] = {"periodo": periodo_siguiente(fs[-1], obj["frecuencia"], h),
                  "modelos": {k: {"valor": destransformar(v, obj["transformacion"]),
                                  "banda": [destransformar(v + mods[k]["banda"][0], obj["transformacion"]),
                                            destransformar(v + mods[k]["banda"][1], obj["transformacion"])]
                                  if k in mods and None not in mods[k]["banda"] else None}
                              for k, v in f.items()}}
    return out


def periodo_siguiente(f: str, frecuencia: str, h: int) -> str:
    if frecuencia == "anual":
        return str(int(f) + h)
    if frecuencia == "mensual":
        a, m = int(f[:4]), int(f[5:7]) + h
        return f"{a + (m - 1) // 12}-{(m - 1) % 12 + 1:02d}"
    return (date.fromisoformat(f) + timedelta(h)).isoformat()


# ---------- registro ----------

CAMPOS = ["fecha", "objetivo", "h", "periodo", "modelo", "valor", "lo", "hi"]


def leer_registro(ruta: str = REGISTRO) -> list[dict]:
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def anotar_mes(prox: dict, hoy: date, ruta: str = REGISTRO) -> bool:
    previas = leer_registro(ruta)
    if any(r["fecha"][:7] == hoy.isoformat()[:7] for r in previas):
        return False
    filas = []
    for oid, por_h in prox.items():
        for h, p in por_h.items():
            for k, m in p["modelos"].items():
                b = m["banda"] or [None, None]
                filas.append({"fecha": hoy.isoformat(), "objetivo": oid, "h": h, "periodo": p["periodo"], "modelo": k,
                              "valor": f"{m['valor']:.6g}", "lo": "" if b[0] is None else f"{b[0]:.6g}",
                              "hi": "" if b[1] is None else f"{b[1]:.6g}"})
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    nuevo = not os.path.exists(ruta)
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        w.writerows(filas)
    return True


def resolver_registro(reg: list[dict], datos: dict[str, dict[str, float]]) -> list[dict]:
    """datos: objetivo -> {periodo: valor original}. Agrega 'real' y 'error' (en la escala del pronóstico)."""
    t = {o["id"]: o["transformacion"] for o in OBJETIVOS}
    out = []
    for r in reg:
        real = datos.get(r["objetivo"], {}).get(r["periodo"])
        fila = {**r, "valor": float(r["valor"]), "real": real, "error": None,
                "dentro": None}
        if real is not None and r["objetivo"] in t:
            yr, yf = transformar(real, t[r["objetivo"]]), transformar(float(r["valor"]), t[r["objetivo"]])
            if yr is not None and yf is not None:
                fila["error"] = yr - yf
            if r["lo"] and r["hi"]:
                fila["dentro"] = float(r["lo"]) <= real <= float(r["hi"])
        out.append(fila)
    return out


# ---------- todo junto ----------

def calcular(series: dict) -> dict:
    prep = {o["id"]: preparar(series.get(o["serie"]), o, series.get(o.get("completar", ""))) for o in OBJETIVOS}
    res = {}
    for o in OBJETIVOS:
        fs, ys = prep[o["id"]]
        if len(ys) < 30:
            res[o["id"]] = None
            continue
        par = None
        if o["id"] == "pib":
            par = prep["inflacion"]
        elif o["id"] == "inflacion":
            par = prep["pib"]
        ev = evaluar_objetivo(fs, ys, o, par)
        aj = ajustar(ys, o)
        res[o["id"]] = {"evaluacion": ev, "proximo": proximo(fs, ys, o, ev, par), "ultimo": fs[-1],
                        "ajuste": {"alfa": aj["alfa"], "p": aj["ar"]["p"] if aj["ar"] else None},
                        "serie": [[f, destransformar(y, o["transformacion"])] for f, y in zip(fs, ys)]}
    return res


def marcador(res: dict) -> list[dict]:
    filas = []
    for o in OBJETIVOS:
        r = res.get(o["id"])
        if not r:
            continue
        for h, ev in r["evaluacion"]["horizontes"].items():
            mods = ev["modelos"]
            mejor = min((k for k in mods if k != "ingenuo"), key=lambda k: mods[k]["mae"], default=None)
            filas.append({"objetivo": o["id"], "nombre": o["nombre"], "h": h, "frecuencia": o["frecuencia"],
                          "ganadores": ev["ganadores"], "mejor": mejor,
                          "razon_mejor": mods[mejor]["razon"] if mejor else None,
                          "p_mejor": (mods[mejor]["dm"] or {}).get("p") if mejor else None,
                          "n": mods["ingenuo"]["n"] if "ingenuo" in mods else 0})
    return filas


def _unidad_h(o: dict, h: int) -> str:
    u = {"anual": ("año", "años"), "mensual": ("mes", "meses"), "diaria": ("día", "días")}[o["frecuencia"]]
    return f"{h} {u[0] if h == 1 else u[1]}"


def guardar(series: dict, hoy: date, ruta: str = SALIDA, informe_ruta: str = INFORME,
            registro_ruta: str = REGISTRO) -> dict:
    res = calcular(series)
    prox = {k: v["proximo"] for k, v in res.items() if v}
    anotar_mes(prox, hoy, registro_ruta)
    datos = {}
    for o in OBJETIVOS:
        if res.get(o["id"]):
            datos[o["id"]] = {f: v for f, v in res[o["id"]]["serie"]}
    reg = resolver_registro(leer_registro(registro_ruta), datos)
    salida = {
        "_nota": "Laboratorio de pronósticos (sesión 30). Lo calcula engine/laboratorio.py; reglas en su docstring.",
        "modelos": MODELOS, "nivel": NIVEL,
        "objetivos": [{**{k: o[k] for k in ("id", "nombre", "unidad", "frecuencia", "transformacion", "horizontes", "fuente")},
                       "horizontes_texto": {h: _unidad_h(o, h) for h in o["horizontes"]},
                       **({"ultimo": res[o["id"]]["ultimo"],
                           "serie": [[f, float(f"{v:.6g}")] for f, v in res[o["id"]]["serie"]][-(120 if o["frecuencia"] != "anual" else 70):],
                           "primer_origen": res[o["id"]]["evaluacion"]["primer_origen"],
                           "escala": res[o["id"]]["evaluacion"]["escala"],
                           "horizontes_eval": {h: {"modelos": ev["modelos"], "ganadores": ev["ganadores"],
                                                   "pares": [{k: (float(f"{v:.6g}") if isinstance(v, float) else v) for k, v in p.items()}
                                                             for p in ev["pares"]][-60:]}
                                               for h, ev in res[o["id"]]["evaluacion"]["horizontes"].items()},
                           "proximo": res[o["id"]]["proximo"], "ajuste": res[o["id"]]["ajuste"]} if res.get(o["id"]) else {"sin_datos": True})}
                      for o in OBJETIVOS],
        "marcador": marcador(res), "titulo": titulo(marcador(res)),
        "registro": {"total": len(reg), "resueltos": sum(r["error"] is not None for r in reg),
                     "primero": min((r["periodo"] for r in reg), default=None),
                     "filas": [r for r in reg if r["error"] is not None][-200:]},
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    with open(informe_ruta, "w", encoding="utf-8") as f:
        f.write(informe(salida))
    return salida


def _n(v, d=2):
    return "—" if v is None else f"{v:.{d}f}".replace(".", ",")


def titulo(marc: list[dict]) -> str:
    gan = [m for m in marc if m["ganadores"]]
    if not marc:
        return "Sin datos suficientes para el laboratorio."
    if not gan:
        return f"Nadie le gana al ingenuo: en {len(marc)} pruebas, ningún modelo pronostica mejor que \"igual que hoy\"."
    lista = "; ".join(f"{m['nombre'].lower()} a {m['h']} {'año' if m['frecuencia']=='anual' else 'mes' if m['frecuencia']=='mensual' else 'día'}"
                      f"{'' if m['h'] == 1 else ('es' if m['frecuencia']=='mensual' else 's')}" for m in gan)
    return f"El ingenuo pierde en {len(gan)} de {len(marc)} pruebas ({lista}); en las demás, nadie le gana."


def informe(s: dict) -> str:
    l = ["# Laboratorio de pronósticos frente al ingenuo", "",
         "Reglas en `engine/laboratorio.py` (fijadas el 19-dic-2026). Fuera de muestra, ventana que crece.", "",
         f"**{titulo(s['marcador'])}**", "",
         "| Objetivo | Horizonte | Pruebas | Mejor modelo | Su error / el del ingenuo | p (Diebold-Mariano) | ¿Le gana alguien? |",
         "|---|---|---|---|---|---|---|"]
    for m in s["marcador"]:
        l.append(f"| {m['nombre']} | {m['h']} | {m['n']} | {MODELOS.get(m['mejor'], '—')} | {_n(m['razon_mejor'])} | "
                 f"{_n(m['p_mejor'], 3)} | {'sí: ' + ', '.join(MODELOS[g] for g in m['ganadores']) if m['ganadores'] else 'no'} |")
    l += ["", "## MASE por modelo", ""]
    for o in s["objetivos"]:
        if o.get("sin_datos"):
            l.append(f"- {o['nombre']}: sin datos suficientes.")
            continue
        for h, ev in o["horizontes_eval"].items():
            fila = ", ".join(f"{MODELOS[k]} {_n(v['mase'])}" for k, v in ev["modelos"].items())
            l.append(f"- {o['nombre']}, {o['horizontes_texto'][h]} (desde {o['primer_origen']}): {fila}.")
    r = s["registro"]
    l += ["", "## Registro", "", f"Pronósticos anotados: {r['total']}; resueltos: {r['resueltos']}."]
    return "\n".join(l) + "\n"


def html_metodologia(s: dict | None = None) -> str:
    from html import escape as E
    texto = (__doc__ or "").strip().split("\n\n")[1:]
    partes = []
    for b in texto:
        lineas = b.splitlines()
        cab = [x.strip() for x in lineas if not x.lstrip().startswith("- ") and not x.startswith("   ")]
        items, cur = [], None
        for x in lineas:
            if x.lstrip().startswith("- "):
                cur = x.strip()[2:]
                items.append(cur)
            elif x.startswith("   ") and items:
                items[-1] += " " + x.strip()
        partes.append((f"<p>{E(' '.join(cab))}</p>" if cab else "")
                      + ("<ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>" if items else ""))
    return ("""
<h2 id="laboratorio">Laboratorio de pronósticos frente al ingenuo</h2>
<p>La vista <a href="index.html#/laboratorio">Laboratorio</a> muestra el marcador; el detalle está en
<code>reports/laboratorio.md</code>.</p>
""" + "\n".join(partes))


if __name__ == "__main__":
    import time

    from pipeline import store
    t = time.time()
    r = calcular(store.por_serie(store.leer()))
    m = marcador(r)
    print(titulo(m))
    for f in m:
        print(f)
    print(f"{time.time() - t:.1f} s")
