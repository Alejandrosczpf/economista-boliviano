"""Ficha de juicio y registro de aciertos (sesión 31).

El usuario autorizó el 19-dic-2026 publicar escenarios con probabilidades, siempre con la tasa base al lado, fuera de
muestra y con registro de aciertos. Esta sesión no pronostica con un modelo: ayuda a una PERSONA a poner sus propias
probabilidades con método (tasa base primero, lista de control, pre-mortem) y lleva la cuenta de sus aciertos.

Reglas fijadas ANTES de ver ningún resultado (19-dic-2026). Si se cambian después, anotarlo aquí y publicar las dos.

Preguntas (PREGUNTAS): cuatro, cada una con tres escenarios que no se pisan y cubren todo:
 - el estado del índice dentro de 12 meses (calma, vigilancia o alerta);
 - el color de la inflación a 12 meses, del cambio de las reservas en un año y del déficit fiscal dentro de 12 meses
   (verde, amarillo o rojo, con los mismos umbrales del índice).
 Se eligieron porque el robot las resuelve solo y porque tienen historia anual desde 1980 para la tasa base.

Resolución: a los 365 días de la fecha de la ficha, con la memoria diaria del índice (data/indice.csv). Cuenta la fila
de ese día; si falta o no es "suficiente" (vota menos de la mitad), la última fila válida de los 7 días anteriores.
Si no hay ninguna, queda sin resolver; a los 30 días de vencida sin dato, se anula (no cuenta para nadie).

Tasa base (la vista de afuera): en la prueba retrospectiva anual (1980 al último año), cuántas veces el año siguiente
quedó en cada escenario cuando el año de partida estaba en el mismo estado que hoy. Se suaviza sumando 1 a cada
escenario (regla de Laplace), para que ninguno tenga 0 %. Si hay menos de 5 años de partida con el estado de hoy, se
usa la frecuencia de todos los años y se dice. Límite: los datos anuales son de fin de año y de otras fuentes que los
diarios (por ejemplo, reservas brutas con oro del Banco Mundial frente a las RIN del BCB).

Puntaje: Brier de varias categorías, suma de (p - resultado)^2 en los tres escenarios, de 0 (acierto pleno) a 2.
Repartir un tercio a cada uno da siempre 0,667. Menor es mejor.

Registro público:
 - el robot anota cada mes la tasa base de cada pregunta (data/juicios/registro.csv, una vez por mes, nunca se
   reescribe): es el rival que una persona tiene que superar;
 - las fichas que el usuario decida publicar (botón "Copiar para publicar" → data/juicios/fichas/*.json) se
   verifican y se puntúan igual. Lo que queda solo en el navegador es privado.
Prueba con la historia (fuera de muestra): cada año desde 1990, la tasa base calculada solo con los años anteriores,
frente a repartir un tercio y frente a la frecuencia sin condicionar.
"""
from __future__ import annotations

import csv
import json
import os
from datetime import date, timedelta

from pipeline.store import RAIZ

CARPETA = os.path.join(RAIZ, "data", "juicios")
REGISTRO = os.path.join(CARPETA, "registro.csv")
FICHAS = os.path.join(CARPETA, "fichas")
INDICE = os.path.join(RAIZ, "data", "indice.csv")
SALIDA = os.path.join(RAIZ, "site", "juicio.json")
INFORME = os.path.join(RAIZ, "reports", "juicio.md")

HORIZONTE = 365
TOLERANCIA = 7
ANULAR_TRAS = 30
MIN_CASOS = 5
DESDE_PRUEBA = 1990

