"""Recolector del panel de países (sesión 28). Se corre a mano: son datos anuales.

    python -m collectors.panel          # descarga y reescribe data/panel/series.csv y data/panel/fuentes.json

La lista de países está fijada en data/panel/paises.json (antes de ver resultados). Fuentes oficiales y abiertas:
- FMI, Exchange Rates (IMF.STA/ER): tipo de cambio de FIN de período, moneda local por dólar (el que usan Laeven y
  Valencia para fechar crisis cambiarias). Una sola consulta para los 30 países.
- Banco Mundial (WDI): inflación del IPC, reservas sin oro, crecimiento del PIB real, importaciones y cuenta corriente
  (en tandas de 10 países), más la inflación de Estados Unidos para el tipo de cambio real.
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time
import urllib.request
from datetime import date

from collectors.fuentes import AGENTE
from pipeline.store import RAIZ

DIR = os.path.join(RAIZ, "data", "panel")
SERIES = os.path.join(DIR, "series.csv")
FUENTES = os.path.join(DIR, "fuentes.json")

BM = {"inflacion": ("FP.CPI.TOTL.ZG", "Inflación anual del IPC (promedio del año), %"),
      "reservas_sin_oro": ("FI.RES.XGLD.CD", "Reservas internacionales sin oro, USD corrientes"),
      "crecimiento": ("NY.GDP.MKTP.KD.ZG", "Crecimiento del PIB real, %"),
      # sesión 29: para las variables del modelo de alerta (meses de importaciones y cuenta corriente)
      "importaciones": ("NE.IMP.GNFS.CD", "Importaciones de bienes y servicios, USD corrientes"),
      "cuenta_corriente": ("BN.CAB.XOKA.GD.ZS", "Saldo de la cuenta corriente, % del PIB")}
# Inflación de Estados Unidos: para el tipo de cambio REAL (sesión 29). Se guarda como serie "inflacion", país "USA".
REFERENCIA = "USA"
FMI_TC = ("tc_fin", "Tipo de cambio de fin de período, moneda local por dólar (FMI, Exchange Rates, EOP_RT)")


def _get(url: str, intentos: int = 3, espera: int = 300) -> str:
    """Como fuentes._get, pero con más paciencia: la API del Banco Mundial a veces tarda minutos en responder."""
    error = None
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=espera) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as e:  # noqa: BLE001
            error = e
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"no se pudo leer {url}: {error}")


def paises() -> list[str]:
    with open(os.path.join(DIR, "paises.json"), encoding="utf-8") as f:
        return [p["iso3"] for p in json.load(f)["paises"]]


def parsear_bm_panel(serie: str, cuerpo: str, isos: set[str]) -> list[tuple]:
    datos = json.loads(cuerpo)
    if not isinstance(datos, list) or len(datos) < 2 or not datos[1]:
        raise ValueError(f"Banco Mundial sin datos para {serie}")
    out = []
    for r in datos[1]:
        iso = r.get("countryiso3code")
        if r.get("value") is None or iso not in isos or not str(r.get("date", "")).isdigit():
            continue
        out.append((serie, iso, int(r["date"]), float(r["value"])))
    return out


def parsear_fmi_tc(cuerpo: str) -> list[tuple]:
    """SDMX-JSON 3.0 del FMI: las series vienen por posición; el país sale de la dimensión COUNTRY."""
    d = json.loads(cuerpo)["data"]
    dims = d["structures"][0]["dimensions"]
    pais = next(x for x in dims["series"] if x["id"] == "COUNTRY")["values"]
    pos_pais = [x["id"] for x in dims["series"]].index("COUNTRY")
    anios = [v.get("value") or v.get("id") for v in dims["observation"][0]["values"]]
    out = []
    for clave, s in d["dataSets"][0].get("series", {}).items():
        iso = pais[int(clave.split(":")[pos_pais])]["id"]
        for p, v in s.get("observations", {}).items():
            v = v[0] if isinstance(v, list) else v
            if v in (None, "", "NaN") or not str(anios[int(p)]).isdigit():
                continue
            out.append((FMI_TC[0], iso, int(anios[int(p)]), float(v)))
    return out


def descargar(isos: list[str]) -> tuple[list[tuple], dict]:
    filas, fuentes = [], {}
    for serie, (codigo, nombre) in BM.items():
        for i in range(0, len(isos), 10):           # tandas de 10 países: una sola consulta grande se corta
            tanda = isos[i:i + 10]
            url = (f"https://api.worldbank.org/v2/country/{';'.join(tanda)}/indicator/{codigo}"
                   "?format=json&per_page=1000&date=1960:2030")
            filas += parsear_bm_panel(serie, _get(url), set(tanda))
        fuentes[serie] = {"nombre": nombre, "fuente": f"Banco Mundial {codigo}",
                          "url": f"https://data.worldbank.org/indicator/{codigo}"}
    url = (f"https://api.worldbank.org/v2/country/{REFERENCIA}/indicator/{BM['inflacion'][0]}"
           "?format=json&per_page=1000&date=1960:2030")
    filas += parsear_bm_panel("inflacion", _get(url), {REFERENCIA})
    fuentes["inflacion"]["nombre"] += " (los 30 países y Estados Unidos, para el tipo de cambio real)"
    url = (f"https://api.imf.org/external/sdmx/3.0/data/dataflow/IMF.STA/ER/+/{'+'.join(isos)}.XDC_USD.EOP_RT.A"
           "?dimensionAtObservation=TIME_PERIOD&attributes=dsd&measures=all")
    filas += parsear_fmi_tc(_get(url))
    fuentes[FMI_TC[0]] = {"nombre": FMI_TC[1], "fuente": "FMI, Exchange Rates (IMF.STA/ER)", "url": url}
    return filas, fuentes


def validar(filas: list[tuple], isos: list[str]) -> list[str]:
    """Avisos: países sin datos y valores imposibles (no se guardan)."""
    avisos = []
    for serie in list(BM) + [FMI_TC[0]]:
        con = {f[1] for f in filas if f[0] == serie}
        faltan = sorted(set(isos) - con)
        if faltan:
            avisos.append(f"{serie}: sin datos para {', '.join(faltan)}")
    return avisos


def guardar(filas: list[tuple], fuentes: dict, hoy: date | None = None) -> None:
    hoy = hoy or date.today()
    filas = sorted(f for f in filas if not (f[0] in ("tc_fin", "reservas_sin_oro") and f[3] <= 0))
    with open(SERIES, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["serie", "pais", "anio", "valor"])
        w.writerows((s, p, a, repr(v)) for s, p, a, v in filas)
    for v in fuentes.values():
        v["descargado"] = hoy.isoformat()
    with open(FUENTES, "w", encoding="utf-8") as f:
        json.dump(fuentes, f, ensure_ascii=False, indent=1)


def leer(ruta: str = SERIES) -> dict[str, dict[str, dict[int, float]]]:
    """{serie: {país: {año: valor}}}"""
    out: dict = {}
    if not os.path.exists(ruta):
        return out
    with open(ruta, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["serie"], {}).setdefault(r["pais"], {})[int(r["anio"])] = float(r["valor"])
    return out


if __name__ == "__main__":
    isos = paises()
    filas, fuentes = descargar(isos)
    for a in validar(filas, isos):
        print("aviso:", a, file=sys.stderr)
    guardar(filas, fuentes)
    print(f"{len(filas)} datos de {len(isos)} países en {SERIES}")
