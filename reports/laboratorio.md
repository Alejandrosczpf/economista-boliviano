# Laboratorio de pronósticos frente al ingenuo

Reglas en `engine/laboratorio.py` (fijadas el 19-dic-2026). Fuera de muestra, ventana que crece.

**Nadie le gana al ingenuo: en 7 pruebas, ningún modelo pronostica mejor que "igual que hoy".**

| Objetivo | Horizonte | Pruebas | Mejor modelo | Su error / el del ingenuo | p (Diebold-Mariano) | ¿Le gana alguien? |
|---|---|---|---|---|---|---|
| Crecimiento del PIB real | 1 | 35 | Suavizado exponencial | 0,91 | 0,149 | no |
| Inflación | 1 | 35 | Suavizado exponencial | 1,00 | 0,500 | no |
| Reservas internacionales del BCB | 1 | 203 | Suavizado exponencial | 1,00 | 0,500 | no |
| Reservas internacionales del BCB | 3 | 201 | Promedio de modelos | 0,97 | 0,195 | no |
| Reservas internacionales del BCB | 12 | 192 | Suavizado exponencial | 1,00 | 0,500 | no |
| Dólar paralelo | 1 | 499 | Suavizado exponencial | 1,00 | 0,893 | no |
| Dólar paralelo | 30 | 470 | Suavizado exponencial | 1,00 | 0,842 | no |

## MASE por modelo

- Crecimiento del PIB real, 1 año (desde 1990): Ingenuo (el último valor) 1,12, Suavizado exponencial 1,02, AR(p) 1,23, VAR(1) 1,03, Promedio de modelos 1,07.
- Inflación, 1 año (desde 1990): Ingenuo (el último valor) 0,08, Suavizado exponencial 0,08, AR(p) 0,33, VAR(1) 0,36, Promedio de modelos 0,23.
- Reservas internacionales del BCB, 1 mes (desde 2009-12): Ingenuo (el último valor) 0,75, Suavizado exponencial 0,75, AR(p) 0,82, Promedio de modelos 0,76.
- Reservas internacionales del BCB, 3 meses (desde 2009-12): Ingenuo (el último valor) 1,50, Suavizado exponencial 1,50, AR(p) 1,60, Promedio de modelos 1,46.
- Reservas internacionales del BCB, 12 meses (desde 2009-12): Ingenuo (el último valor) 4,50, Suavizado exponencial 4,50, AR(p) 5,58, Promedio de modelos 4,56.
- Dólar paralelo, 1 día (desde 2025-08-06): Ingenuo (el último valor) 0,85, Suavizado exponencial 0,85, AR(p) 0,87, Promedio de modelos 0,85.
- Dólar paralelo, 30 días (desde 2025-08-06): Ingenuo (el último valor) 5,78, Suavizado exponencial 5,78, AR(p) 6,11, Promedio de modelos 5,93.

## Registro

Pronósticos anotados: 30; resueltos: 0.
