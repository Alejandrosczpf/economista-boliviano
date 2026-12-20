# Comparación de modelos de alerta (fuera de muestra)

Generado por `engine/evaluacion.py`. Las reglas se fijaron antes de ver los resultados (ver el código).
Todas las cifras son **fuera de muestra**: cada año se predice con un modelo que no lo vio.

## A. Tensión (crisis y su año previo)

39 años con respuesta conocida; 12 positivos.

### Bloques de 5 años

| Modelo | Años | Brier (menor es mejor) | Mejora sobre el ingenuo (BSS) | AUROC [IC 95 %] | Utilidad relativa (mu=0,5) | Crisis avisadas / falsas alarmas |
|---|---|---|---|---|---|---|
| Índice actual (pesos fijos) | 39 | 0,107 | 0,60 | 0,83 [0,67; 0,98] | 0,64 | 9 de 12 / 3 |
| Señales con peso 1/(ruido/señal) | 39 | 0,113 | 0,57 | 0,85 [0,71; 1,00] | 0,64 | 9 de 12 / 3 |
| Logit de Firth (inflación, reservas, déficit) | 39 | 0,190 | 0,28 | 0,65 [0,45; 0,84] | 0,22 | 4 de 12 / 3 |
| Promedio de M0, M1 y M2 | 39 | 0,106 | 0,60 | 0,93 [0,82; 1,00] | 0,64 | 9 de 12 / 3 |
| Ingenuo (frecuencia histórica) | 39 | 0,264 | 0,00 | no aplica | 0,00 | 0 de 12 / 0 |

Índice actual, año por año: avisó 1981, 1982, 1983, 1984, 1985, 2022, 2023, 2024, 2025; no avisó 2001, 2002, 2003; falsas alarmas en 1988, 1989, 1991.

Rivales frente al índice actual (diferencia de Brier; negativo = el rival es mejor):

- Señales con peso 1/(ruido/señal): 0,006 [IC 95 %: -0,003; 0,020] → no alcanza para reemplazarlo
- Logit de Firth (inflación, reservas, déficit): 0,083 [IC 95 %: -0,065; 0,300] → no alcanza para reemplazarlo
- Promedio de M0, M1 y M2: -0,001 [IC 95 %: -0,034; 0,039] → no alcanza para reemplazarlo

**Decisión con la regla fijada de antemano: Índice actual (pesos fijos).**

### Recursiva desde 2000 (como en tiempo real)

| Modelo | Años | Brier (menor es mejor) | Mejora sobre el ingenuo (BSS) | AUROC [IC 95 %] | Utilidad relativa (mu=0,5) | Crisis avisadas / falsas alarmas |
|---|---|---|---|---|---|---|
| Índice actual (pesos fijos) | 21 | 0,129 | 0,47 | 0,85 [0,65; 1,00] | 0,57 | 4 de 7 / 0 |
| Señales con peso 1/(ruido/señal) | 21 | 0,120 | 0,51 | 0,91 [0,75; 1,00] | 0,57 | 4 de 7 / 0 |
| Logit de Firth (inflación, reservas, déficit) | 21 | 0,091 | 0,63 | 0,96 [0,85; 1,00] | 0,43 | 4 de 7 / 2 |
| Promedio de M0, M1 y M2 | 21 | 0,105 | 0,57 | 0,98 [0,90; 1,00] | 0,57 | 4 de 7 / 0 |
| Ingenuo (frecuencia histórica) | 21 | 0,243 | 0,00 | no aplica | 0,00 | 0 de 7 / 0 |

Índice actual, año por año: avisó 2022, 2023, 2024, 2025; no avisó 2001, 2002, 2003; falsas alarmas en ninguno.

Rivales frente al índice actual (diferencia de Brier; negativo = el rival es mejor):

- Señales con peso 1/(ruido/señal): -0,009 [IC 95 %: -0,048; 0,031] → no alcanza para reemplazarlo
- Logit de Firth (inflación, reservas, déficit): -0,038 [IC 95 %: -0,174; 0,090] → no alcanza para reemplazarlo
- Promedio de M0, M1 y M2: -0,023 [IC 95 %: -0,087; 0,028] → no alcanza para reemplazarlo

**Decisión con la regla fijada de antemano: Índice actual (pesos fijos).**

## B. Alerta temprana (una crisis empieza en 1-2 años)

35 años con respuesta conocida; 6 positivos.

### Bloques de 5 años

