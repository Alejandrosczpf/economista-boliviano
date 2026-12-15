from engine import criterio as K
from pipeline.store import Obs


def serie(nombre, pares, fuente="prueba"):
    return [Obs(nombre, f"{a}-12-31", v, fuente) for a, v in pares]


def base(anio=2024, rin_bcb=1976.54, oro_cero=False):
    """Bolivia 2024 con las cifras del Banco Mundial y del BCB usadas en la investigación (14-dic-2026)."""
    return {"rin_brutas": serie("rin_brutas", [(anio, rin_bcb)]),
            "wb_reservas": serie("wb_reservas", [(anio, 579.9e6 if oro_cero else 1977.0e6)]),
            "wb_reservas_sin_oro": serie("wb_reservas_sin_oro", [(anio, 579.9e6 if oro_cero else 87.2e6)]),
            "wb_deuda_cp": serie("wb_deuda_cp", [(anio, 635.358e6)]),
            "wb_m2_bs": serie("wb_m2_bs", [(anio, 226.7e9)]),
            "wb_tc_oficial": serie("wb_tc_oficial", [(anio, 6.96)]),
            "wb_exportaciones": serie("wb_exportaciones", [(anio, 11.76e9)]),
            "wb_importaciones": serie("wb_importaciones", [(anio, 13.1e9)])}


def test_formula_ara_con_pesos_del_fmi():
    a = K.ara(base(), 2024)
    esperado = 0.30 * 635.358e6 + 0.10 * 226.7e9 / 6.96 + 0.10 * 11.76e9
    assert abs(a["metrica"] - esperado) < 1
    fl = K.ara(base(), 2024, "flotante")
    assert abs(fl["metrica"] - (0.30 * 635.358e6 + 0.05 * 226.7e9 / 6.96 + 0.05 * 11.76e9)) < 1
    assert fl["cobertura"] > a["cobertura"]          # flotar reduce la necesidad medida


def test_cobertura_parcial_es_techo_del_dato_del_fmi():
    # El FMI informó 23,0 % de ARA en 2024 con TODOS los componentes (comunicado 25/168).
    # Sin "otros pasivos" la métrica es menor, así que la cobertura parcial debe ser mayor o igual.
    a = K.ara(base(), 2024)
    assert a["parcial"] and a["cobertura"] >= 23.0
    assert 40 < a["cobertura"] < 46                  # la cuenta a mano de la investigación: 43 %


def test_desde_2002_usa_el_bcb_y_avisa_el_oro_en_cero():
    s = base(2025, rin_bcb=3713.24, oro_cero=True)
    res, fuente = K.reservas(s, 2025)
    assert res == 3713.24e6 and fuente.startswith("BCB")
    c = K.cruce_reservas(s)
    assert len(c) == 1 and c[0]["anio"] == 2025 and "oro en cero" in c[0]["causa"]
    assert K.cruce_reservas(base()) == []            # 2024: coinciden


def test_reglas_y_senales():
    assert K.senal("ara", 42.5) == 1.0 and K.senal("ara", 80) == 0.5 and K.senal("ara", 120) == 0.0
    assert K.senal("meses_importacion", 1.4) == 1.0 and K.senal("meses_importacion", 2.5) == 0.5
    assert K.senal("deuda_cp_reservas", 120) == 1.0 and K.senal("deuda_cp_reservas", 60) == 0.5
    v = K.valores(base(), 2024)
    assert abs(v["meses_importacion"] - 1976.54e6 / (13.1e9 / 12)) < 1e-9
    assert abs(v["deuda_cp_reservas"] - 100 * 635.358e6 / 1976.54e6) < 1e-9


def test_tarjeta_de_contexto_y_textos():
    c = K.contexto(base())
    assert len(c) == 1 and c[0]["semaforo"] == "rojo" and c[0]["anio"] == 2024
    assert "no es una mejora" in c[0]["detalle"][0] and "PARCIAL" in c[0]["no_vota"]
    md, h = K.informe(base()), K.html(base(), "https://ejemplo")
    assert "| 2024 (M2 con quiebre) |" in md and "Criterio del economista" in h and "{" not in h
    assert K.contexto({}) == []
