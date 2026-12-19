from engine import crisis as Cr
from pipeline.store import Obs


def tc_desde(deps, base=1.0, desde=1980):
    """Tipo de cambio de fin de año a partir de depreciaciones anuales en %."""
    tc, v = {desde: base}, base
    for i, d in enumerate(deps, start=1):
        v *= 1 + d / 100
        tc[desde + i] = v
    return tc


def test_regla_de_laeven_y_valencia_pide_30_y_10_puntos_mas():
    tc = tc_desde([0, 35, 40, 0, 25, 45])            # 1982: 35 (+35) sí; 1983: 40 (+5) no; 1986: 45 (+20) sí
    assert Cr.anios_que_cumplen(tc) == [1982, 1986]
    assert Cr.crisis_cambiarias(tc, "literal") == [1982, 1986]
    assert Cr.crisis_cambiarias(tc) == [1982]                         # a menos de 5 años: la misma crisis
    assert Cr.crisis_cambiarias(tc_desde([0, 35, 0, 0, 0, 0, 45])) == [1982, 1987]
    assert Cr.crisis_cambiarias(tc_desde([25, 29, 0])) == []          # menos de 30 %
    assert Cr.crisis_cambiarias(tc_desde([40, 45, 0])) == []          # 1982: 45 pero solo 5 puntos más


def test_racha_larga_se_fecha_por_ventanas_de_cinco_anios():
    deps = [0] + [10 * 2 ** k for k in range(2, 10)]   # 40, 80, 160, ... cada año cumple las dos condiciones
    tc = tc_desde(deps)
    assert Cr.crisis_cambiarias(tc) == [1982, 1987]


def test_episodios_de_inflacion():
    inf = {1980: 47, 1981: 32, 1982: 123, 1983: 275, 1984: 1281, 1985: 11750, 1986: 276, 1987: 15, 1988: 16, 2008: 14}
    assert Cr.episodios_inflacion(inf) == [(1980, 1986, 11750)]
    assert Cr.episodios_inflacion({2000: 20.0, 2001: 19.9, 2002: 25}) == [(2000, 2000, 20.0), (2002, 2002, 25)]


def test_presion_cambiaria_usa_solo_el_pasado_y_marca_la_caida_de_reservas():
    anios = range(1990, 2006)
    tc = {a: 6.96 for a in anios}                     # tipo fijo
    res = {a: 1000.0 * (1.05 if a % 2 else 1.0) for a in anios}   # vaivén normal
    res[2005] = 300.0                                  # caída fuerte de reservas con el tipo fijo
    p = Cr.presion(tc, res)
    assert min(p) == 2001                              # hacen falta 10 años previos
    assert p[2005]["marca"] and not any(p[a]["marca"] for a in p if a < 2005)
    assert Cr.inicios_presion(p) == [2005]
    res2 = {**res, 2006: 300.0}
    tc2 = {**tc, 2006: 6.96}
    assert Cr.presion(tc2, res2)[2005]["umbral"] == p[2005]["umbral"]   # agregar el futuro no cambia el pasado


def test_comparacion_con_laeven_y_valencia_a_un_anio():
    c = Cr.comparar_lv([1982, 1990, 2010], [1981, 1995, 2010], datos_desde=1970)
    assert c["recuperadas"] == [1981, 2010] and c["faltan"] == [1995] and c["sobran"] == [1990]
    c2 = Cr.comparar_lv([1975], [1972, 1975], datos_desde=1973)          # 1972 cae antes de nuestros datos
    assert c2["suyas"] == [1975] and c2["faltan"] == []


def test_provisional_del_anio_en_curso():
    s = {"tco": [Obs("tco", "2025-12-31", 6.96, "BCB"), Obs("tco", "2026-12-18", 11.87, "BCB")]}
    panel = {"tc_fin": {"BOL": {2024: 6.91, 2025: 6.91}}}
    p = Cr.provisional_2026(s, panel)
    assert round(p["depreciacion"], 1) == 70.5 and p["cumple"] and p["dep_anterior"] == 0.0
    assert Cr.provisional_2026({}, panel) is None
    solo_2026 = {"tco": [Obs("tco", "2026-06-27", 9.73, "BCB"), Obs("tco", "2026-12-18", 11.87, "BCB")]}
    q = Cr.provisional_2026(solo_2026, panel)                     # el BCB empieza en 2026: base = cierre del FMI
    assert q["desde"].endswith("(FMI)") and round(q["depreciacion"], 1) == round(100 * (11.87 / 6.91 - 1), 1)
    assert Cr.provisional_2026(s, {"tc_fin": {"BOL": {2025: 6.91, 2026: 11.9}}}) is None   # ya hay cierre oficial


def test_lista_de_paises_y_referencias_estan_fijadas():
    ps = Cr.paises()
    assert len(ps) == 30 and ps[0]["iso3"] == "BOL"
    lv = Cr.laeven_valencia()["paises"]
    assert set(lv) == {p["iso3"] for p in ps}
    assert lv["BOL"] == {"banca": [1986, 1994], "cambiaria": [1973, 1981], "deuda": [1980], "reestructura": [1992]}


def test_salidas_con_un_panel_sintetico():
    tc = tc_desde([0, 35, 0, 0, 0, 0, 45], desde=1970)
    panel = {"tc_fin": {"BOL": tc}, "inflacion": {"BOL": {1984: 1281.0, 1985: 11750.0, 1990: 18.0}},
             "reservas_sin_oro": {"BOL": {a: 100.0 for a in tc}}}
    b = Cr.bolivia(panel)
    assert b["cambiaria"] == [1972, 1977] and b["inflacion"] == [[1984, 1985]] and b["lv_banca"] == [1986, 1994]
    md, h = Cr.informe(panel), Cr.html(panel, enlace_informe="https://ejemplo")
    assert "| Bolivia |" in md and "Nuestras fechas de crisis" in h and "{" not in h and "datos desde 1984" in h
