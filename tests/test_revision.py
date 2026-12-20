"""Sesión 16 preinscrita (engine/revision.py). Los valores de prueba son de juguete: comprueban que las reglas
fijadas el 20-dic-2026 hacen lo que dicen, no anticipan el resultado de jun-2027."""
from datetime import date

from engine import revision as R


def test_antes_del_plazo_no_revisa_ni_avisa():
    r = R.calcular({}, {}, [], date(2026, 12, 20))
    assert r == {"lista": False, "faltan_dias": 223}
    assert R.aviso(r, date(2026, 12, 20)) is None
    assert "Todavía no" in R.informe(r) and "faltan 223 días" in R.informe(r)


def test_reglas_de_cobertura_discriminacion_y_candidato():
    # poca cobertura: no se toca
    assert R.revisar_indicador("brecha", [1.0] * 70 + [None] * 30)["veredicto"] == "sin evidencia"
    # reparte colores: el umbral discrimina
    mezcla = [1.0] * 50 + [5.0] * 30 + [12.0] * 20   # brecha: amarillo 3, rojo 10
    assert R.revisar_indicador("brecha", mezcla)["veredicto"] == "discrimina"
    # siempre verde: candidato en los percentiles 80 y 90, con 10 % de días en rojo
    verde = [i / 100 for i in range(100)]
    x = R.revisar_indicador("brecha", verde)
    assert x["reparto"]["verde"] == 1.0 and x["veredicto"] == "proponer cambio"
    assert x["candidato"] == {"amarillo": round(R.percentil(verde, 80), 2), "rojo": round(R.percentil(verde, 90), 2)}
    assert 0.05 <= x["rojo_candidato"] <= 0.25
    # "menos es peor" (reservas): percentiles 20 y 10
    y = R.revisar_indicador("rin_var_12m", [10 + i / 10 for i in range(100)])
    assert y["candidato"]["rojo"] < y["candidato"]["amarillo"]
    # todo igual: no hay candidato que deje entre 5 y 25 % en rojo
    assert R.revisar_indicador("brecha", [1.0] * 100)["veredicto"] == "no discrimina, sin candidato válido"


def test_racha_de_alerta_y_sesion_15():
    filas = [{"fecha": f"2027-01-{d:02d}", "estado": "alerta" if 3 <= d <= 20 else "vigilancia"} for d in range(1, 32)]
    assert R.racha_alerta(filas) == 18
    assert R.percentil([1, 2, 3, 4], 50) == 2.5


def test_corre_con_los_datos_reales_simulando_el_plazo():
    """Simula el 31-jul-2027 con los datos de hoy (la ventana casi vacía): debe correr de punta a punta y decir
    'sin evidencia', nunca proponer cambios sin datos."""
    from engine import memoria
    from pipeline import store
    series = store.por_serie(store.leer())
    r = R.calcular(series, store.cargar_contratos(), memoria.leer(), R.LISTA_DESDE)
    assert r["lista"] and [x["indicador"] for x in r["indicadores"]] == list(R.REVISADOS)
    assert all(x["veredicto"] == "sin evidencia" for x in r["indicadores"])
    av = R.aviso(r, R.LISTA_DESDE)
    assert av.clave == "revision:2027" and "No propone cambios" in av.detalle
    assert R.aviso(r, date(2027, 9, 30)) is None   # pasados 30 días, el aviso se cierra solo
    assert "| Brecha cambiaria |" in R.informe(r)