SEMAFORO = [("verde", "Verde"), ("amarillo", "Amarillo"), ("rojo", "Rojo")]
ESTADOS = [("calma", "Calma"), ("vigilancia", "Vigilancia"), ("alerta", "Alerta")]
PREGUNTAS = [
    {"id": "indice", "titulo": "Estado del índice",
     "pregunta": "Dentro de 12 meses, ¿en qué estado estará el índice de riesgo?", "escenarios": ESTADOS},
    {"id": "inflacion_12m", "titulo": "Inflación a 12 meses",
     "pregunta": "Dentro de 12 meses, ¿de qué color estará la inflación a 12 meses?", "escenarios": SEMAFORO},
    {"id": "rin_var_12m", "titulo": "Reservas: cambio en un año",
     "pregunta": "Dentro de 12 meses, ¿de qué color estará el cambio de las reservas en un año?", "escenarios": SEMAFORO},
    {"id": "deficit_fiscal", "titulo": "Déficit fiscal",
     "pregunta": "Dentro de 12 meses, ¿de qué color estará el déficit fiscal?", "escenarios": SEMAFORO},
]
POR_ID = {p["id"]: p for p in PREGUNTAS}
LETRA = {"calma": "c", "vigilancia": "v", "alerta": "a", "verde": "V", "amarillo": "A", "rojo": "R"}
DE_LETRA = {v: k for k, v in LETRA.items()}
SENAL = {0.0: "verde", 0.5: "amarillo", 1.0: "rojo"}


# ---------- estados ----------

def _senal_a_color(v) -> str | None:
    if v in (None, ""):
        return None
    try:
        return SENAL.get(float(v))
    except ValueError:
        return None


def estado_fila(fila: dict, pregunta: str) -> str | None:
    """Escenario de una fila de data/indice.csv (o de la historia anual, con 'senales')."""
    if pregunta == "indice":
        if "votan" in fila and 2 * int(fila["votan"]) <= int(fila["de"]):
            return None
        return fila.get("estado") or None
    if "senales" in fila:
        return _senal_a_color((fila["senales"] or {}).get(pregunta))
    return _senal_a_color(fila.get(pregunta))


def leer_indice(ruta: str = INDICE) -> list[dict]:
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return sorted(csv.DictReader(f), key=lambda r: r["fecha"])


