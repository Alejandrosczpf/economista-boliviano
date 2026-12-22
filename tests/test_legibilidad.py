"""Lenguaje claro (sesión 36): medida de legibilidad en español y regla para el contenido nuevo."""
from engine import glosario, legibilidad as L
from engine.pulso import EXPLICA


def test_silabas_en_espanol():
    casos = {"economía": 5, "inflación": 3, "país": 2, "Bolivia": 3, "aéreo": 4, "poeta": 3, "oído": 3,
             "queso": 2, "guerra": 2, "ciudad": 2, "hiperinflación": 5, "estaño": 3, "y": 1, "BCB": 1}
    for palabra, n in casos.items():
        assert L.silabas(palabra) == n, (palabra, L.silabas(palabra), n)


def test_medida_y_niveles():
    facil = "El dólar subió. Los precios también. La gente compra menos."
    dificil = ("La consolidación fiscal intertemporal, condicionada por la sostenibilidad de la deuda pública "
               "consolidada y por la credibilidad institucional de la autoridad monetaria, determina la "
               "trayectoria esperada de las expectativas inflacionarias de los agentes económicos.")
    mf, md = L.medir(facil), L.medir(dificil)
    assert mf["oraciones"] == 3 and mf["palabras"] == 10
    assert mf["inflesz"] > 80 and L.nivel_inflesz(mf["inflesz"]) == "muy fácil"
    assert md["inflesz"] < 40 and L.nivel_inflesz(md["inflesz"]) == "muy difícil"
    assert L.problemas(facil) == []
    p = L.problemas(dificil, que="El informe")
    assert p and "INFLESZ" in p[0] and "palabras por oración" in p[0]
    assert L.medir("")["inflesz"] is None and L.problemas("") == []


def test_numeros_y_puntos_de_miles_no_cortan_oraciones():
    m = L.medir("La inflación llegó a 11.750 % en 1985 y a 7,8 % hoy.")
    assert m["oraciones"] == 1
    assert m["palabras"] == 11          # 11.750, 1985 y 7,8 cuentan como una palabra cada uno; "%" no cuenta


def test_textos_fijos_de_la_pagina_se_leen_facil():
    # el glosario y las explicaciones de las tarjetas son para quien lee con esfuerzo
    g = " ".join(f"{t['que']} {t['importa']} {t['bolsillo']}" for t in glosario.TERMINOS)
    assert L.medir(g)["inflesz"] >= L.MINIMO, L.linea(g)
    x = " ".join(f"{v['que']} {v['lectura']} {v['familia']}" for v in EXPLICA.values())
    assert L.medir(x)["inflesz"] >= L.MINIMO, L.linea(x)


def test_la_regla_rige_para_lo_nuevo():
    assert L.REGLA_DESDE == "2026-12-23" and L.MINIMO == 65
