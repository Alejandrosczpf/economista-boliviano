# Criterio del economista: ¿alcanzan las reservas?

Generado por `engine/criterio.py`. Reglas fijadas antes de ver los resultados (ver el código).

Fórmula: FMI 2016, métrica ARA para emergentes (https://www.imf.org/external/np/pp/eng/2016/060316.pdf). **Parcial**: falta "otros pasivos", así que la cobertura real es igual o menor que la de esta tabla.

Deuda de corto plazo por vencimiento residual (plazo corto + cuotas de largo plazo de los 12 meses siguientes); "(original)" = sin las cuotas, subestima. "M2 con quiebre": desde 2020 el M2 del Banco Mundial es 30 % menor por un cambio de cobertura, así que la cobertura sale más alta. "No comparable": inflación de más de 50 %, M2 convertido con el tipo de cambio promedio y no el de fin de año (la cobertura sale más baja).

| Año | Reservas (mill. USD) | Métrica ARA, tipo fijo (mill. USD) | Cobertura fijo | Cobertura flotante | Meses de importaciones | Deuda que vence en 12 meses / reservas | Fuente de reservas |
|---|---|---|---|---|---|---|---|
| 1980 | 553 | 328 | 168,9 % | 241,7 % | 6,6 | 78 % | Banco Mundial, reservas totales |
| 1981 | 429 | 349 | 122,9 % | 179,5 % | 3,8 | 100 % | Banco Mundial, reservas totales |
| 1982 (no comparable) | 563 | 347 | 162,3 % | 249,8 % | 4,1 | 62 % | Banco Mundial, reservas totales |
| 1983 (no comparable) | 509 | 340 | 149,8 % | 212,3 % | 4,7 | 91 % | Banco Mundial, reservas totales |
| 1984 (no comparable) | 533 | 417 | 127,8 % | 171,1 % | 4,0 | 129 % | Banco Mundial, reservas totales |
| 1985 (no comparable) | 492 | 366 | 134,5 % | 165,5 % | 4,8 | 155 % | Banco Mundial, reservas totales |
| 1986 (no comparable) | 513 | 364 | 141,1 % | 166,0 % | 6,1 | 165 % | Banco Mundial, reservas totales |
| 1987 | 530 | 450 | 117,8 % | 139,9 % | 6,1 | 193 % | Banco Mundial, reservas totales |
| 1988 | 473 | 307 | 153,9 % | 205,2 % | 5,3 | 108 % | Banco Mundial, reservas totales |
| 1989 | 563 | 315 | 178,8 % | 249,5 % | 6,2 | 81 % | Banco Mundial, reservas totales |
| 1990 | 511 | 309 | 165,4 % | 254,9 % | 5,3 | 60 % | Banco Mundial, reservas totales |
| 1991 | 422 | 335 | 126,2 % | 201,8 % | 3,5 | 66 % | Banco Mundial, reservas totales |
| 1992 | 480 | 378 | 126,7 % | 198,5 % | 3,5 | 73 % | Banco Mundial, reservas totales |
| 1993 | 572 | 445 | 128,5 % | 204,2 % | 4,2 | 67 % | Banco Mundial, reservas totales |
| 1994 | 793 | 537 | 147,9 % | 233,4 % | 5,9 | 60 % | Banco Mundial, reservas totales |
| 1995 | 1.005 | 562 | 179,1 % | 281,5 % | 6,6 | 51 % | Banco Mundial, reservas totales |
| 1996 | 1.302 | 691 | 188,3 % | 298,1 % | 7,7 | 47 % | Banco Mundial, reservas totales |
| 1997 | 1.359 | 775 | 175,4 % | 278,8 % | 7,0 | 49 % | Banco Mundial, reservas totales |
| 1998 | 1.219 | 809 | 150,6 % | 240,4 % | 5,3 | 56 % | Banco Mundial, reservas totales |
| 1999 | 1.249 | 845 | 147,7 % | 226,9 % | 6,6 | 68 % | Banco Mundial, reservas totales |
| 2000 | 1.184 | 809 | 146,3 % | 229,2 % | 6,2 | 63 % | Banco Mundial, reservas totales |
| 2001 | 1.146 | 887 | 129,1 % | 207,2 % | 6,7 | 64 % | Banco Mundial, reservas totales |
| 2002 | 897 | 800 | 112,1 % | 180,2 % | 4,9 | 73 % | BCB, reservas brutas a diciembre |
| 2003 | 1.096 | 883 | 124,2 % | 201,2 % | 6,2 | 63 % | BCB, reservas brutas a diciembre |
| 2004 | 1.272 | 872 | 145,8 % | 242,5 % | 6,6 | 46 % | BCB, reservas brutas a diciembre |
| 2005 | 1.798 | 937 | 191,9 % | 341,0 % | 7,0 | 22 % | BCB, reservas brutas a diciembre |
| 2006 | 3.193 | 1.388 | 230,0 % | 369,0 % | 10,2 | 36 % | BCB, reservas brutas a diciembre |
| 2007 | 5.319 | 1.584 | 335,7 % | 565,3 % | 14,2 | 19 % | BCB, reservas brutas a diciembre |
| 2008 | 7.722 | 1.990 | 388,0 % | 699,6 % | 14,6 | 9 % | BCB, reservas brutas a diciembre |
| 2009 | 8.580 | 2.021 | 424,7 % | 751,9 % | 18,0 | 10 % | BCB, reservas brutas a diciembre |
| 2010 | 9.730 | 2.262 | 430,2 % | 787,7 % | 17,3 | 7 % | BCB, reservas brutas a diciembre |
| 2011 | 12.019 | 2.881 | 417,2 % | 764,1 % | 15,7 | 7 % | BCB, reservas brutas a diciembre |
| 2012 | 13.927 | 3.495 | 398,5 % | 748,4 % | 16,3 | 5 % | BCB, reservas brutas a diciembre |
| 2013 | 14.430 | 4.007 | 360,1 % | 666,9 % | 15,2 | 7 % | BCB, reservas brutas a diciembre |
| 2014 | 15.123 | 4.519 | 334,6 % | 623,7 % | 13,1 | 7 % | BCB, reservas brutas a diciembre |
| 2015 | 13.056 | 4.441 | 294,0 % | 551,6 % | 12,8 | 7 % | BCB, reservas brutas a diciembre |
| 2016 | 10.081 | 4.332 | 232,7 % | 430,8 % | 11,2 | 12 % | BCB, reservas brutas a diciembre |
| 2017 | 10.261 | 4.703 | 218,2 % | 412,5 % | 10,3 | 9 % | BCB, reservas brutas a diciembre |
| 2018 | 8.946 | 5.062 | 176,7 % | 327,1 % | 8,3 | 15 % | BCB, reservas brutas a diciembre |
| 2019 | 6.468 | 5.005 | 129,2 % | 238,4 % | 6,1 | 22 % | BCB, reservas brutas a diciembre |
| 2020 (M2 con quiebre) | 5.276 | 3.690 | 143,0 % | 254,6 % | 7,2 | 29 % | BCB, reservas brutas a diciembre |
| 2021 (M2 con quiebre) | 4.753 | 4.736 | 100,4 % | 171,3 % | 4,9 | 57 % | BCB, reservas brutas a diciembre |
| 2022 (M2 con quiebre) | 3.796 | 4.840 | 78,4 % | 143,0 % | 3,0 | 41 % | BCB, reservas brutas a diciembre |
| 2023 (M2 con quiebre) | 1.808 | 4.785 | 37,8 % | 67,8 % | 1,5 | 101 % | BCB, reservas brutas a diciembre |
| 2024 (M2 con quiebre) | 1.977 | 4.849 | 40,8 % | 74,4 % | 1,7 | 79 % | BCB, reservas brutas a diciembre |
| 2025 (M2 con quiebre) | 3.713 | 5.425 | 68,4 % | 124,8 % | — | 47 % | BCB, reservas brutas a diciembre |

## Prueba con la historia (reglas de la sesión 15)

| Regla | Años de crisis con rojo | Años de calma con rojo | Ruido/señal (menos de 1 = informa) |
|---|---|---|---|
| Reservas frente a la métrica del FMI (ARA, parcial) | 2 de 12 | 0 de 27 | 0,00 |
| Reservas en meses de importaciones | 0 de 11 | 0 de 27 | — |
| Deuda externa que vence en 12 meses sobre reservas | 4 de 12 | 2 de 27 | 0,22 |

## Control cruzado de reservas: Banco Mundial frente al BCB

| Año | BCB (mill. USD) | Banco Mundial (mill. USD) | Diferencia | Causa probable |
|---|---|---|---|---|
| 2025 | 3.713 | 580 | -84,4 % | el Banco Mundial no incluye el oro (sus reservas totales son iguales a las reservas sin oro) |

Por eso, desde 2002 las reglas usan las reservas del BCB.
