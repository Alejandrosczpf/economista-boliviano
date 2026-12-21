# Nuestras fechas de crisis y el panel de países

Generado por `engine/crisis.py`. Reglas fijadas antes de calcular (ver el código); 30 países fijados antes en `data/panel/paises.json`. Datos: FMI (tipo de cambio de fin de año) y Banco Mundial (inflación, reservas sin oro).

## ¿Reproducimos a Laeven y Valencia (2018)?

Crisis cambiarias de 1970 a 2017 (a un año o menos): recuperamos 70 de sus 82 fechas (85,4 %); de nuestras 86 fechas, 70 están en su lista (81,4 %). Con la lectura literal de la ventana: recuperamos 74 de 82 (90,2 %) y 77 de 122 están en su lista (63,1 %). Decisión fijada antes (80 % o más): **la regla queda validada** y publicamos fechas desde 2018.

| País | Laeven y Valencia | Nuestras (1970-2017) | Faltan | Sobran | Nuestras desde 2018 |
|---|---|---|---|---|---|
| Bolivia | 1973, 1981 | 1972, 1982 | — | — | — |
| Argentina | 1975, 1981, 1987, 2002, 2013 | 1975, 1981, 1987, 2002, 2013 | — | — | 2018, 2023 |
| Brasil | 1976, 1982, 1987, 1992, 1999, 2015 | 1976, 1981, 1987, 1992, 1999, 2008, 2015 | — | 2008 | — |
| Chile | 1972, 1982 | 1973, 1982 | — | — | — |
| Colombia | 1985 | 1985 | — | — | — |
| Costa Rica | 1981, 1991 | 1981 | 1991 | — | — |
| República Dominicana | 1985, 1990, 2003 | 1985, 1990, 2003 | — | — | — |
| Ecuador | 1982, 1999 | 1970, 1982, 1988, 1998 | — | 1970, 1988 | — |
| El Salvador | 1986 | 1986 | — | — | — |
| Guatemala | 1986 | 1986 | — | — | — |
| Honduras | 1990 | 1990 | — | — | — |
| México | 1977, 1982, 1995 | 1976, 1982, 1994 | — | — | — |
| Nicaragua | 1979, 1985, 1990 | 1979, 1985, 1990 | — | — | — |
| Panamá | — | — | — | — | — |
| Paraguay | 1984, 1989, 2002 | 1984, 1989, 2001 | — | — | — |
| Perú | 1976, 1981, 1988 | 1976, 1981, 1987 | — | — | — |
| Uruguay | 1972, 1983, 1990, 2002 | 1972, 1982, 1987, 2002 | 1990 | 1987 | — |
| Venezuela | 1984, 1989, 1994, 2002, 2010 | 1984, 1989, 1994, 2002, 2011, 2016 | — | 2016 | — |
| Guyana | 1987 | 1984, 1989 | 1987 | 1984, 1989 | — |
| Surinam | 1990, 1995, 2001, 2016 | 1994, 1999, 2016 | 1990, 2001 | 1999 | — |
| Jamaica | 1978, 1983, 1991 | 1978, 1983, 1991 | — | — | — |
| Trinidad y Tobago | 1986 | 1985, 1993 | — | 1993 | — |
| Nigeria | 1983, 1989, 1997, 2016 | 1986, 1992, 1999, 2016 | 1983, 1989, 1997 | 1986, 1992, 1999 | 2023 |
| Angola | 1991, 1996, 2015 | 1991, 1996, 2015 | — | — | 2023 |
| Ghana | 1978, 1983, 1993, 2000, 2009, 2014 | 1978, 1983, 1992, 1999, 2014 | 2009 | — | 2022 |
| Zambia | 1983, 1989, 1996, 2009, 2015 | 1983, 1989, 1998, 2015 | 1996, 2009 | 1998 | 2020 |
| Egipto | 1979, 1990, 2016 | 1979, 1989, 2003, 2016 | — | 2003 | 2022 |
| Kazajistán | 1999, 2015 | 1999, 2015 | — | — | — |
| Mongolia | 1997 | 1993 | 1997 | 1993 | — |
| Indonesia | 1979, 1998 | 1978, 1983, 1997 | — | 1983 | — |

