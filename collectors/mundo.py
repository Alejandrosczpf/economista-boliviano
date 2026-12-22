"""Bolivia y el mundo (sesión 23): datos que se bajan a mano, de vez en cuando. `python -m collectors.mundo [todo|precios|mensual|comercio|socios]`.

Tres fuentes, todas con licencia abierta comprobada:
- precios: Pink Sheet del Banco Mundial (Commodity Markets, precios anuales nominales en dólares desde 1960). La página
  https://www.worldbank.org/en/research/commodity-markets remite, en "Using this Data", a los términos de datasets del
  Banco Mundial: CC BY 4.0 "unless specifically labeled otherwise"; el archivo no dice otra cosa (leído el 19-dic-2026).
  La dirección del archivo cambia cada mes: si falla, copiar la nueva del enlace "Annual prices" y pasarla como argumento.
- comercio: Atlas of Economic Complexity (Harvard Growth Lab), comercio bilateral por año (sitc_country_country_year.csv,
  CC0; se comprueba la licencia en Dataverse antes de guardar). Solo se guardan las filas de Bolivia.
- socios: crecimiento del PIB real (NY.GDP.MKTP.KD.ZG) de los socios candidatos y del mundo, Banco Mundial (CC BY 4.0;
  licencia del indicador comprobada en data/licencias_bm.json).

El robot diario no baja nada de esto: engine/mundo.py solo lee data/mundo/.
"""
from __future__ import annotations

import csv
import io
import json
import os
import sys
from datetime import date

from collectors import historico
from collectors.fuentes import _get, leer_xlsx
from pipeline.store import RAIZ

CARPETA = os.path.join(RAIZ, "data", "mundo")
URL_PINK = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
            "CMO-Historical-Data-Annual.xlsx")
PAGINA_PINK = "https://www.worldbank.org/en/research/commodity-markets"
# Precios mensuales (22-dic-2026, pedido del usuario: ver 2026 aunque el año no termine). Se guardan aparte, en
# precios_mensual.csv: el promedio de un año incompleto se muestra como observación parcial y NO entra en los cálculos
# de incidencia, que usan años completos.
URL_PINK_MENSUAL = URL_PINK.replace("CMO-Historical-Data-Annual.xlsx", "CMO-Historical-Data-Monthly.xlsx")
MESES_GUARDADOS = 36
# materias primas candidatas (fijadas antes de calcular): las que el plan nombra y el plomo, que Bolivia también exporta.
# columna del Pink Sheet -> (id, nombre, unidad, grupo de exportación del Atlas para medir su peso)
PRECIOS = {
    "Crude oil, average": ("petroleo", "Petróleo (promedio Brent, Dubai y WTI)", "USD por barril", "petroleo"),
    "Natural gas, Europe": ("gas", "Gas natural (Europa)", "USD por millón de BTU", "gas"),
    "Tin": ("estano", "Estaño", "USD por tonelada", "minerales"),
    "Zinc": ("zinc", "Zinc", "USD por tonelada", "minerales"),
    "Silver": ("plata", "Plata", "USD por onza troy", "minerales"),
    "Lead": ("plomo", "Plomo", "USD por tonelada", "minerales"),
    "Gold": ("oro", "Oro", "USD por onza troy", "oro"),
    "Soybeans": ("soya", "Soya (grano)", "USD por tonelada", "oleaginosas"),
}
ARCHIVO_COMERCIO = "sitc_country_country_year.csv"
# socios candidatos: los seis del plan, más los que pesan al menos 2 % del comercio de Bolivia (exportaciones más
# importaciones, Atlas) en 1980-2024 o en 2015-2024. Calculado el 19-dic-2026 con el Atlas versión 18.
SOCIOS = {"USA": "Estados Unidos", "CHN": "China", "BRA": "Brasil", "ARG": "Argentina", "CHL": "Chile", "PER": "Perú",
          "JPN": "Japón", "COL": "Colombia", "DEU": "Alemania", "IND": "India", "KOR": "Corea del Sur",
          "ARE": "Emiratos Árabes Unidos"}
MUNDO = "WLD"


def _escribir(nombre: str, campos: list[str], filas: list[list]) -> str:
    os.makedirs(CARPETA, exist_ok=True)
    ruta = os.path.join(CARPETA, nombre)
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(campos)
        w.writerows(filas)
    return ruta


