"""Origen de cada cifra y Biblioteca de fuentes (sesión 32).

Idea tomada de la calculadora de inflación argentina (abenassi/calculadora-inflacion-ar, MIT): "nunca confunde un
dato oficial con una estimación". Cada cifra visible lleva una etiqueta corta con su origen, y un enlace a la
Biblioteca de fuentes (site/fuentes.html), que explica cada tipo y da la licencia de cada serie.

Reglas fijadas antes de clasificar (el orden importa: gana la primera que se cumple):
 1. Proyecciones (pib_proy y sus fuentes) y estimaciones con modelo (empleo vulnerable de la OIT) → "estimado".
    No son datos observados, aunque los publique un organismo oficial.
 2. Un cálculo nuestro que combina varias fuentes o aplica una fórmula (tarjetas de contexto) → "cálculo propio".
 3. paralelo.bo → "P2P": precio de mercado, no oficial.
 4. "X vía Y": si Y es una institución oficial boliviana, cuenta como dato oficial de X; si no, es "prensa".
    Un enlace a un periódico también es "prensa".
 5. BCB, INE, MEFP, UDAPE (o un documento de un sitio gob.bo) → dato oficial: "BCB ✓".
 6. FMI y Banco Mundial → organismo internacional (compilan datos oficiales; pueden diferir un poco del dato nacional).
 7. Maddison, Clio Infra y el Atlas de Harvard → reconstrucción histórica.
 8. Cualquier otra cita con enlace (estudio, libro, ley, informe) → "documento".
 Sin fuente y sin enlace no hay origen: la prueba lo trata como error ("sin fuente no hay dato").

Las licencias se leyeron en la página de cada institución el 19-dic-2026 (ver INSTITUCIONES). Las del Banco Mundial
se comprueban indicador por indicador en data/licencias_bm.json (collectors/licencias.py).
"""
from __future__ import annotations

import html
import json
import os
import re
import urllib.parse

VERIFICADO = "2026-12-19"

# Aviso honesto al estilo de las clasificaciones de la ESRB: qué es y qué no es el índice. Coincide con la
# sesión 25 (pregunta B: ni el índice ni sus rivales anticipan una crisis con 1-2 años) y la 29 (panel de 30 países).
AVISO = ("Señal estadística con prueba retrospectiva: no es un pronóstico. Mide cuántas señales de tensión hay "
         "hoy. Probado con la historia desde 1980, reconoce bien las crisis cuando ya están en marcha, pero no "
         "anticipa una crisis con uno o dos años de ventaja.")

TIPOS = {
    "oficial": ("Dato oficial", "Lo publica la institución boliviana que lo produce (BCB, INE, MEFP, UDAPE), y se "
                "leyó en su propio sitio o documento."),
    "internacional": ("Organismo internacional", "Lo compila el FMI o el Banco Mundial a partir de datos oficiales. "
                      "Puede diferir un poco del dato nacional por definiciones o revisiones."),
    "mercado": ("Mercado, no oficial", "Precio de plataformas P2P (USDT/BOB) que recopila paralelo.bo. No es una "
                "cifra oficial ni el precio en efectivo de las casas de cambio."),
    "prensa": ("De la prensa", "Cifra tomada de una nota de prensa que cita a la fuente original. Se carga a mano, "
               "con su enlace, porque la fuente no la publica en un formato que se pueda leer solo."),
    "estimado": ("Estimado", "Proyección o estimación con un modelo, de un organismo o de un banco central. No es "
                 "un dato observado: puede cambiar mucho cuando llegue el dato real."),
    "calculo": ("Cálculo propio", "Lo calculamos con datos de las fuentes que se nombran y una fórmula publicada en "
                "«Cómo se calcula». Si una fuente revisa sus datos, el cálculo cambia."),
    "historico": ("Reconstrucción histórica", "Serie armada por historiadores económicos con fuentes de época. "
                  "Sirve para ver la forma del siglo, no para comparar décimas con los datos de hoy."),
    "documento": ("Documento citado", "Cifra copiada de un documento con enlace: un estudio, un libro, una ley o un "
                  "informe. Se puede abrir el enlace y comprobarla."),
}

