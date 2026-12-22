"""Catálogo de episodios de la historia económica de Bolivia (1900 -> hoy).

Cada episodio es un archivo data/episodios/<id>.json. La IA redacta borradores; una persona los revisa y cambia
"estado" a "revisado" en un pull request. Nada se publica como hecho revisado sin esa aprobación.

Reglas que el validador hace cumplir (las mismas en las pruebas y en el pull request):
- campos completos, título-conclusión corto, "en 1 minuto" breve;
- al menos dos fuentes con enlace;
- cada cifra clave: si dice de qué serie sale ("serie"), su valor debe coincidir con esa serie en ese año
  (data/historico/ o las series anuales del robot); si no, debe traer su propia fuente con enlace;
- los hilos ("lo que arrastramos") y los episodios relacionados deben existir;
- 2 o 3 preguntas de repaso (sesión 27) con su respuesta; la respuesta no trae datos nuevos: cada número que
  menciona tiene que estar en el propio episodio (texto o cifras clave);
- "en_simple" (sesión 36, lenguaje claro): el mismo "en 1 minuto" contado para quien lee con esfuerzo. Debe llegar
  a INFLESZ 65 o más (engine/legibilidad.py) y no trae datos nuevos: cada número sale del propio episodio. La página
  lo muestra primero y deja la versión original desplegable.
"""
from __future__ import annotations

import json
import os
import re

from engine import biblioteca, largo_plazo

RAIZ = os.path.join(largo_plazo._BASE, "data", "episodios")
SALIDA = os.path.join(largo_plazo._BASE, "site", "episodios.json")

CARRILES = {"economico": "Economía", "politico": "Política", "social": "Sociedad", "mundo": "Mundo"}

# Los problemas que arrastramos (sesión 22): cada episodio dice cuáles alimenta.
HILOS = {
    "materias_primas": "Dependencia de las materias primas",
    "fiscal": "Déficit fiscal y gasto público",
    "dolares": "Escasez de dólares y tipo de cambio",
    "inflacion": "Inflación y confianza en la moneda",
    "deuda": "Endeudamiento externo",
    "informalidad": "Informalidad y empleo",
    "instituciones": "Inestabilidad política e institucional",
    "territorio": "Territorio, mar y vecinos",
    "desigualdad": "Desigualdad, tierra e inclusión",
}

ESTADOS = ("borrador", "revisado")
OBLIGATORIOS = ("id", "anio_inicio", "anio_fin", "titulo", "en_1_minuto", "en_simple", "carriles", "que_paso", "causas",
                "consecuencias", "hilos", "cifras", "fuentes", "estado", "repaso")
MAX_TITULO, MAX_MINUTO = 90, 700
REPASO_MIN, REPASO_MAX, MAX_PREGUNTA, MAX_RESPUESTA = 2, 3, 160, 320
_NUM = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")


def _es_url(u) -> bool:
    return isinstance(u, str) and u.startswith(("http://", "https://"))


def valor_serie(serie: str, anio: int, recientes: dict | None = None):
    """Valor de una serie en un año: primero data/historico/, luego las series anuales del robot."""
    datos = largo_plazo.leer_serie(serie)
    if not datos and recientes is not None:
        datos = largo_plazo.anual(recientes.get(serie))
    return datos.get(anio)


def coincide(valor: float, referencia: float, tolerancia: float | None = None) -> bool:
    """Por defecto: 3 % del valor de la serie, y al menos 0,5 (para tasas chicas)."""
    tol = tolerancia if tolerancia is not None else max(0.5, 0.03 * abs(referencia))
    return abs(valor - referencia) <= tol


def numeros(texto: str) -> list[tuple[float, int]]:
    """Números escritos en español (11.750 / 8,7 / 1985) como (valor, decimales)."""
    out = []
    for m in _NUM.findall(texto or ""):
        entero, _, dec = m.replace(".", "").partition(",")
        out.append((float(f"{entero}.{dec}" if dec else entero), len(dec)))
    return out


