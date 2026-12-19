# Alerta temprana con 30 países

Generado a mano con `python -m engine.alerta_panel` (2026-12-19). Reglas fijadas antes de correr los modelos (ver el código). Todas las cifras son **fuera de muestra**.

Pregunta: ¿empieza una crisis cambiaria en uno o dos años? 1503 país-años de 30 países, 206 con una crisis por delante (13,7 %, la tasa base).

## Dejando un país fuera

864 país-años donde todos los modelos predicen; 99 positivos; 27 países.

| Modelo | Brier | Mejora sobre el ingenuo (BSS) [IC 95 %] | AUROC [IC 95 %] |
|---|---|---|---|
| Señales (Kaminsky, Lizondo y Reinhart) | 0,0981 | 0,04 [-0,00; 0,09] | 0,50 [0,41; 0,60] |
| Logit de Firth (5 variables) | 0,0981 | 0,04 [-0,02; 0,11] | 0,66 [0,60; 0,74] |
| Promedio de señales y logit | 0,0971 | 0,05 [0,00; 0,11] | 0,65 [0,58; 0,72] |
| Ingenuo (frecuencia del panel) | 0,1026 | — | no aplica |

## Recursiva 2000-2023 (como en tiempo real)

514 país-años donde todos los modelos predicen; 33 positivos; 27 países.

| Modelo | Brier | Mejora sobre el ingenuo (BSS) [IC 95 %] | AUROC [IC 95 %] |
|---|---|---|---|
| Señales (Kaminsky, Lizondo y Reinhart) | 0,0646 | 0,07 [-0,00; 0,18] | 0,45 [0,30; 0,64] |
| Logit de Firth (5 variables) | 0,0636 | 0,09 [0,00; 0,21] | 0,58 [0,46; 0,71] |
| Promedio de señales y logit | 0,0637 | 0,09 [0,00; 0,20] | 0,56 [0,45; 0,70] |
| Ingenuo (frecuencia del panel) | 0,0697 | — | no aplica |

## Decisión (regla fijada antes)

**Ningún modelo es útil en las dos validaciones**: no hay tarjeta de segunda opinión.

## Sensibilidad: crisis cambiaria o presión cambiaria extrema

| Modelo | BSS (dejar un país fuera) | AUROC (dejar un país fuera) | BSS (recursiva) | AUROC (recursiva) |
|---|---|---|---|---|
| Señales (Kaminsky, Lizondo y Reinhart) | 0,04 | 0,53 | 0,08 | 0,50 |
| Logit de Firth (5 variables) | 0,05 | 0,67 | 0,11 | 0,56 |
| Promedio de señales y logit | 0,05 | 0,66 | 0,10 | 0,57 |

## Tasas base: ¿con qué frecuencia vino una crisis en 1-2 años?

En todos los país-años: 13,7 % (206 de 1503).

| Condición en el año | Si se cumple | Si no se cumple |
|---|---|---|
| Reservas de menos de 3 meses de importaciones | 15,9 % [11 %; 22 %] (90 de 567) | 11,2 % [6 %; 17 %] (73 de 649) |
| Reservas que cayeron más de 20 % en el año | 29,5 % [21 %; 40 %] (52 de 176) | 11,1 % [8 %; 15 %] (143 de 1291) |
| Tipo de cambio real que se apreció más de 20 % en 3 años | 20,3 % [14 %; 26 %] (51 de 251) | 9,0 % [6 %; 13 %] (92 de 1018) |
| Inflación de 20 % o más | 30,2 % [21 %; 39 %] (58 de 192) | 8,5 % [6 %; 11 %] (96 de 1130) |
| Déficit de cuenta corriente de más de 5 % del PIB | 16,5 % [11 %; 25 %] (53 de 321) | 13,7 % [9 %; 19 %] (109 de 798) |

| Condiciones cumplidas a la vez | Frecuencia [IC 95 %] |
|---|---|
| 0 | 6,0 % [3 %; 11 %] (18 de 299) |
| 1 | 9,6 % [6 %; 15 %] (28 de 291) |
| 2 o más | 19,3 % [13 %; 27 %] (53 de 274) |

## Bolivia (modelo: Promedio de señales y logit, entrenado sin Bolivia)

Crisis cambiarias fechadas: 1953, 1958, 1972, 1982.

| Año | Probabilidad de crisis en 1-2 años | ¿Vino? |
|---|---|---|
| 1976 | 10 % | no |
| 1977 | 9 % | no |
| 1978 | 12 % | no |
| 1979 | 12 % | no |
| 1980 | 30 % | sí |
| 1981 | 17 % | sí |
| 1985 | 53 % | no |
| 1986 | 54 % | no |
| 1987 | 30 % | no |
| 1988 | 18 % | no |
| 1989 | 8 % | no |
| 1990 | 13 % | no |
| 1991 | 22 % | no |
| 1992 | 9 % | no |
| 1993 | 10 % | no |
| 1994 | 7 % | no |
| 1995 | 8 % | no |
| 1996 | 9 % | no |
| 1997 | 9 % | no |
| 1998 | 10 % | no |
| 1999 | 9 % | no |
| 2000 | 9 % | no |
| 2001 | 9 % | no |
| 2002 | 15 % | no |
| 2003 | 8 % | no |
| 2004 | 8 % | no |
| 2005 | 8 % | no |
| 2006 | 7 % | no |
| 2007 | 7 % | no |
| 2008 | 8 % | no |
| 2009 | 8 % | no |
| 2010 | 8 % | no |
| 2011 | 9 % | no |
| 2012 | 8 % | no |
| 2013 | 8 % | no |
| 2014 | 9 % | no |
| 2015 | 9 % | no |
| 2016 | 15 % | no |
| 2017 | 9 % | no |
| 2018 | 9 % | no |
| 2019 | 16 % | no |
| 2020 | 16 % | no |
| 2021 | 10 % | no |
| 2022 | 17 % | no |
| 2023 | 26 % | no |

Antes de 2026 (no entra en las métricas: 2026 es provisional):

- Con los datos de 2024: 27 % [banda del 90 %: 15 % a 38 %]; condiciones: reservas de menos de 3 meses de importaciones, reservas que cayeron más de 20 % en el año.
- Con los datos de 2025: — [banda del 90 %: — a —]; sin dato de reservas en meses de importaciones, apreciación real en 3 años.

## Cómo leer esto

- **Brier**: error cuadrático de la probabilidad (0 = perfecto). **BSS** > 0: le gana a decir siempre la tasa base.
- **AUROC**: probabilidad de que un país-año con crisis por delante reciba más riesgo que uno sin ella (0,5 = azar).
- Los intervalos sortean países enteros, porque los años de un mismo país se parecen entre sí.
- Los datos son los de hoy del Banco Mundial y del FMI, no los que se conocían en cada año.