def historial(filas: list[dict]) -> dict:
    """Un carácter por día y pregunta desde la primera fila ('-' = sin dato): lo que usa la página para resolver."""
    if not filas:
        return {"inicio": None, "estados": {p["id"]: "" for p in PREGUNTAS}}
    por_fecha = {r["fecha"]: r for r in filas}
    d0, d1 = date.fromisoformat(filas[0]["fecha"]), date.fromisoformat(filas[-1]["fecha"])
    dias = [(d0 + timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]
    est = {}
    for p in PREGUNTAS:
        est[p["id"]] = "".join(LETRA.get(estado_fila(por_fecha[d], p["id"]) if d in por_fecha else None, "-")
                               for d in dias)
    return {"inicio": d0.isoformat(), "estados": est}


def resolver(fecha: str, pregunta: str, hist: dict, hoy: date) -> dict:
    """Resultado de una ficha hecha en `fecha`: {'estado': 'pendiente'|'resuelta'|'anulada', 'resultado', 'vence'}."""
    vence = date.fromisoformat(fecha) + timedelta(HORIZONTE)
    out = {"vence": vence.isoformat(), "estado": "pendiente", "resultado": None}
    if hoy < vence or not hist.get("inicio"):
        return out
    s = hist["estados"].get(pregunta, "")
    d0 = date.fromisoformat(hist["inicio"])
    for atras in range(TOLERANCIA + 1):
        i = (vence - timedelta(atras) - d0).days
        if 0 <= i < len(s) and s[i] != "-":
            return {**out, "estado": "resuelta", "resultado": DE_LETRA[s[i]]}
    if (hoy - vence).days >= ANULAR_TRAS:
        out["estado"] = "anulada"
    return out


def brier(p: list[float], escenarios: list[str], resultado: str) -> float:
    """p en fracciones (suman 1), en el orden de `escenarios`."""
    return sum((pi - (1.0 if e == resultado else 0.0)) ** 2 for pi, e in zip(p, escenarios))


# ---------- tasa base ----------

def transiciones(anual: list[dict], pregunta: str, hasta: int | None = None) -> list[tuple[str, str]]:
    """Pares (estado del año t, estado del año t+1) de la prueba retrospectiva, con t+1 <= hasta."""
    por_anio = {r["anio"]: estado_fila(r, pregunta) for r in anual}
    return [(por_anio[a], por_anio[a + 1]) for a in sorted(por_anio)
            if a + 1 in por_anio and por_anio[a] and por_anio[a + 1] and (hasta is None or a + 1 <= hasta)]


def tasa_base(pares: list[tuple[str, str]], hoy: str | None, escenarios: list[str]) -> dict:
    con = [b for a, b in pares if a == hoy] if hoy else []
    condicionada = len(con) >= MIN_CASOS
    usados = con if condicionada else [b for _, b in pares]
    cuenta = [usados.count(e) for e in escenarios]
    n = len(usados)
    p = [(c + 1) / (n + len(escenarios)) for c in cuenta]
    return {"p": p, "cuenta": cuenta, "n": n, "condicionada": condicionada, "casos_hoy": len(con), "hoy": hoy}


def prueba_historica(anual: list[dict], desde: int = DESDE_PRUEBA) -> dict:
    """Fuera de muestra: cada año t+1 desde `desde`, la tasa base con los años anteriores frente a dos rivales."""
    out = {}
    for preg in PREGUNTAS:
        esc = [k for k, _ in preg["escenarios"]]
        pares = transiciones(anual, preg["id"])
        anios = {r["anio"]: estado_fila(r, preg["id"]) for r in anual}
        b_base, b_clima, b_unif, aciertos = [], [], [], 0
        for a in sorted(anios):
            if a + 1 < desde or a + 1 not in anios or not anios[a] or not anios[a + 1]:
                continue
            previos = transiciones(anual, preg["id"], hasta=a)
            if len(previos) < MIN_CASOS:
                continue
            tb = tasa_base(previos, anios[a], esc)
            clima = tasa_base(previos, None, esc)
            real = anios[a + 1]
            b_base.append(brier(tb["p"], esc, real))
            b_clima.append(brier(clima["p"], esc, real))
            b_unif.append(brier([1 / 3] * 3, esc, real))
            aciertos += esc[max(range(3), key=lambda i: tb["p"][i])] == real
        n = len(b_base)
        out[preg["id"]] = {"n": n, "pares": len(pares),
                           "brier_base": sum(b_base) / n if n else None,
                           "brier_sin_condicionar": sum(b_clima) / n if n else None,
                           "brier_tercios": sum(b_unif) / n if n else None,
                           "aciertos_mas_probable": aciertos}
    return out


# ---------- registro público ----------

CAMPOS = ["fecha", "pregunta", "hoy", "p1", "p2", "p3", "n", "condicionada"]


def leer_registro(ruta: str = REGISTRO) -> list[dict]:
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def anotar_mes(bases: dict, hoy: date, ruta: str = REGISTRO) -> bool:
    """Anota la tasa base de cada pregunta UNA vez por mes (la primera corrida del mes); nunca reescribe."""
    previas = leer_registro(ruta)
    if any(r["fecha"][:7] == hoy.isoformat()[:7] for r in previas):
        return False
    nuevas = [{"fecha": hoy.isoformat(), "pregunta": pid, "hoy": b["hoy"] or "",
               "p1": f"{b['p'][0]:.4f}", "p2": f"{b['p'][1]:.4f}", "p3": f"{b['p'][2]:.4f}",
               "n": b["n"], "condicionada": int(b["condicionada"])} for pid, b in bases.items()]
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    nuevo = not os.path.exists(ruta)
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS, lineterminator="\n")
        if nuevo:
            w.writeheader()
        w.writerows(nuevas)
    return True


def validar_ficha(f: dict) -> list[str]:
    """Una ficha publicada (data/juicios/fichas/*.json), con el formato que exporta la página."""
    err = []
    preg = POR_ID.get(f.get("pregunta"))
    if not preg:
        return [f"pregunta desconocida: {f.get('pregunta')}"]
    try:
        date.fromisoformat(str(f.get("fecha")))
    except ValueError:
        err.append("fecha inválida (AAAA-MM-DD)")
    p = f.get("p")
    if not isinstance(p, list) or len(p) != 3 or not all(isinstance(x, (int, float)) and 0 <= x <= 100 for x in p):
        err.append("p: tres porcentajes de 0 a 100")
    elif abs(sum(p) - 100) > 0.5:
        err.append("las probabilidades deben sumar 100")
    if len(str(f.get("premortem", "")).strip()) < 20:
        err.append("falta el pre-mortem (al menos una frase)")
    esc = [k for k, _ in preg["escenarios"]]
    if f.get("hoy") and f["hoy"] not in esc:
        err.append("estado de partida desconocido")
    return err