def numeros_del_episodio(ep: dict) -> list[float]:
    textos = [ep.get(k) or "" for k in ("titulo", "en_1_minuto", "que_paso", "pregunta")]
    textos += list(ep.get("causas") or []) + list(ep.get("consecuencias") or [])
    textos += [str(c.get("texto", "")) for c in ep.get("cifras") or []]
    pool = [v for t in textos for v, _ in numeros(t)]
    pool += [float(c[k]) for c in ep.get("cifras") or [] for k in ("valor", "anio") if isinstance(c.get(k), (int, float))]
    return pool + [float(ep[k]) for k in ("anio_inicio", "anio_fin") if isinstance(ep.get(k), int)]


def _legible(texto: str) -> str:
    from engine import legibilidad
    return legibilidad.linea(texto)


def validar_repaso(ep: dict) -> list[str]:
    rep = ep.get("repaso")
    if not isinstance(rep, list) or not REPASO_MIN <= len(rep) <= REPASO_MAX:
        return [f"hacen falta de {REPASO_MIN} a {REPASO_MAX} preguntas de repaso"]
    e, pool = [], numeros_del_episodio(ep)
    for i, r in enumerate(rep, 1):
        q, a = (r.get("pregunta"), r.get("respuesta")) if isinstance(r, dict) else (None, None)
        if not isinstance(q, str) or "¿" not in q or not q.rstrip().endswith("?"):
            e.append(f"repaso {i}: la pregunta debe llevar ¿...?")
        elif len(q) > MAX_PREGUNTA:
            e.append(f"repaso {i}: pregunta de {len(q)} caracteres (máximo {MAX_PREGUNTA})")
        if not isinstance(a, str) or not a.strip():
            e.append(f"repaso {i}: falta la respuesta")
            continue
        if len(a) > MAX_RESPUESTA:
            e.append(f"repaso {i}: respuesta de {len(a)} caracteres (máximo {MAX_RESPUESTA})")
        for v, d in numeros(a):
            if not any(abs(round(n, d) - v) < 1e-9 for n in pool):
                e.append(f"repaso {i}: el número {v:g} de la respuesta no está en el episodio")
    return e


def validar(ep: dict, ids: set[str] | None = None, recientes: dict | None = None) -> list[str]:
    e = [f"falta '{c}'" for c in OBLIGATORIOS if ep.get(c) in (None, "", [])]
    if e:
        return e
    if not 1800 <= ep["anio_inicio"] <= ep["anio_fin"] <= 2100:
        e.append(f"años inválidos: {ep['anio_inicio']}-{ep['anio_fin']}")
    if len(ep["titulo"]) > MAX_TITULO:
        e.append(f"título de {len(ep['titulo'])} caracteres (máximo {MAX_TITULO})")
    if len(ep["en_1_minuto"]) > MAX_MINUTO:
        e.append(f"'en 1 minuto' de {len(ep['en_1_minuto'])} caracteres (máximo {MAX_MINUTO})")
    if len(ep["en_simple"]) > MAX_MINUTO:
        e.append(f"'en simple' de {len(ep['en_simple'])} caracteres (máximo {MAX_MINUTO})")
    from engine import legibilidad
    e += legibilidad.problemas(ep["en_simple"], que="'en simple'")
    pool = numeros_del_episodio(ep)
    for v, d in numeros(ep["en_simple"]):
        if not any(abs(round(n, d) - v) < 1e-9 for n in pool):
            e.append(f"'en simple': el número {v:g} no está en el episodio")
    if ep["estado"] not in ESTADOS:
        e.append(f"estado desconocido: {ep['estado']}")
    e += [f"carril desconocido: {c}" for c in ep["carriles"] if c not in CARRILES]
    e += [f"hilo desconocido: {h}" for h in ep["hilos"] if h not in HILOS]
    for campo in ("causas", "consecuencias"):
        if not isinstance(ep[campo], list):
            e.append(f"'{campo}' debe ser una lista")
    fuentes = [f for f in ep["fuentes"] if isinstance(f, dict) and f.get("cita") and _es_url(f.get("url"))]
    if len(fuentes) < 2:
        e.append("hacen falta al menos dos fuentes con cita y enlace")
    for i, c in enumerate(ep["cifras"], 1):
        falta = [k for k in ("texto", "valor", "unidad", "anio") if c.get(k) in (None, "")]
        if falta:
            e.append(f"cifra {i}: falta {', '.join(falta)}")
            continue
        if c.get("serie"):
            ref = valor_serie(c["serie"], int(c["anio"]), recientes)
            if ref is None:
                e.append(f"cifra {i} ({c['texto']}): la serie {c['serie']} no tiene dato en {c['anio']}")
            elif not coincide(float(c["valor"]), ref, c.get("tolerancia")):
                e.append(f"cifra {i} ({c['texto']}): dice {c['valor']}, la serie {c['serie']} da {ref:.6g} en {c['anio']}")
        elif not (c.get("fuente") and _es_url(c.get("url"))):
            e.append(f"cifra {i} ({c['texto']}): sin serie, necesita su propia fuente con enlace")
    for sid in ep.get("series", []):
        existe = largo_plazo.leer_serie(sid) or (recientes is not None and largo_plazo.anual(recientes.get(sid)))
        if not existe:
            e.append(f"serie para el gráfico inexistente o sin datos anuales: {sid}")
    e += validar_repaso(ep)
    if ids is not None:
        e += [f"episodio relacionado inexistente: {r}" for r in ep.get("relacionados", []) if r not in ids]
    return e


