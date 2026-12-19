"""Comparación de modelos de alerta fuera de muestra (sesión 25, 14-dic-2026).

Pregunta: ¿hay un modelo matemático que avise mejor que nuestro índice? Todo lo que decide se fijó AQUÍ,
ANTES de ver los resultados (lo mismo que hicimos con los candidatos en la sesión 15):

Qué se predice (dos versiones; los años de crisis son los de la sesión 15, engine/candidatos.py):
  A. "Tensión": y = 1 en los años de crisis y su año previo (1981-85, 2001-03, 2022-25); y = 0 en calma.
     Los años neutros (1980, 1986, 2015-16, 2019-21) no cuentan. Es lo que el índice dice medir hoy.
  B. "Alerta temprana": y = 1 si una crisis EMPIEZA en t+1 o t+2 (empiezan en 1982, 2002 y 2023).
     Se sacan los años de crisis y el siguiente (sesgo poscrisis, Bussière y Fratzscher 2006).

Modelos (máximo 3 variables, por la muestra chica):
  M0  el índice actual (señales KLR con pesos fijos), pasado a probabilidad con una calibración logística.
  M1  señales KLR con peso 1/(ruido/señal) estimado solo con los años de entrenamiento.
  M2  logit penalizado de Firth con corrección del intercepto (FLIC, Puhr et al. 2017) sobre tres variables
      fijadas de antemano: inflación (en logaritmo, por la hiperinflación), cambio de reservas y déficit fiscal.
  M3  promedio simple de M0, M1 y M2 (Holopainen y Sarlin 2017: el promedio simple casi iguala al ponderado).
  Ingenuo: la frecuencia de crisis del entrenamiento (la vara mínima).

Validación (todas las cifras del informe son FUERA de muestra):
  1. Bloques de 5 años: se deja fuera un bloque y un año de margen a cada lado, se entrena con el resto.
  2. Recursiva (como en tiempo real): para cada año desde 2000 se entrena solo con años ya conocidos
     (hasta t-2 en A; hasta t-3 en B, porque la respuesta de un año se conoce uno o dos años después).

Qué decide:
  - La puntuación de Brier (promedio de (p - y)^2): premia probabilidades bien calibradas, sin umbral.
  - Un rival reemplaza a M0 SOLO si (a) su ventaja en Brier frente a M0 tiene un intervalo del 95 %
    (bootstrap por bloques de 5 años, 2000 repeticiones, semilla fija) que no incluye el 0, (b) le gana al
    ingenuo (BSS > 0) y (c) el intervalo de su AUROC queda por encima de 0,5. Si no, se queda M0.
  - El umbral de alarma se elige con el entrenamiento minimizando la pérdida de Alessi y Detken
    L(mu) = mu * crisis no avisadas + (1 - mu) * falsas alarmas, con mu = 0,5 (y 0,7 como sensibilidad).

Expectativa honesta escrita antes: con 3 episodios, lo más probable es que ningún rival gane de forma
significativa. El valor del ejercicio es la medida de incertidumbre, no "encontrar el mejor modelo".
Solo biblioteca estándar.
"""
from __future__ import annotations

import math
import random
from statistics import mean

from engine.candidatos import CRISIS, NEUTROS
from engine.historia import indicadores_anio
from engine.motor import PESOS, evaluar, senal

DESDE, HASTA = 1980, 2025
INICIOS = (1982, 2002, 2023)                # primer año de cada crisis (sesión 15)
EN_CRISIS = set(range(1982, 1986)) | {2002, 2003} | set(range(2023, 2026))
VARIABLES_M2 = ("inflacion_12m", "rin_var_12m", "deficit_fiscal")
MUS = (0.5, 0.7)
BLOQUE = 5
REPETICIONES = 2000
SEMILLA = 20261214
NOMBRES = {"M0": "Índice actual (pesos fijos)", "M1": "Señales con peso 1/(ruido/señal)",
           "M2": "Logit de Firth (inflación, reservas, déficit)", "M3": "Promedio de M0, M1 y M2",
           "ingenuo": "Ingenuo (frecuencia histórica)"}