OFICIALES = {"BCB": "BCB", "Banco Central de Bolivia": "BCB", "INE": "INE", "MEFP": "MEFP", "UDAPE": "UDAPE"}
INTERNACIONALES = {"FMI": "FMI", "Banco Mundial": "Banco Mundial"}
HISTORICAS = {"Maddison": "Maddison", "Clio Infra": "Clio Infra", "Atlas of Economic Complexity": "Atlas Harvard"}
PROYECCIONES = {"pib_proy", "pib_proy_fmi", "pib_proy_bcb", "pib_proy_bm"}
MODELADAS = {"wb_empleo_vulnerable"}   # la OIT la estima con un modelo (ficha del Banco Mundial: "ILO Modelled Estimates")
PRENSA = {"correodelsur.com", "lostiempos.com", "eju.tv", "emol.com", "lanacion.com.ar", "bloomberglinea.com",
          "pagina12.com.ar", "eltiempo.com", "time.com", "aljazeera.com", "pbs.org", "eldeber.com.bo",
          "la-razon.com", "opinion.com.bo", "eaduana.com", "finanzasdigital.com", "lapatria.bo", "erbol.com.bo",
          "unitel.bo", "brujuladigital.net", "infobae.com", "reuters.com", "elpais.com", "bbc.com"}


def _dominio(url: str) -> str:
    return urllib.parse.urlparse(url or "").netloc.lower().removeprefix("www.")


def _prefijo(texto: str, tabla: dict) -> str | None:
    for k, v in tabla.items():
        if texto.startswith(k):
            return v
    return None


def origen(fuente: str | None, serie: str | None = None, url: str = "", calculo: bool = False) -> dict | None:
    """Etiqueta de origen de una cifra: {"tipo", "etiqueta", "texto"}. None si no hay fuente ni enlace."""
    f = " ".join((fuente or "").split())
    if not f and not url:
        return None

    def r(tipo: str, etiqueta: str) -> dict:
        return {"tipo": tipo, "etiqueta": etiqueta, "texto": f"{TIPOS[tipo][0]}: {TIPOS[tipo][1]}"}

    if serie in PROYECCIONES:
        return r("estimado", "proyección")
    if serie in MODELADAS:
        return r("estimado", "estimado")
    if calculo:
        return r("calculo", "cálculo propio")
    if "paralelo.bo" in f:
        return r("mercado", "P2P")
    m = re.search(r"\bvía\s+(.+)$", f)
    if m:
        intermediario = _prefijo(m.group(1), OFICIALES)
        propio = _prefijo(f, OFICIALES)
        if intermediario and propio:
            return r("oficial", f"{propio} ✓")
        return r("prensa", "prensa")
    dom = _dominio(url)
    if dom in PRENSA or any(dom.endswith("." + p) for p in PRENSA):
        return r("prensa", "prensa")
    inst = _prefijo(f, OFICIALES)
    if inst:
        return r("oficial", f"{inst} ✓")
    inst = _prefijo(f, INTERNACIONALES)
    if inst or dom.endswith("imf.org") or dom.endswith("worldbank.org"):
        return r("internacional", inst or ("FMI" if dom.endswith("imf.org") else "Banco Mundial"))
    for k, v in HISTORICAS.items():
        if k in f:
            return r("historico", v)
    if dom.endswith(".gob.bo"):
        sigla = {"bcb.gob.bo": "BCB", "ine.gob.bo": "INE", "udape.gob.bo": "UDAPE",
                 "economiayfinanzas.gob.bo": "MEFP"}.get(dom, "oficial")
        return r("oficial", f"{sigla} ✓")
    if url:
        return r("documento", "documento")
    return None


# ---------- Licencias de cada institución (leídas el 19-dic-2026) ----------

