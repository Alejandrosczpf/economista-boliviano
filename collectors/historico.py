"""Recolector de series de largo plazo (se corre a mano: estas bases se actualizan cada pocos años).

    python -m collectors.historico maddison            # descarga el archivo oficial y reescribe data/historico/
    python -m collectors.historico maddison archivo.xlsx  # usa un archivo ya descargado
    python -m collectors.historico clio                # Clio Infra (verifica la licencia de cada indicador)
    python -m collectors.historico atlas               # Atlas de Complejidad Económica (Harvard), desde 1962
    python -m collectors.historico udape               # Dossier de UDAPE (cifras del MEFP, BCB e INE), desde 1980
    python -m collectors.historico udape carpeta/      # usa los .ods ya descargados (<codigo>.ods)

Cada serie queda en data/historico/<id>.csv con su ficha en data/historico/fuentes.json (ver engine/largo_plazo.py).
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
import urllib.request
from datetime import date

from collectors.fuentes import AGENTE, _get, leer_xlsx
from engine.largo_plazo import FICHAS, RAIZ, factor_a_bolivianos_actuales

# --- Maddison Project Database 2023 (DataverseNL, doi:10.34894/INZBF2) ---
URL_MADDISON = "https://dataverse.nl/api/access/datafile/421302"
CITA_MADDISON = ("Bolt, J. y J. L. van Zanden (2024), \"Maddison style estimates of the evolution of the world "
                 "economy: A new 2023 update\", Journal of Economic Surveys, doi:10.1111/joes.12618. "
                 "Maddison Project Database, versión 2023")
LICENCIA_MADDISON = ("CC BY 4.0: \"Maddison Project Database, version 2023 by Jutta Bolt and Jan Luiten van Zanden "
                     "is licensed under a Creative Commons Attribution 4.0 International License.\"")
DESDE_PIB, DESDE_POB = 1890, 1900  # tramos continuos para Bolivia (antes hay datos sueltos: 1846, 1820, 1850, 1870)


def parsear_maddison(datos: bytes, pais: str = "BOL") -> tuple[dict[int, float], dict[int, float]]:
    """(PIB por habitante en USD internacionales de 2011, población en miles) del país, por año."""
    filas = leer_xlsx(datos, hojas=("Full data",))["Full data"]
    cab = filas[0]
    col = {v: k for k, v in cab.items()}
    if not {"countrycode", "year", "gdppc", "pop"} <= set(col):
        raise ValueError(f"la hoja 'Full data' cambió de columnas: {sorted(col)}")
    pib, pob = {}, {}
    for f in filas[1:]:
        if f.get(col["countrycode"]) != pais:
            continue
        anio = int(float(f[col["year"]]))
        if f.get(col["gdppc"]) and anio >= DESDE_PIB:
            pib[anio] = round(float(f[col["gdppc"]]), 1)
        if f.get(col["pop"]) and anio >= DESDE_POB:
            pob[anio] = round(float(f[col["pop"]]), 3)
    return pib, pob


def fichas_maddison(descargado: str) -> list[dict]:
    comun = {"fuente": "Maddison Project Database 2023 (Groningen Growth and Development Centre)",
             "licencia": LICENCIA_MADDISON, "licencia_url": "https://creativecommons.org/licenses/by/4.0/",
             "url_descarga": URL_MADDISON, "url_ficha": "https://doi.org/10.34894/INZBF2", "descargado": descargado}
    return [
        dict(comun, id="maddison_pib_pc", nombre="PIB por habitante (largo plazo)",
             unidad="dólares internacionales de 2011 (paridad de poder de compra)", min=300, max=30000,
             cita=CITA_MADDISON + ". Bolivia 1846-1950: Herranz-Loncán, A. y J. A. Peres-Cajías (2016), \"Bolivian "
                  "GDP per capita since the mid-nineteenth century\", Cliometrica 10: 99-128",
             nota="Estimación histórica en dólares de poder de compra de 2011: sirve para ver la forma del siglo "
                  "(cuánto creció o cayó Bolivia), no para compararla con el PIB en dólares corrientes del Banco "
                  "Mundial ni con el del INE. Hasta 1990 la serie se arma con precios de referencia de 1990 y se "
                  "empalma a los de 2011 (metodología de Maddison 2023). Termina en 2022. Antes de 1890 solo hay "
                  "un dato suelto (1846), que no se guarda.",
             empalme={"modo": "nivel", "con": None,
                      "nota": "para 2023 en adelante se puede extender con el crecimiento real por habitante "
                              "(FMI WEO), marcado como extensión"}),
        dict(comun, id="maddison_poblacion", nombre="Población (largo plazo)", unidad="miles de habitantes",
             min=1000, max=20000, cita=CITA_MADDISON,
             nota="Entre 1949 (2.984) y 1950 (2.766) la serie baja: es un cambio de fuente, no una caída real "
                  "de la población. No presentarlo como hecho demográfico.",
             empalme={"modo": "nivel", "con": None, "nota": "termina en 2022"}),
    ]


def escribir_serie(id_: str, datos: dict[int, float], raiz: str = RAIZ, notas: dict[int, str] | None = None) -> str:
    os.makedirs(raiz, exist_ok=True)
    ruta = os.path.join(raiz, f"{id_}.csv")
    with open(ruta, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["anio", "valor", "nota"])
        for anio in sorted(datos):
            w.writerow([anio, f"{datos[anio]:.10g}", (notas or {}).get(anio, "")])
    return ruta


def guardar_fichas(nuevas: list[dict], ruta: str = FICHAS) -> None:
    """Reemplaza las fichas con el mismo id y conserva las demás."""
    actuales = []
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as fh:
            actuales = json.load(fh).get("series", [])
    ids = {f["id"] for f in nuevas}
    todas = sorted([f for f in actuales if f["id"] not in ids] + nuevas, key=lambda f: f["id"])
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump({"_nota": "Una ficha por serie de largo plazo. Ver engine/largo_plazo.py.", "series": todas},
                  fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def maddison(archivo: str | None = None, raiz: str = RAIZ, hoy: date | None = None) -> dict:
    datos = open(archivo, "rb").read() if archivo else _get(URL_MADDISON, binario=True)
    pib, pob = parsear_maddison(datos)
    fichas = fichas_maddison((hoy or date.today()).isoformat())
    for ficha, serie in zip(fichas, (pib, pob)):
        ficha["desde"], ficha["hasta"] = min(serie), max(serie)
        escribir_serie(ficha["id"], serie, raiz)
    guardar_fichas(fichas, os.path.join(raiz, "fuentes.json"))
    return {"maddison_pib_pc": len(pib), "maddison_poblacion": len(pob)}


# --- Clio Infra (IISG, Ámsterdam): un archivo con todos los indicadores de Bolivia ---
URL_CLIO = "https://clio-infra.eu/docs/Bolivia_AllIndicatorsAvailable_TerritorialRef_1946_2012_CCode_68.xlsx"
LICENCIA_CLIO = "CC-BY-SA-4.0"
NOTA_CLIO = ("Clio Infra (clio-infra.eu), fronteras de 2012. Licencia CC BY-SA 4.0: este archivo derivado (solo Bolivia, "
             "años desde 1900) se publica con la misma licencia.")

# indicador en Clio -> nuestra serie. Solo entran indicadores con la licencia comprobada en DataverseNL al descargar.
CLIO = [
    {"indicador": "Inflation", "id": "clio_inflacion", "nombre": "Inflación anual (largo plazo)", "unidad": "%",
     "min": -50, "max": 30000, "empalme": {"modo": "tasa", "con": "wb_inflacion"},
     "nota": "Desde 1937 (antes no hay dato). Desde 1960 manda la serie del Banco Mundial. Parece medir el "
             "promedio del año, como el Banco Mundial: en 1985 coinciden (11.749,6 %), mientras el INE da 8.170,5 % "
             "de diciembre a diciembre; en 1956, Clio da 179 % y el INE 474,7 % de diciembre a diciembre. Entre "
             "1972 y 1979 difiere del Banco Mundial (1972: 23,6 % contra 6,5 %; 1979: 45,5 % contra 19,7 %) sin "
             "una explicación confirmada. Hasta 1954 el índice cubre solo La Paz.",
     "notas_anio": {1960: "dudoso: 198 % entre 20 % (1959) y 7 % (1961); desde 1960 se usa el Banco Mundial"}},
    {"indicador": "Exchange Rates to US Dollar", "id": "clio_tc_usd", "nombre": "Tipo de cambio oficial (largo plazo)",
     "unidad": "bolivianos de hoy por dólar", "min": 1e-12, "max": 100, "a_bolivianos_actuales_hasta": 1951,
     "empalme": {"modo": "tasa", "con": "wb_tc_oficial"},
     "nota": "Hay 1920-1921 y luego desde 1952. Clio publica 1920-1921 en bolivianos antiguos: aquí se pasan a "
             "bolivianos de hoy (÷ mil millones). Para mostrarlo en la moneda de cada época, multiplicar por el "
             "factor inverso de las redenominaciones de 1963 y 1987. Desde 1960 manda el Banco Mundial."},
    {"indicador": "Total Gross Central Government Debt as a Percentage of GDP", "id": "clio_deuda_pib",
     "nombre": "Deuda bruta del gobierno central (largo plazo)", "unidad": "% del PIB", "min": 0, "max": 400,
     "empalme": {"modo": "tasa", "con": None}, "nota": "Desde 1914; faltan 1945-1946 y 1953-1969. Termina en 2010."},
    {"indicador": "Polity2 Index", "id": "clio_polity2", "nombre": "Democracia (índice Polity2)",
     "unidad": "de -10 (autocracia) a +10 (democracia plena)", "min": -10, "max": 10, "empalme": {"modo": "tasa", "con": None},
     "nota": "Índice del proyecto Polity (Marshall, Jaggers y Gurr). Termina en 2012."},
    {"indicador": "Life Expectancy at Birth (Total)", "id": "clio_esperanza_vida", "nombre": "Esperanza de vida al nacer",
     "unidad": "años", "min": 15, "max": 90, "empalme": {"modo": "tasa", "con": None},
     "nota": "Antes de 1950, solo algunos años. Desde 1950 la fuente repite el mismo valor por grupos de años "
             "(no es anual de verdad). Termina en 2009."},
    {"indicador": "Tin Production", "id": "clio_estano", "nombre": "Producción de estaño", "unidad": "miles de toneladas",
     "min": 0, "max": 100, "empalme": {"modo": "nivel", "con": None},
     "nota": "Producción minera de estaño (contenido fino). Pico en 1929. Termina en 2012."},
    {"indicador": "Silver Production", "id": "clio_plata", "nombre": "Producción de plata", "unidad": "toneladas",
     "min": 0, "max": 3000, "empalme": {"modo": "nivel", "con": None}, "nota": "Termina en 2012."},
    {"indicador": "Average Years of Education", "id": "clio_educacion", "nombre": "Años promedio de educación",
     "unidad": "años", "min": 0, "max": 20, "empalme": {"modo": "tasa", "con": None},
     "nota": "Solo cada diez años (1900, 1910, ...). Termina en 2010."},
    {"indicador": "Income Inequality", "id": "clio_gini", "nombre": "Desigualdad del ingreso (Gini)",
     "unidad": "Gini de 0 a 100", "min": 0, "max": 100, "empalme": {"modo": "tasa", "con": None},
     "nota": "Solo siete años (1929, 1950, 1960, ..., 2000): sirve para ver tendencias, no años sueltos."},
]


def parsear_clio(datos: bytes, desde: int = 1900) -> tuple[dict[str, dict[int, float]], dict[str, str]]:
    """({indicador: {anio: valor}}, {indicador: cita textual}) del archivo de Bolivia."""
    libro = leer_xlsx(datos, hojas=("Data Clio Infra Format", "Text Citations"))
    filas = libro["Data Clio Infra Format"]
    cab = filas[0]
    if cab.get("C") != "Indicator":
        raise ValueError("la hoja 'Data Clio Infra Format' cambió de formato")
    series = {}
    for f in filas[1:]:
        d = {}
        for col, v in f.items():
            if col in ("A", "B", "C") or col not in cab or v in (None, ""):
                continue
            anio = int(float(cab[col]))
            if anio >= desde:
                d[anio] = float(v)
        series[f.get("C")] = d
    citas = {}
    for f in libro["Text Citations"][1:]:
        m = re.search(r"\(\d{4}\)\. (.+?)\. http", f.get("B", ""))
        if m:
            citas[m.group(1)] = f["B"]
    return series, citas


def licencia_dataverse(handle_url: str) -> dict:
    """Sigue el handle hasta DataverseNL y lee la licencia declarada: {doi, licencia, publicado}."""
    req = urllib.request.Request(handle_url.replace("http://", "https://"), headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=40) as r:
        destino = r.geturl()
    m = re.search(r"10\.34894/[A-Z0-9]+", destino)
    if not m:
        raise RuntimeError(f"el handle {handle_url} no llevó a un DOI de DataverseNL: {destino}")
    doi = m.group(0)
    v = json.loads(_get(f"https://dataverse.nl/api/datasets/:persistentId/?persistentId=doi:{doi}"))["data"]["latestVersion"]
    return {"doi": doi, "licencia": (v.get("license") or {}).get("name", ""), "publicado": v.get("releaseTime", "")}


def clio(archivo: str | None = None, raiz: str = RAIZ, hoy: date | None = None, verificar=licencia_dataverse) -> dict:
    datos = open(archivo, "rb").read() if archivo else _get(URL_CLIO, binario=True)
    series, citas = parsear_clio(datos)
    descargado = (hoy or date.today()).isoformat()
    fichas, resultado = [], {}
    for c in CLIO:
        serie, cita = series.get(c["indicador"]), citas.get(c["indicador"])
        if not serie or not cita:
            resultado[c["id"]] = "sin datos o sin cita en el archivo"
            continue
        handle = re.search(r"http://hdl\.handle\.net/\S+?(?=,|$)", cita).group(0)
        lic = verificar(handle)
        if lic["licencia"] != LICENCIA_CLIO:
            resultado[c["id"]] = f"licencia no comprobada ({lic['licencia'] or 'ninguna'}): no se guarda"
            continue
        if c.get("a_bolivianos_actuales_hasta"):
            serie = {a: (v * factor_a_bolivianos_actuales(a) if a <= c["a_bolivianos_actuales_hasta"] else v)
                     for a, v in serie.items()}
        escribir_serie(c["id"], serie, raiz, c.get("notas_anio"))
        fichas.append({
            "id": c["id"], "nombre": c["nombre"], "unidad": c["unidad"], "min": c["min"], "max": c["max"],
            "fuente": "Clio Infra (IISG, Ámsterdam)", "cita": cita.replace(", accessed via the Clio Infra website.", "").rstrip(". ")
            + f" (doi:{lic['doi']}), vía Clio Infra",
            "licencia": f"CC BY-SA 4.0: comprobada en DataverseNL (doi:{lic['doi']}, versión del {lic['publicado'][:10]}). "
                        "Este archivo derivado se publica con la misma licencia.",
            "licencia_url": "https://creativecommons.org/licenses/by-sa/4.0/", "url_descarga": URL_CLIO,
            "url_ficha": f"https://doi.org/{lic['doi']}", "descargado": descargado,
            "desde": min(serie), "hasta": max(serie), "nota": c["nota"] + " " + NOTA_CLIO, "empalme": c["empalme"]})
        resultado[c["id"]] = len(serie)
    guardar_fichas(fichas, os.path.join(raiz, "fuentes.json"))
    return resultado


# --- Atlas of Economic Complexity (Harvard Growth Lab), SITC Rev. 2, doi:10.7910/DVN/H8SFD2, CC0 ---
DOI_ATLAS = "10.7910/DVN/H8SFD2"
ARCHIVOS_ATLAS = {"pais_anio": "sitc_country_year.csv", "producto_2": "sitc_country_product_year_2.csv"}
CITA_ATLAS = ("The Growth Lab at Harvard University, \"International Trade Data (SITC, Rev. 2)\", Harvard Dataverse, "
              "doi:10.7910/DVN/H8SFD2; Atlas of Economic Complexity (atlas.hks.harvard.edu). Datos de origen: UN Comtrade, "
              "conciliados por el Growth Lab")
NOTA_ATLAS = ("Cifras del Atlas: comercio conciliado con lo que declaran los países compradores (datos espejo), no las "
              "cifras oficiales del INE o del BCB; pueden diferir, sobre todo antes de 1990 y en oro y minerales.")
# Divisiones de la SITC Rev. 2 (clasificación de la ONU) agrupadas por lo que importa en la historia de Bolivia.
GRUPOS_SITC = {
    "minerales": ("Minerales y metales (estaño, zinc, plata, plomo...)", ("27", "28", "68")),
    "gas": ("Gas natural", ("34",)),
    "petroleo": ("Petróleo y derivados", ("33",)),
    "oro": ("Oro no monetario", ("97",)),
    "oleaginosas": ("Soya, girasol y derivados (semillas, tortas y aceites)", ("08", "22", "42")),
}


def parsear_atlas(pais_anio: str, producto_2: str, pais: str = "BOL") -> dict[str, dict[int, float]]:
    """Del texto de los dos CSV: total exportado (millones de USD), complejidad (ECI), diversidad y la
    participación (%) de cada grupo de productos en lo exportado, por año."""
    total, eci, div = {}, {}, {}
    for r in csv.DictReader(pais_anio.splitlines()):
        if r["country_iso3_code"] == pais:
            a = int(r["year"])
            total[a] = round(float(r["export_value"]) / 1e6, 1)
            if r.get("eci"):
                eci[a] = float(r["eci"])
            if r.get("diversity"):
                div[a] = float(r["diversity"])
    por_anio: dict[int, dict[str, float]] = {}
    for r in csv.DictReader(producto_2.splitlines()):
        if r["country_iso3_code"] == pais and r["export_value"]:
            por_anio.setdefault(int(r["year"]), {})[r["product_sitc_code"]] = float(r["export_value"])
    out = {"atlas_exportaciones": total, "atlas_complejidad": eci, "atlas_diversidad": div}
    for g in list(GRUPOS_SITC) + ["otros"]:
        out[f"atlas_part_{g}"] = {}
    for a, prods in por_anio.items():
        t = sum(prods.values())
        if t <= 0:
            continue
        usado = 0.0
        for g, (_, codigos) in GRUPOS_SITC.items():
            v = sum(prods.get(c, 0.0) for c in codigos)
            usado += v
            out[f"atlas_part_{g}"][a] = round(100 * v / t, 2)
        out["atlas_part_otros"][a] = round(100 * (t - usado) / t, 2)
    return out


def _dataverse_harvard(doi: str) -> dict:
    return json.loads(_get(f"https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:{doi}"))["data"]["latestVersion"]


def atlas(archivos: dict | None = None, raiz: str = RAIZ, hoy: date | None = None, version: dict | None = None) -> dict:
    """archivos = {"pais_anio": ruta, "producto_2": ruta} para usar copias locales (y `version`, la ficha del conjunto)."""
    v = version or _dataverse_harvard(DOI_ATLAS)
    lic = (v.get("license") or {}).get("rightsIdentifier") or (v.get("license") or {}).get("name")
    if lic not in ("CC0-1.0", "CC0 1.0"):
        raise RuntimeError(f"el Atlas ya no declara CC0 (declara {lic!r}): no se guarda nada")
    ids = {f["dataFile"]["filename"]: f["dataFile"]["id"] for f in v.get("files", [])}
    textos = {}
    for clave, nombre in ARCHIVOS_ATLAS.items():
        if archivos:
            with open(archivos[clave], encoding="utf-8") as fh:
                textos[clave] = fh.read()
        else:
            textos[clave] = _get(f"https://dataverse.harvard.edu/api/access/datafile/{ids[nombre]}")
    series = parsear_atlas(textos["pais_anio"], textos["producto_2"])
    descargado = (hoy or date.today()).isoformat()
    comun = {"fuente": "Atlas of Economic Complexity (Harvard Growth Lab)", "cita": CITA_ATLAS,
             "licencia": f"CC0 1.0 (dominio público): comprobada en Harvard Dataverse (versión {v.get('versionNumber')}."
                         f"{v.get('versionMinorNumber')}, publicada el {str(v.get('releaseTime', ''))[:10]})",
             "licencia_url": "https://creativecommons.org/publicdomain/zero/1.0/",
             "url_descarga": f"https://doi.org/{DOI_ATLAS}", "descargado": descargado}
    defs = {
        "atlas_exportaciones": ("Exportaciones de bienes (Atlas)", "millones de USD corrientes", 0, 100000,
                                "Solo bienes (sin servicios): no es comparable con la serie de exportaciones del Banco "
                                "Mundial, que incluye servicios."),
        "atlas_complejidad": ("Complejidad económica (ECI)", "índice (0 = promedio mundial)", -5, 5,
                              "Mide cuánto saber productivo hay detrás de lo que un país exporta: valores negativos = "
                              "exporta materias primas que casi todos pueden producir."),
        "atlas_diversidad": ("Diversidad exportadora", "productos exportados con ventaja comparativa", 0, 1000,
                             "Cuántos productos (SITC Rev. 2 a 4 dígitos) exporta Bolivia con ventaja comparativa "
                             "revelada, según el Growth Lab."),
    }
    for g, (nombre, codigos) in list(GRUPOS_SITC.items()) + [("otros", ("Todo lo demás", ()))]:
        defs[f"atlas_part_{g}"] = (f"Exportaciones: {nombre}" if g != "otros" else "Exportaciones: todo lo demás",
                                   "% de lo exportado", 0, 100,
                                   (f"Divisiones SITC Rev. 2: {', '.join(codigos)}." if codigos else
                                    "Lo que no entra en los otros grupos."))
    fichas, resultado = [], {}
    for id_, serie in series.items():
        nombre, unidad, lo, hi, nota = defs[id_]
        escribir_serie(id_, serie, raiz)
        fichas.append(dict(comun, id=id_, nombre=nombre, unidad=unidad, min=lo, max=hi, desde=min(serie),
                           hasta=max(serie), nota=f"{nota} {NOTA_ATLAS}", empalme={"modo": "tasa", "con": None}))
        resultado[id_] = len(serie)
    guardar_fichas(fichas, os.path.join(raiz, "fuentes.json"))
    return resultado


# --- UDAPE: Dossier de Estadísticas Sociales y Económicas (dossier.udape.gob.bo) ---
# El Dossier reúne las series oficiales del BCB, el MEFP y el INE. Cada cuadro se publica como .xls y .ods en
# https://dossier.udape.gob.bo/assets/files/<codigo>.ods; el catálogo (código, título, fecha de actualización)
# es público en https://bdossier.udape.gob.bo/api/cuadrossa. Se leen los .ods con la biblioteca estándar.
# Licencia: el sitio no declara una licencia abierta (sin licencia = derechos reservados, Ley 1322 de Derecho de
# Autor). Se copian las cifras para análisis y educación a pedido del usuario (20-dic-2026), citando la fuente y
# el cuadro, como cita de datos de interés público; la ficha lo dice así y la Biblioteca lo muestra.
URL_UDAPE_CATALOGO = "https://bdossier.udape.gob.bo/api/cuadrossa"
URL_UDAPE_CUADRO = "https://dossier.udape.gob.bo/assets/files/{}.ods"
LICENCIA_UDAPE = ("Sin licencia abierta declarada (derechos reservados): cifras oficiales copiadas para análisis y "
                  "educación, citando a UDAPE y a la institución que produce el dato")


def leer_ods(datos: bytes) -> list[list[str]]:
    """Filas de la primera hoja de un .ods: cada celda es el valor numérico crudo (office:value) o su texto."""
    import io
    import xml.etree.ElementTree as ET
    import zipfile
    t = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    o = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    x = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    raiz = ET.fromstring(zipfile.ZipFile(io.BytesIO(datos)).read("content.xml"))
    hoja = next(raiz.iter(f"{{{t}}}table"))
    filas = []
    for fila in hoja.iter(f"{{{t}}}table-row"):
        celdas = []
        for c in fila:
            if c.tag not in (f"{{{t}}}table-cell", f"{{{t}}}covered-table-cell"):
                continue
            rep = min(int(c.get(f"{{{t}}}number-columns-repeated", "1")), 64)
            v = c.get(f"{{{o}}}value")
            if v is None:
                v = " ".join("".join(p.itertext()) for p in c.iter(f"{{{x}}}p")).strip()
            celdas += [v] * rep
        while celdas and celdas[-1] == "":
            celdas.pop()
        if celdas:
            filas.append(celdas)
    return filas


def _anio_encabezado(celda: str) -> int | None:
    """'1990', '2025 (p)', '2025(p)' -> año; otra cosa -> None."""
    m = re.fullmatch(r"\s*((?:19|20)\d\d)(?:\.0)?\s*(?:\(\w\))?\s*", celda or "")
    return int(m.group(1)) if m else None


def _numero(celda: str) -> float | None:
    try:
        return float(celda)
    except (TypeError, ValueError):
        return None


def tabla_por_anio(filas: list[list[str]]) -> dict[str, dict[int, float]]:
    """Cuadro del Dossier armado en bloques (uno por década, cada uno con su fila de años): {rótulo: {año: valor}}.
    Cada valor se toma de la columna de su año (algunos bloques dejan columnas vacías antes de los años).
    Si un rótulo se repite dentro de un bloque (p. ej. 'Otros'), vale el primero."""
    out: dict[str, dict[int, float]] = {}
    anios: dict[int, int] = {}
    vistos: set[str] = set()
    for f in filas:
        cab = {i: a for i, c in enumerate(f) if i > 0 and (a := _anio_encabezado(c))}
        if len(cab) >= 2:
            anios, vistos = cab, set()
            continue
        rotulo = re.sub(r"\s+", " ", f[0]).strip()
        if not anios or not rotulo or rotulo in vistos:
            continue
        vistos.add(rotulo)
        for i, a in anios.items():
            v = _numero(f[i]) if i < len(f) else None
            if v is not None:
                out.setdefault(rotulo, {})[a] = v
    return out


def saldos_deuda_externa(filas: list[list[str]]) -> dict[int, float]:
    """Cuadro de deuda externa por acreedor: un bloque por año con 'ADEUDADO AL 31.12.AAAA' al inicio y al final.
    Devuelve {año: saldo al 31 de diciembre} de la fila TOTAL (columna final; la inicial da el año anterior)."""
    out: dict[int, float] = {}
    fechas: list[int] = []
    for f in filas:
        en_fila = [int(m.group(1)) for c in f for m in [re.search(r"AL\s+31\.12\.((?:19|20)\d\d)", c)] if m]
        if en_fila:
            fechas = (fechas + en_fila)[-2:] if len(en_fila) == 1 else en_fila[-2:]
        if re.match(r"TOTAL\b", f[0].strip()) and fechas:
            nums = [v for c in f[1:] if (v := _numero(c)) is not None]
            if len(nums) >= 2 and len(fechas) == 2:
                out.setdefault(fechas[0], nums[0])
                out[fechas[1]] = nums[-1]
            fechas = []
    return out


def _fila(tabla: dict[str, dict[int, float]], *prefijos: str) -> dict[int, float]:
    """Une las filas cuyo rótulo empieza con alguno de los prefijos (los bloques de distintas décadas a veces
    rotulan distinto la misma fila: 'RESERVAS NETAS' y 'RESERVAS INTERNACIONALES NETAS'). Manda el primer prefijo."""
    out: dict[int, float] = {}
    for p in reversed(prefijos):
        for rotulo, serie in tabla.items():
            if rotulo.upper().startswith(p.upper()):
                out.update(serie)
    if not out:
        raise ValueError(f"no se encontró la fila {prefijos[0]!r} en el cuadro (¿cambió el formato?)")
    return out


CUADROS_UDAPE = {
    "spnf": "c01030101",          # Operaciones consolidadas del SPNF (millones de Bs), MEFP
    "pib_1990": "c01010109",      # PIB por tipo de gasto, base 1990 (miles de Bs corrientes), INE
    "pib_2017": "c01010116",      # PIB por el enfoque del gasto, base 2017 (millones de Bs corrientes), INE
    "bdp_pib": "c01020502",       # Balanza de pagos en % del PIB, BCB
    "reservas": "c01020302",      # Reservas internacionales del BCB (millones de USD), BCB
    "deuda_externa": "c01020401",  # Deuda pública externa de mediano y largo plazo (millones de USD), BCB
    "deuda_interna": "c01030901",  # Stock de deuda interna del TGN (millones de USD), MEFP
}


def series_udape(cuadros: dict[str, list[list[str]]]) -> dict[str, dict[int, float]]:
    """De los cuadros leídos ({clave de CUADROS_UDAPE: filas}) a las series anuales que usa la página."""
    spnf = tabla_por_anio(cuadros["spnf"])
    pib90 = {a: v / 1000 for a, v in _fila(tabla_por_anio(cuadros["pib_1990"]), "PIB a Precios de Mercado").items()}
    pib17 = _fila(tabla_por_anio(cuadros["pib_2017"]), "PRODUCTO INTERNO BRUTO")
    # PIB nominal: base 1990 hasta 2016 y base 2017 desde 2017 (el INE cambió de base; el salto está en la ficha).
    pib = {a: v for a, v in pib90.items() if a < 2017} | pib17
    global_ = _fila(spnf, "SUP (DÉF) GLOBAL", "SUP. (DÉF.) GLOBAL", "SUPERÁVIT (DÉFICIT) GLOBAL")
    primario = _fila(spnf, "SUP (DÉF) PRIMARIO", "SUPERÁVIT (DÉFICIT) PRIMARIO")
    bdp = tabla_por_anio(cuadros["bdp_pib"])
    reservas = tabla_por_anio(cuadros["reservas"])
    interna = tabla_por_anio(cuadros["deuda_interna"])
    return {
        "udape_balance_spnf": {a: round(v / pib[a] * 100, 2) for a, v in global_.items() if a in pib},
        "udape_balance_primario": {a: round(v / pib[a] * 100, 2) for a, v in primario.items() if a in pib},
        "udape_cuenta_corriente": {a: round(v, 2) for a, v in _fila(bdp, "I. CUENTA CORRIENTE", "CUENTA CORRIENTE").items()},
        "udape_rin": {a: round(v, 1) for a, v in _fila(reservas, "RESERVAS NETAS", "RESERVAS INTERNACIONALES NETAS").items()},
        "udape_deuda_externa": {a: round(v, 1) for a, v in saldos_deuda_externa(cuadros["deuda_externa"]).items()},
        "udape_deuda_interna": {a: round(v, 1) for a, v in _fila(interna, "Total").items()},
    }


DEFS_UDAPE = {
    # id: (nombre, unidad, min, max, cuadros, institución que produce el dato, nota)
    "udape_balance_spnf": ("Balance fiscal del sector público (SPNF)", "% del PIB", -40, 20, ("spnf", "pib_1990", "pib_2017"),
                           "MEFP; PIB del INE",
                           "Superávit (+) o déficit (-) global del sector público no financiero, dividido por el PIB "
                           "nominal. El PIB es el de base 1990 hasta 2016 y el de base 2017 desde 2017: el INE cambió "
                           "de base y el PIB nuevo es más grande, así que desde 2017 el mismo déficit en bolivianos "
                           "pesa algo menos. El último año es preliminar."),
    "udape_balance_primario": ("Balance primario del sector público (SPNF)", "% del PIB", -40, 20,
                               ("spnf", "pib_1990", "pib_2017"), "MEFP; PIB del INE",
                               "El balance fiscal sin contar los intereses de la deuda: muestra si el Estado gasta más "
                               "de lo que recauda antes de pagar a sus acreedores. Mismo PIB que el balance global."),
    "udape_cuenta_corriente": ("Cuenta corriente de la balanza de pagos", "% del PIB", -40, 40, ("bdp_pib",), "BCB",
                               "Lo que el país gana del exterior (exportaciones, remesas, renta) menos lo que paga. "
                               "Negativa = el país gasta en el exterior más de lo que gana."),
    "udape_rin": ("Reservas internacionales netas del BCB (fin de año)", "millones de USD", -2000, 30000,
                  ("reservas",), "BCB",
                  "Saldo al 31 de diciembre: reservas brutas menos obligaciones de corto plazo con el exterior, "
                  "según el Dossier. Ojo: para 2025 el Dossier da 3.713 millones (casi igual a las brutas), pero "
                  "la planilla mensual del BCB que usa la pantalla Hoy da 2.972 millones de RIN a diciembre de "
                  "2025. Ninguna de las dos fuentes explica la diferencia; se muestran ambas tal cual."),
    "udape_deuda_externa": ("Deuda pública externa (fin de año)", "millones de USD", 0, 50000, ("deuda_externa",), "BCB",
                            "Saldo adeudado al 31 de diciembre de la deuda pública externa de mediano y largo plazo."),
    "udape_deuda_interna": ("Deuda interna del Tesoro (fin de año)", "millones de USD", 0, 100000, ("deuda_interna",),
                            "MEFP",
                            "Saldo de la deuda interna del Tesoro General de la Nación con el BCB y con el sector "
                            "privado (AFP, bonos, letras), expresado en dólares."),
}


def udape(archivo: str | None = None, raiz: str = RAIZ, hoy: date | None = None,
          leer=None, catalogo: list | None = None) -> dict:
    """Baja los cuadros del Dossier de UDAPE y reescribe data/historico/udape_*.csv con sus fichas.
    archivo: carpeta con <codigo>.ods ya descargados (opcional). leer/catalogo: para las pruebas."""
    import time

    def bajar(codigo: str) -> bytes:
        if archivo:
            with open(os.path.join(archivo, f"{codigo}.ods"), "rb") as fh:
                return fh.read()
        time.sleep(2)  # cortesía con el servidor
        return _get(URL_UDAPE_CUADRO.format(codigo), binario=True)

    leer = leer or (lambda codigo: leer_ods(bajar(codigo)))
    if catalogo is None:
        catalogo = json.loads(_get(URL_UDAPE_CATALOGO))
    info = {c["codigocuadro"]: c for c in catalogo}
    cuadros = {k: leer(cod) for k, cod in CUADROS_UDAPE.items()}
    series = series_udape(cuadros)
    descargado = (hoy or date.today()).isoformat()
    fichas, resultado = [], {}
    for id_, serie in series.items():
        nombre, unidad, lo, hi, claves, quien, nota = DEFS_UDAPE[id_]
        partes = []
        for k in claves:
            c = info.get(CUADROS_UDAPE[k], {})
            partes.append(f"cuadro {CUADROS_UDAPE[k]} \"{(c.get('cuadro') or '').strip().capitalize()} "
                          f"{(c.get('detalle') or '').strip()}\" (actualizado {str(c.get('fechaactualizacion', ''))[:10]})")
        escribir_serie(id_, serie, raiz)
        fichas.append({
            "fuente": "UDAPE", "cita": f"UDAPE, Dossier de Estadísticas Sociales y Económicas: {'; '.join(partes)}. "
                                       f"Dato original: {quien}",
            "licencia": LICENCIA_UDAPE, "licencia_url": "https://dossier.udape.gob.bo/",
            "url_descarga": URL_UDAPE_CUADRO.format(CUADROS_UDAPE[claves[0]]), "descargado": descargado,
            "id": id_, "nombre": nombre, "unidad": unidad, "min": lo, "max": hi,
            "desde": min(serie), "hasta": max(serie), "nota": nota, "empalme": {"modo": "tasa", "con": None}})
        resultado[id_] = len(serie)
    guardar_fichas(fichas, os.path.join(raiz, "fuentes.json"))
    return resultado


FUENTES = {"maddison": maddison, "clio": clio, "atlas": atlas, "udape": udape}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in FUENTES:
        sys.exit(f"uso: python -m collectors.historico {{{'|'.join(FUENTES)}}} [archivo]")
    print(FUENTES[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else None))
