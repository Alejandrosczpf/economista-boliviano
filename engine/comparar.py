"""¿Qué tan grave es el índice de hoy? (sesión 34, 22-dic-2026)

Pedido del usuario: "44 de 100" no se entiende solo; quiere ver la historia y una comparación con países que
estuvieron mal, para tener conciencia de qué significan esos números. Todo lo que decide se fijó AQUÍ, el
22-dic-2026, ANTES de calcular ningún resultado:

1. Termómetro: el índice de hoy junto al índice anual de años que todos recuerdan, elegidos por su historia y no
   por su valor: 1985 (hiperinflación), 2003 (crisis del gas), 2012 (bonanza), 2020 (pandemia) y el último año
   completo. El índice anual se calcula con las reglas del tipo de cambio fijo (engine/historia.py) y el de hoy
   con las del flotante: se dice en la nota, porque no son idénticos.
2. Años parecidos: los años con un índice anual a 10 puntos o menos del de hoy y con los dos años siguientes ya
   medidos. Para cada uno, el índice más alto de esos dos años; se cuenta cuántos llegaron a alerta (60 o más).
   Es una tasa base de lo que pasó, no un pronóstico.
3. Bolivia frente a otros países, con cuatro preguntas que se entienden sin saber economía, y datos del panel de
   30 países (data/panel, Banco Mundial y FMI):
     meses       ¿Para cuántos meses de compras al exterior alcanzan los dólares del Banco Central?
                 12 · reservas sin oro / importaciones de bienes y servicios. Si falta la importación del año,
                 se usa la del año anterior y se avisa. Referencia: 3 meses, la vara clásica del FMI.
     inflacion   ¿Cuánto subieron los precios en el año? (%)
     crecimiento ¿Creció la economía? (%)
     cuenta      ¿Le sobran o le faltan dólares en su trato con el mundo? Cuenta corriente, % del PIB.
   Filas principales (mediana del grupo, para no abrumar; el detalle va aparte):
     - Bolivia, último dato anual de cada pregunta.
     - Bolivia en la bonanza: 2012.
     - Antes de una crisis: el año anterior a cada crisis cambiaria del panel desde 2000 (nuestras fechas,
       engine/crisis.py, validadas contra Laeven y Valencia), sin Bolivia.
     - Vecinos sin crisis: los vecinos de Bolivia (Perú, Chile, Paraguay, Brasil, Argentina) que no tuvieron crisis
       cambiaria ni inflación de 20 % o más en 2016-2025; último dato anual de cada uno.
   Detalle país por país: las crisis desde 2018 (las más recientes, con nombre) y cada vecino sin crisis.

Cambio anotado (22-dic-2026, DESPUÉS de ver el primer cálculo): la fila de Bolivia usaba el último dato anual del
panel (2025: inflación promedio de 19,5 %), más viejo que el índice de hoy (inflación a 12 meses de 7,8 % en
nov-2026). Se agrega la fila "Bolivia hoy" con los datos del Pulso y se CONSERVA la fila "Bolivia 2025" del panel
(se publican las dos versiones). Bolivia hoy:
     meses       divisas del BCB del último mes (rin_divisas) / (importaciones de bienes y servicios del último año
                 completo / 12). Las divisas son algo menos que las "reservas sin oro" del panel (que suman DEG y la
                 posición en el FMI): si algo, la cifra de hoy queda corta.
     inflacion   inflación a 12 meses del INE (el panel usa el promedio del año: se avisa)
     crecimiento la proyección del año que usa el índice (indicador pib_proy)
     cuenta      el último dato anual (no hay uno más nuevo)
"""
from __future__ import annotations

from statistics import median

from engine import crisis as C

AÑOS_TERMOMETRO = {1985: "hiperinflación", 2003: "crisis del gas", 2012: "bonanza", 2020: "pandemia"}
BANDA_PARECIDO = 10.0
ALERTA = 60.0
VECINOS = ["PER", "CHL", "PRY", "BRA", "ARG"]
VENTANA_SANOS = (2016, 2025)
CRISIS_DESDE = 2000
DETALLE_DESDE = 2018
AÑO_BONANZA = 2012
META_MESES = 3.0

