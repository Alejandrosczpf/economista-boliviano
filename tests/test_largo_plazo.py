import json
import os
import tempfile

from collectors import historico as H
from engine import largo_plazo as L


def xlsx_minimo(hojas: dict[str, list[list]]) -> bytes:
    """Un .xlsx mínimo (cadenas en línea) para probar los lectores sin descargar nada."""
    import io
    import zipfile
    from xml.sax.saxutils import escape
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns}><sheets>' + "".join(
            f'<sheet name="{n}" sheetId="{i}"/>' for i, n in enumerate(hojas, 1)) + "</sheets></workbook>")
        for i, filas in enumerate(hojas.values(), 1):
            xml = []
            for r, fila in enumerate(filas, 1):
                celdas = []
                for c, v in enumerate(fila):
                    ref = f"{chr(65 + c)}{r}"
                    if v is None:
                        continue
                    if isinstance(v, str):
                        celdas.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(v)}</t></is></c>')
                    else:
                        celdas.append(f'<c r="{ref}"><v>{v}</v></c>')
                xml.append(f'<row r="{r}">{"".join(celdas)}</row>')
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet {ns}><sheetData>{"".join(xml)}</sheetData></worksheet>')
    return buf.getvalue()


CAB = ["countrycode", "country", "region", "year", "gdppc", "pop"]

FICHA = {"id": "pib_pc", "nombre": "PIB por habitante", "unidad": "USD de 2011", "fuente": "Maddison",
         "cita": "Bolt y van Zanden (2023)", "licencia": "CC BY 4.0", "licencia_url": "https://x",
         "url_descarga": "https://y", "descargado": "2026-12-13", "min": 100, "max": 50000}


def test_redenominaciones():
    assert L.factor_a_bolivianos_actuales(2000) == 1
    assert L.factor_a_bolivianos_actuales(1987) == 1
    assert L.factor_a_bolivianos_actuales(1986) == 1e-6
    assert L.factor_a_bolivianos_actuales(1963) == 1e-6
    assert abs(L.factor_a_bolivianos_actuales(1962) - 1e-9) < 1e-15
    # 1.000.000.000 de bolivianos antiguos = 1 boliviano de hoy
    assert abs(1e9 * L.factor_a_bolivianos_actuales(1950) - 1) < 1e-15


def test_validar_exige_ficha_completa():
    assert L.validar(FICHA, {1900: 1000.0}) == []
    sin_licencia = dict(FICHA, licencia="")
    assert "falta 'licencia' en la ficha" in L.validar(sin_licencia, {1900: 1000.0})


def test_validar_rango_y_vacio():
    assert any("fuera de" in e for e in L.validar(FICHA, {1900: 5.0}))
    assert "sin datos" in L.validar(FICHA, {})


def test_empalme_tasa_manda_lo_reciente():
    r = L.empalmar({1958: 5.0, 1959: 6.0, 1960: 7.0}, {1960: 8.0, 1961: 9.0}, "tasa", "MOxLAD", "BM")
    assert r == [(1958, 5.0, "MOxLAD"), (1959, 6.0, "MOxLAD"), (1960, 8.0, "BM"), (1961, 9.0, "BM")]


def test_empalme_nivel_reescala_sin_salto():
    r = L.empalmar({1950: 50.0, 1960: 100.0}, {1960: 200.0, 1970: 300.0}, "nivel", "Maddison", "BM")
    assert [x[1] for x in r] == [100.0, 200.0, 300.0]
    assert "reescalado a BM en 1960" in r[0][2]


def test_empalme_modo_desconocido():
    try:
        L.empalmar({}, {}, "otro")
    except ValueError:
        return
    raise AssertionError("debió rechazar el modo")


def test_cargar_desde_directorio():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "fuentes.json"), "w", encoding="utf-8") as fh:
            json.dump({"series": [FICHA]}, fh)
        with open(os.path.join(d, "pib_pc.csv"), "w", encoding="utf-8") as fh:
            fh.write("anio,valor,nota\n1900,1500,\n1901,,sin dato\n1902,1600,\n")
        s = L.cargar(d)["pib_pc"]
        assert s["datos"] == {1900: 1500.0, 1902: 1600.0}
        assert s["errores"] == []


def test_parsear_maddison_solo_tramo_continuo_de_bolivia():
    datos = xlsx_minimo({"Notes": [["x"]], "Full data": [
        CAB,
        ["BOL", "Bolivia", "LA", 1846, 1184, None],
        ["BOL", "Bolivia", "LA", 1850, None, 1374],
        ["BOL", "Bolivia", "LA", 1890, 1361, None],
        ["BOL", "Bolivia", "LA", 1900, 1462, 1696],
        ["BOL", "Bolivia", "LA", 2022, 6481.39044, 12059.96],
        ["CHL", "Chile", "LA", 1900, 4000, 3000],
    ]})
    pib, pob = H.parsear_maddison(datos)
    assert pib == {1890: 1361.0, 1900: 1462.0, 2022: 6481.4}
    assert pob == {1900: 1696.0, 2022: 12059.96}