# ---------------------------------------------------------------- datos y objetivo
def objetivo(anio: int, modo: str) -> int | None:
    if modo == "A":
        if anio in NEUTROS:
            return None
        return 1 if anio in CRISIS else 0
    if anio in EN_CRISIS or anio - 1 in EN_CRISIS:
        return None
    if anio + 2 > HASTA:                    # todavía no se sabe si empieza una crisis
        return None
    return 1 if (anio + 1 in INICIOS or anio + 2 in INICIOS) else 0


def filas(series: dict, modo: str = "A") -> list[dict]:
    out = []
    for a in range(DESDE, HASTA + 1):
        y = objetivo(a, modo)
        v, _ = indicadores_anio(series, a)
        if y is not None and v:
            out.append({"anio": a, "y": y, "v": v})
    return out


# ---------------------------------------------------------------- álgebra mínima
def _resolver(A: list[list[float]], b: list[float]) -> list[float]:
    """Gauss-Jordan con pivoteo parcial (k <= 4)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            raise ValueError("matriz singular")
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        M[c] = [x / piv for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]


def _inversa(A: list[list[float]]) -> list[list[float]]:
    n = len(A)
    cols = [_resolver(A, [1.0 if i == j else 0.0 for i in range(n)]) for j in range(n)]
    return [[cols[j][i] for j in range(n)] for i in range(n)]


def _sig(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def logit_firth(X: list[list[float]], y: list[int], iters: int = 100) -> list[float]:
    """Logit con penalización de Firth (1993) y corrección del intercepto FLIC (Puhr et al. 2017).

    X ya trae la columna de unos al principio. Firth evita coeficientes infinitos con eventos raros o
    separación; FLIC reestima el intercepto para que la probabilidad promedio iguale la frecuencia observada."""
    k = len(X[0])
    b = [0.0] * k
    for _ in range(iters):
        p = [_sig(sum(bi * xi for bi, xi in zip(b, x))) for x in X]
        w = [pi * (1 - pi) for pi in p]
        info = [[sum(w[n] * X[n][i] * X[n][j] for n in range(len(X))) for j in range(k)] for i in range(k)]
        inv = _inversa(info)
        h = [w[n] * sum(X[n][i] * inv[i][j] * X[n][j] for i in range(k) for j in range(k)) for n in range(len(X))]
        score = [sum((y[n] - p[n] + h[n] * (0.5 - p[n])) * X[n][i] for n in range(len(X))) for i in range(k)]
        paso = _resolver(info, score)
        mx = max(abs(s) for s in paso)
        if mx > 5:                                  # paso amortiguado (estabilidad)
            paso = [s * 5 / mx for s in paso]
        b = [bi + s for bi, s in zip(b, paso)]
        if mx < 1e-8:
            break
    # FLIC: intercepto por máxima verosimilitud con las pendientes fijas
    eta = [sum(bi * xi for bi, xi in zip(b[1:], x[1:])) for x in X]
    a = b[0]
    for _ in range(100):
        p = [_sig(a + e) for e in eta]
        g, hh = sum(yy - pp for yy, pp in zip(y, p)), sum(pp * (1 - pp) for pp in p)
        if hh < 1e-12:
            break
        d = max(-5.0, min(5.0, g / hh))
        a += d
        if abs(d) < 1e-10:
            break
    return [a] + b[1:]


# ---------------------------------------------------------------- modelos
def _puntaje_fijo(v: dict) -> float:
    return evaluar(v, "fijo").indice / 100


def _ruido_senal(train: list[dict]) -> dict:
    """Peso por indicador = 1 / (ruido/señal), con señal = rojo, solo con el entrenamiento."""
    pesos = {}
    for ind in PESOS["fijo"]:
        c = [senal(ind, r["v"].get(ind)) for r in train if r["y"] == 1]
        s = [senal(ind, r["v"].get(ind)) for r in train if r["y"] == 0]
        c, s = [x for x in c if x is not None], [x for x in s if x is not None]
        if not c or not s:
            pesos[ind] = 0.0
            continue
        buena, falsa = sum(x == 1.0 for x in c) / len(c), sum(x == 1.0 for x in s) / len(s)
        if buena == 0:
            pesos[ind] = 0.0
        else:
            ns = max(falsa / buena, 0.1)            # tope: un indicador perfecto pesa 10
            pesos[ind] = 1 / ns if ns < 1 else 0.0  # KLR: ruido/señal >= 1 no informa
    return pesos


def _puntaje_klr(v: dict, pesos: dict) -> float | None:
    num = den = 0.0
    for ind, w in pesos.items():
        s = senal(ind, v.get(ind))
        if s is not None and w > 0:
            num, den = num + w * s, den + w
    return num / den if den else None


def _x_m2(v: dict) -> list[float] | None:
    if any(v.get(k) is None for k in VARIABLES_M2):
        return None
    return [math.log1p(max(v["inflacion_12m"], -99) / 100), v["rin_var_12m"] / 100, v["deficit_fiscal"] / 10]


def _calibrar(puntajes: list[float], y: list[int]) -> list[float]:
    return logit_firth([[1.0, s] for s in puntajes], y)


def ajustar(train: list[dict]) -> dict:
    """Ajusta todos los modelos con el entrenamiento. Devuelve una función de predicción por modelo."""
    ys = [r["y"] for r in train]
    base = mean(ys)
    m = {"ingenuo": lambda v: base}
    b0 = _calibrar([_puntaje_fijo(r["v"]) for r in train], ys)
    m["M0"] = lambda v, b=b0: _sig(b[0] + b[1] * _puntaje_fijo(v))
    pesos = _ruido_senal(train)
    t1 = [(r, _puntaje_klr(r["v"], pesos)) for r in train]
    t1 = [(r, s) for r, s in t1 if s is not None]
    if t1 and len({r["y"] for r, _ in t1}) == 2:
        b1 = _calibrar([s for _, s in t1], [r["y"] for r, _ in t1])
        m["M1"] = lambda v, b=b1, p=pesos: (None if _puntaje_klr(v, p) is None else _sig(b[0] + b[1] * _puntaje_klr(v, p)))
    else:
        m["M1"] = lambda v: None
    t2 = [(r, _x_m2(r["v"])) for r in train]
    t2 = [(r, x) for r, x in t2 if x is not None]
    if len({r["y"] for r, _ in t2}) == 2:
        # estandarizar con el entrenamiento (la penalización de Firth no depende de la escala, pero ayuda a converger)
        med = [mean(x[i] for _, x in t2) for i in range(3)]
        de = [max(1e-9, math.sqrt(mean((x[i] - med[i]) ** 2 for _, x in t2))) for i in range(3)]
        z = lambda x: [1.0] + [(x[i] - med[i]) / de[i] for i in range(3)]
        b2 = logit_firth([z(x) for _, x in t2], [r["y"] for r, _ in t2])
        m["M2"] = lambda v, b=b2, z=z: (None if _x_m2(v) is None else _sig(sum(bi * xi for bi, xi in zip(b, z(_x_m2(v))))))
    else:
        m["M2"] = lambda v: None

    def promedio(v):
        ps = [m[k](v) for k in ("M0", "M1", "M2")]
        return mean(ps) if all(p is not None for p in ps) else None
    m["M3"] = promedio
    return m


# ---------------------------------------------------------------- métricas
def brier(p: list[float], y: list[int]) -> float:
    return mean((a - b) ** 2 for a, b in zip(p, y))


def auroc(p: list[float], y: list[int]) -> float | None:
    pos = [a for a, b in zip(p, y) if b == 1]
    neg = [a for a, b in zip(p, y) if b == 0]
    if not pos or not neg:
        return None
    gana = sum((1.0 if a > c else 0.5 if a == c else 0.0) for a in pos for c in neg)
    return gana / (len(pos) * len(neg))


def ic_hanley_mcneil(A: float, n_pos: int, n_neg: int) -> tuple[float, float]:
    """IC 95 % de la AUROC (Hanley y McNeil 1982), suponiendo años independientes (es optimista)."""
    q1, q2 = A / (2 - A), 2 * A * A / (1 + A)
    var = (A * (1 - A) + (n_pos - 1) * (q1 - A * A) + (n_neg - 1) * (q2 - A * A)) / (n_pos * n_neg)
    se = math.sqrt(max(var, 0))
    return max(0.0, A - 1.96 * se), min(1.0, A + 1.96 * se)


def perdida(alarma: list[bool], y: list[int], mu: float) -> float:
    """Pérdida de Alessi y Detken: mu * fracción de crisis no avisadas + (1-mu) * fracción de falsas alarmas."""
    pos, neg = sum(y), len(y) - sum(y)
    fn = sum(1 for a, b in zip(alarma, y) if b == 1 and not a)
    fp = sum(1 for a, b in zip(alarma, y) if b == 0 and a)
    return mu * (fn / pos if pos else 0) + (1 - mu) * (fp / neg if neg else 0)


def umbral_optimo(p: list[float], y: list[int], mu: float) -> float:
    candidatos = sorted(set(p)) + [1.01]
    return min(candidatos, key=lambda u: (perdida([x >= u for x in p], y, mu), -u))


# ---------------------------------------------------------------- validación
def _predecir(train: list[dict], test: list[dict], modelos: tuple[str, ...]) -> list[dict]:
    m = ajustar(train)
    # umbral por modelo con las probabilidades del propio entrenamiento
    umbrales = {}
    for k in modelos:
        pt = [(m[k](r["v"]), r["y"]) for r in train]
        pt = [(a, b) for a, b in pt if a is not None]
        umbrales[k] = {mu: umbral_optimo([a for a, _ in pt], [b for _, b in pt], mu) if pt else 1.01 for mu in MUS}
    out = []
    for r in test:
        out.append({"anio": r["anio"], "y": r["y"], "p": {k: m[k](r["v"]) for k in modelos},
                    "umbral": {k: umbrales[k] for k in modelos}})
    return out


MODELOS = ("M0", "M1", "M2", "M3", "ingenuo")


def bloques(fs: list[dict]) -> list[dict]:
    """Deja fuera cada bloque de 5 años (con 1 año de margen a cada lado) y predice ese bloque."""
    out = []
    for ini in range(DESDE, HASTA + 1, BLOQUE):
        test = [r for r in fs if ini <= r["anio"] < ini + BLOQUE]
        train = [r for r in fs if r["anio"] < ini - 1 or r["anio"] >= ini + BLOQUE + 1]
        if test and len({r["y"] for r in train}) == 2:
            for x in _predecir(train, test, MODELOS):
                x["bloque"] = ini
                out.append(x)
    return out


def recursiva(fs: list[dict], modo: str, desde: int = 2000) -> list[dict]:
    hueco = 2 if modo == "A" else 3
    out = []
    for r in fs:
        if r["anio"] < desde:
            continue
        train = [x for x in fs if x["anio"] <= r["anio"] - hueco]
        if len({x["y"] for x in train}) == 2:
            for x in _predecir(train, [r], MODELOS):
                x["bloque"] = r["anio"] // BLOQUE * BLOQUE
                out.append(x)
    return out


def metricas(preds: list[dict], k: str) -> dict:
    """Métricas fuera de muestra de un modelo, en los años en que TODOS los modelos predicen (comparación justa)."""
    com = [x for x in preds if all(v is not None for v in x["p"].values())]
    p, y = [x["p"][k] for x in com], [x["y"] for x in com]
    if not com or len(set(y)) < 2:
        return {"n": len(com)}
    ing = [x["p"]["ingenuo"] for x in com]
    A = auroc(p, y) if k != "ingenuo" else None   # el ingenuo es constante: su AUROC no significa nada
    res = {"n": len(com), "positivos": sum(y), "brier": brier(p, y), "bss": 1 - brier(p, y) / brier(ing, y),
           "auroc": A, "auroc_ic": ic_hanley_mcneil(A, sum(y), len(y) - sum(y)) if A is not None else (None, None)}
    for mu in MUS:
        alarma = [x["p"][k] >= x["umbral"][k][mu] for x in com]
        L = perdida(alarma, y, mu)
        res[f"ur_{mu}"] = 1 - L / min(mu, 1 - mu)
        res[f"avisadas_{mu}"] = sum(1 for a, b in zip(alarma, y) if a and b)
        res[f"falsas_{mu}"] = sum(1 for a, b in zip(alarma, y) if a and not b)
        res[f"anios_{mu}"] = {"avisadas": [x["anio"] for x, a in zip(com, alarma) if a and x["y"] == 1],
                              "no_avisadas": [x["anio"] for x, a in zip(com, alarma) if not a and x["y"] == 1],
                              "falsas": [x["anio"] for x, a in zip(com, alarma) if a and x["y"] == 0]}
    return res


def bootstrap_diferencia(preds: list[dict], k: str, base: str = "M0", reps: int = REPETICIONES,
                         semilla: int = SEMILLA) -> tuple[float, float, float]:
    """Diferencia de Brier (k - base) con IC 95 % por bootstrap de bloques de 5 años. Negativo = k es mejor."""
    com = [x for x in preds if all(v is not None for v in x["p"].values())]
    por_bloque: dict[int, list[dict]] = {}
    for x in com:
        por_bloque.setdefault(x["bloque"], []).append(x)
    claves = sorted(por_bloque)
    dif = lambda xs: mean((x["p"][k] - x["y"]) ** 2 - (x["p"][base] - x["y"]) ** 2 for x in xs)
    obs = dif(com)
    rng = random.Random(semilla)
    sims = []
    for _ in range(reps):
        xs = [x for c in (rng.choice(claves) for _ in claves) for x in por_bloque[c]]
        sims.append(dif(xs))
    sims.sort()
    return obs, sims[int(0.025 * reps)], sims[int(0.975 * reps) - 1]


def decidir(preds: list[dict]) -> dict:
    m = {k: metricas(preds, k) for k in MODELOS}
    rivales = {}
    for k in ("M1", "M2", "M3"):
        d, lo, hi = bootstrap_diferencia(preds, k)
        ok = (hi < 0 and m[k].get("bss", -1) > 0 and (m[k].get("auroc_ic") or (0, 0))[0] is not None
              and m[k]["auroc_ic"][0] > 0.5)
        rivales[k] = {"dif_brier": d, "ic": (lo, hi), "reemplaza": ok}
    ganadores = [k for k, r in rivales.items() if r["reemplaza"]]
    elegido = min(ganadores, key=lambda k: m[k]["brier"]) if ganadores else "M0"
    return {"metricas": m, "rivales": rivales, "elegido": elegido}


def evaluar_todo(series: dict) -> dict:
    out = {}
    for modo in ("A", "B"):
        fs = filas(series, modo)
        out[modo] = {"filas": len(fs), "positivos": sum(r["y"] for r in fs),
                     "bloques": decidir(bloques(fs)), "recursiva": decidir(recursiva(fs, modo))}
    return out


# ---------------------------------------------------------------- informe
def _n(v, d=2):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def informe(res: dict) -> str:
    L = ["# Comparación de modelos de alerta (fuera de muestra)", "",
         "Generado por `engine/evaluacion.py`. Las reglas se fijaron antes de ver los resultados (ver el código).",
         "Todas las cifras son **fuera de muestra**: cada año se predice con un modelo que no lo vio.", ""]
    titulos = {"A": "A. Tensión (crisis y su año previo)", "B": "B. Alerta temprana (una crisis empieza en 1-2 años)"}
    for modo in ("A", "B"):
        r = res[modo]
        L += [f"## {titulos[modo]}", "", f"{r['filas']} años con respuesta conocida; {r['positivos']} positivos.", ""]
        for val, etiqueta in (("bloques", "Bloques de 5 años"), ("recursiva", "Recursiva desde 2000 (como en tiempo real)")):
            d = r[val]
            L += [f"### {etiqueta}", "",
                  "| Modelo | Años | Brier (menor es mejor) | Mejora sobre el ingenuo (BSS) | AUROC [IC 95 %] | "
                  "Utilidad relativa (mu=0,5) | Crisis avisadas / falsas alarmas |",
                  "|---|---|---|---|---|---|---|"]
            for k in MODELOS:
                m = d["metricas"][k]
                if "brier" not in m:
                    L.append(f"| {NOMBRES[k]} | {m.get('n', 0)} | — | — | — | — | — |")
                    continue
                lo, hi = m["auroc_ic"]
                au = f"{_n(m['auroc'])} [{_n(lo)}; {_n(hi)}]" if m["auroc"] is not None else "no aplica"
                L.append(f"| {NOMBRES[k]} | {m['n']} | {_n(m['brier'], 3)} | {_n(m['bss'])} | "
                         f"{au} | {_n(m['ur_0.5'])} | "
                         f"{m['avisadas_0.5']} de {m['positivos']} / {m['falsas_0.5']} |")
            an = d["metricas"]["M0"].get("anios_0.5")
            if an:
                lista = lambda xs: ", ".join(map(str, xs)) or "ninguno"
                L += ["", f"Índice actual, año por año: avisó {lista(an['avisadas'])}; no avisó {lista(an['no_avisadas'])}; "
                          f"falsas alarmas en {lista(an['falsas'])}."]
            L += ["", "Rivales frente al índice actual (diferencia de Brier; negativo = el rival es mejor):", ""]
            for k, x in d["rivales"].items():
                L.append(f"- {NOMBRES[k]}: {_n(x['dif_brier'], 3)} [IC 95 %: {_n(x['ic'][0], 3)}; {_n(x['ic'][1], 3)}] → "
                         + ("**reemplazaría al índice**" if x["reemplaza"] else "no alcanza para reemplazarlo"))
            L += ["", f"**Decisión con la regla fijada de antemano: {NOMBRES[d['elegido']]}.**", ""]
    L += ["## Cómo leer esto", "",
          "- **Brier**: error cuadrático de la probabilidad (0 = perfecto). El ingenuo siempre dice la frecuencia histórica.",
          "- **BSS** > 0: el modelo le gana al ingenuo. **AUROC**: probabilidad de que un año de crisis reciba más "
          "riesgo que uno de calma (0,5 = azar). Su intervalo supone años independientes, así que es optimista.",
          "- **Utilidad relativa**: 1 = perfecto, 0 = igual que no usar el indicador, negativo = peor (Alessi y Detken).",
          "- Con tres episodios, una diferencia entre modelos casi nunca es significativa: la incertidumbre es el resultado.",
          "- Aunque un rival ganara, el índice no cambia ahora: el peso de cada indicador según su historial (M1) se decide "
          "en la revisión de junio de 2027 (sesión 16) solo con los datos de diciembre de 2026 a junio de 2027.",
          ""]
    return "\n".join(L)


def html(res: dict, enlace_informe: str = "") -> str:
    """Sección para "Cómo se calcula": lo esencial de la comparación, sin jerga."""
    from html import escape as E

    def tabla(d):
        filas = []
        for k in MODELOS:
            m = d["metricas"][k]
            if "brier" not in m:
                continue
            au = "no aplica" if m["auroc"] is None else f"{_n(m['auroc'])} <span class=\"sub\">[{_n(m['auroc_ic'][0])}; {_n(m['auroc_ic'][1])}]</span>"
            filas.append(f"<tr{' class=\"elegido\"' if k == d['elegido'] else ''}><td>{E(NOMBRES[k])}</td>"
                         f"<td class=\"n\">{_n(m['brier'], 3)}</td><td class=\"n\">{_n(m['bss'])}</td><td class=\"n\">{au}</td>"
                         f"<td class=\"n\">{m['avisadas_0.5']} de {m['positivos']} · {m['falsas_0.5']}</td></tr>")
        return ("<table><thead><tr><th>Modelo</th><th>Brier</th><th>Mejora sobre el ingenuo</th><th>AUROC [IC 95 %]</th>"
                "<th>Avisos acertados · falsas alarmas</th></tr></thead><tbody>" + "".join(filas) + "</tbody></table>")

    a, b = res["A"]["bloques"], res["B"]["bloques"]
    an = a["metricas"]["M0"].get("anios_0.5", {})
    lista = lambda xs: ", ".join(map(str, xs)) or "ninguno"
    ba, bb = a["metricas"]["M0"], b["metricas"]["M0"]
    no_av = an.get("no_avisadas", [])
    por_que = (" (crisis política y corrida bancaria que no se vio en estos indicadores)"
               if no_av and set(no_av) <= {2001, 2002, 2003} else "")
    lo_a = ba.get("auroc_ic", (None, None))[0]
    mide = "Sí" if ba.get("bss", 0) > 0 and lo_a is not None and lo_a > 0.5 else "No de forma confiable"
    if a["elegido"] == "M0":
        veredicto = "Ningún rival lo supera con una diferencia que no pueda deberse al azar: <b>se queda el índice</b>."
    else:
        veredicto = (f"<b>{E(NONBRES_HTML(a['elegido']))} le gana con una diferencia significativa</b>: queda propuesto "
                     "para que una persona lo revise antes de cambiar la fórmula.")
    anticipa = bb.get("auroc_ic", (None, None))[0]
    rival_anticipa = [k for k in ("M1", "M2", "M3") if (b["metricas"][k].get("auroc_ic") or (None,))[0] not in (None,)
                      and b["metricas"][k]["auroc_ic"][0] > 0.5]
    if anticipa is not None and anticipa > 0.5:
        p_anticipa = "<b>¿Anticipa una crisis uno o dos años antes?</b> Algo:"
    else:
        p_anticipa = "<b>¿Anticipa una crisis uno o dos años antes?</b> No de forma confiable:"
    p_rivales = ("Tampoco los rivales." if not rival_anticipa else
                 "Algún rival sí muestra algo de anticipación: " + ", ".join(E(NOMBRES[k]) for k in rival_anticipa) + ".")
    return f"""