INSTITUCIONES = {
    "bcb": {"nombre": "Banco Central de Bolivia (BCB)", "url": "https://www.bcb.gob.bo",
            "licencia": "Sin licencia abierta", "licencia_url": "https://www.bcb.gob.bo",
            "dice": "El pie del sitio dice «Derechos Reservados ® Banco Central de Bolivia 2011 - 2026». No publica "
                    "condiciones de uso para sus estadísticas.",
            "uso": "Usamos las cifras que necesita el índice (dólar oficial, reservas desde 2002) con enlace a cada "
                   "archivo del BCB. No transcribimos sus series históricas antiguas."},
    "ine": {"nombre": "Instituto Nacional de Estadística (INE)", "url": "https://www.ine.gob.bo",
            "licencia": "Sin licencia abierta", "licencia_url": "https://www.ine.gob.bo",
            "dice": "La Ley 1405 (art. 23.I) dice que el acceso a la información estadística «no supone cesión o "
                    "licencia de derechos».",
            "uso": "Usamos la inflación de cada mes, con enlace al comunicado del INE. Sus series históricas "
                   "(«80 años») solo sirven de control: para publicarlas hace falta su permiso escrito."},
    "mefp": {"nombre": "Ministerio de Economía y Finanzas Públicas (MEFP)", "url": "https://www.economiayfinanzas.gob.bo",
             "licencia": "Sin licencia abierta declarada", "licencia_url": "https://www.economiayfinanzas.gob.bo",
             "dice": "No revisamos condiciones de uso propias del MEFP.",
             "uso": "Solo el déficit fiscal anual, una cifra suelta con su documento."},
    "udape": {"nombre": "Unidad de Análisis de Políticas Sociales y Económicas (UDAPE)", "url": "https://www.udape.gob.bo",
              "licencia": "Sin licencia abierta declarada", "licencia_url": "https://www.udape.gob.bo",
              "dice": "No da una licencia abierta para su Dossier de estadísticas.",
              "uso": "Seis series anuales copiadas de su Dossier (balance fiscal y primario, cuenta corriente, "
                     "reservas netas, deuda externa e interna; datos originales del MEFP, el BCB y el INE), para "
                     "análisis y educación, citando cada cuadro (decisión del 20-dic-2026). Y cifras sueltas en los "
                     "episodios."},
    "fmi": {"nombre": "Fondo Monetario Internacional (FMI)", "url": "https://www.imf.org",
            "licencia": "Términos de uso del FMI", "licencia_url": "https://www.imf.org/en/About/copyright-and-terms",
            "dice": "«Users may download, extract, copy, create derivative works, publish, distribute, and use Data» "
                    "citando la fuente («Source: International Monetary Fund»). El uso comercial requiere pedir "
                    "permiso (copyright@imf.org), y la descarga masiva automatizada, autorización expresa.",
            "uso": "Uso no comercial, con la cita en cada serie. El robot pide pocas series de un solo país; el panel "
                   "de 30 países se descarga a mano, de vez en cuando."},
    "bm": {"nombre": "Banco Mundial", "url": "https://data.worldbank.org",
           "licencia": "CC BY 4.0", "licencia_url": "https://www.worldbank.org/ext/en/legal/terms-conditions/datasets",
           "dice": "«Unless specifically labeled otherwise, these Datasets are provided to you under a Creative "
                   "Commons Attribution 4.0 International License (CC BY 4.0)». Algunos indicadores de terceros "
                   "pueden tener otras condiciones, que figuran en su ficha.",
           "uso": "Comprobamos la licencia en la ficha de cada indicador que usamos (data/licencias_bm.json)."},
    "paralelo": {"nombre": "paralelo.bo", "url": "https://paralelo.bo", "licencia": "CC BY 4.0",
                 "licencia_url": "https://creativecommons.org/licenses/by/4.0/",
                 "dice": "Publica sus datos con licencia CC BY 4.0, sin clave ni registro.",
                 "uso": "La mediana diaria del USDT en plataformas P2P, con la atribución en cada gráfico."},
    "jpmorgan": {"nombre": "JP Morgan (EMBI, riesgo país)", "url": "", "licencia": "Datos privados",
                 "licencia_url": "",
                 "dice": "JP Morgan no publica el EMBI abiertamente.",
                 "uso": "Solo valores sueltos que publica la prensa, cada uno con su enlace."},
}


def institucion_de(fuente: str) -> str | None:
    f = " ".join((fuente or "").split())
    if "paralelo.bo" in f:
        return "paralelo"
    if f.startswith("JP Morgan"):
        return "jpmorgan"
    for pref, clave in (("INE", "ine"), ("BCB", "bcb"), ("Banco Central de Bolivia", "bcb"), ("MEFP", "mefp"),
                        ("UDAPE", "udape"), ("FMI", "fmi"), ("Banco Mundial", "bm")):
        if f.startswith(pref):
            return clave
    return None


# ---------- La Biblioteca ----------

