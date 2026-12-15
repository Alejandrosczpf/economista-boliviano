# Criterio del economista: deuda, dominancia fiscal y tipo de cambio

Generado por `engine/fiscal.py`. Reglas fijadas antes de ver los resultados; las correcciones de la revisión del 15-dic-2026 están anotadas en el código y la brecha fiscal se prueba con las dos reglas.

## Dinámica de la deuda del gobierno general (FMI WEO, % del PIB)

Variante de la descomposición del FMI (2022): el término de tasa real del FMI se separa en intereses netos y licuación por inflación. Gobierno general: no incluye las empresas públicas (el FMI estimó en mayo de 2025 una deuda de 95 % del PIB para 2024 contando todo el sector público no financiero, comunicado 25/168).

| Año | Deuda | Cambio | Intereses netos | Crecimiento real | Inflación | Déficit primario | Otros (no explicado) | Saldo primario que la estabiliza | Brecha fiscal medida | Sin la inflación alta |
|---|---|---|---|---|---|---|---|---|---|---|
| 2001 | 74,4 | 7,9 | 2,3 | -1,1 | -1,1 | 3,8 | 4,0 | 0,1 | 3,9 | 3,9 |
| 2002 | 77,2 | 2,8 | 2,3 | -1,9 | -2,3 | 5,5 | -0,8 | -2,0 | 3,5 | 3,5 |
| 2003 | 85,5 | 8,3 | 2,5 | -1,4 | -4,8 | 4,5 | 7,5 | -3,7 | 0,8 | 2,1 |
| 2004 | 80,6 | -4,9 | 2,6 | -3,3 | -5,8 | 2,3 | -0,7 | -6,5 | -4,2 | -2,2 |
| 2005 | 73,2 | -7,4 | 2,7 | -3,3 | -5,0 | -0,7 | -1,1 | -5,6 | -6,3 | -4,9 |
| 2006 | 48,6 | -24,6 | 2,3 | -3,3 | -8,3 | -6,2 | -9,0 | -9,3 | -15,5 | -10,4 |
| 2007 | 35,5 | -13,1 | 2,3 | -2,3 | -3,3 | -0,9 | -8,8 | -3,4 | -4,3 | -3,1 |
| 2008 | 32,4 | -3,1 | 1,7 | -2,2 | -3,2 | -4,8 | 5,4 | -3,7 | -8,5 | -6,8 |
| 2009 | 34,1 | 1,7 | 1,4 | -0,9 | 0,3 | -4,8 | 5,7 | 0,8 | -4,0 | -4,0 |
| 2010 | 32,8 | -1,3 | 1,2 | -1,5 | -2,5 | -2,6 | 4,0 | -2,7 | -5,4 | -4,4 |
| 2011 | 30,5 | -2,3 | 1,1 | -1,7 | -4,1 | -1,8 | 4,3 | -4,8 | -6,5 | -3,8 |
| 2012 | 30,7 | 0,2 | 0,9 | -1,6 | -1,7 | -2,4 | 5,0 | -2,4 | -4,8 | -4,4 |
| 2013 | 31,0 | 0,3 | 0,8 | -2,0 | -1,8 | -1,3 | 4,7 | -3,0 | -4,4 | -3,9 |
| 2014 | 31,8 | 0,8 | 0,8 | -1,7 | -0,9 | 2,1 | 0,6 | -1,8 | 0,2 | 0,2 |
| 2015 | 34,0 | 2,2 | 0,8 | -1,5 | 0,9 | 4,9 | -3,0 | 0,3 | 5,2 | 5,2 |
| 2016 | 38,2 | 4,2 | 0,8 | -1,4 | 0,1 | 5,1 | -0,4 | -0,5 | 4,7 | 4,7 |
| 2017 | 41,9 | 3,7 | 0,9 | -1,6 | -2,3 | 5,5 | 1,1 | -2,9 | 2,6 | 3,1 |
| 2018 | 44,2 | 2,3 | 1,0 | -1,2 | -1,0 | 5,8 | -2,3 | -1,2 | 4,7 | 4,7 |
| 2019 | 48,9 | 4,7 | 1,1 | -0,7 | 0,1 | 4,9 | -0,8 | 0,6 | 5,5 | 5,5 |
| 2020 | 67,5 | 18,6 | 1,3 | 7,1 | 0,7 | 9,7 | -0,2 | 9,1 | 18,8 | 18,8 |
| 2021 | 68,7 | 1,2 | 1,1 | -6,2 | -1,7 | 6,7 | 1,2 | -6,7 | 0,0 | 0,0 |
| 2022 | 69,2 | 0,5 | 1,4 | -2,5 | -1,7 | 4,7 | -1,5 | -2,8 | 2,0 | 2,0 |
| 2023 | 78,3 | 9,1 | 2,0 | -1,7 | -0,1 | 7,5 | 1,5 | 0,1 | 7,6 | 7,6 |
| 2024 | 83,2 | 4,9 | 2,6 | 0,9 | -4,5 | 6,1 | -0,1 | -1,0 | 5,1 | 5,9 |
| 2025 | 83,3 | 0,1 | 2,5 | 1,3 | -14,0 | 8,8 | 1,4 | -10,2 | -1,3 | 9,2 |

