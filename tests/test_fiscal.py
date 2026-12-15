from engine import fiscal as Fz
from pipeline.store import Obs


def serie(nombre, pares):
    return [Obs(nombre, f"{a}-12-31", v, "prueba") for a, v in pares]


def caso(d0=50.0, i=0.05, gam=0.10, pi=0.04, pb=-3.0, y0=1000.0, p0=100.0):
    """Deuda que evoluciona EXACTAMENTE por la identidad: d1 = (1+i)/(1+γ)·d0 − pb (sin residuo)."""
    y1, p1 = y0 * (1 + gam), p0 * (1 + pi)
    d1 = (1 + i) / (1 + gam) * d0 - pb
    intereses = i * d0 * y0 / y1          # % del PIB del año: i·D₀ / Y₁
    return {"fmi_weo_deuda": serie("fmi_weo_deuda", [(2020, d0), (2021, d1)]),
            "fmi_weo_balance_primario": serie("fmi_weo_balance_primario", [(2021, pb)]),
            "fmi_weo_balance": serie("fmi_weo_balance", [(2021, pb - intereses)]),
            "fmi_weo_pib_nominal": serie("fmi_weo_pib_nominal", [(2020, y0), (2021, y1)]),
            "fmi_weo_deflactor": serie("fmi_weo_deflactor", [(2020, p0), (2021, p1)])}


def test_descomposicion_suma_el_cambio_y_sin_residuo():
    dd = Fz.dinamica_deuda(caso(), 2021)
    suma = dd["efecto_interes"] + dd["efecto_crecimiento"] + dd["efecto_inflacion"] + dd["efecto_primario"] + dd["residuo"]
    assert abs(suma - dd["cambio_deuda"]) < 1e-9
    assert abs(dd["residuo"]) < 1e-9
    assert abs(dd["tasa_efectiva"] - 5) < 1e-9 and abs(dd["crec_nominal"] - 10) < 1e-9
    assert abs(dd["inflacion_deflactor"] - 4) < 1e-9
    assert abs(dd["crec_real"] - 100 * (1.10 / 1.04 - 1)) < 1e-9


def test_con_i_igual_a_gamma_pb_estabiliza_es_cero_y_brecha_es_menos_pb():
    dd = Fz.dinamica_deuda(caso(i=0.10, gam=0.10, pb=-3.0), 2021)
    assert abs(dd["pb_estabiliza"]) < 1e-9 and abs(dd["brecha"] - 3.0) < 1e-9
    # y con esa brecha la deuda sube exactamente 3 puntos
    assert abs(dd["cambio_deuda"] - 3.0) < 1e-9


def test_brecha_es_el_cambio_de_deuda_sin_residuo():
    for args in ({}, {"pb": 2.0}, {"i": 0.02, "gam": 0.25, "pi": 0.2}):
        dd = Fz.dinamica_deuda(caso(**args), 2021)
        assert abs(dd["brecha"] - dd["cambio_deuda"]) < 1e-9


def test_credito_al_gobierno_es_flujo_no_cambio_del_cociente():
    # Crédito de 10 % del PIB que no cambia en bolivianos, con PIB nominal que se duplica: el cociente cae a 5 %,
    # pero no hubo crédito nuevo: el flujo es 0 (la medida vieja daba −5 y escondía el financiamiento).
    s = {"wb_credito_gobierno_pib": serie("wb_credito_gobierno_pib", [(1983, 10.0), (1984, 5.0)]),
         "fmi_weo_pib_nominal": serie("fmi_weo_pib_nominal", [(1983, 100.0), (1984, 200.0)])}
    assert abs(Fz.credito_gobierno(s, 1984)) < 1e-9
    s["wb_credito_gobierno_pib"] = serie("wb_credito_gobierno_pib", [(1983, 10.0), (1984, 12.0)])
    assert abs(Fz.credito_gobierno(s, 1984) - 7.0) < 1e-9        # saldo de 10 a 24: 14 nuevos sobre un PIB de 200
    assert Fz.credito_gobierno({**s, "fmi_weo_pib_nominal": []}, 1984) is None   # sin PIB nominal no se mide
    q = {"wb_credito_gobierno_pib": serie("wb_credito_gobierno_pib", [(2004, 9.2), (2005, 25.9)]),
         "fmi_weo_pib_nominal": serie("fmi_weo_pib_nominal", [(2004, 100.0), (2005, 110.0)])}
    assert Fz.credito_gobierno(q, 2005) is None                   # quiebre de la serie