def test_parsear_maddison_avisa_si_cambian_las_columnas():
    datos = xlsx_minimo({"Full data": [["iso", "year", "gdp"], ["BOL", 1900, 1]]})
    try:
        H.parsear_maddison(datos)
    except ValueError:
        return
    raise AssertionError("debió avisar del cambio de columnas")


def test_maddison_escribe_series_y_fichas_validas():
    datos = xlsx_minimo({"Full data": [CAB, ["BOL", "Bolivia", "LA", 1900, 1462, 1696],
                                       ["BOL", "Bolivia", "LA", 1901, 1480, 1710]]})
    with tempfile.TemporaryDirectory() as d:
        arch = os.path.join(d, "mpd.xlsx")
        with open(arch, "wb") as fh:
            fh.write(datos)
        raiz = os.path.join(d, "historico")
        H.maddison(arch, raiz)
        series = L.cargar(raiz)
        assert set(series) == {"maddison_pib_pc", "maddison_poblacion"}
        for s in series.values():
            assert s["errores"] == []
            assert "Bolt" in s["ficha"]["cita"]
        assert "Herranz-Loncán" in series["maddison_pib_pc"]["ficha"]["cita"]


def test_series_del_repositorio_estan_sanas():
    for id_, s in L.cargar().items():
        assert s["errores"] == [], id_


def test_metodologia_muestra_series_largas_con_su_cita():
    from engine import paginas
    largo = {"clio_inflacion": {
        "nombre": "Inflación", "unidad": "%", "cita": "Zwart (2015)", "fuente": "Clio Infra", "descargado": "2026-12-14",
        "desde": 1937, "hasta": 2025, "anios": 89, "licencia": "CC BY-SA 4.0", "licencia_url": "https://x",
        "nota": "ojo <medida>", "con": "wb_inflacion",
        "coincidencia": {"desde": 1960, "hasta": 2010, "anios": 51, "unidad": "puntos", "dif_mediana": 0.02,
                         "discrepan": [1960, 1972]}, "puntos": []}}
    h = paginas.metodologia({}, largo=largo)
    assert 'data-historica="clio_inflacion"' in h
    assert "1937–2025" in h and "Zwart (2015)" in h and "ojo &lt;medida&gt;" in h
    assert "difieren 2 años: 1960, 1972" in h and "0,02 puntos" in h
    assert 'id="historicas"' not in paginas.metodologia({}, largo={})


def test_comparar_tasas_en_puntos_y_niveles_en_porcentaje():
    c = L.comparar({1960: 198.0, 1961: 7.4, 1962: -0.6}, {1960: 11.5, 1961: 7.4, 1962: -0.7, 1963: 3.0}, en_puntos=True)
    assert c["anios"] == 3 and c["discrepan"] == [1960] and c["unidad"] == "puntos"
    c = L.comparar({1960: 100.0, 1961: 110.0}, {1960: 100.0, 1961: 100.0})
    assert c["discrepan"] == [1961] and c["unidad"] == "%"
    assert L.comparar({1900: 1.0}, {2000: 1.0}) is None


def test_exportar_empalma_con_el_banco_mundial():
    from pipeline.store import Obs
    ficha = dict(FICHA, id="clio_inflacion", unidad="%", min=-50, max=30000, empalme={"modo": "tasa", "con": "wb_inflacion"})
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "fuentes.json"), "w", encoding="utf-8") as fh:
            json.dump({"series": [ficha]}, fh)
        with open(os.path.join(d, "clio_inflacion.csv"), "w", encoding="utf-8") as fh:
            fh.write("anio,valor,nota\n1959,20,\n1960,198,dudoso\n")
        wb = [Obs("wb_inflacion", f"{a}-12-31", v, "Banco Mundial") for a, v in ((1960, 11.5), (1961, 7.4))]
        x = L.exportar({"wb_inflacion": wb}, d)["clio_inflacion"]
        assert x["puntos"] == [[1959, 20.0, "Maddison"], [1960, 11.5, "Banco Mundial (wb_inflacion)"],
                               [1961, 7.4, "Banco Mundial (wb_inflacion)"]]
        assert x["coincidencia"]["discrepan"] == [1960] and x["desde"] == 1959


def _xlsx_clio():
    return xlsx_minimo({
        "Data Clio Infra Format": [
            ["Country Code", "Country Name", "Indicator", 1899, 1920, 1960, 1985],
            [68, "Bolivia", "Inflation", 5, None, 198, 11749.6],
            [68, "Bolivia", "Exchange Rates to US Dollar", None, 3.03, 1.2e-05, 0.44],
            [68, "Bolivia", "Tin Production", 8, 29.5, 20.5, 16.1],
        ],
        "Text Citations": [
            ["Description", "Value"],
            ["Text Citation", "Zwart, Pim de (2015). Inflation. http://hdl.handle.net/10622/UJ3H1Q, accessed via the Clio Infra website."],
            ["Text Citation", "Bosch, Reinoud (2015). Exchange Rates to US Dollar. http://hdl.handle.net/10622/KC0ZHV, accessed via the Clio Infra website."],
            ["Text Citation", "Klein Goldewijk, Kees and Jonathan Fink-Jensen (2015). Tin Production. http://hdl.handle.net/10622/WOTROV, accessed via the Clio Infra website."],
        ]})


