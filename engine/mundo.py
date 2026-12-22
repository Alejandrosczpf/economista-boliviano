"""Bolivia y el mundo (sesión 23): ¿qué socios y qué materias primas pesan en la economía boliviana?

Reglas fijadas ANTES de calcular (19-dic-2026). Si se cambian después de ver los resultados, anotarlo aquí y
publicar las dos versiones.

Candidatos
- Socios: los seis del plan (Estados Unidos, China, Brasil, Argentina, Chile, Perú) más todo país que pese al menos 2 %
  del comercio de bienes de Bolivia (exportaciones más importaciones, Atlas de Harvard) en promedio en 1980-2024 o en
  2015-2024 (lista en collectors/mundo.py: SOCIOS).
- Materias primas: petróleo, gas natural (Europa), estaño, zinc, plata, plomo, oro y soya (Pink Sheet del Banco Mundial).

Dos maneras de "pesar"; entra lo que cumpla al menos una, aunque no "parezca" importante:
 1. Peso en el comercio: un socio pesa si su participación promedio en el comercio de Bolivia en 2015-2024 es de 5 % o
    más. Una materia prima pesa si su grupo de exportación (Atlas: minerales, gas, petróleo, oro, oleaginosas) es 5 % o
    más de lo exportado en 2015-2024. Los cuatro metales comparten el grupo "minerales": nuestros extractos del Atlas no
    los separan (límite anotado).
 2. Se mueve con Bolivia: correlación del mismo año, 1981-2024, entre
    - el crecimiento del PIB real del socio y el de Bolivia (socios);
    - el cambio % del precio y el cambio % del valor de las exportaciones de Bolivia (materias primas; Banco Mundial
      NE.EXP.GNFS.CD, en dólares corrientes).
    Cuenta si el intervalo de confianza del 95 % excluye el cero (bootstrap por bloques móviles de 4 años, 2000
    repeticiones, semilla 20261219) Y la correlación tiene el mismo signo en las dos mitades (1981-2002 y 2003-2024).
    El segundo requisito protege contra correlaciones de una sola época; con unos 20 candidatos, alguno podría pasar el
    primero por azar.
Se informan también, sin decidir con ellas: la correlación con un año de rezago (socio) y con el crecimiento del PIB
(materias primas), y la pendiente (cuántos puntos se mueve Bolivia por cada punto del candidato).
Correlación no es causa: sirve para elegir qué mirar, no para pronosticar.

Agregado DESPUÉS de ver los resultados (19-dic-2026), solo informativo, no cambia quién entra: Emiratos Árabes Unidos
pasó la regla 2 con poco comercio directo. La sospecha era un factor común (el petróleo mueve a los dos), así que cada
socio muestra también la correlación parcial descontando el cambio del precio del petróleo del mismo año (se le quita
a cada serie lo que explica el petróleo con una recta y se correlacionan los restos). Con los datos del 19-dic-2026 la
parcial de Emiratos baja poco: el petróleo del mismo año no lo explica, y puede ser otro factor común o azar. Por eso el
título-conclusión solo nombra a los socios que además pesan en el comercio.
"""
from __future__ import annotations

import csv
import json
import os
import random
from statistics import mean

from engine import biblioteca
from pipeline.store import RAIZ

CARPETA = os.path.join(RAIZ, "data", "mundo")
SALIDA = os.path.join(RAIZ, "site", "mundo.json")
INFORME = os.path.join(RAIZ, "reports", "mundo.md")
UMBRAL_PESO = 5.0
DESDE, HASTA, CORTE = 1981, 2024, 2002
BLOQUE, REPETICIONES, SEMILLA = 4, 2000, 20261219
RECIENTE = (2015, 2024)
GRUPOS = {"minerales": "atlas_part_minerales", "gas": "atlas_part_gas", "petroleo": "atlas_part_petroleo",
          "oro": "atlas_part_oro", "oleaginosas": "atlas_part_oleaginosas"}


