# Ficha de juicio y registro de aciertos

Generado con los datos del 2026-12-19. Reglas en `engine/juicio.py` (fijadas el 19-dic-2026).

## Tasa base de hoy (la vista de afuera)

| Pregunta | Hoy | Escenario 1 | Escenario 2 | Escenario 3 | Años | ¿Condicionada? |
|---|---|---|---|---|---|---|
| Estado del índice | vigilancia | Calma: 38 % (2) | Vigilancia: 25 % (1) | Alerta: 38 % (2) | 5 | sí |
| Inflación a 12 meses | amarillo | Verde: 31 % (4) | Amarillo: 44 % (6) | Rojo: 25 % (3) | 13 | sí |
| Reservas: cambio en un año | verde | Verde: 61 % (18) | Amarillo: 29 % (8) | Rojo: 10 % (2) | 28 | sí |
| Déficit fiscal | rojo | Verde: 14 % (1) | Amarillo: 21 % (2) | Rojo: 64 % (8) | 11 | sí |

## Prueba con la historia (1990-2025, fuera de muestra)

Brier medio (0 perfecto, 2 peor; menor es mejor).

| Pregunta | Años | Tasa base condicionada | Sin condicionar | Un tercio a cada uno | Acertó el más probable |
|---|---|---|---|---|---|
| Estado del índice | 18 | 0,641 | 0,641 | 0,667 | 10 de 18 |
| Inflación a 12 meses | 36 | 0,664 | 0,762 | 0,667 | 17 de 36 |
| Reservas: cambio en un año | 36 | 0,587 | 0,559 | 0,667 | 21 de 36 |
| Déficit fiscal | 36 | 0,568 | 0,679 | 0,667 | 21 de 36 |

## Registro público

Tasa base anotada por el robot: 4 pronósticos (0 resueltos, 4 pendientes; el primero vence el 2027-12-19).
Fichas publicadas por el usuario: 0.
