# Lenguaje claro (regla de escritura para todo lo que lee el público)

Vale para el informe semanal, los episodios (el campo `en_simple`), los hilos, los textos de la página y cualquier
texto nuevo que vaya a la página o al canal.

## Para quién escribimos

En la evaluación ERCE 2023 de la UNESCO, solo el 18,5 % de los estudiantes de sexto de primaria de Bolivia llegó al
nivel mínimo en lectura y el 9 % en matemáticas ([Correo del Sur, 22-nov-2026](https://correodelsur.com/sociedad/20261122/informe-sobre-rezago-escolar-expone-crisis-de-la-educacion.html)).
Escribimos para una persona adulta que lee con esfuerzo y no maneja porcentajes. Si ella entiende, entiende todo el mundo.

## Las reglas

1. **Una idea por oración.** Quince palabras o menos. Si una oración lleva "y", "pero" o un punto y coma, probablemente
   son dos oraciones.
2. **Palabras de todos los días.** "Gastó más de lo que cobraba", no "incurrió en déficit". "Préstamos de afuera", no
   "financiamiento externo". "Bajó el valor del boliviano", no "se depreció la moneda".
3. **Cada palabra técnica, explicada la primera vez**, en pocas palabras y dentro del texto. Use las definiciones de
   `engine/glosario.py`: la página marca esas palabras y abre su explicación al pasar el ratón o al tocarlas.
4. **Cifras con comparación.** Una cifra sola no dice nada. Compare con algo que la persona conozca: "como en 2019",
   "el más alto desde 1988", "de cada 10 dólares, 2". La comparación también tiene que salir de los datos (la ficha
   de hechos, el propio episodio): **no se inventa ninguna cifra para comparar**.
5. **De usted o impersonal; sin jerga ni siglas sueltas.** La primera vez: "el Banco Central (BCB)".
6. **Sin adornos.** Nada de "en un contexto de", "cabe destacar", "en ese sentido".

## Cómo se comprueba

`python -m engine.legibilidad <archivo>` mide el texto con dos medidas clásicas para el español (INFLESZ de
Szigriszt-Pazos y Fernández-Huerta). **La regla exige INFLESZ 65 o más** ("bastante fácil", el nivel de la educación
primaria). Si no llega, el programa dice cuántas palabras tiene cada oración y cuáles son las más largas: córtelas y
cambie las palabras largas por otras comunes. Repita hasta que pase.

El revisor automático exige esta regla:
- a los **informes semanales** desde el 23-dic-2026: si el informe no llega, el verificador falla y no se publica;
- a los **episodios** (`en_simple`): el revisor de episodios lo rechaza.

## Ejemplo

- ❌ "La persistencia del déficit fiscal, financiado con emisión monetaria, presiona sobre el nivel general de precios."
  (INFLESZ 46,8: algo difícil)
- ✅ "El Estado gasta más de lo que cobra. Para cubrir la diferencia, el Banco Central imprime billetes. Con más
  billetes, los precios suben." (INFLESZ 85,4: muy fácil)