# ---------- lectura ----------

def leer(carpeta: str = CARPETA) -> dict | None:
    if not os.path.exists(os.path.join(carpeta, "precios.csv")):
        return None
    def filas(nombre):
        with open(os.path.join(carpeta, nombre), encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    precios: dict[str, dict[int, float]] = {}
    for r in filas("precios.csv"):
        precios.setdefault(r["serie"], {})[int(r["anio"])] = float(r["valor"])
    crec: dict[str, dict[int, float]] = {}
    for r in filas("crecimiento.csv"):
        crec.setdefault(r["pais"], {})[int(r["anio"])] = float(r["valor"])
    comercio = [(int(r["anio"]), r["socio"], float(r["exportaciones"]), float(r["importaciones"])) for r in filas("comercio.csv")]
    with open(os.path.join(carpeta, "fuentes.json"), encoding="utf-8") as f:
        fichas = json.load(f)
    mensual: dict[str, dict[str, float]] = {}
    if os.path.exists(os.path.join(carpeta, "precios_mensual.csv")):
        for r in filas("precios_mensual.csv"):
            mensual.setdefault(r["serie"], {})[r["mes"]] = float(r["valor"])
    return {"precios": precios, "crecimiento": crec, "comercio": comercio, "fichas": fichas, "mensual": mensual}


MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
            "noviembre", "diciembre"]


def anio_parcial(mensual: dict[str, float], anual: dict[int, float]) -> dict | None:
    """Promedio del año que todavía no tiene precio anual, con los meses ya publicados (22-dic-2026, pedido del
    usuario). Es una OBSERVACIÓN: se muestra marcada como parcial y no entra en ningún cálculo de incidencia."""
    if not mensual:
        return None
    anio = max(int(m[:4]) for m in mensual)
    if anual and anio <= max(anual):
        return None
    meses = sorted(m for m in mensual if int(m[:4]) == anio)
    hay = [int(m[5:]) for m in meses]
    faltan = [MESES_ES[i - 1] for i in range(1, 13) if i not in hay]
    return {"anio": anio, "valor": round(sum(mensual[m] for m in meses) / len(meses), 4), "meses": len(meses),
            "desde": meses[0], "hasta": meses[-1], "faltan": faltan,
            "nota": f"Promedio de {MESES_ES[hay[0] - 1]} a {MESES_ES[hay[-1] - 1]} de {anio}"
                    + (f"; {'falta' if len(faltan) == 1 else 'faltan'} {' y '.join([', '.join(faltan[:-1]), faltan[-1]] if len(faltan) > 1 else faltan)}" if faltan else "")
                    + ". Puede cambiar cuando se publiquen los meses que faltan."}


# ---------- cálculos ----------

def participaciones(comercio: list, que: str = "total") -> dict[int, dict[str, float]]:
    """Por año, % de cada socio en el comercio de Bolivia (que: total, exportaciones o importaciones)."""
    por_anio: dict[int, dict[str, float]] = {}
    for a, s, e, i in comercio:
        v = {"total": e + i, "exportaciones": e, "importaciones": i}[que]
        por_anio.setdefault(a, {})[s] = por_anio.get(a, {}).get(s, 0) + v
    out = {}
    for a, d in por_anio.items():
        t = sum(d.values())
        if t > 0:
            out[a] = {s: 100 * v / t for s, v in d.items()}
    return out


def promedio_participacion(part: dict, socio: str, a0: int, a1: int) -> float | None:
    anios = [a for a in range(a0, a1 + 1) if a in part]
    return mean(part[a].get(socio, 0.0) for a in anios) if anios else None


def variacion(serie: dict[int, float]) -> dict[int, float]:
    return {a: 100 * (v / serie[a - 1] - 1) for a, v in serie.items() if serie.get(a - 1)}