def _fichas(nuevas: dict) -> None:
    ruta = os.path.join(CARPETA, "fuentes.json")
    fichas = {}
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            fichas = json.load(f)
    fichas.update(nuevas)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(fichas, f, ensure_ascii=False, indent=1)
        f.write("\n")


def parsear_pink(datos: bytes) -> dict[str, dict[int, float]]:
    filas = leer_xlsx(datos, ("Annual Prices (Nominal)",))["Annual Prices (Nominal)"]
    i = next(k for k, f in enumerate(filas) if "Crude oil, average" in f.values())
    cab = {v.strip(): c for c, v in filas[i].items()}
    faltan = [n for n in PRECIOS if n not in cab]
    if faltan:
        raise ValueError(f"el Pink Sheet ya no trae: {faltan}")
    out = {id_: {} for id_, *_ in PRECIOS.values()}
    for f in filas[i + 2:]:
        a = f.get("A", "").strip()
        if not a.isdigit():
            continue
        for col, (id_, *_) in PRECIOS.items():
            v = f.get(cab[col], "").strip()
            try:
                out[id_][int(a)] = round(float(v), 4)
            except ValueError:
                pass
    return out


def parsear_pink_mensual(datos: bytes) -> dict[str, dict[str, float]]:
    """Hoja "Monthly Prices": filas "2026M11" → {id: {"2026-11": valor}}."""
    filas = leer_xlsx(datos, ("Monthly Prices",))["Monthly Prices"]
    i = next(k for k, f in enumerate(filas) if "Crude oil, average" in f.values())
    cab = {v.strip(): c for c, v in filas[i].items()}
    faltan = [n for n in PRECIOS if n not in cab]
    if faltan:
        raise ValueError(f"el Pink Sheet mensual ya no trae: {faltan}")
    out = {id_: {} for id_, *_ in PRECIOS.values()}
    for f in filas[i + 1:]:
        a = f.get("A", "").strip()
        if len(a) != 7 or a[4] != "M" or not (a[:4] + a[5:]).isdigit():
            continue
        mes = f"{a[:4]}-{a[5:]}"
        for col, (id_, *_) in PRECIOS.items():
            try:
                out[id_][mes] = round(float(f.get(cab[col], "").strip()), 4)
            except ValueError:
                pass
    return out


def precios_mensuales(archivo: str | None = None, url: str | None = None) -> dict:
    datos = open(archivo, "rb").read() if archivo else _get(url or URL_PINK_MENSUAL, binario=True)
    series = parsear_pink_mensual(datos)
    filas = [[id_, m, v] for id_, s in series.items() for m, v in sorted(s.items())[-MESES_GUARDADOS:]]
    _escribir("precios_mensual.csv", ["serie", "mes", "valor"], filas)
    _fichas({"precios_mensual": {"nombre": "Precios mensuales de las mismas materias primas (últimos 36 meses)",
                                 "fuente": "Banco Mundial, Commodity Price Data (The Pink Sheet), precios mensuales nominales",
                                 "url": PAGINA_PINK, "licencia": "CC BY 4.0",
                                 "licencia_url": "https://www.worldbank.org/ext/en/legal/terms-conditions/datasets",
                                 "descargado": date.today().isoformat()}})
    return {k: len(v) for k, v in series.items()}


def precios(archivo: str | None = None, url: str | None = None) -> dict:
    datos = open(archivo, "rb").read() if archivo else _get(url or URL_PINK, binario=True)
    series = parsear_pink(datos)
    filas = [[id_, a, v] for id_, s in series.items() for a, v in sorted(s.items())]
    _escribir("precios.csv", ["serie", "anio", "valor"], filas)
    hoy = date.today().isoformat()
    _fichas({f"precio_{id_}": {"nombre": nombre, "unidad": unidad, "grupo": grupo, "columna": col,
                                "fuente": "Banco Mundial, Commodity Price Data (The Pink Sheet), precios anuales nominales",
                                "url": PAGINA_PINK, "licencia": "CC BY 4.0",
                                "licencia_url": "https://www.worldbank.org/ext/en/legal/terms-conditions/datasets",
                                "descargado": hoy}
             for col, (id_, nombre, unidad, grupo) in PRECIOS.items()})
    return {k: len(v) for k, v in series.items()}