PREGUNTAS = [
    {"id": "meses", "pregunta": "¿Para cuántos meses de compras al exterior alcanzan los dólares del Banco Central?",
     "corta": "Meses de compras que cubren los dólares", "unidad": "meses", "dec": 1,
     "explica": "Bolivia compra afuera combustible, máquinas y remedios, y paga en dólares. Esta cifra dice para "
                "cuántos meses de esas compras alcanzan los dólares guardados en el Banco Central (sin contar el oro). "
                "Más es mejor. Por mucho tiempo, el FMI usó 3 meses como lo mínimo prudente.",
     "referencia": {"valor": META_MESES, "texto": "3 meses: lo mínimo prudente"}, "mejor": "alto"},
    {"id": "inflacion", "pregunta": "¿Cuánto subieron los precios en el año?",
     "corta": "Subida de precios en el año", "unidad": "%", "dec": 1,
     "explica": "Es la inflación: cuánto más caro está, en promedio, lo que compra una familia frente a un año antes. "
                "Un 10 % quiere decir que lo que costaba 100 bolivianos ahora cuesta 110. Menos es mejor.",
     "referencia": None, "mejor": "bajo"},
    {"id": "crecimiento", "pregunta": "¿Creció la economía?",
     "corta": "Crecimiento de la economía", "unidad": "%", "dec": 1,
     "explica": "Cuánto más (o menos) produjo el país que el año anterior: más trabajo, más ventas. "
                "Un número negativo quiere decir que la economía se achicó.",
     "referencia": {"valor": 0.0, "texto": "0: ni crece ni se achica"}, "mejor": "alto"},
    {"id": "cuenta", "pregunta": "¿Le sobran o le faltan dólares en su trato con el mundo?",
     "corta": "Dólares que sobran o faltan con el mundo", "unidad": "% del PIB", "dec": 1,
     "explica": "Es la cuenta corriente: lo que el país gana del mundo (ventas, remesas) menos lo que le paga. "
                "Negativo quiere decir que gasta más dólares de los que gana y tiene que cubrir la diferencia "
                "con reservas o con deuda. Se mide como parte de todo lo que produce el país (el PIB).",
     "referencia": {"valor": 0.0, "texto": "0: gana lo mismo que gasta"}, "mejor": "alto"},
]


def _ultimo(serie: dict[int, float], hasta: int | None = None) -> tuple[int, float] | None:
    anios = [a for a, v in serie.items() if v is not None and (hasta is None or a <= hasta)]
    return (max(anios), serie[max(anios)]) if anios else None


def valores(panel: dict, iso: str, anio: int | None = None) -> dict[str, dict]:
    """Las cuatro preguntas para un país: en un año fijo, o el último dato de cada una (anio=None)."""
    g = lambda s: panel.get(s, {}).get(iso, {})  # noqa: E731
    out = {}
    res, imp = g("reservas_sin_oro"), g("importaciones")
    r = (anio, res.get(anio)) if anio is not None else _ultimo(res)
    if r and r[1] is not None:
        a = r[0]
        i = imp.get(a)
        aviso = None
        if i is None and imp.get(a - 1):
            i, aviso = imp[a - 1], f"importaciones de {a - 1}"
        if i:
            out["meses"] = {"v": round(12 * r[1] / i, 2), "anio": a, **({"aviso": aviso} if aviso else {})}
    for clave, serie in (("inflacion", "inflacion"), ("crecimiento", "crecimiento"), ("cuenta", "cuenta_corriente")):
        s = g(serie)
        x = (anio, s.get(anio)) if anio is not None else _ultimo(s)
        if x and x[1] is not None:
            out[clave] = {"v": round(x[1], 2), "anio": x[0]}
    return out


def casos_crisis(panel: dict, desde: int = CRISIS_DESDE) -> list[dict]:
    """Cada crisis cambiaria del panel desde `desde` (sin Bolivia): país, año de la crisis y año anterior."""
    nombres = {p["iso3"]: p["nombre"] for p in C.paises()}
    out = []
    for iso, nombre in nombres.items():
        if iso == "BOL":
            continue
        for a in C.fechar(panel, iso)["cambiaria"]:
            if a >= desde:
                out.append({"iso": iso, "nombre": nombre, "crisis": a, "anio": a - 1})
    return sorted(out, key=lambda c: (c["crisis"], c["nombre"]))


def vecinos_sanos(panel: dict) -> list[dict]:
    nombres = {p["iso3"]: p["nombre"] for p in C.paises()}
    a0, a1 = VENTANA_SANOS
    out = []
    for iso in VECINOS:
        f = C.fechar(panel, iso)
        crisis = any(a0 <= a <= a1 for a in f["cambiaria"])
        inflacion = any(v is not None and v >= C.INFLACION_CRISIS and a0 <= a <= a1
                        for a, v in panel.get("inflacion", {}).get(iso, {}).items())
        if not crisis and not inflacion:
            out.append({"iso": iso, "nombre": nombres.get(iso, iso)})
    return out


def _mediana(filas: list[dict], clave: str) -> dict | None:
    xs = [f["valores"][clave]["v"] for f in filas if clave in f["valores"]]
    return {"v": round(median(xs), 2), "n": len(xs)} if xs else None


def bolivia_hoy(series: dict, pul: dict, panel: dict) -> dict:
    out = {}
    div, imp = (series.get("rin_divisas") or [None])[-1], (series.get("wb_importaciones") or [None])[-1]
    if div and imp and imp.valor:
        out["meses"] = {"v": round(12 * div.valor * 1e6 / imp.valor, 2), "fecha": div.fecha,
                        "aviso": f"divisas del BCB a {div.fecha[:7]}; importaciones de {imp.fecha[:4]}"}
    inf = (series.get("inflacion_12m") or [None])[-1]
    if inf:
        out["inflacion"] = {"v": round(inf.valor, 2), "fecha": inf.fecha, "aviso": "inflación a 12 meses (INE)"}
    t = next((t for t in pul.get("tarjetas", []) if t["id"] == "pib_proy" and t.get("valor") is not None), None)
    if t:
        out["crecimiento"] = {"v": round(t["valor"], 2), "fecha": t.get("fecha"), "aviso": "proyección para este año"}
    c = valores(panel, "BOL").get("cuenta")
    if c:
        out["cuenta"] = c
    return out