def correlacion(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    if n < 3:
        return None
    mx, my = mean(xs), mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    return sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else None


def pendiente(xs: list[float], ys: list[float]) -> float | None:
    mx, my = mean(xs), mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx > 0 else None


def bootstrap(pares: list[tuple[float, float]], bloque: int = BLOQUE, b: int = REPETICIONES,
              semilla: int = SEMILLA) -> tuple[tuple[float, float], tuple[float, float]] | None:
    """IC del 95 % de la correlación y de la pendiente, remuestreando bloques móviles de años seguidos."""
    n = len(pares)
    if n < 2 * bloque:
        return None
    rng = random.Random(semilla)
    rs, ps = [], []
    inicios = range(n - bloque + 1)
    for _ in range(b):
        m = []
        while len(m) < n:
            k = rng.choice(inicios)
            m.extend(pares[k:k + bloque])
        m = m[:n]
        xs, ys = [p[0] for p in m], [p[1] for p in m]
        r, s = correlacion(xs, ys), pendiente(xs, ys)
        if r is not None and s is not None:
            rs.append(r)
            ps.append(s)
    rs.sort()
    ps.sort()
    q = lambda v, p: v[min(len(v) - 1, int(p * len(v)))]  # noqa: E731
    return (q(rs, 0.025), q(rs, 0.975)), (q(ps, 0.025), q(ps, 0.975))


def parcial(x: dict[int, float], y: dict[int, float], z: dict[int, float], desde: int = DESDE,
            hasta: int = HASTA) -> float | None:
    """Correlación de x e y (mismo año) descontando z: se correlacionan los restos de cada una sobre z."""
    anios = [a for a in range(desde, hasta + 1) if a in x and a in y and a in z]
    if len(anios) < 10:
        return None
    zs = [z[a] for a in anios]
    def resto(v):
        vs = [v[a] for a in anios]
        b = pendiente(zs, vs)
        if b is None:
            return vs
        c = mean(vs) - b * mean(zs)
        return [vi - (c + b * zi) for vi, zi in zip(vs, zs)]
    return correlacion(resto(x), resto(y))


def relacion(x: dict[int, float], y: dict[int, float], rezago: int = 0, desde: int = DESDE, hasta: int = HASTA,
             corte: int = CORTE) -> dict | None:
    """Correlación de x (año t - rezago) con y (año t), su IC, las dos mitades y la regla "se mueve con Bolivia"."""
    anios = [a for a in range(desde, hasta + 1) if (a - rezago) in x and a in y]
    if len(anios) < 10:
        return None
    pares = [(x[a - rezago], y[a]) for a in anios]
    xs, ys = [p[0] for p in pares], [p[1] for p in pares]
    r = correlacion(xs, ys)
    ic = bootstrap(pares)
    m1 = [(x[a - rezago], y[a]) for a in anios if a <= corte]
    m2 = [(x[a - rezago], y[a]) for a in anios if a > corte]
    r1 = correlacion([p[0] for p in m1], [p[1] for p in m1]) if len(m1) >= 8 else None
    r2 = correlacion([p[0] for p in m2], [p[1] for p in m2]) if len(m2) >= 8 else None
    excluye = bool(ic and (ic[0][0] > 0 or ic[0][1] < 0))
    mismo = r1 is not None and r2 is not None and r1 * r2 > 0 and (r1 > 0) == (r > 0)
    return {"n": len(anios), "desde": anios[0], "hasta": anios[-1], "r": r, "ic": list(ic[0]) if ic else None,
            "pendiente": pendiente(xs, ys), "ic_pendiente": list(ic[1]) if ic else None,
            "r_primera": r1, "r_segunda": r2, "se_mueve": excluye and mismo}


def incidencia(datos: dict, pib_bol: dict[int, float], export_bol: dict[int, float],
               grupos: dict[str, dict[int, float]], socios: dict[str, str], precios_def: dict) -> dict:
    """pib_bol: crecimiento real de Bolivia (%, por año); export_bol: exportaciones en USD por año;
    grupos: participación de cada grupo de exportación (Atlas, %); socios: iso3 -> nombre;
    precios_def: id -> (nombre, unidad, grupo)."""
    part = participaciones(datos["comercio"])
    part_e = participaciones(datos["comercio"], "exportaciones")
    part_i = participaciones(datos["comercio"], "importaciones")
    dexp = variacion(export_bol)
    dpet = variacion(datos["precios"].get("petroleo", {}))
    out_s = []
    for iso, nombre in socios.items():
        peso = promedio_participacion(part, iso, *RECIENTE)
        g = datos["crecimiento"].get(iso, {})
        rel = relacion(g, pib_bol)
        out_s.append({"id": iso, "nombre": nombre, "peso": peso,
                      "peso_exportaciones": promedio_participacion(part_e, iso, *RECIENTE),
                      "peso_importaciones": promedio_participacion(part_i, iso, *RECIENTE),
                      "peso_1980": promedio_participacion(part, iso, 1980, 2024),
                      "pesa": peso is not None and peso >= UMBRAL_PESO,
                      "relacion": rel, "rezago": relacion(g, pib_bol, rezago=1),
                      "sin_petroleo": parcial(g, pib_bol, dpet),
                      "con_exportaciones": relacion(g, dexp)})
    for s in out_s:
        s["entra"] = s["pesa"] or bool(s["relacion"] and s["relacion"]["se_mueve"])
    out_s.sort(key=lambda s: -(s["peso"] or 0))
    out_m = []
    for id_, (nombre, unidad, grupo) in precios_def.items():
        serie = datos["precios"].get(id_, {})
        dp = variacion(serie)
        gs = grupos.get(grupo, {})
        peso = mean(gs[a] for a in range(RECIENTE[0], RECIENTE[1] + 1) if a in gs) if any(
            a in gs for a in range(RECIENTE[0], RECIENTE[1] + 1)) else None
        rel = relacion(dp, dexp)
        out_m.append({"id": id_, "nombre": nombre, "unidad": unidad, "grupo": grupo, "peso_grupo": peso,
                      "pesa": peso is not None and peso >= UMBRAL_PESO, "relacion": rel,
                      "con_pib": relacion(dp, pib_bol)})
    for m in out_m:
        m["entra"] = m["pesa"] or bool(m["relacion"] and m["relacion"]["se_mueve"])
    mundo = relacion(datos["crecimiento"].get("WLD", {}), pib_bol)
    return {"socios": out_s, "materias": out_m, "mundo": mundo,
            "reglas": {"umbral_peso": UMBRAL_PESO, "reciente": list(RECIENTE), "desde": DESDE, "hasta": HASTA,
                       "corte": CORTE, "bloque": BLOQUE, "repeticiones": REPETICIONES, "semilla": SEMILLA}}


# ---------- textos ----------

def _n(v: float | None, d: int = 2) -> str:
    if v is None:
        return "—"
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def titulo(res: dict) -> str:
    """Título-conclusión calculado con los resultados."""
    pesan = [s["nombre"] for s in res["socios"] if s["pesa"]]
    # en el título, solo los socios que además pesan en el comercio (el resto queda en la tabla)
    mueven = [s["nombre"] for s in res["socios"] if s["pesa"] and s["relacion"] and s["relacion"]["se_mueve"]]
    mat = [m["nombre"].split(" (")[0].lower() for m in res["materias"] if m["relacion"] and m["relacion"]["se_mueve"]]
    partes = []
    if pesan:
        partes.append(f"Bolivia comercia sobre todo con {_lista(pesan[:3])}")
    if mat:
        partes.append(f"sus exportaciones suben y bajan con el precio de {_lista(mat)}")
    if mueven:
        partes.append(f"su crecimiento va de la mano con el de {_lista(mueven)}")
    else:
        partes.append("ningún socio por sí solo arrastra su crecimiento")
    t = "; ".join(partes)
    return t[0].upper() + t[1:] + "."


def _lista(xs: list[str]) -> str:
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def informe(res: dict) -> str:
    r = res["reglas"]
    def fila_rel(rel):
        if not rel:
            return "— | — | — | —"
        return (f"{_n(rel['r'])} | [{_n(rel['ic'][0])}; {_n(rel['ic'][1])}] | {_n(rel['r_primera'])} / {_n(rel['r_segunda'])} | "
                f"{'sí' if rel['se_mueve'] else 'no'}") if rel["ic"] else f"{_n(rel['r'])} | — | — | no"
    lin = [f"# Bolivia y el mundo: análisis de incidencia", "",
           f"**{titulo(res)}**", "",
           "Reglas fijadas antes de calcular: ver el docstring de `engine/mundo.py`. Entra lo que pesa en el comercio "
           f"(≥ {_n(r['umbral_peso'], 0)} % en {r['reciente'][0]}-{r['reciente'][1]}) o lo que se mueve con Bolivia "
           f"(IC del 95 % sin el cero, bootstrap por bloques de {r['bloque']} años, {r['repeticiones']} repeticiones, "
           f"y el mismo signo en {r['desde']}-{r['corte']} y {r['corte'] + 1}-{r['hasta']}). Correlación no es causa.", "",
           "## Socios", "",
           "| Socio | Comercio 2015-24 (%) | Exporta / importa (%) | r con el PIB de Bolivia | IC 95 % | 1.ª / 2.ª mitad | Se mueve | r con 1 año de rezago | r sin el petróleo* | Entra |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for s in res["socios"]:
        lin.append(f"| {s['nombre']} | {_n(s['peso'], 1)} | {_n(s['peso_exportaciones'], 1)} / {_n(s['peso_importaciones'], 1)} | "
                   f"{fila_rel(s['relacion'])} | {_n((s['rezago'] or {}).get('r'))} | {_n(s['sin_petroleo'])} | {'**sí**' if s['entra'] else 'no'} |")
    lin += ["", "\\* Agregado después de ver los resultados, solo informativo: correlación parcial descontando el cambio del "
                "precio del petróleo del mismo año. Si cae mucho, la relación es sobre todo un factor común."]
    m = res["mundo"]
    if m:
        lin += ["", f"Referencia, el mundo: r = {_n(m['r'])} [{_n(m['ic'][0])}; {_n(m['ic'][1])}] con el PIB de Bolivia "
                    f"({m['desde']}-{m['hasta']})."]
    lin += ["", "## Materias primas", "",
            "| Materia prima | Grupo (% de lo exportado 2015-24) | r con las exportaciones de Bolivia | IC 95 % | 1.ª / 2.ª mitad | Se mueve | Pendiente | r con el PIB | Entra |",
            "|---|---|---|---|---|---|---|---|---|"]
    for x in res["materias"]:
        rel = x["relacion"] or {}
        lin.append(f"| {x['nombre']} | {x['grupo']}: {_n(x['peso_grupo'], 1)} | {fila_rel(x['relacion'])} | "
                   f"{_n(rel.get('pendiente'))} | {_n((x['con_pib'] or {}).get('r'))} | {'**sí**' if x['entra'] else 'no'} |")
    lin += ["", "La pendiente dice cuántos puntos cambian las exportaciones de Bolivia (en %) por cada punto que cambia el "
                "precio (en %), en el mismo año.", "",
            "**Límites:** el comercio es del Atlas (datos espejo, solo bienes); los cuatro metales comparten el grupo "
            "«minerales»; con unos 20 candidatos, alguna correlación puede pasar por azar (por eso se exige el mismo signo "
            "en las dos mitades); el gas boliviano se vende con contratos atados al petróleo, así que el precio europeo es "
            "una aproximación.", ""]
    return "\n".join(lin)


# ---------- sucesos mundiales ----------

RAIZ_SUCESOS = os.path.join(CARPETA, "sucesos")
CANALES = {"precios": "Precios de lo que Bolivia vende", "demanda": "Demanda de los socios",
           "tasas": "Tasas de interés y deuda", "credito": "Crédito y capitales", "remesas": "Remesas y migración",
           "importaciones": "Precio de lo que Bolivia compra"}
OBLIGATORIOS = ("id", "anio", "titulo", "en_1_minuto", "canales", "cadena", "series", "fuentes", "estado")


def cargar_sucesos(raiz: str = RAIZ_SUCESOS) -> list[dict]:
    if not os.path.isdir(raiz):
        return []
    out = []
    for n in sorted(os.listdir(raiz)):
        if n.endswith(".json"):
            with open(os.path.join(raiz, n), encoding="utf-8") as f:
                out.append(json.load(f))
    return sorted(out, key=lambda s: s.get("anio", 0))


def validar_suceso(s: dict, series_validas: set[str], episodios_validos: set[str]) -> list[str]:
    from engine.hilos import cifras_no_permitidas
    err = [f"falta '{k}'" for k in OBLIGATORIOS if k not in s]
    if err:
        return err
    if s["estado"] not in ("borrador", "revisado"):
        err.append("estado debe ser borrador o revisado")
    if not s["canales"] or any(c not in CANALES for c in s["canales"]):
        err.append(f"canal desconocido (válidos: {', '.join(CANALES)})")
    if not 2 <= len(s["cadena"]) <= 5:
        err.append("la cadena de transmisión necesita de 2 a 5 pasos")
    for campo, texto in [("título", s["titulo"]), ("en 1 minuto", s["en_1_minuto"])] + [("cadena", p) for p in s["cadena"]]:
        malas = cifras_no_permitidas(texto)
        if malas:
            err.append(f"{campo}: cifras que no son años ({', '.join(malas)})")
    for sid in s["series"]:
        if sid not in series_validas:
            err.append(f"serie para el gráfico inexistente: {sid}")
    if s.get("episodio") and s["episodio"] not in episodios_validos:
        err.append(f"episodio inexistente: {s['episodio']}")
    if len(s["fuentes"]) < 2 or any(not f.get("cita") or not str(f.get("url", "")).startswith("http") for f in s["fuentes"]):
        err.append("al menos dos fuentes, cada una con cita y enlace")
    return err


# ---------- salida ----------

def grupos_atlas() -> dict[str, dict[int, float]]:
    from engine import largo_plazo
    return {g: largo_plazo.leer_serie(sid) for g, sid in GRUPOS.items()}


def evaluar(series: dict, datos: dict | None = None) -> dict | None:
    from collectors import mundo as CM
    from engine import largo_plazo
    datos = datos or leer()
    if not datos:
        return None
    pib = largo_plazo.anual(series.get("wb_pib_crec"))
    exp = largo_plazo.anual(series.get("wb_exportaciones"))
    defs = {id_: (n, u, g) for id_, n, u, g in CM.PRECIOS.values()}
    return incidencia(datos, pib, exp, grupos_atlas(), CM.SOCIOS, defs)


def guardar(series: dict, eps: list[dict], ruta: str = SALIDA, informe_ruta: str = INFORME,
            datos: dict | None = None, raiz_sucesos: str = RAIZ_SUCESOS) -> dict | None:
    """site/mundo.json (la vista #/mundo) y reports/mundo.md. Sin datos en data/mundo/, no hace nada."""
    from collectors import mundo as CM
    datos = datos or leer()
    if not datos:
        return None
    res = evaluar(series, datos)
    part_e = participaciones(datos["comercio"], "exportaciones")
    elegidos = [s["id"] for s in res["socios"] if s["entra"]]
    serie_part = {iso: {a: round(part_e[a].get(iso, 0.0), 2) for a in sorted(part_e)} for iso in elegidos}
    from engine import largo_plazo
    largas = {id_: s for id_, s in largo_plazo.cargar().items() if not s["errores"]}
    series_validas = {f"precio_{k}" for k in datos["precios"]} | set(largas)
    sucesos = [s for s in cargar_sucesos(raiz_sucesos) if not validar_suceso(s, series_validas, {e["id"] for e in eps})]
    usadas = {sid for s in sucesos for sid in s["series"] if sid in largas}
    historicas = {sid: {"nombre": largas[sid]["ficha"]["nombre"], "unidad": largas[sid]["ficha"]["unidad"],
                        "fuente": largas[sid]["ficha"]["fuente"],
                        "origen": biblioteca.origen(largas[sid]["ficha"]["fuente"]),
                        "puntos": [[a, v] for a, v in sorted(largas[sid]["datos"].items())]} for sid in sorted(usadas)}
    fichas = datos["fichas"]
    salida = {
        "_nota": "Bolivia y el mundo (sesión 23). Lo calcula engine/mundo.py con data/mundo/; reglas en su docstring.",
        "titulo": titulo(res), "incidencia": res, "canales": CANALES,
        "precios": {f"precio_{k}": dict({c: fichas.get(f"precio_{k}", {}).get(c) for c in ("nombre", "unidad", "fuente", "licencia")},
                                       origen={"tipo": "internacional", "etiqueta": "Banco Mundial",
                                               "texto": "Organismo internacional: precios del Pink Sheet del Banco Mundial."},
                                       puntos=[[a, v] for a, v in sorted(s.items())],
                                       parcial=anio_parcial(datos.get("mensual", {}).get(k, {}), s))
                    for k, s in datos["precios"].items()},
        "participacion_exportaciones": {"nombres": {iso: CM.SOCIOS.get(iso, iso) for iso in elegidos}, "series": serie_part},
        "sucesos": sucesos,
        "historicas": historicas,
        "fuentes": fichas,
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    with open(informe_ruta, "w", encoding="utf-8") as f:
        f.write(informe(res))
    return res


def html_metodologia() -> str:
    """Sección de metodologia.html: las reglas del docstring, tal cual (lo fijado antes y lo agregado después)."""
    from html import escape as E
    bloques, actual = [], []
    for linea in (__doc__ or "").strip().splitlines()[2:]:
        if not linea.strip():
            if actual:
                bloques.append(actual)
            actual = []
        else:
            actual.append(linea)
    if actual:
        bloques.append(actual)
    partes = []
    for b in bloques:
        texto = " ".join(x.strip() for x in b)
        if len(b) > 1 and not b[0].startswith((" ", "-")) and any(x.lstrip().startswith(("-", "1.", "2.")) for x in b[1:]):
            # encabezado seguido de una lista
            items, cab = [], b[0]
            for x in b[1:]:
                if x.lstrip().startswith(("-", "1.", "2.")) and not x.startswith("    "):
                    items.append(x.strip().lstrip("-").strip())
                elif items:
                    items[-1] += " " + x.strip().lstrip("-").strip()
            partes.append(f"<p>{E(cab)}</p><ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>")
        else:
            partes.append(f"<p>{E(texto)}</p>")
    return ("""
<h2 id="mundo">Bolivia y el mundo (desde 1981)</h2>
<p>Qué socios comerciales y qué materias primas pesan en la economía boliviana. Se calcula con
<code>engine/mundo.py</code> sobre <code>data/mundo/</code> (precios del Pink Sheet del Banco Mundial, comercio por socio
del Atlas de Harvard y crecimiento de los socios del Banco Mundial). Las reglas:</p>
""" + "\n".join(partes) + """
<p class="sub">Los sucesos mundiales (1929, 1973, 1982, 2008, 2014, 2020, 2022) son borradores redactados por IA con
fuentes: el verificador exige canal de transmisión, una cadena de dos a cinco pasos sin cifras inventadas y al menos dos
fuentes con enlace.</p>""")


if __name__ == "__main__":
    from pipeline import store
    r = evaluar(store.por_serie(store.leer()))
    print(informe(r) if r else "sin datos en data/mundo/ (python -m collectors.mundo)")
