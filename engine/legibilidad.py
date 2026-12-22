"""Legibilidad de textos en español (sesión 36, fase 4 "que lo entienda cualquiera").

Dos medidas clásicas, las dos sobre sílabas por palabra y palabras por oración:
- Fernández-Huerta (1959), adaptación de Flesch al español:
      L = 206,84 − 0,60·P − 1,02·F
  P = sílabas cada 100 palabras; F = oraciones cada 100 palabras. Escala (grado escolar aproximado):
  90-100 muy fácil (4.º de primaria), 80-90 fácil (5.º), 70-80 algo fácil (6.º), 60-70 normal (7.º-8.º),
  50-60 algo difícil, 30-50 difícil, 0-30 muy difícil.
- Szigriszt-Pazos (1993), con la escala INFLESZ de Barrio-Cantalejo y otros (2008):
      IFSZ = 206,835 − 62,3·(sílabas/palabras) − (palabras/oraciones)
  < 40 muy difícil, 40-55 algo difícil, 55-65 normal, 65-80 bastante fácil, > 80 muy fácil.

Cómo se cuenta (fijado el 22-dic-2026, antes de medir los textos de la página):
- palabras: grupos de letras; un número (7,8 / 11.750 / 1985) cuenta como UNA palabra de DOS sílabas (se lee en voz
  alta, pero no se quiere castigar ni premiar un texto por traer cifras);
- oraciones: terminan en . ! ? o en un salto de línea; un punto entre dígitos (11.750) no corta;
- sílabas: núcleos vocálicos. Dos vocales fuertes seguidas (a, e, o y las acentuadas) son hiato y cuentan dos; una débil
  (i, u, ü) junto a otra vocal forma diptongo y cuenta una; la "u" de que/qui/gue/gui no suena y no cuenta.
  Es la regla de los programas de legibilidad; se equivoca en pocos casos (p. ej. "guion"), sin efecto en el puntaje.

Regla de escritura (sesión 36): el contenido NUEVO para el público (informe semanal, versiones "en simple" de los
episodios) tiene que llegar a INFLESZ 65 o más ("bastante fácil", el nivel de la educación primaria). Ver REGLA_DESDE.
Por qué INFLESZ y no Fernández-Huerta: al medir los textos de la página, Fernández-Huerta daba "muy fácil" (91) a
"En pocas palabras", con oraciones de 22 a 33 palabras; casi no castiga las oraciones largas, que es justo lo que
más cuesta a quien lee con esfuerzo. INFLESZ resta las palabras por oración de forma directa y está validada en
español. Se informan las dos; la regla usa INFLESZ. (Decidido el 22-dic-2026 después de medir; se deja escrito.)
"""
from __future__ import annotations

import re

MINIMO = 65.0                 # INFLESZ: "bastante fácil", nivel de la educación primaria
REGLA_DESDE = "2026-12-23"    # se exige a lo que se escriba desde esta fecha; lo anterior solo se mide

ESCALA_FH = [(90, "muy fácil", "4.º de primaria"), (80, "fácil", "5.º de primaria"), (70, "algo fácil", "6.º de primaria"),
             (60, "normal", "7.º y 8.º"), (50, "algo difícil", "secundaria"), (30, "difícil", "bachillerato y universidad"),
             (-1e9, "muy difícil", "universitario")]
ESCALA_INFLESZ = [(80, "muy fácil"), (65, "bastante fácil"), (55, "normal"), (40, "algo difícil"), (-1e9, "muy difícil")]

_FUERTES = set("aeoáéíóú")
_VOCALES = set("aeiouáéíóúü")
_TOKEN = re.compile(r"\d[\d.,]*\d|\d|[^\W\d_]+", re.U)
_FIN = re.compile(r"(?<!\d)[.!?…]+(?!\d)|[.!?…]+(?=\s|$)|\n+")


def silabas(palabra: str) -> int:
    p = palabra.lower()
    n, previa = 0, ""
    for i, c in enumerate(p):
        if c not in _VOCALES:
            previa = ""
            continue
        # la u muda de que, qui, gue, gui
        if c == "u" and i > 0 and p[i - 1] in "qg" and i + 1 < len(p) and p[i + 1] in "eiéí":
            previa = ""
            continue
        if not previa or (previa in _FUERTES and c in _FUERTES):
            n += 1
        previa = c
    return max(1, n)


def medir(texto: str) -> dict:
    """Cuenta palabras, sílabas y oraciones, y calcula las dos medidas."""
    t = re.sub(r"https?://\S+", " ", texto or "")
    t = re.sub(r"[*_`#>\[\]()]", " ", t)            # marcas de markdown y enlaces
    oraciones = [o for o in _FIN.split(t) if _TOKEN.search(o)]
    palabras = _TOKEN.findall(t)
    if not palabras:
        return {"palabras": 0, "oraciones": 0, "silabas": 0, "fernandez_huerta": None, "inflesz": None}
    s = sum(2 if w[0].isdigit() else silabas(w) for w in palabras)
    w, f = len(palabras), max(1, len(oraciones))
    fh = 206.84 - 0.60 * (100 * s / w) - 1.02 * (100 * f / w)
    sz = 206.835 - 62.3 * (s / w) - (w / f)
    return {"palabras": w, "oraciones": f, "silabas": s, "palabras_por_oracion": round(w / f, 1),
            "silabas_por_palabra": round(s / w, 2), "fernandez_huerta": round(fh, 1), "inflesz": round(sz, 1)}