def test_brecha_sin_la_inflacion_alta_es_continua_y_coherente():
    dd = Fz.dinamica_deuda(caso(d0=80.0, i=0.03, gam=0.18, pi=0.20, pb=-8.0), 2021)
    assert dd["brecha"] < 2                                       # medida: verde, porque la inflación licuó la deuda
    # se devuelve solo la licuación de la inflación que pasa de 5 %: (0,20 − 0,05)/1,18·80
    assert abs(Fz.brecha_color(dd) - (dd["brecha"] + 0.15 / 1.18 * 80)) < 1e-9
    assert Fz.senal("brecha_fiscal", Fz.brecha_color(dd)) == 1.0
    assert Fz.brecha_color(Fz.dinamica_deuda(caso(), 2021)) == Fz.dinamica_deuda(caso(), 2021)["brecha"]  # 4 %: igual
    justo = Fz.dinamica_deuda(caso(pi=0.0501), 2021)              # sin saltos: apenas pasa de 5 %, casi no cambia
    assert 0 < Fz.brecha_color(justo) - justo["brecha"] < 0.01
    c = Fz.contexto(caso(d0=80.0, i=0.03, gam=0.18, pi=0.20, pb=-8.0))
    assert c[0]["semaforo"] == "rojo" and abs(c[0]["valor"] - round(Fz.brecha_color(dd), 1)) < 1e-9   # valor = color
    assert "Medida tal cual" in c[0]["detalle"][0] and "regla original" in c[0]["no_vota"]


def test_apreciacion_solo_con_el_pasado():
    s = {"wb_tcr": serie("wb_tcr", [(a, 100.0) for a in range(2015, 2020)] + [(2020, 125.0), (2021, 90.0)])}
    assert abs(Fz.apreciacion_real(s, 2020) - 25.0) < 1e-9
    s["wb_tcr"] = serie("wb_tcr", [(a, 100.0) for a in range(2015, 2020)] + [(2020, 125.0), (2021, 999.0)])
    assert abs(Fz.apreciacion_real(s, 2020) - 25.0) < 1e-9     # cambiar el futuro no cambia el pasado
    assert Fz.apreciacion_real(s, 2016) is None                 # faltan 5 años previos
    assert Fz.senal("apreciacion_real", 25) == 1.0 and Fz.senal("credito_gobierno", 3.5) == 0.5


def test_zona_de_seguridad():
    verde = {"senal": 0.0, "valor": 0}
    assert Fz.en_zona_segura({"a": verde, "b": verde, "c": verde, "d": verde})
    assert not Fz.en_zona_segura({"a": verde, "b": verde, "c": verde})           # un dato que falta no es verde
    assert not Fz.en_zona_segura({"a": verde, "b": verde, "c": verde, "d": {"senal": 0.5, "valor": 0}})
    s = {"wb_tc_oficial": serie("wb_tc_oficial", [(1986, 1.9), (1987, 2.05), (1988, 2.35)])}
    assert Fz.devaluaciones(s, 1987, 1988) == [1988]             # 7,9 % no cuenta; 14,6 % sí


def test_salidas_con_un_caso():
    s = caso()
    c = Fz.contexto(s)
    assert [x["id"] for x in c] == ["brecha_fiscal"] and c[0]["anio"] == 2021
    md, h = Fz.informe(s), Fz.html(s, "https://ejemplo")
    assert "| 2021 |" in md and "Zona de seguridad" in md and "Criterio del economista" in h and "{" not in h
    assert Fz.contexto({}) == []