def series_diarias(contratos: dict, licencias_bm: dict, codigos_bm: dict) -> list[dict]:
    """Una fila por serie del robot: origen, institución y licencia (la del indicador, si es del Banco Mundial)."""
    out = []
    for sid, c in contratos.items():
        inst = institucion_de(c["fuente"])
        lic = dict(INSTITUCIONES[inst]) if inst else {}
        cod = codigos_bm.get(sid)
        from collectors import fuentes as _f
        if sid in _f.GEM:   # Global Economic Monitor: licencia del dataset (catálogo), no de cada indicador
            lic = dict(lic, **{k: _f.LICENCIA_GEM[k] for k in ("licencia", "licencia_url", "fuente_original", "comprobado")},
                       codigo=_f.GEM[sid])
        elif cod:
            l = licencias_bm.get(cod, {})
            lic = dict(lic, licencia=l.get("licencia", "").replace("CC BY-4.0", "CC BY 4.0") or "sin comprobar",
                       licencia_url=l.get("licencia_url", ""), fuente_original=l.get("fuente_original", ""),
                       comprobado=l.get("comprobado", ""), codigo=cod)
        out.append({"id": sid, "nombre": c["nombre"], "fuente": c["fuente"], "frecuencia": c["frecuencia"],
                    "institucion": inst, "origen": origen(c["fuente"], serie=sid),
                    "licencia": lic.get("licencia", ""), "licencia_url": lic.get("licencia_url", ""),
                    "fuente_original": lic.get("fuente_original", ""), "codigo": lic.get("codigo", "")})
    return out


def documentos(eps: list[dict], hilos: list[dict]) -> list[dict]:
    """Cada documento citado por los episodios y los hilos (fuentes y cifras sueltas), sin repetir el enlace."""
    vistos: dict[str, dict] = {}
    for tipo, items in (("episodio", eps), ("hilo", hilos)):
        for it in items:
            citas = list(it.get("fuentes", [])) + [{"cita": c.get("fuente", ""), "url": c.get("url", "")}
                                                    for c in it.get("cifras", []) if not c.get("serie")]
            for c in citas:
                if not c.get("url"):
                    continue
                d = vistos.setdefault(c["url"], {"cita": c.get("cita", ""), "url": c["url"], "en": [],
                                                 "origen": origen(c.get("cita"), url=c["url"])})
                if (tipo, it["id"]) not in d["en"]:
                    d["en"].append((tipo, it["id"]))
    return sorted(vistos.values(), key=lambda d: d["cita"].lower())


E = html.escape


def chip(o: dict | None) -> str:
    if not o:
        return '<span class="origen o-sin">sin origen</span>'
    return (f'<a class="origen o-{o["tipo"]}" href="#origen-{o["tipo"]}" title="{E(o["texto"])}">'
            f'{E(o["etiqueta"])}</a>')


ESTILO = """
.origen{display:inline-block;font-size:11px;line-height:1.5;padding:0 7px;border-radius:999px;border:1px solid var(--line);
 color:var(--text-secondary);text-decoration:none;white-space:nowrap;vertical-align:1px;font-weight:550}
a.origen:hover{background:var(--surface-2)}
.origen.o-oficial{border-color:var(--text-secondary);color:var(--text-primary)}
.origen.o-estimado,.origen.o-mercado{border-style:dashed}
.aviso-esrb{border:1.5px solid var(--text-primary);border-radius:10px;padding:10px 14px;margin:14px 0;display:flex;gap:12px;align-items:flex-start}
.aviso-esrb b{display:block;letter-spacing:.04em;font-size:12px;text-transform:uppercase}
"""