| Modelo | Años | Brier (menor es mejor) | Mejora sobre el ingenuo (BSS) | AUROC [IC 95 %] | Utilidad relativa (mu=0,5) | Crisis avisadas / falsas alarmas |
|---|---|---|---|---|---|---|
| Índice actual (pesos fijos) | 34 | 0,127 | 0,13 | 0,52 [0,24; 0,80] | 0,22 | 3 de 5 / 11 |
| Señales con peso 1/(ruido/señal) | 34 | 0,143 | 0,02 | 0,57 [0,28; 0,85] | 0,22 | 3 de 5 / 11 |
| Logit de Firth (inflación, reservas, déficit) | 34 | 0,227 | -0,55 | 0,43 [0,17; 0,70] | -0,01 | 2 de 5 / 12 |
| Promedio de M0, M1 y M2 | 34 | 0,150 | -0,02 | 0,50 [0,23; 0,78] | 0,15 | 3 de 5 / 13 |
| Ingenuo (frecuencia histórica) | 34 | 0,147 | 0,00 | no aplica | 0,00 | 0 de 5 / 0 |

Índice actual, año por año: avisó 1981, 2021, 2022; no avisó 2000, 2001; falsas alarmas en 1987, 1988, 1989, 1990, 1991, 1993, 2015, 2016, 2018, 2019, 2020.

Rivales frente al índice actual (diferencia de Brier; negativo = el rival es mejor):

- Señales con peso 1/(ruido/señal): 0,016 [IC 95 %: -0,019; 0,066] → no alcanza para reemplazarlo
- Logit de Firth (inflación, reservas, déficit): 0,100 [IC 95 %: -0,013; 0,286] → no alcanza para reemplazarlo
- Promedio de M0, M1 y M2: 0,022 [IC 95 %: -0,003; 0,060] → no alcanza para reemplazarlo

**Decisión con la regla fijada de antemano: Índice actual (pesos fijos).**

### Recursiva desde 2000 (como en tiempo real)

| Modelo | Años | Brier (menor es mejor) | Mejora sobre el ingenuo (BSS) | AUROC [IC 95 %] | Utilidad relativa (mu=0,5) | Crisis avisadas / falsas alarmas |
|---|---|---|---|---|---|---|
| Índice actual (pesos fijos) | 20 | 0,167 | 0,05 | 0,45 [0,14; 0,77] | 0,19 | 2 de 4 / 5 |
| Señales con peso 1/(ruido/señal) | 20 | 0,171 | 0,03 | 0,44 [0,12; 0,75] | -0,12 | 1 de 4 / 6 |
| Logit de Firth (inflación, reservas, déficit) | 20 | 0,258 | -0,46 | 0,58 [0,25; 0,91] | 0,12 | 2 de 4 / 6 |
| Promedio de M0, M1 y M2 | 20 | 0,189 | -0,07 | 0,41 [0,10; 0,71] | 0,12 | 2 de 4 / 6 |
| Ingenuo (frecuencia histórica) | 20 | 0,177 | 0,00 | no aplica | 0,00 | 0 de 4 / 0 |

Índice actual, año por año: avisó 2021, 2022; no avisó 2000, 2001; falsas alarmas en 2015, 2016, 2018, 2019, 2020.

Rivales frente al índice actual (diferencia de Brier; negativo = el rival es mejor):

- Señales con peso 1/(ruido/señal): 0,004 [IC 95 %: -0,021; 0,023] → no alcanza para reemplazarlo
- Logit de Firth (inflación, reservas, déficit): 0,091 [IC 95 %: -0,010; 0,217] → no alcanza para reemplazarlo
- Promedio de M0, M1 y M2: 0,022 [IC 95 %: -0,009; 0,058] → no alcanza para reemplazarlo

**Decisión con la regla fijada de antemano: Índice actual (pesos fijos).**

## Cómo leer esto

- **Brier**: error cuadrático de la probabilidad (0 = perfecto). El ingenuo siempre dice la frecuencia histórica.
- **BSS** > 0: el modelo le gana al ingenuo. **AUROC**: probabilidad de que un año de crisis reciba más riesgo que uno de calma (0,5 = azar). Su intervalo supone años independientes, así que es optimista.
- **Utilidad relativa**: 1 = perfecto, 0 = igual que no usar el indicador, negativo = peor (Alessi y Detken).
- Con tres episodios, una diferencia entre modelos casi nunca es significativa: la incertidumbre es el resultado.
- Aunque un rival ganara, el índice no cambia ahora: el peso de cada indicador según su historial (M1) se decide en la revisión de junio de 2027 (sesión 16) solo con los datos de diciembre de 2026 a junio de 2027.