def cargar_fichas(carpeta: str = FICHAS) -> tuple[list[dict], dict[str, list[str]]]:
    if not os.path.isdir(carpeta):
        return [], {}
    buenas, malas = [], {}
    for n in sorted(os.listdir(carpeta)):
        if not n.endswith(".json"):
            continue
        with open(os.path.join(carpeta, n), encoding="utf-8") as fh:
            f = json.load(fh)
        e = validar_ficha(f)
        if e:
            malas[n] = e
        else:
            buenas.append({**f, "archivo": n})
    return buenas, malas


def puntuar(items: list[dict], hist: dict, hoy: date) -> list[dict]:
    """items: {'fecha','pregunta','p' (fracciones)} → con resolución y Brier si ya se resolvió."""
    out = []
    for it in items:
        esc = [k for k, _ in POR_ID[it["pregunta"]]["escenarios"]]
        r = resolver(it["fecha"], it["pregunta"], hist, hoy)
        b = brier(it["p"], esc, r["resultado"]) if r["estado"] == "resuelta" else None
        out.append({**it, **r, "brier": b})
    return out


# ---------- salida ----------

def calcular(anual: list[dict], filas: list[dict]) -> dict:
    ultima = filas[-1] if filas else {}
    bases = {}
    for preg in PREGUNTAS:
        esc = [k for k, _ in preg["escenarios"]]
        hoy_est = estado_fila(ultima, preg["id"]) if ultima else None
        bases[preg["id"]] = tasa_base(transiciones(anual, preg["id"]), hoy_est, esc)
    anios = [r["anio"] for r in anual]
    return {"bases": bases, "prueba": prueba_historica(anual),
            "desde": min(anios) if anios else None, "hasta": max(anios) if anios else None,
            "fecha_hoy": ultima.get("fecha")}


def guardar(anual: list[dict], hoy: date, ruta: str = SALIDA, informe_ruta: str = INFORME,
            filas: list[dict] | None = None, registro_ruta: str = REGISTRO, fichas_carpeta: str = FICHAS) -> dict:
    filas = leer_indice() if filas is None else filas
    c = calcular(anual, filas)
    anotar_mes(c["bases"], hoy, registro_ruta)
    hist = historial(filas)
    registro = puntuar([{"fecha": r["fecha"], "pregunta": r["pregunta"], "hoy": r["hoy"] or None,
                         "p": [float(r["p1"]), float(r["p2"]), float(r["p3"])]}
                        for r in leer_registro(registro_ruta) if r["pregunta"] in POR_ID], hist, hoy)
    buenas, malas = cargar_fichas(fichas_carpeta)
    fichas = puntuar([{"fecha": f["fecha"], "pregunta": f["pregunta"], "hoy": f.get("hoy"), "autor": f.get("autor", ""),
                       "p": [x / 100 for x in f["p"]], "premortem": f["premortem"], "archivo": f["archivo"]}
                      for f in buenas], hist, hoy)
    salida = {
        "_nota": "Ficha de juicio (sesión 31). Lo calcula engine/juicio.py; reglas en su docstring.",
        "reglas": {"horizonte": HORIZONTE, "tolerancia": TOLERANCIA, "anular_tras": ANULAR_TRAS,
                   "min_casos": MIN_CASOS, "desde_prueba": DESDE_PRUEBA, "anual_desde": c["desde"],
                   "anual_hasta": c["hasta"]},
        "preguntas": [{**{k: p[k] for k in ("id", "titulo", "pregunta")},
                       "escenarios": [{"id": k, "nombre": n} for k, n in p["escenarios"]],
                       "base": c["bases"][p["id"]], "prueba": c["prueba"][p["id"]]} for p in PREGUNTAS],
        "fecha_datos": c["fecha_hoy"],
        "historial": hist,
        "registro": registro,
        "fichas": fichas,
        "fichas_rechazadas": malas,
    }
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    with open(informe_ruta, "w", encoding="utf-8") as f:
        f.write(informe(salida))
    return salida


def _p(x: float | None, d: int = 0) -> str:
    return "—" if x is None else f"{100 * x:.{d}f} %".replace(".", ",")


def _b(x: float | None) -> str:
    return "—" if x is None else f"{x:.3f}".replace(".", ",")


