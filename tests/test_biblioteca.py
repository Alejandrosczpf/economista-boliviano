"""Origen de cada cifra y Biblioteca de fuentes (sesión 32)."""
import json
import os
import tempfile
from datetime import date

from collectors import fuentes, licencias, panel
from engine import biblioteca as B
from engine import candidatos, criterio, episodios, fiscal, hilos, largo_plazo
from engine import pulso as P
from pipeline import store

CONTRATOS = store.cargar_contratos()
SERIES = store.por_serie(store.leer())


def test_reglas_de_origen():
    casos = [
        (("BCB",), {}, "oficial", "BCB ✓"),
        (("INE vía BCB",), {}, "oficial", "INE ✓"),
        (("INE vía finanzasdigital",), {}, "prensa", "prensa"),
        (("JP Morgan vía eaduana",), {}, "prensa", "prensa"),
        (("paralelo.bo (CC-BY 4.0)",), {}, "mercado", "P2P"),
        (("MEFP/FMI",), {}, "oficial", "MEFP ✓"),
        (("FMI WEO",), {}, "internacional", "FMI"),
        (("Banco Mundial (IDS)",), {}, "internacional", "Banco Mundial"),
        (("FMI WEO oct-2026",), {"serie": "pib_proy"}, "estimado", "proyección"),
        (("Banco Mundial",), {"serie": "wb_empleo_vulnerable"}, "estimado", "estimado"),
        (("Banco Mundial (NE.EXP.GNFS.CD)",), {"calculo": True}, "calculo", "cálculo propio"),
        (("Maddison Project Database 2023 (Groningen Growth and Development Centre)",), {}, "historico", "Maddison"),
        (("Clio Infra (IISG, Ámsterdam)",), {}, "historico", "Clio Infra"),
        (("Correo del Sur, 26-jun-2026",), {"url": "https://correodelsur.com/x"}, "prensa", "prensa"),
        (("Morales y Sachs (1987), IISEC-UCB",), {"url": "https://iisec.ucb.edu.bo/x.pdf"}, "documento", "documento"),
        (("UDAPE, Dossier 2023",), {"url": "https://udape.gob.bo/x"}, "oficial", "UDAPE ✓"),
        (("FMI, Comunicado de prensa 05/289",), {"url": "https://www.imf.org/x"}, "internacional", "FMI"),
    ]
    for args, kw, tipo, etiqueta in casos:
        o = B.origen(*args, **kw)
        assert (o["tipo"], o["etiqueta"]) == (tipo, etiqueta), (args, kw, o)
        assert o["texto"].startswith(B.TIPOS[tipo][0])
    assert B.origen("", url="") is None   # sin fuente no hay dato


def test_toda_serie_del_robot_tiene_origen_institucion_y_licencia():
    lic = licencias.leer()
    filas = B.series_diarias(CONTRATOS, lic, B.codigos_bm())
    assert len(filas) == len(CONTRATOS)
    for f in filas:
        assert f["origen"], f["id"]
        assert f["institucion"] in B.INSTITUCIONES, f["id"]
        assert f["licencia"] and f["licencia"] != "sin comprobar", f["id"]


def test_licencias_del_banco_mundial_comprobadas():
    """Cada indicador del Banco Mundial que usamos (robot y panel) tiene su licencia leída de la ficha, y es abierta.
    Si se agrega un indicador, hay que correr python -m collectors.licencias."""
    lic = licencias.leer()
    for cod in licencias.codigos():
        assert cod in lic, f"{cod}: falta comprobar la licencia (python -m collectors.licencias)"
        assert lic[cod]["licencia"] == licencias.ABIERTA, (cod, lic[cod])
    assert set(B.codigos_bm().values()) <= set(lic)
    assert {c for c, _ in panel.BM.values()} <= set(lic)
    assert set(fuentes.IDS.values()) <= set(lic)


