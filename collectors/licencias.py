"""Licencia de cada indicador del Banco Mundial (sesión 32). Se corre a mano: `python -m collectors.licencias`.

Los términos del Banco Mundial (https://www.worldbank.org/ext/en/legal/terms-conditions/datasets, leídos el
19-dic-2026) dan CC BY 4.0 "salvo que se indique otra cosa", y advierten que algunos indicadores de terceros
"may not be redistributed or reused without the consent of the original data provider". Por eso no se supone:
se lee la licencia que declara la ficha (metadatos) de cada indicador que usamos y se guarda en
data/licencias_bm.json, con la fuente original y la fecha. La Biblioteca de fuentes y las pruebas leen ese archivo:
un indicador sin licencia comprobada, o con una que no sea CC BY 4.0, aparece marcado y hace fallar la prueba.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

from collectors import fuentes, panel
from pipeline.store import RAIZ

SALIDA = os.path.join(RAIZ, "data", "licencias_bm.json")
# Fuente 2 = Indicadores del Desarrollo Mundial (WDI). La ficha de la fuente 6 (Estadísticas de la Deuda
# Internacional, IDS) no trae el campo de licencia; el mismo código también está en WDI, y esa ficha sí lo trae.
FICHA = "https://api.worldbank.org/v2/sources/{fuente}/series/{codigo}/metadata?format=json"
ABIERTA = "CC BY-4.0"


def codigos() -> dict[str, list[str]]:
    """Código del Banco Mundial → series nuestras que lo usan (robot diario y panel de países)."""
    out: dict[str, list[str]] = {}
    for serie, cod in {**fuentes.BM, **fuentes.IDS}.items():
        out.setdefault(cod, []).append(serie)
    for serie, (cod, _) in panel.BM.items():
        out.setdefault(cod, []).append(f"panel:{serie}")
    return out


def leer_ficha(cuerpo: str) -> dict:
    """Saca licencia, enlace de la licencia y fuente original de la respuesta de la API de metadatos."""
    datos = json.loads(cuerpo)
    campos = {m["id"]: m.get("value", "") for m in datos["source"][0]["concept"][0]["variable"][0]["metatype"]}
    return {"licencia": campos.get("License_Type", "").strip(), "licencia_url": campos.get("License_URL", "").strip(),
            "fuente_original": " ".join(campos.get("Source", "").split())}


def comprobar(hoy: str | None = None) -> dict:
    hoy = hoy or date.today().isoformat()
    out = {}
    for cod, series in sorted(codigos().items()):
        try:
            ficha = leer_ficha(fuentes._get(FICHA.format(fuente=2, codigo=cod)))
            if cod in fuentes.IDS.values():
                ficha["nota"] = "Los datos vienen de IDS (fuente 6); la licencia, de la ficha WDI del mismo código."
        except Exception as e:  # noqa: BLE001 - se anota y se sigue con los demás
            ficha = {"licencia": "", "licencia_url": "", "fuente_original": "", "error": str(e)[:200]}
        out[cod] = dict(ficha, series=series, comprobado=hoy)
        print(f"  {cod}: {ficha['licencia'] or 'SIN LICENCIA'}")
    return out


def leer(ruta: str = SALIDA) -> dict:
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as f:
        return json.load(f).get("indicadores", {})


def guardar(indicadores: dict, ruta: str = SALIDA) -> None:
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump({"_nota": "Licencia que declara la ficha de cada indicador del Banco Mundial que usamos. "
                            "Se genera con python -m collectors.licencias (a mano).",
                   "indicadores": indicadores}, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    res = comprobar()
    guardar(res)
    malas = [c for c, v in res.items() if v["licencia"] != ABIERTA]
    print(f"{len(res)} indicadores; sin CC BY 4.0: {', '.join(malas) or 'ninguno'}")
    sys.exit(1 if malas else 0)