def html_pagina(contratos: dict, licencias_bm: dict, codigos_bm: dict, largo: dict, eps: list[dict],
                hilos: list[dict], fichas_panel: dict | None = None, fichas_mundo: dict | None = None) -> str:
    """Cuerpo de site/fuentes.html."""
    tipos = "".join(f'<tr id="origen-{k}"><td>{chip(origen_demo(k))}</td><td><b>{E(n)}</b><br>{E(t)}</td></tr>'
                    for k, (n, t) in TIPOS.items())
    insts = "".join(
        f'<tr id="inst-{k}"><td><b>{E(v["nombre"])}</b>'
        + (f'<br><a href="{E(v["url"])}">{E(_dominio(v["url"]))}</a>' if v["url"] else "")
        + f'</td><td>{_lic(v["licencia"], v["licencia_url"])}</td><td>{E(v["dice"])}</td><td>{E(v["uso"])}</td></tr>'
        for k, v in INSTITUCIONES.items())
    filas = []
    for s in series_diarias(contratos, licencias_bm, codigos_bm):
        extra = f'<br><span class="sub">Fuente original según la ficha: {E(s["fuente_original"])}</span>' if s["fuente_original"] else ""
        cod = f' <code>{E(s["codigo"])}</code>' if s["codigo"] else ""
        filas.append(f'<tr data-serie="{E(s["id"])}"><td><code>{E(s["id"])}</code><br><span class="sub">{E(s["nombre"])}</span></td>'
                     f'<td>{chip(s["origen"])}</td><td>{E(s["fuente"])}{cod}{extra}</td>'
                     f'<td>{_lic(s["licencia"], s["licencia_url"])}</td><td>{E(s["frecuencia"])}</td></tr>')
    largas = "".join(
        f'<tr data-serie="{E(k)}"><td><code>{E(k)}</code><br><span class="sub">{E(v["nombre"])}</span></td>'
        f'<td>{chip(v.get("origen"))}</td><td>{E(v["cita"])}</td><td>{_lic(v["licencia"], v["licencia_url"])}</td>'
        f'<td class="n">{v["desde"]}-{v["hasta"]}</td></tr>' for k, v in sorted(largo.items()))
    panel = []
    for k, f in (fichas_panel or {}).items():
        inst = institucion_de(f.get("fuente", "")) or ("fmi" if "FMI" in f.get("nombre", "") else None)
        cod = f.get("fuente", "").split()[-1] if inst == "bm" else ""
        lic = licencias_bm.get(cod, {}) if cod else {}
        nombre_lic = (lic.get("licencia", "").replace("CC BY-4.0", "CC BY 4.0") if cod
                      else INSTITUCIONES[inst]["licencia"] if inst else "")
        url_lic = lic.get("licencia_url", "") if cod else (INSTITUCIONES[inst]["licencia_url"] if inst else "")
        panel.append(f'<tr data-serie="panel:{E(k)}"><td>{E(f.get("nombre", k))}</td>'
                     f'<td>{chip(origen(f.get("fuente") or f.get("nombre"), url=f.get("url", "")))}</td>'
                     f'<td><a href="{E(f.get("url", ""))}">{E(f.get("fuente", ""))}</a></td>'
                     f'<td>{_lic(nombre_lic or "sin comprobar", url_lic)}</td><td>{E(f.get("descargado", ""))}</td></tr>')
    panel = "".join(panel)
    mundo = "".join(
        f'<tr data-serie="mundo:{E(k)}"><td>{E(f.get("nombre", k))}</td>'
        f'<td>{chip(origen(f.get("fuente", ""), url=f.get("url", "")) if "Atlas" not in f.get("fuente", "") else {"tipo": "historico", "etiqueta": "Atlas de Harvard", "texto": "Base académica con datos espejo (CC0)."})}</td>'
        f'<td><a href="{E(f.get("url", ""))}">{E(f.get("fuente", ""))}</a></td>'
        f'<td>{_lic(f.get("licencia", ""), f.get("licencia_url", ""))}</td><td>{E(f.get("descargado", ""))}</td></tr>'
        for k, f in (fichas_mundo or {}).items())
    docs = documentos(eps, hilos)
    lis = "".join(
        f'<li>{chip(d["origen"])} <a href="{E(d["url"])}">{E(d["cita"])}</a> '
        f'<span class="sub">({_donde(d["en"])})</span></li>' for d in docs)
    return f"""
<p>Aquí está de dónde sale cada número de la aplicación, con qué licencia se usa y qué tan firme es. Inspirada en la
«Biblioteca de fuentes» de Argendata y en la calculadora de inflación argentina, que nunca confunde un dato oficial
con una estimación.</p>
<div class="aviso-esrb" role="note"><div><b>Qué es el índice</b>{E(AVISO)}</div></div>

<h2 id="tipos">Qué dice la etiqueta de cada cifra</h2>
<p>Junto a cada cifra de la aplicación hay una etiqueta corta. Un clic en ella trae aquí.</p>
<table><thead><tr><th>Etiqueta</th><th>Qué significa</th></tr></thead><tbody>{tipos}</tbody></table>

<h2 id="instituciones">Instituciones y licencias</h2>
<p class="sub">Condiciones leídas en la página de cada institución el {VERIFICADO[8:]}-dic-{VERIFICADO[:4]}. Esto no es
asesoría legal.</p>
<table><thead><tr><th>Institución</th><th>Licencia</th><th>Qué dice</th><th>Cómo la usamos</th></tr></thead>
<tbody>{insts}</tbody></table>

<h2 id="series">Series que lee el robot cada día ({len(contratos)})</h2>
<details open><summary>Ver la tabla</summary>
<table id="biblioteca-series"><thead><tr><th>Serie</th><th>Origen</th><th>Fuente</th><th>Licencia</th><th>Frecuencia</th></tr></thead>
<tbody>{''.join(filas)}</tbody></table></details>

<h2 id="largo-plazo">Series de largo plazo ({len(largo)})</h2>
<details><summary>Ver la tabla</summary>
<table id="biblioteca-largo"><thead><tr><th>Serie</th><th>Origen</th><th>Cita</th><th>Licencia</th><th>Años</th></tr></thead>
<tbody>{largas}</tbody></table></details>

{f"""<h2 id="panel">Panel de 30 países</h2><p>Para fechar crisis y comparar modelos (sesiones 28 y 29). Se descarga a
mano con <code>python -m collectors.panel</code>.</p>
<details><summary>Ver la tabla</summary><table id="biblioteca-panel"><thead><tr><th>Serie</th><th>Origen</th><th>Fuente</th><th>Licencia</th>
<th>Descargada</th></tr></thead><tbody>{panel}</tbody></table></details>""" if panel else ''}

{f"""<h2 id="mundo">Bolivia y el mundo</h2><p>Precios de materias primas, comercio por socio y crecimiento de los socios
(sesión 23). Se descarga a mano con <code>python -m collectors.mundo</code>.</p>
<details><summary>Ver la tabla</summary><table id="biblioteca-mundo"><thead><tr><th>Serie</th><th>Origen</th><th>Fuente</th><th>Licencia</th>
<th>Descargada</th></tr></thead><tbody>{mundo}</tbody></table></details>""" if mundo else ''}

<h2 id="documentos">Documentos citados ({len(docs)})</h2>
<p>Estudios, leyes, informes y notas de prensa que citan los episodios y los hilos. Son textos de sus autores:
aquí solo está el enlace.</p>
<details><summary>Ver la lista</summary><ul class="fuentes">{lis}</ul></details>
"""


