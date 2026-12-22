"""Orquestador: recolectar -> validar -> guardar -> calcular -> publicar -> informe de salud.

python run.py                 # todo, incluidas fuentes en internet
python run.py --sin-red       # solo entradas manuales (para probar sin internet)
python run.py --hoy 2026-11-25
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timedelta, timezone

from collectors import panel as panel_paises
from collectors.fuentes import RECOLECTORES, FallaParcial
from engine import alerta_panel, biblioteca, candidatos, cercania, compartir, comparar, crisis, criterio, episodios, evaluacion, fiscal, glosario, hechos, hilos, historia, juicio, laboratorio, largo_plazo, memoria, mundo, novedades, paginas
from engine import pulso as P
from engine import revision as revision_umbrales
from pipeline import avisos, store, validate

BOLIVIA = timezone(timedelta(hours=-4))


def hoy_bolivia() -> date:
    return datetime.now(BOLIVIA).date()


RED = ["bcb_tco", "paralelo", "ine_ipc", "bcb_rin", "banco_mundial", "fmi"]


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-red", action="store_true")
    # La fecha del día es la de BOLIVIA (UTC−4, sin horario de verano), no la del servidor: GitHub atrasa las
    # corridas programadas hasta muchas horas, y una corrida del lunes a las 20:00 de Bolivia ya es martes en UTC.
    ap.add_argument("--hoy", type=date.fromisoformat, default=hoy_bolivia())
    a = ap.parse_args(argv)

    contratos = store.cargar_contratos()
    existentes = store.leer()
    nuevas, errores = [], {}
    intentadas = ["manual"] + ([] if a.sin_red else RED)
    for nombre in intentadas:
        try:
            got = RECOLECTORES[nombre]()
            nuevas += got
            print(f"  {nombre}: {len(got)} datos")
        except FallaParcial as e:  # algunos indicadores sí llegaron: se usan, y se anota el resto
            nuevas += e.obs
            errores[nombre] = ("parcial: " + str(e))[:300]
            print(f"  {nombre}: {len(e.obs)} datos; ERROR PARCIAL {e}")
        except Exception as e:  # noqa: BLE001 - una fuente caída no detiene al sistema
            errores[nombre] = str(e)[:300]
            print(f"  {nombre}: ERROR {errores[nombre]}")

    # Si dos fuentes traen la misma serie y fecha, gana la última recolectada (las automáticas
    # van después de la manual). Sin esto, las dos se pisarían en cada corrida.
    nuevas = store.deduplicar(nuevas)

    # Validar solo lo que es nuevo o cambió
    previas = store.por_serie(existentes)
    idx = {(o.serie, o.fecha): o.valor for o in existentes}
    candidatas = [o for o in nuevas if idx.get((o.serie, o.fecha)) != o.valor]
    aceptadas, rechazadas = validate.revisar(candidatas, previas, contratos, a.hoy, store.cargar_aprobados())
    validate.guardar_cuarentena(rechazadas)
    todas, cambios = store.fusionar(existentes, aceptadas)
    store.escribir(todas)

    series = store.por_serie(todas)
    fresc = validate.frescura(series, contratos, a.hoy)
    salud = {
        "fecha": a.hoy.isoformat(),
        "datos_nuevos": cambios,
        "en_cuarentena": [{"serie": o.serie, "fecha": o.fecha, "valor": o.valor, "motivo": m} for o, m in rechazadas],
        "fuentes_con_error": errores,
        "frescura": fresc,
    }
    pul = P.construir(series, contratos, salud, a.hoy)

    # Memoria: el índice de cada día desde el inicio de la flotación
    filas = memoria.actualizar(memoria.leer(), series, contratos, a.hoy)
    memoria.escribir(filas)
    pul["indice_historia"] = memoria.para_pulso(filas)
    # el estado del día es el de la memoria: con histéresis, bajar de estado exige margen
    pul["estado_sin_histeresis"] = pul["estado"]
    pul["estado"] = filas[-1]["estado"]
    pul["semana"] = memoria.resumen_semana(filas)
    # A un paso de cambiar: distancia de cada indicador a su próximo umbral (no es una predicción)
    pul["a_un_paso"] = cercania.calcular(pul)

    # Prueba retrospectiva anual con series oficiales (reports/historia.md y el Pulso)
    anual = historia.prueba_retrospectiva(series, 1980, a.hoy.year - 1)
    with open(os.path.join(store.RAIZ, "reports", "historia.md"), "w", encoding="utf-8") as fh:
        fh.write(historia.informe(anual))
    pul["historia_anual"] = [{k: r[k] for k in ("anio", "indice", "estado", "votan", "de", "episodio", "valores", "senales", "fuentes")}
                           for r in anual]  # valores y señales: para la ficha de cada episodio (sesión 17)
    # Ficha de juicio (sesión 31): tasa base de hoy, registro mensual de la tasa base y aciertos (site/juicio.json)
    juicio.guardar(anual, a.hoy, filas=filas)
    # Candidatos a nuevos indicadores (sesión 15): evaluación con la historia y contexto que no vota
    with open(os.path.join(store.RAIZ, "reports", "candidatos.md"), "w", encoding="utf-8") as fh:
        fh.write(candidatos.informe(series))
    pul["contexto"] = candidatos.contexto(series)
    # Criterio del economista (sesión 26): ¿alcanzan las reservas? (contexto que no vota; reports/criterio.md)
    pul["contexto"] += criterio.contexto(series)
    # Deuda, dominancia fiscal y tipo de cambio fijo (sesión 26b; reports/fiscal.md)
    pul["contexto"] += fiscal.contexto(series)
    for c in pul["contexto"]:   # origen de cada cifra (sesión 32): las tarjetas de contexto son cálculos nuestros
        c["origen"] = biblioteca.origen(c.get("fuente"), calculo=True)
    with open(os.path.join(store.RAIZ, "reports", "fiscal.md"), "w", encoding="utf-8") as fh:
        fh.write(fiscal.informe(series))
    with open(os.path.join(store.RAIZ, "reports", "criterio.md"), "w", encoding="utf-8") as fh:
        fh.write(criterio.informe(series))

    # Textos para el lector, armados con los datos del día
    pul["notas_graficos"] = P.notas_graficos(series)
    pul["resumen"] = P.resumen(pul)

    # Ficha de hechos del día: las únicas cifras que un informe escrito por IA puede citar
    hechos.guardar(hechos.construir(pul, series))
    # Informe semanal: se publica el más reciente SOLO si todas sus cifras pasan el verificador
    pul["informe"] = P.informe_publicable()
    # ¿Qué tan grave es el índice de hoy? Termómetro, años parecidos y otros países (sesión 34)
    panel = panel_paises.leer()
    pul["comparar"] = comparar.calcular(pul, panel, series)
    pul["glosario"] = glosario.para_pagina()   # sesión 35: palabras en simple, para las ventanitas
    P.guardar(pul)
    # Páginas que se generan con el propio sistema: metodología y archivo
    informes = paginas.informes_verificados()
    # Series de largo plazo (desde 1900), empalmadas con las del Banco Mundial: para la línea de tiempo
    largo = largo_plazo.exportar(series)
    # Nuestras fechas de crisis y el panel de países (sesión 28; reports/crisis.md): franja de crisis en la línea
    largo_plazo.guardar(largo, crisis=crisis.bolivia(panel, series) if panel else None)
    if panel:
        with open(os.path.join(store.RAIZ, "reports", "crisis.md"), "w", encoding="utf-8") as fh:
            fh.write(crisis.informe(panel, series))
    # Catálogo de episodios: solo los que pasan la revisión (los borradores van marcados como tales)
    revision = episodios.revisar(recientes=series)
    publicados = [ep for ep in episodios.cargar() if not revision.get(ep.get("id"))]
    episodios.guardar(publicados, recientes=series, contratos=contratos)
    # Lo que arrastramos (sesión 22): hilos que cruzan la historia; solo los que pasan la revisión
    rev_hilos = hilos.revisar(recientes=series)
    hilos_sanos = [h for h in hilos.cargar() if not rev_hilos.get(h["id"])]
    hilos.guardar(hilos_sanos, publicados, recientes=series, contratos=contratos)
    # Biblioteca de fuentes (sesión 32): licencia de cada serie y documentos citados → site/fuentes.html
    biblioteca.guardar(contratos, largo, publicados, hilos_sanos)
    mundo.guardar(series, publicados)  # sesión 23: Bolivia y el mundo (site/mundo.json, reports/mundo.md)
    laboratorio.guardar(series, a.hoy)  # sesión 30: ¿le gana alguien al ingenuo? (site/laboratorio.json)
    # Novedades del día (sesión 21b): solo cambios respecto de la corrida anterior, para marcar como vistos
    novedades.guardar(novedades.actualizar(pul, publicados, novedades.leer(), a.hoy))
    # Comparación de modelos fuera de muestra (sesión 25): ¿hay uno mejor que el índice? (reports/modelos.md)
    modelos = evaluacion.evaluar_todo(series)
    with open(os.path.join(store.RAIZ, "reports", "modelos.md"), "w", encoding="utf-8") as fh:
        fh.write(evaluacion.informe(modelos))
    paginas.guardar(contratos, filas, anual, informes, candidatos.evaluar_candidatos(series), largo, modelos,
                    criterio.html(series, f"{paginas.REPO}/blob/main/reports/criterio.md")
                    + fiscal.html(series, f"{paginas.REPO}/blob/main/reports/fiscal.md")
                    + (crisis.html(panel, series, f"{paginas.REPO}/blob/main/reports/crisis.md") if panel else "")
                    # Alerta temprana con 30 países (sesión 29): se calcula a mano (python -m engine.alerta_panel)
                    + alerta_panel.html(alerta_panel.leer(), crisis.provisional_2026(series, panel) if panel else None,
                                        f"{paginas.REPO}/blob/main/reports/alerta_panel.md"))
    # Compartir: imagen de vista previa (WhatsApp, redes) y RSS de los informes
    compartir.imagen_og(pul)
    compartir.rss(informes)

    # Avisos: lo que una persona debe saber hoy (en GitHub se vuelven issues)
    estado = avisos.actualizar_estado(avisos.leer_estado(), intentadas, errores, a.hoy)
    avisos.guardar_estado(estado)
    notas = {t["id"]: t.get("nota") for t in pul["tarjetas"]}
    lista = avisos.calcular(estado, fresc, pul["no_votan"], notas, salud["en_cuarentena"])
    # sesión 16, preinscrita: la revisión de umbrales corre sola desde el 31-jul-2027 (reports/revision_umbrales.md)
    rev = revision_umbrales.guardar(series, contratos, filas, a.hoy)
    if (av := revision_umbrales.aviso(rev, a.hoy)):
        lista.append(av)
    avisos.guardar_avisos(lista, a.hoy)

    escribir_informe_salud(salud, pul, lista)
    print(f"Índice {pul['indice']} ({pul['estado']}), régimen {pul['regimen']}; "
          f"{cambios} datos nuevos, {len(rechazadas)} en cuarentena, {len(errores)} fuentes con error, "
          f"{len(lista)} avisos.")
    for av in lista:
        print(f"  aviso: {av.titulo}")
    return pul


def escribir_informe_salud(salud: dict, pul: dict, lista_avisos: list | None = None) -> None:
    viejos = [f for f in salud["frescura"] if f["estado"] != "fresco"]
    lista_avisos = lista_avisos or []
    L = [f"# Informe de salud del sistema — {salud['fecha']}", "",
         f"- Índice de riesgo: **{pul['indice']}** ({pul['estado']}), régimen {pul['regimen']}",
         f"- Datos nuevos o corregidos: {salud['datos_nuevos']}",
         f"- En cuarentena esta corrida: {len(salud['en_cuarentena'])}",
         f"- Fuentes con error: {len(salud['fuentes_con_error'])}",
         f"- Series con dato viejo o sin datos: {len(viejos)} de {len(salud['frescura'])}",
         f"- Indicadores que no votaron por falta de dato fresco: {', '.join(pul['no_votan']) or 'ninguno'}",
         f"- Avisos vigentes: {len(lista_avisos)}", ""]
    if lista_avisos:
        L += ["## Avisos", ""] + [f"- **{av.titulo}**" for av in lista_avisos] + [""]
    if salud["en_cuarentena"]:
        L += ["## Cuarentena", "", "| Serie | Fecha | Valor | Motivo |", "|---|---|---|---|"]
        L += [f"| {q['serie']} | {q['fecha']} | {q['valor']} | {q['motivo']} |" for q in salud["en_cuarentena"]]
        L.append("")
    if salud["fuentes_con_error"]:
        L += ["## Fuentes con error", ""] + [f"- **{k}**: {v}" for k, v in salud["fuentes_con_error"].items()] + [""]
    L += ["## Frescura de cada serie", "", "| Serie | Último dato | Edad (días) | Límite | Estado |",
          "|---|---|---|---|---|"]
    for f in salud["frescura"]:
        L.append(f"| {f['nombre']} | {f['ultimo'] or '—'} | {f['edad_dias'] if f['edad_dias'] is not None else '—'} "
                 f"| {f['limite_dias']} | {f['estado']} |")
    os.makedirs(os.path.join(store.RAIZ, "reports"), exist_ok=True)
    with open(os.path.join(store.RAIZ, "reports", "salud.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