def nivel(fh: float | None) -> tuple[str, str]:
    if fh is None:
        return ("sin texto", "")
    return next((n, g) for lim, n, g in ESCALA_FH if fh >= lim)


def nivel_inflesz(sz: float | None) -> str:
    if sz is None:
        return "sin texto"
    return next(n for lim, n in ESCALA_INFLESZ if sz >= lim)


def problemas(texto: str, minimo: float = MINIMO, que: str = "el texto") -> list[str]:
    """Lista vacía si se lee bien (INFLESZ ≥ minimo); si no, qué falla y qué hacer (para el revisor y la rutina)."""
    m = medir(texto)
    if m["inflesz"] is None or m["inflesz"] >= minimo:
        return []
    largas = sorted((o.strip() for o in _FIN.split(texto) if len(_TOKEN.findall(o)) > 18),
                    key=lambda o: -len(_TOKEN.findall(o)))[:3]
    consejo = (" Oraciones más largas: " + " | ".join(f"«{o[:80]}…» ({len(_TOKEN.findall(o))} palabras)" for o in largas)
               if largas else "")
    return [f"{que} se lee con dificultad: INFLESZ {m['inflesz']:g} ({nivel_inflesz(m['inflesz'])}); hace falta {minimo:g} "
            f"o más (bastante fácil). Tiene {m['palabras_por_oracion']:g} palabras por oración y "
            f"{m['silabas_por_palabra']:g} sílabas por palabra: corte las oraciones (una idea por oración, 15 palabras o "
            f"menos) y cambie palabras largas por otras comunes.{consejo}"]


def linea(texto: str) -> str:
    m = medir(texto)
    if m["inflesz"] is None:
        return "sin texto"
    n, g = nivel(m["fernandez_huerta"])
    return (f"INFLESZ {m['inflesz']:g} ({nivel_inflesz(m['inflesz'])}) · Fernández-Huerta {m['fernandez_huerta']:g} "
            f"({n}, {g}) · {m['palabras']} palabras, {m['palabras_por_oracion']:g} por oración")


def main(argv: list[str]) -> int:
    """python -m engine.legibilidad <archivo.md|archivo.json> ...: mide cada texto (para las rutinas, antes de proponer)."""
    import json
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    malos = 0
    for ruta in argv:
        crudo = open(ruta, encoding="utf-8").read()
        texto = json.loads(crudo).get("en_simple", "") if ruta.endswith(".json") else crudo
        p = problemas(texto)
        print(f"{'❌' if p else '✅'} {ruta}: {linea(texto)}")
        for x in p:
            print(f"   - {x}")
        malos += bool(p)
    return 1 if malos else 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))


def html_metodologia() -> str:
    """Sección de Cómo se calcula: la regla y cómo están hoy los textos (medidos al armar la página)."""
    from html import escape as E

    from engine import episodios, glosario
    eps = episodios.cargar()
    antes = sorted(medir(e["en_1_minuto"])["inflesz"] for e in eps)
    ahora = sorted(medir(e.get("en_simple", ""))["inflesz"] or 0 for e in eps)
    med = lambda xs: xs[len(xs) // 2] if xs else 0
    g = medir(" ".join(f"{t['que']} {t['importa']} {t['bolsillo']}" for t in glosario.TERMINOS))
    f = lambda x: f"{x:.1f}".replace(".", ",")
    return f"""
<h2 id="lenguaje-claro">Lenguaje claro: cómo medimos si se entiende</h2>
<p>Escribimos para una persona adulta que lee con esfuerzo (en la evaluación ERCE 2023, solo el 18,5 % de los
estudiantes de sexto de primaria de Bolivia llegó al nivel mínimo en lectura). Cada texto nuevo se mide con la escala
<b>INFLESZ</b> (Szigriszt-Pazos, validada en español por Barrio-Cantalejo y otros, 2008), que cuenta sílabas por palabra
y palabras por oración. La regla: <b>{MINIMO:g} o más</b>, "bastante fácil", el nivel de la educación primaria. El
informe semanal que no llega no se publica, y un episodio sin su versión simple no pasa la revisión.</p>
<ul>
<li><b>Episodios, "en 1 minuto":</b> la versión original tenía una mediana de {f(med(antes))}
({E(nivel_inflesz(med(antes)))}); {sum(x >= MINIMO for x in antes)} de {len(antes)} llegaban a {MINIMO:g}. La versión
simple, que la página muestra primero, tiene una mediana de {f(med(ahora))}; llegan {sum(x >= MINIMO for x in ahora)}
de {len(ahora)}. Las dos están en cada episodio.</li>
<li><b>Palabras, en simple:</b> {f(g["inflesz"])} ({E(nivel_inflesz(g["inflesz"]))}).</li>
</ul>
<p>Cómo se cuenta: <code>engine/legibilidad.py</code>. También se informa la medida de Fernández-Huerta, pero no se usa
como regla: casi no castiga las oraciones largas, que es lo que más cuesta a quien lee con esfuerzo.</p>
"""
