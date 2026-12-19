import copy

from engine import novedades as N

T = [{"id": "inflacion_12m", "titulo": "Inflación a 12 meses", "unidad": "%", "valor": 7.83, "fecha": "2026-11-30",
      "semaforo": "amarillo", "fuente": "INE"},
     {"id": "rin_var_12m", "titulo": "Reservas: cambio en un año", "unidad": "%", "valor": 46.9, "fecha": "2026-11-30",
      "semaforo": "verde", "fuente": "BCB"}]
CERCA = [{"id": "rin_var_12m", "titulo": "Reservas: cambio en un año", "unidad": "%", "valor": 46.9, "pasaria_a": "amarillo",
          "umbral": 0, "indice_si_cambia": 50.0, "estado_si_cambia": "vigilancia", "cerca": False}]
EPS = [{"id": "acre-1903", "titulo": "Bolivia perdió el Acre", "estado": "borrador"}]


def pulso(fecha="2026-12-14", estado="vigilancia", indice=43.5, tarjetas=None, cerca=None, informe=None):
    return {"generado": fecha, "estado": estado, "indice": indice, "tarjetas": copy.deepcopy(tarjetas or T),
            "a_un_paso": copy.deepcopy(cerca or CERCA), "informe": informe}


def test_primera_vez_presenta_el_catalogo_una_sola_vez():
    n = N.actualizar(pulso(), EPS, None, fichas=[])
    assert [i["id"] for i in n["items"]] == ["episodio:acre-1903"]
    assert n["foto"]["semaforos"]["inflacion_12m"] == "amarillo"


def test_sin_cambios_no_hay_novedades_y_correr_dos_veces_no_duplica():
    n1 = N.actualizar(pulso(), EPS, None, fichas=[])
    n2 = N.actualizar(pulso("2026-12-15"), EPS, n1)
    n3 = N.actualizar(pulso("2026-12-15"), EPS, n2)
    assert n2["items"] == n1["items"] == n3["items"]


def test_cambio_de_semaforo_da_una_sola_novedad_y_no_se_repite_como_dato():
    n1 = N.actualizar(pulso(), EPS, None, fichas=[])
    t = copy.deepcopy(T); t[0].update(semaforo="rojo", valor=12.4, fecha="2026-12-31")
    n2 = N.actualizar(pulso("2027-01-10", tarjetas=t), EPS, n1)
    nuevas = [i for i in n2["items"] if i["fecha"] == "2027-01-10"]
    assert [i["id"] for i in nuevas] == ["semaforo:inflacion_12m:2027-01-10"]
    assert "amarillo a rojo" in nuevas[0]["titulo"] and "12,4 %" in nuevas[0]["titulo"]


def test_datos_nuevos_se_agrupan_y_estado_va_primero():
    n1 = N.actualizar(pulso(), EPS, None, fichas=[])
    t = copy.deepcopy(T)
    for x in t:
        x["fecha"] = "2026-12-31"
    n2 = N.actualizar(pulso("2027-01-10", estado="alerta", indice=61.0, tarjetas=t), EPS, n1)
    nuevas = [i for i in n2["items"] if i["fecha"] == "2027-01-10"]
    assert [i["tipo"] for i in nuevas] == ["estado", "datos"]
    assert nuevas[1]["titulo"].startswith("2 datos nuevos (Inflación a 12 meses, reservas") and len(nuevas[1]["detalle"]) == 2


def test_series_diarias_no_inundan():
    t = [dict(T[0], id="brecha", titulo="Brecha cambiaria", fecha="2026-12-13", semaforo="verde")]
    n1 = N.actualizar(pulso("2026-12-13", tarjetas=t), [], None, fichas=[])
    t2 = [dict(t[0], fecha="2026-12-14", valor=0.3)]
    n2 = N.actualizar(pulso("2026-12-14", tarjetas=t2), [], n1)
    assert n2["items"] == []