def cargar(raiz: str = RAIZ) -> list[dict]:
    if not os.path.isdir(raiz):
        return []
    eps = []
    for nombre in sorted(os.listdir(raiz)):
        if nombre.endswith(".json"):
            with open(os.path.join(raiz, nombre), encoding="utf-8") as fh:
                ep = json.load(fh)
            ep["_archivo"] = nombre
            eps.append(ep)
    return sorted(eps, key=lambda x: (x.get("anio_inicio", 0), x.get("id", "")))


def revisar(raiz: str = RAIZ, recientes: dict | None = None) -> dict[str, list[str]]:
    """{id: errores} de todo el catálogo (incluye ids repetidos y archivo con nombre distinto del id)."""
    eps = cargar(raiz)
    ids = [ep.get("id") for ep in eps]
    out = {}
    for ep in eps:
        err = validar(ep, set(ids), recientes)
        if ids.count(ep.get("id")) > 1:
            err.append("id repetido")
        if ep["_archivo"] != f"{ep.get('id')}.json":
            err.append(f"el archivo debe llamarse {ep.get('id')}.json")
        out[ep.get("id") or ep["_archivo"]] = err
    return out


def series_para(eps: list[dict], recientes: dict | None = None, contratos: dict | None = None) -> dict:
    """Datos anuales de las series que usan los episodios en sus gráficos, con nombre, unidad y fuente."""
    fichas = largo_plazo.leer_fichas(os.path.join(largo_plazo.RAIZ, "fuentes.json"))
    out = {}
    for sid in sorted({x for ep in eps for x in ep.get("series", [])}):
        datos = largo_plazo.leer_serie(sid)
        if datos:
            f = fichas.get(sid, {})
            meta = {"nombre": f.get("nombre", sid), "unidad": f.get("unidad", ""), "fuente": f.get("fuente", ""),
                    "nota": f.get("nota", "")}
        else:
            datos = largo_plazo.anual((recientes or {}).get(sid))
            c = (contratos or {}).get(sid, {})
            meta = {"nombre": c.get("nombre", sid), "unidad": c.get("unidad", ""), "fuente": c.get("fuente", ""), "nota": ""}
        if datos:
            meta["origen"] = biblioteca.origen(meta["fuente"], serie=sid)
            out[sid] = dict(meta, puntos=[[a, float(f"{v:.6g}")] for a, v in sorted(datos.items())])
    return out