def test_leer_ficha_del_banco_mundial():
    cuerpo = json.dumps({"source": [{"concept": [{"variable": [{"metatype": [
        {"id": "License_Type", "value": "CC BY-4.0"}, {"id": "License_URL", "value": "https://x"},
        {"id": "Source", "value": "ILO  Modelled\nEstimates"}]}]}]}]})
    assert licencias.leer_ficha(cuerpo) == {"licencia": "CC BY-4.0", "licencia_url": "https://x",
                                             "fuente_original": "ILO Modelled Estimates"}


def test_toda_cifra_visible_tiene_etiqueta():
    """Tarjetas de Hoy, tarjetas de contexto, cifras de los episodios y series de los gráficos."""
    hoy = date.today()
    salud = {"fecha": hoy.isoformat(), "datos_nuevos": 0, "en_cuarentena": [], "fuentes_con_error": {}, "frescura": []}
    pul = P.construir(SERIES, CONTRATOS, salud, hoy)
    for t in pul["tarjetas"]:
        if t.get("fuente") or t.get("url"):
            assert t["origen"] and t["origen"]["tipo"] in B.TIPOS, t["id"]
    contexto = candidatos.contexto(SERIES) + criterio.contexto(SERIES) + fiscal.contexto(SERIES)
    for c in contexto:
        assert B.origen(c.get("fuente"), calculo=True)["tipo"] == "calculo", c["id"]
    eps = episodios.cargar()
    with tempfile.TemporaryDirectory() as d:
        ruta = os.path.join(d, "episodios.json")
        episodios.guardar(eps, ruta, recientes=SERIES, contratos=CONTRATOS)
        with open(ruta, encoding="utf-8") as f:
            sal = json.load(f)
    for ep in sal["episodios"]:
        for c in ep["cifras"]:
            assert c.get("origen") and c["origen"]["tipo"] in B.TIPOS, (ep["id"], c["texto"])
    for sid, s in sal["series"].items():
        assert s.get("origen"), sid
    for sid, s in largo_plazo.exportar(SERIES).items():
        # las series del Dossier de UDAPE son cifras oficiales (MEFP, BCB, INE), no reconstrucciones
        esperado = ("oficial", "UDAPE ✓") if sid.startswith("udape_") else ("historico", None)
        assert s["origen"]["tipo"] == esperado[0], sid
        assert esperado[1] in (None, s["origen"]["etiqueta"]), sid
    # guardar no toca los episodios originales (la huella de Novedades no debe cambiar)
    assert all("origen" not in c for ep in eps for c in ep.get("cifras", []))


def test_biblioteca_lista_cada_serie_y_documento():
    eps, hs = episodios.cargar(), hilos.cargar()
    largo = largo_plazo.exportar(SERIES)
    with tempfile.TemporaryDirectory() as d:
        ruta = B.guardar(CONTRATOS, largo, eps, hs, ruta=os.path.join(d, "fuentes.html"))
        with open(ruta, encoding="utf-8") as f:
            pagina = f.read()
    for sid in CONTRATOS:
        assert f'data-serie="{sid}"' in pagina, sid
    for sid in largo:
        assert f'data-serie="{sid}"' in pagina, sid
    for k in B.TIPOS:
        assert f'id="origen-{k}"' in pagina, k
    assert "sin origen" not in pagina and "sin comprobar" not in pagina
    docs = B.documentos(eps, hs)
    assert docs and all(d["origen"] for d in docs)
    for d in docs:
        assert f'href="{d["url"]}"'.replace("&", "&amp;") in pagina, d["url"]
    assert B.AVISO in pagina.replace("&quot;", '"')


def test_aviso_en_metodologia_y_en_hoy():
    with open(os.path.join(store.RAIZ, "site", "plantilla.html"), encoding="utf-8") as f:
        plantilla = f.read()
    assert "__AVISO__" in plantilla and "/*ORIGEN_ESTILOS*/" in plantilla
    assert "no es un pronóstico" in B.AVISO
    from engine import paginas
    html = paginas.metodologia(CONTRATOS)
    assert 'id="aviso"' in html and B.AVISO in html