def test_a_un_paso_solo_en_la_transicion():
    n1 = N.actualizar(pulso(), EPS, None, fichas=[])
    c = copy.deepcopy(CERCA); c[0]["cerca"] = True
    n2 = N.actualizar(pulso("2026-12-15", cerca=c), EPS, n1)
    n3 = N.actualizar(pulso("2026-12-16", cerca=c), EPS, n2)
    ids = [i["id"] for i in n3["items"]]
    assert ids.count("cerca:rin_var_12m:2026-12-15") == 1 and not any(i.endswith("2026-12-16") for i in ids)


def test_episodio_corregido_y_revisado():
    n1 = N.actualizar(pulso(), EPS, None, fichas=[])
    corregido = [dict(EPS[0], titulo="Bolivia perdió el Acre (1903)")]
    n2 = N.actualizar(pulso("2026-12-15"), corregido, n1)
    assert any(i["id"].startswith("episodio:acre-1903@") for i in n2["items"])
    revisado = [dict(corregido[0], estado="revisado")]
    n3 = N.actualizar(pulso("2026-12-16"), revisado, n2)
    assert any(i["id"] == "episodio:acre-1903:revisado" for i in n3["items"])


def test_reconstruye_con_fichas_de_hechos_y_olvida_lo_viejo():
    fichas = [{"fecha": "2026-08-01", "estado": "calma", "hechos": [{"id": "inflacion_12m", "valor": 5.0, "fecha": "2026-06-30"}]},
              {"fecha": "2026-08-02", "estado": "vigilancia", "hechos": [{"id": "inflacion_12m", "valor": 6.0, "fecha": "2026-07-31"}]},
              {"fecha": "2026-12-13", "estado": "vigilancia", "hechos": [{"id": "inflacion_12m", "valor": 7.83, "fecha": "2026-10-31"}]}]
    n = N.actualizar(pulso(), [], None, fichas=fichas)
    ids = [i["id"] for i in n["items"]]
    assert "datos:2026-12-14" in ids           # 31 oct -> 30 nov
    assert next(i for i in n["items"] if i["id"] == "datos:2026-12-14")["titulo"].startswith("Dato nuevo: Inflación")
    assert "estado:2026-08-02" not in ids      # más de 90 días: se olvida
    n = N.actualizar(pulso("2026-10-01"), [], None, fichas=fichas[:2])
    assert "estado:2026-08-02" in [i["id"] for i in n["items"]]


def test_informe_nuevo():
    n1 = N.actualizar(pulso(), [], None, fichas=[])
    n2 = N.actualizar(pulso("2026-12-21", informe={"fecha": "2026-12-21", "html": ""}), [], n1)
    assert any(i["id"] == "informe:2026-12-21" for i in n2["items"])


def test_cambio_de_color_del_contexto_es_novedad():
    ctx = [{"id": "ara", "titulo": "¿Alcanzan las reservas?", "unidad": "%", "anio": 2024, "valor": 42.5, "semaforo": "rojo",
            "fuente": "FMI"}]
    p1 = dict(pulso(), contexto=copy.deepcopy(ctx))
    n1 = N.actualizar(p1, [], None, fichas=[])
    ctx[0].update(anio=2025, valor=80.0, semaforo="amarillo")
    n2 = N.actualizar(dict(pulso("2027-01-10"), contexto=ctx), [], n1)
    ids = [i["id"] for i in n2["items"]]
    assert "semaforo:ara:2027-01-10" in ids and "datos:2027-01-10" not in ids
    it = next(i for i in n2["items"] if i["id"] == "semaforo:ara:2027-01-10")
    assert "no vota" in str(it) and "que vota en el índice" not in str(it)


def test_preguntas_de_repaso_no_marcan_el_episodio_como_corregido():
    from engine.novedades import _huella
    ep = {"id": "x", "titulo": "T", "que_paso": "Algo."}
    con = dict(ep, repaso=[{"pregunta": "¿a?", "respuesta": "b"}])
    assert _huella(ep) == _huella(con)
    assert _huella(ep) != _huella(dict(ep, que_paso="Otra cosa."))