def comparacion(panel: dict, series: dict | None = None, pul: dict | None = None) -> dict:
    crisis = [dict(c, valores=valores(panel, c["iso"], c["anio"])) for c in casos_crisis(panel)]
    crisis = [c for c in crisis if c["valores"]]
    sanos = [dict(s, valores=valores(panel, s["iso"])) for s in vecinos_sanos(panel)]
    principales = ([{"id": "hoy", "nombre": "Bolivia hoy", "corto": "Bolivia hoy", "grupo": "bolivia", "valores": bolivia_hoy(series, pul, panel)}]
                   if series is not None and pul is not None else []) + [
        {"id": "bolivia", "nombre": "Bolivia en 2025", "corto": "Bolivia 2025", "grupo": "historia", "valores": valores(panel, "BOL", 2025)},
        {"id": "bonanza", "nombre": f"Bolivia en la bonanza ({AÑO_BONANZA})", "corto": f"Bolivia {AÑO_BONANZA} (bonanza)", "grupo": "historia",
         "valores": valores(panel, "BOL", AÑO_BONANZA)},
        {"id": "crisis", "nombre": "Países un año antes de su crisis", "corto": "Antes de una crisis", "grupo": "crisis",
         "valores": {k: m for k in ("meses", "inflacion", "crecimiento", "cuenta") if (m := _mediana(crisis, k))},
         "casos": len(crisis), "desde": CRISIS_DESDE},
        {"id": "sanos", "nombre": "Vecinos sin crisis", "corto": "Vecinos sin crisis", "grupo": "sanos",
         "valores": {k: m for k in ("meses", "inflacion", "crecimiento", "cuenta") if (m := _mediana(sanos, k))},
         "paises": [s["nombre"] for s in sanos]},
    ]
    detalle = ([{"id": f"{c['iso']}-{c['crisis']}", "nombre": f"{c['nombre']} {c['anio']}", "grupo": "crisis",
                 "nota": f"un año antes de su crisis de {c['crisis']}", "valores": c["valores"]}
                for c in crisis if c["crisis"] >= DETALLE_DESDE]
               + [{"id": s["iso"], "nombre": s["nombre"], "grupo": "sanos", "nota": "último dato", "valores": s["valores"]}
                  for s in sanos])
    return {"preguntas": PREGUNTAS, "principales": principales, "detalle": detalle,
            "crisis_todas": [{"nombre": c["nombre"], "crisis": c["crisis"]} for c in crisis]}


def termometro(historia_anual: list[dict], hoy: float) -> dict:
    por_anio = {r["anio"]: r for r in historia_anual}
    marcas = [{"anio": a, "indice": por_anio[a]["indice"], "etiqueta": t}
              for a, t in AÑOS_TERMOMETRO.items() if a in por_anio]
    if historia_anual:
        u = historia_anual[-1]
        if u["anio"] not in AÑOS_TERMOMETRO:
            marcas.append({"anio": u["anio"], "indice": u["indice"], "etiqueta": u.get("episodio") or "último año completo"})
    return {"hoy": hoy, "marcas": sorted(marcas, key=lambda m: m["indice"])}


def parecidos(historia_anual: list[dict], hoy: float, banda: float = BANDA_PARECIDO) -> dict:
    por_anio = {r["anio"]: r["indice"] for r in historia_anual}
    filas = []
    for a, v in sorted(por_anio.items()):
        if abs(v - hoy) > banda or a + 1 not in por_anio or a + 2 not in por_anio:
            continue
        sig = max((por_anio[a + 1], a + 1), (por_anio[a + 2], a + 2))
        filas.append({"anio": a, "indice": v, "max_siguiente": sig[0], "anio_max": sig[1], "alerta": sig[0] >= ALERTA})
    return {"banda": banda, "anios": filas, "n": len(filas), "alerta": sum(f["alerta"] for f in filas)}


def calcular(pul: dict, panel: dict | None, series: dict | None = None) -> dict:
    hist = pul.get("historia_anual") or []
    out = {"termometro": termometro(hist, pul["indice"]), "parecidos": parecidos(hist, pul["indice"]),
           "nota": "El índice de cada año se calcula con las reglas del tipo de cambio fijo, y el de hoy con las del "
                   "dólar flotante: se parecen, pero no son idénticos. Los años parecidos muestran lo que pasó, no lo "
                   "que va a pasar."}
    if panel:
        out["paises"] = comparacion(panel, series, pul)
    return out