def test_parsear_clio_desde_1900_con_citas():
    series, citas = H.parsear_clio(_xlsx_clio())
    assert series["Inflation"] == {1960: 198.0, 1985: 11749.6}
    assert series["Tin Production"][1920] == 29.5 and 1899 not in series["Tin Production"]
    assert citas["Tin Production"].startswith("Klein Goldewijk")


def test_clio_guarda_solo_con_licencia_comprobada_y_convierte_moneda():
    def verificar(handle):
        lic = "CC-BY-SA-4.0" if not handle.endswith("WOTROV") else "otra"
        return {"doi": "10.34894/XYZ", "licencia": lic, "publicado": "2026-12-13T23:10:12Z"}
    with tempfile.TemporaryDirectory() as d:
        arch = os.path.join(d, "clio.xlsx")
        with open(arch, "wb") as fh:
            fh.write(_xlsx_clio())
        raiz = os.path.join(d, "historico")
        r = H.clio(arch, raiz, verificar=verificar)
        assert "licencia no comprobada" in r["clio_estano"]
        series = L.cargar(raiz)
        assert set(series) == {"clio_inflacion", "clio_tc_usd"}
        for s in series.values():
            assert s["errores"] == [] and "CC BY-SA 4.0" in s["ficha"]["licencia"]
            assert "accessed via" not in s["ficha"]["cita"] and "doi:10.34894/XYZ" in s["ficha"]["cita"]
        tc = series["clio_tc_usd"]["datos"]
        assert abs(tc[1920] - 3.03e-9) < 1e-15  # bolivianos antiguos -> de hoy
        assert tc[1985] == 0.44  # desde 1952 ya viene en bolivianos de hoy
        with open(os.path.join(raiz, "clio_inflacion.csv"), encoding="utf-8") as fh:
            assert "dudoso" in fh.read()


PAIS_ANIO = ("country_id,country_iso3_code,year,export_value,import_value,eci,coi,diversity,growth_proj\n"
             "68,BOL,1962,58329110,79914423,-0.628,-0.484,28,\n"
             "152,CHL,1962,500000000,1,0.1,0.1,50,\n")
PRODUCTO_2 = ("country_id,country_iso3_code,product_id,product_sitc_code,year,export_value,import_value\n"
              "68,BOL,1,28,1962,30000000,0\n68,BOL,2,68,1962,20000000,0\n68,BOL,3,34,1962,5000000,0\n"
              "68,BOL,4,08,1962,2500000,0\n68,BOL,5,89,1962,2500000,0\n152,CHL,1,28,1962,99,0\n")
VERSION_CC0 = {"license": {"name": "CC0 1.0", "rightsIdentifier": "CC0-1.0"}, "versionNumber": 18,
               "versionMinorNumber": 0, "releaseTime": "2026-04-22T16:47:21Z", "files": []}


def test_parsear_atlas_agrupa_productos():
    s = H.parsear_atlas(PAIS_ANIO, PRODUCTO_2)
    assert s["atlas_exportaciones"] == {1962: 58.3}
    assert s["atlas_complejidad"] == {1962: -0.628} and s["atlas_diversidad"] == {1962: 28.0}
    assert s["atlas_part_minerales"][1962] == 83.33  # 28 + 68
    assert s["atlas_part_gas"][1962] == 8.33 and s["atlas_part_oleaginosas"][1962] == 4.17
    assert s["atlas_part_otros"][1962] == 4.17 and s["atlas_part_oro"][1962] == 0.0
    assert abs(sum(s[f"atlas_part_{g}"][1962] for g in list(H.GRUPOS_SITC) + ["otros"]) - 100) < 0.05


def test_atlas_exige_cc0():
    with tempfile.TemporaryDirectory() as d:
        rutas = {}
        for clave, texto in (("pais_anio", PAIS_ANIO), ("producto_2", PRODUCTO_2)):
            rutas[clave] = os.path.join(d, clave + ".csv")
            with open(rutas[clave], "w", encoding="utf-8") as fh:
                fh.write(texto)
        raiz = os.path.join(d, "historico")
        try:
            H.atlas(rutas, raiz, version=dict(VERSION_CC0, license={"name": "CC BY-NC"}))
            raise AssertionError("debió rechazar una licencia distinta de CC0")
        except RuntimeError:
            pass
        assert not os.path.exists(os.path.join(raiz, "fuentes.json"))
        H.atlas(rutas, raiz, version=VERSION_CC0)
        series = L.cargar(raiz)
        assert len(series) == 9 and all(s["errores"] == [] for s in series.values())
        assert "versión 18.0" in series["atlas_part_gas"]["ficha"]["licencia"]
        assert "datos espejo" in series["atlas_exportaciones"]["ficha"]["nota"]
