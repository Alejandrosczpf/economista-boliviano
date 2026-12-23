# Laboratorio de pronósticos frente al ingenuo

Reglas en `engine/laboratorio.py` (fijadas el 19-dic-2026). Fuera de muestra, ventana que crece.

**El ingenuo pierde en 1 de 10 pruebas (inflación a 12 meses (mensual) a 1 mes); en las demás, nadie le gana.**

| Objetivo | Horizonte | Pruebas | Mejor modelo | Su error / el del ingenuo | p (Diebold-Mariano) | ¿Le gana alguien? |
|---|---|---|---|---|---|---|
| Crecimiento del PIB real | 1 | 35 | Suavizado exponencial | 0,91 | 0,149 | no |
| Inflación | 1 | 35 | Suavizado exponencial | 1,00 | 0,500 | no |
| Reservas internacionales del BCB | 1 | 203 | Suavizado exponencial | 1,00 | 0,500 | no |
| Reservas internacionales del BCB | 3 | 201 | Promedio de modelos | 0,97 | 0,195 | no |
| Reservas internacionales del BCB | 12 | 192 | Suavizado exponencial | 1,00 | 0,500 | no |
| Dólar paralelo | 1 | 503 | Suavizado exponencial | 1,00 | 0,893 | no |
| Dólar paralelo | 30 | 474 | Suavizado exponencial | 1,00 | 0,842 | no |
| Inflación a 12 meses (mensual) | 1 | 322 | AR(p) | 0,91 | 0,000 | sí: AR(p), Promedio de modelos |
| Inflación a 12 meses (mensual) | 3 | 320 | AR(p) | 0,97 | 0,184 | no |
| Inflación a 12 meses (mensual) | 12 | 311 | Promedio de modelos | 0,97 | 0,197 | no |

## MASE por modelo

- Crecimiento del PIB real, 1 año (desde 1990): Ingenuo (el último valor) 1,12, Suavizado exponencial 1,02, AR(p) 1,23, VAR(1) 1,03, Promedio de modelos 1,07.
- Inflación, 1 año (desde 1990): Ingenuo (el último valor) 0,08, Suavizado exponencial 0,08, AR(p) 0,33, VAR(1) 0,36, Promedio de modelos 0,23.
- Reservas internacionales del BCB, 1 mes (desde 2009-12): Ingenuo (el último valor) 0,75, Suavizado exponencial 0,75, AR(p) 0,82, Promedio de modelos 0,76.
- Reservas internacionales del BCB, 3 meses (desde 2009-12): Ingenuo (el último valor) 1,50, Suavizado exponencial 1,50, AR(p) 1,60, Promedio de modelos 1,46.
- Reservas internacionales del BCB, 12 meses (desde 2009-12): Ingenuo (el último valor) 4,50, Suavizado exponencial 4,50, AR(p) 5,58, Promedio de modelos 4,56.
- Dólar paralelo, 1 día (desde 2025-08-06): Ingenuo (el último valor) 0,84, Suavizado exponencial 0,84, AR(p) 0,87, Promedio de modelos 0,85.
- Dólar paralelo, 30 días (desde 2025-08-06): Ingenuo (el último valor) 5,74, Suavizado exponencial 5,74, AR(p) 6,07, Promedio de modelos 5,89.
- Inflación a 12 meses (mensual), 1 mes (desde 2000-01): Ingenuo (el último valor) 0,68, Suavizado exponencial 0,68, AR(p) 0,62, Promedio de modelos 0,64.
- Inflación a 12 meses (mensual), 3 meses (desde 2000-01): Ingenuo (el último valor) 1,53, Suavizado exponencial 1,53, AR(p) 1,48, Promedio de modelos 1,49.
- Inflación a 12 meses (mensual), 12 meses (desde 2000-01): Ingenuo (el último valor) 3,73, Suavizado exponencial 3,73, AR(p) 3,68, Promedio de modelos 3,61.

## Registro

Pronósticos anotados: 30; resueltos: 4.