def origen_demo(tipo: str) -> dict:
    """Un ejemplo de etiqueta para cada tipo (para la tabla de la Biblioteca)."""
    ejemplo = {"oficial": "BCB ✓", "internacional": "FMI", "mercado": "P2P", "prensa": "prensa",
               "estimado": "estimado", "calculo": "cálculo propio", "historico": "Maddison", "documento": "documento"}
    return {"tipo": tipo, "etiqueta": ejemplo[tipo], "texto": f"{TIPOS[tipo][0]}: {TIPOS[tipo][1]}"}


def _lic(nombre: str, url: str) -> str:
    return f'<a href="{E(url)}">{E(nombre)}</a>' if url else E(nombre)


def _donde(en: list) -> str:
    eps = [i for t, i in en if t == "episodio"]
    hil = [i for t, i in en if t == "hilo"]
    partes = []
    if eps:
        partes.append(", ".join(f'<a href="index.html#/episodio/{E(i)}">{E(i)}</a>' for i in eps[:4])
                      + (f" y {len(eps) - 4} más" if len(eps) > 4 else ""))
    if hil:
        partes.append("hilo " + ", ".join(f'<a href="index.html#/hilos/{E(i)}">{E(i)}</a>' for i in hil))
    return "; ".join(partes)


def codigos_bm() -> dict:
    from collectors import fuentes
    return {**fuentes.BM, **fuentes.IDS}


def guardar(contratos: dict, largo: dict, eps: list[dict], hilos: list[dict], ruta: str | None = None) -> str:
    """Escribe site/fuentes.html. Devuelve la ruta."""
    from collectors import licencias
    from engine import paginas
    ruta = ruta or os.path.join(paginas.SITIO, "fuentes.html")
    fichas_panel = None
    ruta_panel = os.path.join(paginas.RAIZ, "data", "panel", "fuentes.json")
    if os.path.exists(ruta_panel):
        with open(ruta_panel, encoding="utf-8") as f:
            fichas_panel = json.load(f)
    fichas_mundo = None
    ruta_mundo = os.path.join(paginas.RAIZ, "data", "mundo", "fuentes.json")
    if os.path.exists(ruta_mundo):
        with open(ruta_mundo, encoding="utf-8") as f:
            fichas_mundo = json.load(f)
    cuerpo = html_pagina(contratos, licencias.leer(), codigos_bm(), largo, eps, hilos, fichas_panel, fichas_mundo)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(paginas._pagina("Biblioteca de fuentes", cuerpo, activo="fuentes"))
    return ruta
