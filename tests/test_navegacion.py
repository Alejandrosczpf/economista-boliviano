"""Pruebas de la aplicación con barra lateral (sesión 17): una sola barra para todas las páginas,
y cada sección de la barra existe en el Pulso."""
import os
import re

from engine.navegacion import PRINCIPALES, SECUNDARIAS, barra
from engine.paginas import archivo, metodologia
from pipeline.store import RAIZ, cargar_contratos

PLANTILLA = open(os.path.join(RAIZ, "site", "plantilla.html"), encoding="utf-8").read()


def test_cada_seccion_de_la_barra_existe_en_el_pulso():
    for clave, _, destino, _ in PRINCIPALES:
        assert destino == f"#/{clave}"
        assert f'data-vista="{clave}"' in PLANTILLA, f"falta la sección {clave} en la plantilla"
    vistas_js = re.search(r"const VISTAS = \[([^\]]+)\]", PLANTILLA).group(1)
    for clave, *_ in PRINCIPALES:
        assert f"'{clave}'" in vistas_js, f"el enrutador no conoce {clave}"


def test_en_el_pulso_las_secciones_son_anclas_y_fuera_van_a_index():
    adentro, afuera = barra("hoy", en_index=True), barra("archivo", en_index=False)
    assert 'href="#/episodios"' in adentro and 'href="index.html#/episodios"' in afuera
    for _, _, destino in SECUNDARIAS:
        if destino.startswith("#"):   # secciones de la aplicación (Ajustes): como las principales
            assert f'href="{destino}"' in adentro and f'href="index.html{destino}"' in afuera
        else:
            assert f'href="{destino}"' in adentro and f'href="{destino}"' in afuera


def test_la_seccion_activa_se_marca():
    assert re.search(r'href="#/hoy"[^>]*aria-current="page"', barra("hoy"))
    assert re.search(r'href="archivo.html"[^>]*aria-current="page"', barra("archivo", en_index=False))
    assert barra("hoy").count('aria-current="page"') == 1


def test_metodologia_y_archivo_usan_la_misma_aplicacion():
    for html, activo in ((metodologia(cargar_contratos()), "metodologia.html"), (archivo([], []), "archivo.html")):
        assert '<div class="app">' in html and '<nav class="lateral"' in html
        assert re.search(rf'href="{activo}"[^>]*aria-current="page"', html)
        assert "/*NAV_ESTILOS*/" not in html and ".lateral{" in html
