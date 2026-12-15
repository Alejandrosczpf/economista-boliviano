import math

from engine import evaluacion as E


def test_resolver_e_inversa():
    A = [[4.0, 1.0], [2.0, 3.0]]
    x = E._resolver(A, [1.0, 2.0])
    assert abs(4 * x[0] + x[1] - 1) < 1e-12 and abs(2 * x[0] + 3 * x[1] - 2) < 1e-12
    inv = E._inversa(A)
    assert abs(inv[0][0] - 0.3) < 1e-12 and abs(inv[0][1] + 0.1) < 1e-12


def test_firth_no_explota_con_separacion_perfecta_y_flic_calibra():
    # separación perfecta: la máxima verosimilitud daría coeficientes infinitos; Firth los mantiene finitos
    xs = [-3, -2, -1.5, -1, -0.5, 0.5, 1, 1.5, 2, 3]
    ys = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
    b = E.logit_firth([[1.0, x] for x in xs], ys)
    assert all(math.isfinite(v) for v in b) and 0 < b[1] < 20
    # FLIC: la probabilidad promedio iguala la frecuencia observada
    p = [E._sig(b[0] + b[1] * x) for x in xs]
    assert abs(sum(p) / len(p) - 0.5) < 1e-6


def test_firth_se_parece_a_maxima_verosimilitud_con_muestra_grande():
    # datos sin separación: Firth ~ ML. Pendiente verdadera de una tabla simétrica conocida
    xs, ys = [], []
    for x, n1, n0 in ((-1, 25, 75), (1, 75, 25)):          # log(3) = 1,0986 por unidad de x... /2 por paso de 2
        xs += [x] * 100
        ys += [1] * n1 + [0] * n0
    b = E.logit_firth([[1.0, x] for x in xs], ys)
    assert abs(b[1] - math.log(3)) < 0.02 and abs(b[0]) < 1e-6


def test_auroc_y_hanley_mcneil():
    assert E.auroc([0.9, 0.8, 0.1, 0.2], [1, 1, 0, 0]) == 1.0
    assert E.auroc([0.5, 0.5], [1, 0]) == 0.5
    assert E.auroc([0.1, 0.9], [1, 0]) == 0.0
    lo, hi = E.ic_hanley_mcneil(0.8, 14, 31)
    assert 0.63 < lo < 0.67 and 0.93 < hi < 0.97      # el cálculo de la investigación: [0,65; 0,95]


def test_perdida_y_umbral():
    y = [1, 1, 0, 0]
    assert E.perdida([True, True, False, False], y, 0.5) == 0
    assert E.perdida([False, False, False, False], y, 0.5) == 0.5   # nunca avisar = min(mu, 1-mu)
    assert E.perdida([True, False, True, False], y, 0.7) == 0.7 * 0.5 + 0.3 * 0.5
    assert E.umbral_optimo([0.9, 0.7, 0.4, 0.2], y, 0.5) == 0.7


def test_objetivos_fijados():
    assert E.objetivo(1984, "A") == 1 and E.objetivo(1990, "A") == 0 and E.objetivo(2016, "A") is None
    assert E.objetivo(1980, "B") == 1 and E.objetivo(2000, "B") == 1 and E.objetivo(2021, "B") == 1
    assert E.objetivo(1984, "B") is None and E.objetivo(1986, "B") is None   # en crisis y año siguiente
    assert E.objetivo(1995, "B") == 0 and E.objetivo(2024, "B") is None


def test_bootstrap_determinista_y_signo():
    preds = [{"anio": a, "bloque": a // 5 * 5, "y": int(a % 3 == 0),
              "p": {"M0": 0.5, "M1": 0.9 if a % 3 == 0 else 0.1, "M2": 0.5, "M3": 0.5, "ingenuo": 0.33}}
             for a in range(1980, 2020)]
    a = E.bootstrap_diferencia(preds, "M1", reps=300)
    assert a == E.bootstrap_diferencia(preds, "M1", reps=300)
    assert a[0] < 0 and a[2] < 0                     # M1 claramente mejor que M0


def test_con_los_datos_del_repositorio_arma_informe_y_seccion():
    from pipeline import store
    s = store.por_serie(store.leer())
    r = E.evaluar_todo(s)
    for modo in ("A", "B"):
        for val in ("bloques", "recursiva"):
            d = r[modo][val]
            assert d["elegido"] in ("M0", "M1", "M2", "M3")
            assert d["metricas"]["ingenuo"]["auroc"] is None
            assert set(d["rivales"]) == {"M1", "M2", "M3"}
    md, h = E.informe(r), E.html(r, "https://ejemplo")
    assert "Decisión con la regla fijada de antemano" in md
    assert "¿Hay un modelo matemático mejor?" in h and "¿Anticipa una crisis" in h and "{" not in h