def informe(s: dict) -> str:
    r = s["reglas"]
    l = ["# Ficha de juicio y registro de aciertos", "",
         f"Generado con los datos del {s['fecha_datos']}. Reglas en `engine/juicio.py` (fijadas el 19-dic-2026).", "",
         "## Tasa base de hoy (la vista de afuera)", "",
         "| Pregunta | Hoy | " + " | ".join(["Escenario 1", "Escenario 2", "Escenario 3"]) + " | Años | ¿Condicionada? |",
         "|---|---|---|---|---|---|---|"]
    for p in s["preguntas"]:
        b = p["base"]
        celdas = [f"{e['nombre']}: {_p(x)} ({c})" for e, x, c in zip(p["escenarios"], b["p"], b["cuenta"])]
        l.append(f"| {p['titulo']} | {b['hoy'] or 'sin dato'} | " + " | ".join(celdas)
                 + f" | {b['n']} | {'sí' if b['condicionada'] else 'no: pocos años con el estado de hoy'} |")
    l += ["", f"## Prueba con la historia ({r['desde_prueba']}-{r['anual_hasta']}, fuera de muestra)", "",
          "Brier medio (0 perfecto, 2 peor; menor es mejor).", "",
          "| Pregunta | Años | Tasa base condicionada | Sin condicionar | Un tercio a cada uno | Acertó el más probable |",
          "|---|---|---|---|---|---|"]
    for p in s["preguntas"]:
        t = p["prueba"]
        l.append(f"| {p['titulo']} | {t['n']} | {_b(t['brier_base'])} | {_b(t['brier_sin_condicionar'])} | "
                 f"{_b(t['brier_tercios'])} | {t['aciertos_mas_probable']} de {t['n']} |")
    res = [x for x in s["registro"] if x["estado"] == "resuelta"]
    pend = [x for x in s["registro"] if x["estado"] == "pendiente"]
    l += ["", "## Registro público", "",
          f"Tasa base anotada por el robot: {len(s['registro'])} pronósticos ({len(res)} resueltos, {len(pend)} pendientes"
          + (f"; el primero vence el {min(x['vence'] for x in pend)}" if pend else "") + ").",
          f"Fichas publicadas por el usuario: {len(s['fichas'])}"
          + (f" (rechazadas: {', '.join(s['fichas_rechazadas'])})" if s["fichas_rechazadas"] else "") + "."]
    if res:
        l.append(f"Brier medio de la tasa base resuelta: {_b(sum(x['brier'] for x in res) / len(res))}.")
    return "\n".join(l) + "\n"


def html_metodologia() -> str:
    """Sección de metodologia.html: las reglas del docstring y la prueba con la historia."""
    from html import escape as E
    bloques, actual = [], []
    for linea in (__doc__ or "").strip().splitlines()[2:]:
        if not linea.strip():
            bloques, actual = (bloques + [actual]) if actual else bloques, []
        else:
            actual.append(linea)
    if actual:
        bloques.append(actual)
    partes = []
    for b in bloques:
        cab, items = [], []
        for x in b:
            if x.lstrip().startswith("- "):
                items.append(x.strip()[2:])
            elif items:
                items[-1] += " " + x.strip()
            else:
                cab.append(x.strip())
        partes.append((f"<p>{E(' '.join(cab))}</p>" if cab else "")
                      + ("<ul>" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>" if items else ""))
    return """
<h2 id="juicio">Ficha de juicio y registro de aciertos</h2>
<p>La vista <a href="index.html#/juicio">Ficha de juicio</a> ayuda a poner probabilidades propias con método y lleva la
cuenta de los aciertos. Se calcula con <code>engine/juicio.py</code>; el resultado de hoy está en
<code>reports/juicio.md</code>.</p>
""" + "\n".join(partes)


if __name__ == "__main__":
    from datetime import date as _d

    from engine import historia
    from pipeline import store
    anual = historia.prueba_retrospectiva(store.por_serie(store.leer()), 1980, _d.today().year - 1)
    c = calcular(anual, leer_indice())
    for p in PREGUNTAS:
        print(p["id"], json.dumps(c["bases"][p["id"]], ensure_ascii=False), json.dumps(c["prueba"][p["id"]]))