## Bolivia

- Crisis cambiarias (nuestra regla): 1953, 1958, 1972 y 1982.
- Inflación de 20 % o más: 1973-1974, 1980-1986 y 1991.
- Presión cambiaria extrema (reservas que caen con el tipo fijo): 1982, 1984, 1985 y 2023.
- Laeven y Valencia (citadas): bancarias 1986 y 1994; impago de deuda 1980; reestructuración 1992.
- 2026, PROVISIONAL: el tipo oficial pasó de 6,91 (2025-12-31 (FMI)) a 11,74 (2026-12-21), 69,9 % en el año: cumple la regla de crisis cambiaria si el año cierra así.

## Panel: inflación de 20 % o más y presión cambiaria extrema

| País | Episodios de inflación ≥ 20 % | Presión cambiaria extrema (inicios) |
|---|---|---|
| Bolivia | 1973-1974, 1980-1986, 1991 | 1982, 1984, 2023 |
| Argentina | 2018-2024 | 1975, 1989 |
| Brasil | 1981-1995 | 1979, 1983, 1987, 1993 |
| Chile | 1971-1980, 1983, 1985, 1990-1991 | 1971, 1973 |
| Colombia | 1963, 1973-1975, 1977, 1979-1982, 1985, 1987-1996 | 1983 |
| Costa Rica | 1974, 1981-1983, 1988, 1991-1992, 1995 | 1974, 1981 |
| República Dominicana | 1984-1985, 1988-1991, 2003-2004 | 1985, 1987, 1990, 2003 |
| Ecuador | 1974, 1983-2001 | 1982, 1986, 1999 |
| El Salvador | 1985-1987, 1990 | 1973, 1979, 1986 |
| Guatemala | 1986, 1990-1991 | 1980, 1986 |
| Honduras | 1990-1991, 1994-1997 | 1988, 1993 |
| México | 1974, 1977, 1980-1991, 1995-1997 | 1976, 1982, 1994 |
| Nicaragua | — | 1978, 1980, 1988, 1990 |
| Panamá | — | 1985, 1987 |
| Paraguay | 1974, 1979-1980, 1984-1991, 1994 | 1984, 1989 |
| Perú | 1975-1994 | 1975, 1981, 1983, 1987, 1990 |
| Uruguay | 1960-1961, 1963-1969, 1971-1981, 1983-1996 | 1982, 2002 |
| Venezuela | 2009-2025 | 1984, 1986, 1989, 2016 |
| Guyana | — | 1973, 1981, 1984, 1987, 1989 |
| Surinam | 1987, 1990-1995, 1999-2001, 2003, 2016-2017, 2020-2023 | 1983, 1991, 1994 |
| Jamaica | 1974, 1978-1980, 1984-1985, 1990-1994, 1996, 2008 | 1976, 1978, 1983, 1991 |
| Trinidad y Tobago | 1974 | 1985, 1993 |
| Nigeria | 1975-1976, 1978, 1981, 1983, 1988-1989, 1992-1996, 2023-2025 | 1981, 1986, 1992, 1999 |
| Angola | 1991-2005, 2016-2017, 2020-2022, 2024-2025 | — |
| Ghana | 1965, 1975-1984, 1986-1990, 1993-1997, 2000-2001, 2003, 2022-2024 | 1971, 1983, 1987 |
| Zambia | 1986-2003, 2021 | 1976, 1983, 1986, 1998 |
| Egipto | 1980, 1986, 1989, 2017, 2023-2024 | 1979, 1989, 2016, 2022 |
| Kazajistán | 1994-1996 | — |
| Mongolia | 1993-1994, 1996-1997, 2008 | 2013 |
| Indonesia | 1960, 1962-1968, 1973-1974, 1998-1999 | 1978, 1983, 1986, 1997 |
