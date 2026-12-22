"""Lectura de URLs: reintentos y corte por servidor que no responde (22-dic-2026)."""
import urllib.error

from collectors import fuentes as F


class _Resp:
    def __init__(self, cuerpo):
        self.cuerpo = cuerpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.cuerpo


def _con_red(responder):
    """Reemplaza urlopen y time.sleep; devuelve la lista de URLs pedidas."""
    pedidas, originales = [], (F.urllib.request.urlopen, F.time.sleep)

    def falso(req, timeout=None):
        pedidas.append(req.full_url)
        return responder(req.full_url)
    F.urllib.request.urlopen, F.time.sleep = falso, (lambda s: None)
    F._fallas_host.clear()
    return pedidas, originales


def _restaurar(originales):
    F.urllib.request.urlopen, F.time.sleep = originales
    F._fallas_host.clear()


def _leer(url):
    try:
        return F._get(url)
    except RuntimeError as e:
        return str(e)


def test_servidor_sin_respuesta_se_corta_tras_dos_pedidos():
    def responder(url):
        if "lento.org" in url:
            raise TimeoutError("The read operation timed out")
        return _Resp(b"ok")
    pedidas, orig = _con_red(responder)
    try:
        r = [_leer(f"https://lento.org/{i}") for i in range(5)]
        otro = _leer("https://bien.org/x")
    finally:
        _restaurar(orig)
    assert sum(u.startswith("https://lento.org") for u in pedidas) == 6     # 2 pedidos x 3 intentos; los otros 3 no salen
    assert "timed out" in r[0] and "timed out" in r[1]
    assert all("se omitió porque lento.org" in x for x in r[2:])
    assert otro == "ok"                                                     # los demás servidores siguen


def test_un_403_no_cuenta_como_servidor_caido_ni_se_reintenta():
    def responder(url):
        raise urllib.error.HTTPError(url, 403, "Forbidden", {}, None)
    pedidas, orig = _con_red(responder)
    try:
        r = [_leer(f"https://cerrado.org/{i}") for i in range(4)]
    finally:
        _restaurar(orig)
    assert len(pedidas) == 4 and all("403" in x for x in r)


def test_una_respuesta_buena_reinicia_la_cuenta():
    estado = {"n": 0}

    def responder(url):
        estado["n"] += 1
        if url.endswith("/bien"):
            return _Resp(b"ok")
        raise TimeoutError("timed out")
    pedidas, orig = _con_red(responder)
    try:
        a = _leer("https://inestable.org/1")       # 1 falla completa
        b = _leer("https://inestable.org/bien")    # responde: la cuenta vuelve a cero
        c = _leer("https://inestable.org/2")       # otra falla completa (1)
        d = _leer("https://inestable.org/3")       # 2: todavía se intenta
        e = _leer("https://inestable.org/4")       # ya se omite
    finally:
        _restaurar(orig)
    assert b == "ok" and "timed out" in d and "se omitió" in e and "timed out" in a and "timed out" in c
