"""Aplicación instalable (pedido del usuario, 22-dic-2026): archivo de instalación, íconos, modo sin internet."""
import json
import os
import struct

from engine import navegacion as N
from tests.test_repaso import PLANTILLA

SITIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")


def _png(ruta):
    with open(ruta, "rb") as f:
        cab = f.read(24)
    assert cab[:8] == b"\x89PNG\r\n\x1a\n", ruta
    return struct.unpack(">II", cab[16:24])


def test_archivo_de_instalacion():
    m = json.load(open(os.path.join(SITIO, "manifest.webmanifest"), encoding="utf-8"))
    # lo que Chrome y Edge piden para ofrecer "Instalar"
    assert m["name"] and m["short_name"] and m["display"] == "standalone"
    assert m["start_url"].startswith("./") and m["scope"] == "./"
    tam = {i["sizes"] for i in m["icons"] if i.get("purpose", "any") == "any"}
    assert {"192x192", "512x512"} <= tam
    assert any(i.get("purpose") == "maskable" for i in m["icons"])
    for i in m["icons"] + [ic for s in m.get("shortcuts", []) for ic in s.get("icons", [])]:
        w, h = _png(os.path.join(SITIO, i["src"]))
        assert f"{w}x{h}" == i["sizes"], i
    for s in m.get("shortcuts", []):
        assert s["url"].startswith("./index.html#/")


def test_icono_de_iphone():
    assert _png(os.path.join(SITIO, "iconos", "apple-touch-icon.png")) == (180, 180)


def test_modo_sin_internet():
    sw = open(os.path.join(SITIO, "sw.js"), encoding="utf-8").read()
    assert "addEventListener('fetch'" in sw and "caches.match" in sw
    # primero la red: con internet nunca se muestra un dato viejo
    assert sw.index("fetch(req)") < sw.index("caches.match(req")
    # lo que guarda al instalarse existe en el sitio (o lo genera el robot)
    basicos = sw[sw.index("const BASICOS"):sw.index("];", sw.index("const BASICOS"))]
    for nombre in [x.strip(" '\n") for x in basicos.split("[", 1)[1].split(",")]:
        if nombre and nombre != "./":
            assert os.path.exists(os.path.join(SITIO, nombre)), nombre


def test_todas_las_paginas_se_pueden_instalar():
    assert N.CABEZA_APP in PLANTILLA
    from engine import paginas
    assert N.CABEZA_APP in paginas.metodologia({}, [])
    barra = N.barra()
    assert 'id="instalar-app"' in barra and "hidden" in barra   # se muestra solo si el navegador puede instalar
    assert "serviceWorker" in N.SCRIPT_COMPACTAR and "beforeinstallprompt" in N.SCRIPT_COMPACTAR
    assert "tarjetaInstalar()" in PLANTILLA
