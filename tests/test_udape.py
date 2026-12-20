"""Lector del Dossier de UDAPE (.ods armado en bloques por década). Las tablas de aquí son de prueba:
imitan la forma de los cuadros reales, no sus cifras."""
import io
import zipfile

from collectors import historico as h


def _ods(filas):
    """Un .ods mínimo con una hoja: los números van como office:value, el texto como text:p."""
    celdas = []
    for f in filas:
        cs = []
        for c in f:
            if isinstance(c, (int, float)):
                cs.append(f'<table:table-cell office:value-type="float" office:value="{c}"><text:p>x</text:p>'
                          '</table:table-cell>')
            else:
                cs.append(f'<table:table-cell office:value-type="string"><text:p>{c}</text:p></table:table-cell>')
        celdas.append("<table:table-row>" + "".join(cs) + "</table:table-row>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content '
           'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
           'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
           'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:spreadsheet>'
           '<table:table table:name="c">' + "".join(celdas) + '</table:table></office:spreadsheet></office:body>'
           '</office:document-content>')
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("content.xml", xml)
    return b.getvalue()


def test_lee_ods_con_numeros_crudos_y_columnas_repetidas():
    filas = h.leer_ods(_ods([["DETALLE", "1990", "1991"], ["RESERVAS NETAS", 132.295, 200.3]]))
    assert filas == [["DETALLE", "1990", "1991"], ["RESERVAS NETAS", "132.295", "200.3"]]


def test_bloques_por_decada_y_columnas_vacias_antes_de_los_anios():
    filas = [["ÁREA MACROECONÓMICA"], ["PARTIDAS", "2010", "2011"], ["I. CUENTA CORRIENTE (1+2)", "3.9", "0.3"],
             ["Fuente: BCB"], ["PARTIDAS", "", "", "2022(p)", "2023 (p)"],
             ["Cuenta Corriente", "", "", "2.2", "-0.1"], ["Cuenta Corriente", "", "", "99", "99"]]
    t = h.tabla_por_anio(filas)
    assert t["I. CUENTA CORRIENTE (1+2)"] == {2010: 3.9, 2011: 0.3}
    assert t["Cuenta Corriente"] == {2022: 2.2, 2023: -0.1}  # el rótulo repetido en el bloque no pisa al primero
    assert h._fila(t, "I. CUENTA CORRIENTE", "CUENTA CORRIENTE") == {2010: 3.9, 2011: 0.3, 2022: 2.2, 2023: -0.1}


def test_saldo_de_deuda_externa_al_31_de_diciembre():
    filas = [["ACREEDOR", "", "DESEMBOLSOS"], ["", "ADEUDADO", "EFECTIVOS", "ADEUDADO"],
             ["", "AL 31.12.1995", "", "AL 31.12.1996"], ["FMI", "1", "2", "3"], ["TOTAL", "4782.5", "50", "4643.2"],
             ["ACREEDOR", "ADEUDADO  AL 31.12.2024", "DESEMBOLSOS", "ADEUDADO  AL 31.12.2025"],
             ["TOTAL (2)", "13345.4", "1419.3", "14131.4"]]
    assert h.saldos_deuda_externa(filas) == {1995: 4782.5, 1996: 4643.2, 2024: 13345.4, 2025: 14131.4}


def test_balance_fiscal_en_porcentaje_del_pib_con_cambio_de_base():
    cuadros = {
        "spnf": [["DETALLE", "2016", "2017"], ["SUP (DÉF) GLOBAL", "-100", "-120"], ["SUP (DÉF) PRIMARIO (11)", "-50", "-60"]],
        "pib_1990": [["RAMAS/AÑOS", "2016", "2017"], ["PIB a Precios de Mercado", "1000000", "1100000"]],  # miles de Bs
        "pib_2017": [["CONCEPTO/ AÑOS", "2017", "2018"], ["PRODUCTO INTERNO BRUTO", "1500", "1600"]],  # millones
        "bdp_pib": [["PARTIDAS", "2016", "2017"], ["I. CUENTA CORRIENTE", "-5.6", "-5.0"]],
        "reservas": [["DETALLE", "2016", "2017"], ["RESERVAS NETAS", "10081", "10260.6"]],
        "deuda_externa": [["", "AL 31.12.2016", "AL 31.12.2017"], ["TOTAL", "7267.7", "9428"]],
        "deuda_interna": [["DETALLE", "2016", "2017"], ["Total", "4321.5", "4539.8"]],
    }
    s = h.series_udape(cuadros)
    assert s["udape_balance_spnf"] == {2016: -10.0, 2017: -8.0}  # 2016: base 1990; 2017: base 2017
    assert s["udape_balance_primario"] == {2016: -5.0, 2017: -4.0}
    assert s["udape_deuda_externa"] == {2016: 7267.7, 2017: 9428.0}


def test_fichas_completas_y_series_en_rango_del_dossier_guardado():
    from engine import largo_plazo
    series = largo_plazo.cargar()
    ids = [i for i in series if i.startswith("udape_")]
    assert len(ids) == 6
    for i in ids:
        assert series[i]["errores"] == [], (i, series[i]["errores"])
        assert "UDAPE" in series[i]["ficha"]["cita"] and "derechos reservados" in series[i]["ficha"]["licencia"]


def test_fmi_ifs_fechas_y_pib_trimestral_a_doce_meses():
    import json
    from collectors import fuentes
    cuerpo = json.dumps({"data": {"structures": [{"dimensions": {"observation": [{"id": "TIME_PERIOD", "values": [
        {"value": "2024-Q1"}, {"value": "2024-Q2"}, {"value": "2025-Q1"}, {"value": "2025-Q2"}]}]}}],
        "dataSets": [{"series": {"0:0:0:0:0:0": {"observations": {"0": ["100"], "1": ["200"], "2": ["103"],
                                                                     "3": ["190"]}}}}]}})
    obs = fuentes.parsear_fmi_ifs("fmi_pib_trim_crec", cuerpo)
    assert [(o.fecha, o.valor) for o in obs] == [("2025-03-31", 3.0), ("2025-06-30", -5.0)]
    assert fuentes._fecha_periodo("2026-M09").isoformat() == "2026-09-30"
    assert fuentes._fecha_periodo("2025-Q4").isoformat() == "2025-12-31"
