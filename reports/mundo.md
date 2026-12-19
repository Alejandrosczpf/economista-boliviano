# Bolivia y el mundo: análisis de incidencia

**Bolivia comercia sobre todo con Brasil, Argentina y China; sus exportaciones suben y bajan con el precio de petróleo, gas natural, estaño, zinc, plomo y soya; su crecimiento va de la mano con el de Argentina y Perú.**

Reglas fijadas antes de calcular: ver el docstring de `engine/mundo.py`. Entra lo que pesa en el comercio (≥ 5 % en 2015-2024) o lo que se mueve con Bolivia (IC del 95 % sin el cero, bootstrap por bloques de 4 años, 2000 repeticiones, y el mismo signo en 1981-2002 y 2003-2024). Correlación no es causa.

## Socios

| Socio | Comercio 2015-24 (%) | Exporta / importa (%) | r con el PIB de Bolivia | IC 95 % | 1.ª / 2.ª mitad | Se mueve | r con 1 año de rezago | r sin el petróleo* | Entra |
|---|---|---|---|---|---|---|---|---|---|
| Brasil | 20,1 | 19,8 / 20,7 | 0,24 | [-0,31; 0,58] | 0,01 / 0,43 | no | -0,00 | 0,13 | **sí** |
| Argentina | 11,7 | 14,1 / 9,0 | 0,44 | [0,10; 0,67] | 0,17 / 0,60 | sí | 0,19 | 0,37 | **sí** |
| China | 9,6 | 6,9 / 12,7 | 0,17 | [-0,34; 0,52] | -0,12 / 0,53 | no | 0,05 | 0,18 | **sí** |
| Chile | 7,9 | 1,8 / 14,9 | 0,62 | [-0,01; 0,80] | 0,67 / 0,75 | no | 0,25 | 0,57 | **sí** |
| Perú | 7,5 | 6,1 / 9,2 | 0,50 | [0,03; 0,86] | 0,14 / 0,87 | sí | 0,04 | 0,44 | **sí** |
| Estados Unidos | 7,2 | 6,6 / 7,9 | 0,25 | [-0,42; 0,69] | 0,03 / 0,56 | no | -0,10 | 0,16 | **sí** |
| India | 5,8 | 9,4 / 1,3 | 0,57 | [-0,11; 0,86] | 0,00 / 0,79 | no | 0,03 | 0,53 | **sí** |
| Colombia | 3,9 | 5,6 / 1,9 | 0,66 | [0,10; 0,87] | 0,24 / 0,85 | sí | 0,08 | 0,60 | **sí** |
| Japón | 3,1 | 4,0 / 2,0 | 0,12 | [-0,44; 0,66] | -0,25 / 0,58 | no | -0,17 | 0,03 | no |
| Corea del Sur | 2,9 | 4,8 / 0,7 | -0,12 | [-0,62; 0,35] | -0,34 / 0,62 | no | -0,06 | -0,20 | no |
| Emiratos Árabes Unidos | 2,7 | 4,9 / 0,1 | 0,57 | [0,14; 0,74] | 0,66 / 0,56 | sí | 0,13 | 0,47 | **sí** |
| Alemania | 1,8 | 1,5 / 2,1 | 0,43 | [-0,03; 0,74] | 0,30 / 0,59 | no | -0,01 | 0,33 | no |

\* Agregado después de ver los resultados, solo informativo: correlación parcial descontando el cambio del precio del petróleo del mismo año. Si cae mucho, la relación es sobre todo un factor común.

Referencia, el mundo: r = 0,56 [-0,13; 0,86] con el PIB de Bolivia (1981-2024).

## Materias primas

| Materia prima | Grupo (% de lo exportado 2015-24) | r con las exportaciones de Bolivia | IC 95 % | 1.ª / 2.ª mitad | Se mueve | Pendiente | r con el PIB | Entra |
|---|---|---|---|---|---|---|---|---|
| Petróleo (promedio Brent, Dubai y WTI) | petroleo: 1,0 | 0,70 | [0,43; 0,88] | 0,22 / 0,91 | sí | 0,51 | 0,39 | **sí** |
| Gas natural (Europa) | gas: 31,1 | 0,61 | [0,41; 0,78] | 0,18 / 0,68 | sí | 0,17 | 0,38 | **sí** |
| Estaño | minerales: 24,8 | 0,63 | [0,47; 0,78] | 0,34 / 0,67 | sí | 0,46 | 0,35 | **sí** |
| Zinc | minerales: 24,8 | 0,41 | [0,14; 0,58] | 0,17 / 0,46 | sí | 0,28 | 0,17 | **sí** |
| Plata | minerales: 24,8 | 0,31 | [0,05; 0,64] | -0,09 / 0,42 | no | 0,25 | 0,06 | **sí** |
| Plomo | minerales: 24,8 | 0,35 | [0,21; 0,56] | 0,15 / 0,38 | sí | 0,27 | 0,26 | **sí** |
| Oro | oro: 16,7 | 0,19 | [-0,17; 0,61] | -0,22 / 0,25 | no | 0,26 | -0,09 | **sí** |
| Soya (grano) | oleaginosas: 13,6 | 0,50 | [0,23; 0,71] | 0,17 / 0,61 | sí | 0,57 | 0,22 | **sí** |

La pendiente dice cuántos puntos cambian las exportaciones de Bolivia (en %) por cada punto que cambia el precio (en %), en el mismo año.

**Límites:** el comercio es del Atlas (datos espejo, solo bienes); los cuatro metales comparten el grupo «minerales»; con unos 20 candidatos, alguna correlación puede pasar por azar (por eso se exige el mismo signo en las dos mitades); el gas boliviano se vende con contratos atados al petróleo, así que el precio europeo es una aproximación.