def guardar(eps: list[dict], ruta: str = SALIDA, recientes: dict | None = None, contratos: dict | None = None) -> None:
    """site/episodios.json: los episodios sanos (los borradores van marcados) y los datos de sus gráficos."""
    limpios = [{k: v for k, v in ep.items() if not k.startswith("_")} for ep in eps]
    series = series_para(limpios, recientes, contratos)
    fichas = largo_plazo.leer_fichas(os.path.join(largo_plazo.RAIZ, "fuentes.json"))

    def de_serie(sid: str) -> dict | None:
        fuente = (fichas.get(sid) or (contratos or {}).get(sid) or {}).get("fuente", "")
        return biblioteca.origen(fuente, serie=sid)

    for ep in limpios:   # origen de cada cifra (sesión 32), sin tocar los episodios originales
        ep["cifras"] = [dict(c, origen=(de_serie(c["serie"]) if c.get("serie")
                                        else biblioteca.origen(c.get("fuente"), url=c.get("url", ""))))
                        for c in ep.get("cifras", [])]
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump({"_nota": "Catálogo de episodios. 'borrador' = redactado por IA, aún sin revisión humana.",
                   "carriles": CARRILES, "hilos": HILOS, "episodios": limpios,
                   "series": series}, fh, ensure_ascii=False, separators=(",", ":"))


def markdown(eps: list[dict], revision: dict[str, list[str]] | None = None) -> str:
    """Versión legible del catálogo, para revisar en GitHub sin abrir los JSON."""
    def num(v):
        return f"{v:,.2f}".rstrip("0").rstrip(".").replace(",", "X").replace(".", ",").replace("X", ".")

    def lista(items):
        return "\n".join(f"- {x}" for x in items)

    partes = ["# Catálogo de episodios (para revisar)",
              "Cada episodio está en `data/episodios/<id>.json`. Para aprobarlo, cambie `\"estado\": \"borrador\"` por "
              "`\"estado\": \"revisado\"`. Este archivo se genera con `python -m engine.episodios --markdown`.",
              "| Años | Episodio | Estado | Revisión automática |" + "\n" + "|---|---|---|---|" + "\n" + "\n".join(
                  f"| {ep['anio_inicio']}–{ep['anio_fin']} | [{ep['titulo']}](#{ep['id']}) | {ep['estado']} | "
                  + ("✅" if not (revision or {}).get(ep["id"]) else "❌ " + "; ".join(revision[ep["id"]])) + " |"
                  for ep in eps)]
    for ep in eps:
        cifras = [f"{c['texto']} ({c['anio']}): **{num(float(c['valor']))} {c['unidad']}** — "
                  + (f"serie `{c['serie']}`" if c.get("serie") else f"[{c.get('fuente', '')}]({c.get('url', '')})")
                  for c in ep["cifras"]]
        partes += ["---", f'<a id="{ep["id"]}"></a>' + "\n" + f"## {ep['anio_inicio']}–{ep['anio_fin']}: {ep['titulo']}",
                   f"`{ep['id']}` · {', '.join(CARRILES[c] for c in ep['carriles'] if c in CARRILES)} · "
                   f"arrastra: {', '.join(HILOS.get(h, h) for h in ep['hilos'])}",
                   f"**En 1 minuto.** {ep['en_1_minuto']}",
                   f"**En simple** (lo que muestra la página; {_legible(ep['en_simple'])}). {ep['en_simple']}",
                   f"**Qué pasó.** {ep['que_paso']}",
                   "**Causas**" + "\n" + lista(ep["causas"]), "**Consecuencias**" + "\n" + lista(ep["consecuencias"]),
                   "**Cifras clave**" + "\n" + lista(cifras)]
        if ep.get("pregunta"):
            partes.append(f"**Prediga antes de ver:** {ep['pregunta']}")
        if ep.get("repaso"):
            partes.append("**Preguntas de repaso**" + "\n" + lista(f"{r['pregunta']} → {r['respuesta']}" for r in ep["repaso"]))
        partes.append("**Fuentes**" + "\n" + lista(f"[{f['cita']}]({f['url']})" for f in ep["fuentes"]))
    return "\n\n".join(partes) + "\n"


if __name__ == "__main__":
    import sys
    from pipeline import store
    res = revisar(recientes=store.por_serie(store.leer()))
    if "--markdown" in sys.argv:
        ruta = os.path.join(largo_plazo._BASE, "reports", "episodios.md")
        with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(markdown(cargar(), res))
        print(f"escrito {ruta}")
    malos = {k: v for k, v in res.items() if v}
    for k, v in res.items():
        print(("✅ " if not v else "❌ ") + k + ("" if not v else "\n   - " + "\n   - ".join(v)))
    print(f"\n{len(res) - len(malos)} de {len(res)} episodios pasan la revisión.")
    sys.exit(1 if malos else 0)