def parsear_comercio(texto, pais: str = "BOL") -> list[list]:
    """Filas de Bolivia del comercio bilateral del Atlas: [anio, socio, exportaciones, importaciones] (USD)."""
    lector = csv.DictReader(io.StringIO(texto) if isinstance(texto, str) else texto)
    out = []
    for r in lector:
        if r["country_iso3_code"] == pais:
            e, i = float(r["export_value"] or 0), float(r["import_value"] or 0)
            if e or i:
                out.append([int(r["year"]), r["partner_iso3_code"], round(e), round(i)])
    return sorted(out)


def comercio(archivo: str | None = None) -> dict:
    v = historico._dataverse_harvard(historico.DOI_ATLAS)
    lic = (v.get("license") or {}).get("rightsIdentifier") or (v.get("license") or {}).get("name")
    if lic not in ("CC0-1.0", "CC0 1.0"):
        raise RuntimeError(f"el Atlas ya no declara CC0 (declara {lic!r}): no se guarda nada")
    if archivo:
        with open(archivo, encoding="utf-8", newline="") as f:
            filas = parsear_comercio(f)
    else:
        ids = {x["dataFile"]["filename"]: x["dataFile"]["id"] for x in v.get("files", [])}
        filas = parsear_comercio(_get(f"https://dataverse.harvard.edu/api/access/datafile/{ids[ARCHIVO_COMERCIO]}"))
    _escribir("comercio.csv", ["anio", "socio", "exportaciones", "importaciones"], filas)
    _fichas({"comercio": {"nombre": "Comercio de bienes de Bolivia por socio (exportaciones e importaciones, USD)",
                          "fuente": "Atlas of Economic Complexity (Harvard Growth Lab)", "cita": historico.CITA_ATLAS,
                          "archivo": ARCHIVO_COMERCIO, "url": f"https://doi.org/{historico.DOI_ATLAS}",
                          "licencia": f"CC0 1.0 (comprobada en Harvard Dataverse, versión {v.get('versionNumber')}.{v.get('versionMinorNumber')})",
                          "licencia_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                          "nota": historico.NOTA_ATLAS, "descargado": date.today().isoformat()}})
    return {"filas": len(filas), "desde": filas[0][0], "hasta": filas[-1][0]}


def socios() -> dict:
    paises = ";".join(list(SOCIOS) + [MUNDO])
    url = (f"https://api.worldbank.org/v2/country/{paises}/indicator/NY.GDP.MKTP.KD.ZG"
           "?format=json&per_page=20000&date=1960:2030")
    datos = json.loads(_get(url))
    filas = sorted([r["countryiso3code"], int(r["date"]), round(float(r["value"]), 4)]
                   for r in (datos[1] or []) if r.get("value") is not None)
    _escribir("crecimiento.csv", ["pais", "anio", "valor"], filas)
    _fichas({"crecimiento": {"nombre": "Crecimiento del PIB real de los socios y del mundo, %",
                             "fuente": "Banco Mundial NY.GDP.MKTP.KD.ZG", "codigo": "NY.GDP.MKTP.KD.ZG",
                             "url": "https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG", "licencia": "CC BY 4.0",
                             "licencia_url": "https://datacatalog.worldbank.org/public-licenses#cc-by",
                             "descargado": date.today().isoformat()}})
    return {"filas": len(filas), "paises": len({f[0] for f in filas})}


if __name__ == "__main__":
    que = sys.argv[1] if len(sys.argv) > 1 else "todo"
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    if que in ("todo", "precios"):
        print("precios:", precios(arg if que == "precios" and arg and os.path.exists(arg) else None,
                                  arg if que == "precios" and arg and arg.startswith("http") else None))
    if que in ("todo", "mensual"):
        print("precios mensuales:", precios_mensuales(arg if que == "mensual" and arg and os.path.exists(arg) else None,
                                                      arg if que == "mensual" and arg and arg.startswith("http") else None))
    if que in ("todo", "comercio"):
        print("comercio:", comercio(arg if que == "comercio" else None))
    if que in ("todo", "socios"):
        print("socios:", socios())