<h2 id="modelos">¿Hay un modelo matemático mejor? Comparación fuera de muestra</h2>
<p>Comparamos el índice con tres rivales de la literatura de alerta temprana: señales con pesos según su historial
(Kaminsky, Lizondo y Reinhart), una regresión logística penalizada de Firth con inflación, reservas y déficit, y el
promedio de los tres. Cada año se predice con un modelo que <b>no lo vio</b> (se entrena dejando fuera bloques de
5 años). Las reglas, incluida la que decide si un rival reemplaza al índice, se fijaron <b>antes</b> de ver los resultados.</p>
<p><b>¿Mide la tensión cuando ya está?</b> {mide}: el índice le gana a la regla ingenua por {_n(ba['bss'] * 100, 0)} %
(Brier {_n(ba['brier'], 3)}) y avisó {lista(an.get('avisadas', []))}. <b>No avisó en {lista(no_av)}</b>{por_que}
y dio falsas alarmas en {lista(an.get('falsas', []))}. {veredicto}</p>
{tabla(a)}
<p>{p_anticipa} su mejora sobre la regla ingenua es de
{_n(bb['bss'] * 100, 0)} % y su AUROC de {_n(bb['auroc'])} (0,5 es azar). {p_rivales} Por eso el tablero dice
"vigilancia" y "alerta", y no "probabilidad de crisis el año que viene".</p>
<details><summary>Ver la tabla de alerta temprana</summary>{tabla(b)}</details>
<p class="sub">Brier: error de la probabilidad (0 = perfecto). AUROC: probabilidad de que un año de crisis reciba más
riesgo que uno de calma; su intervalo supone años independientes y por eso es optimista. Con tres episodios casi
ninguna diferencia es significativa: la incertidumbre es parte del resultado. Aunque un rival ganara, el índice no cambia antes de la
revisión de junio de 2027, que decide con datos nuevos.
{f'<a href="{E(enlace_informe)}">Informe completo, con la validación recursiva</a>.' if enlace_informe else ''}</p>
"""