Lectura: las columnas de intereses a "otros" suman el cambio de la deuda; un número negativo la achica. Intereses netos = pagados menos cobrados. "Crecimiento real" positivo = el PIB real cayó. "Déficit primario" negativo = superávit. "Otros" es lo que el déficit no explica: compra o venta de activos (depósitos del gobierno), tipo de cambio y alivios de deuda. La brecha medida es la suma de las cuatro primeras columnas (sin "otros"): positiva = la deuda sube. "Sin la inflación alta" le devuelve la licuación de la inflación que pasa de 5 %; es la que se pinta.

## Prueba con la historia (reglas de la sesión 15)

| Regla | Desde | Años de crisis con rojo | Años de calma con rojo | Ruido/señal (menos de 1 = informa) | Rojo en años neutros (no cuentan) |
|---|---|---|---|---|---|
| Brecha fiscal sin la ayuda de la inflación alta | 2001 | 3 de 7 | 0 de 13 | 0,00 | 2015, 2019, 2020 |
| Brecha fiscal medida (regla original) | 2001 | 2 de 7 | 0 de 13 | 0,00 | 2015, 2019, 2020 |
| Crédito interno al gobierno (BCB y bancos): flujo del año | 1981 | 6 de 12 | 1 de 26 | 0,08 | — |
| Apreciación real frente a los 5 años previos | 1985 | 1 de 8 | 0 de 27 | 0,00 | 2015, 2016 |

Años sin medir el crédito al gobierno: 2005, la encuesta monetaria amplía su cobertura (el flujo medido, 17,7 puntos, sería ocho veces el déficit total, 2,0).

## Lista de control del tipo de cambio fijo, año por año

| Año | Brecha con el dólar paralelo | Apreciación real | Dinero (M2) sobre reservas | Reservas: cambio en el año | Crédito al gobierno | ¿Zona de seguridad? |
|---|---|---|---|---|---|---|
| 1980 | — | — | verde | verde | — | — (faltan datos) |
| 1981 | — | — | verde | rojo | amarillo | — (faltan datos) |
| 1982 | — | — | verde | verde | rojo | — (faltan datos) |
| 1983 | — | — | verde | amarillo | rojo | — (faltan datos) |
| 1984 | — | — | verde | verde | rojo | — (faltan datos) |
| 1985 | rojo | rojo | verde | amarillo | verde | no |
| 1986 | — | verde | verde | verde | verde | sí |
| 1987 | — | verde | verde | verde | verde | sí |
| 1988 | — | verde | verde | amarillo | verde | no |
| 1989 | — | verde | verde | verde | verde | sí |
| 1990 | — | verde | verde | amarillo | verde | no |
| 1991 | — | verde | verde | rojo | verde | no |
| 1992 | — | verde | verde | verde | verde | sí |
| 1993 | — | verde | verde | verde | rojo | no |
| 1994 | — | verde | verde | verde | verde | sí |
| 1995 | — | verde | verde | verde | verde | sí |
| 1996 | — | verde | verde | verde | verde | sí |
| 1997 | — | verde | verde | verde | verde | sí |
| 1998 | — | verde | verde | amarillo | amarillo | no |
| 1999 | — | verde | verde | verde | verde | sí |
| 2000 | — | verde | verde | amarillo | verde | no |
| 2001 | — | verde | verde | verde | amarillo | no |
| 2002 | — | verde | amarillo | rojo | amarillo | no |
| 2003 | — | verde | verde | verde | verde | sí |
| 2004 | — | verde | verde | verde | verde | sí |
| 2005 | — | verde | verde | verde | — | — (faltan datos) |
| 2006 | — | verde | verde | verde | verde | sí |
| 2007 | — | verde | verde | verde | verde | sí |
| 2008 | — | verde | verde | verde | verde | sí |
| 2009 | — | amarillo | verde | verde | verde | no |
| 2010 | — | verde | verde | verde | verde | sí |
| 2011 | — | verde | verde | verde | verde | sí |
| 2012 | — | verde | verde | verde | verde | sí |
| 2013 | — | verde | verde | verde | verde | sí |
| 2014 | — | amarillo | verde | verde | verde | no |
| 2015 | — | rojo | verde | amarillo | amarillo | no |
| 2016 | — | rojo | verde | rojo | verde | no |
| 2017 | — | amarillo | verde | verde | verde | no |
| 2018 | — | amarillo | verde | amarillo | amarillo | no |
| 2019 | — | verde | amarillo | rojo | amarillo | no |
| 2020 | — | amarillo | verde | rojo | amarillo | no |
| 2021 | — | verde | amarillo | amarillo | amarillo | no |
| 2022 | — | verde | amarillo | rojo | amarillo | no |
| 2023 | — | verde | rojo | rojo | rojo | no |
| 2024 | rojo | verde | rojo | verde | rojo | no |
| 2025 | rojo | amarillo | rojo | verde | rojo | no |

**Zona de seguridad** (todas las señales con dato en verde, al menos 4 de 5; se puede evaluar desde 1985): 18 años (1986, 1987, 1989, 1992, 1994, 1995, 1996, 1997, 1999, 2003, 2004, 2006, 2007, 2008, 2010, 2011, 2012, 2013). Seguidos de un inicio de crisis en los dos años siguientes: ninguno. Seguidos de una devaluación de más de 10 %: 1986, 1987, 1989 (devaluaciones: 1980, 1982, 1983, 1984, 1985, 1986, 1988, 1989, 1990, 1991; las de 1986-1991 fueron minidevaluaciones graduales en el bolsín). Años en la zona que ya estaban en crisis: 2003; con inflación de más de 50 %: 1986 (276 %) (la lista mira el tipo de cambio fijo; no ve la inflación ni la deuda).
