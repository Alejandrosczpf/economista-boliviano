# Plan de trabajo, sesión por sesión

Cada sesión tiene un objetivo, sus tareas y una condición de **"listo cuando"** que se puede comprobar.
Una sesión se da por cerrada solo si las pruebas pasan y la corrida en GitHub termina en verde.
El orden va de lo que más mejora la confiabilidad a lo que más mejora la lectura.

### Fase 1

| # | Sesión | Estado |
|---|---|---|
| 1 | Fuentes que no fallan | ✅ hecha (25-nov-2026) |
| 2 | Un robot que avisa | ✅ hecha (25-nov-2026) |
| 3 | Memoria del índice | ✅ hecha (25-nov-2026) |
| 4 | Dólar paralelo automático | ✅ hecha (25-nov-2026) |
| 5 | Más series oficiales automáticas | ✅ hecha (25-nov-2026) |
| 6 | El motor con datos reales | ✅ hecha (25-nov-2026) |
| 7 | El Pulso para el lector | ✅ hecha (25-nov-2026) |
| 8 | Carga semanal asistida por IA | ✅ hecha (25-nov-2026) |
| 9 | Informe semanal verificado | ✅ hecha (25-nov-2026) |

### Fase 2

La fase 1 dejó el sistema funcionando solo. La fase 2 cierra los huecos que quedaron a la vista y lo hace más útil para quien lo lee. El orden sigue siendo: primero lo que puede romperse o vencerse, después lo que mejora la lectura.

| # | Sesión | Por qué ahora | Estado |
|---|---|---|---|
| 10 | Riesgo país que no se vence | Es el único indicador con fecha de vencimiento cercana y sin fuente estable | ✅ hecha (25-nov-2026) |
| 11 | Vigilar a las rutinas | Una rutina que falla en silencio se confunde con "esta semana no hubo datos" | ✅ hecha (25-nov-2026) |
| 12 | Metodología y archivo públicos | Un índice público necesita explicar cómo se calcula y mostrar lo que dijo antes | ✅ hecha (25-nov-2026) |
| 13 | Compartir y accesibilidad | El Pulso se lee y se comparte desde el celular (WhatsApp); los gráficos no tienen tabla | ✅ hecha (25-nov-2026) |
| 14 | "A un paso de cambiar" | Decir qué indicadores están cerca de cambiar de color, sin predecir | ✅ hecha (25-nov-2026) |
| 15 | Nuevos indicadores con prueba histórica | Comercio exterior, depósitos y bolivianización; solo entran si pasan la prueba desde 1980 | ✅ hecha (25-nov-2026): ninguno entra; dos como contexto |
| 16 | Revisión de umbrales del régimen flotante | Programada para **junio de 2027**, al cumplirse 12 meses de flotación | **preinscrita** (20-dic-2026): reglas fijadas en `engine/revision.py`; corre sola desde el 31-jul-2027 |

---

## 10. Riesgo país que no se vence

**Por qué:** el EMBI vence el 2-dic-2026 y la rutina semanal no halló un valor posterior con fecha explícita. JP Morgan no publica el EMBI abiertamente, así que solo llega a través de la prensa, de forma irregular.

- Investigar fuentes **públicas y legítimas**:
  - comunicados periódicos del MEFP o del BCB;
  - resúmenes mensuales de la prensa ("Riesgo país en noviembre", de Bloomberg Línea);
  - el rendimiento de los bonos soberanos de Bolivia publicado por bolsas o por el emisor.
- Si no hay una fuente frecuente, **ajustar el contrato a la realidad**. Si el dato es mensual, la frescura no puede ser de 30 días. Hay que documentar la decisión y cuánto pesa un dato más viejo.
- Agregar la fuente elegida a las instrucciones de la rutina y a los dominios permitidos.

**Listo cuando:** el riesgo país tiene una fuente con frecuencia conocida y su contrato coincide con esa frecuencia, de modo que no queda "vencido" por diseño.

**Hecho:**
- **No existe una fuente pública frecuente del EMBI de Bolivia.** Se revisó:
  - JP Morgan: no lo publica abiertamente.
  - API pública del BCRP (Perú): publica el EMBI de 8 países (Argentina, Brasil, Chile, Colombia, Ecuador, México, Perú y Venezuela), **no el de Bolivia**.
  - Bonos soberanos 2028 y 2030: no tienen cotización pública con permiso de uso, solo en servicios pagos. Además, el BCB los está canjeando por deuda local.
  - MEFP: anuncia el dato cuando baja, por medio de la prensa.
- **Frecuencia real:** la prensa trae cifras **con fecha explícita** cada 2 o 3 meses (18-feb, 22-may, 13-ago y 2-nov de 2026).
- **Decisión:** frescura de **90 días** (antes 30) y frecuencia "irregular". La justificación quedó en `nota_frescura` del contrato. Con 30 días el indicador estaba vencido por diseño. Pesa 1 de 10,5, sus umbrales son anchos (400 y 800) y en una crisis la prensa lo publica más seguido.
- **Dos valores recuperados y verificados**, con fecha explícita: 605 pb el 22-may (Bloomberg Línea) y 407 pb el 13-ago (La Patria, EMBI de JP Morgan). Los demás valores que aparecieron ("este lunes", "en febrero pasado", "en el último año") no se cargaron, por no tener fecha exacta.
- La rutina de carga tiene una lista de fuentes ampliada. La Razón quedó descartada por su muro de pago.
- **Resultado:** el EMBI vota los 150 días de la reconstrucción, y desaparece el aviso de "por vencer".
- 1 prueba nueva (96 en total).

## 11. Vigilar a las rutinas

**Por qué:** si una rutina en la nube no corre (cuenta, red, GitHub), hoy nadie se entera. "No hubo *pull request*" puede significar "no había datos" o "la rutina falló".

- Una **bitácora**: cada lunes, las dos rutinas dejan su resumen como comentario en un issue fijo ("Bitácora de rutinas"), aunque no propongan nada.
- El robot de los martes revisa la bitácora. Si falta el comentario del lunes de alguna rutina, abre un aviso.
- Avisar también si un *pull request* de datos o de informe lleva más de 7 días sin revisarse.

**Listo cuando:** si se desactiva una rutina a propósito, el martes llega un aviso.

**Hecho:**
- **Bitácora:** el issue fijo #8, "Bitácora de las rutinas", con la etiqueta `bitacora`. Las dos rutinas, al terminar y **siempre**, haya o no propuesta, comentan ahí con la marca `<!-- bitacora: carga|informe AAAA-MM-DD -->` y su resumen. Para eso usan sus herramientas de GitHub en la nube (`mcp__github__add_issue_comment`). Se actualizaron sus instrucciones; la del informe antes terminaba sin hacer nada si el informe ya existía.
- **Vigilancia** (`pipeline/avisos.py`, `vigilancia`). El robot la corre en cada corrida, con la API de GitHub:
  - **rutina sin noticias:** desde el martes, si falta el comentario del lunes de alguna rutina. El lunes de referencia es el más reciente cuyas rutinas ya debían terminar (15:00 UTC), y no se exigen lunes anteriores a la creación de la bitácora.
  - **propuesta sin revisar:** un *pull request* abierto hace más de 7 días.

  Los dos avisos se cierran solos al resolverse. `python -m pipeline.avisos --solo-revisar` hace la revisión sin tocar issues.
- **Comprobado en vivo (25-nov):**
  - las dos rutinas comentaron en la bitácora;
  - la vigilancia contra GitHub real da "sin avisos" hoy, y avisa de las dos rutinas si se simula el martes 1-dic sin comentarios del lunes 30;
  - el robot corrió la vigilancia sin error.
- 7 pruebas nuevas, 102 en total con la de la sesión 10. Una es la condición de "listo": una rutina desactivada genera el aviso el martes.

## 12. Metodología y archivo públicos

**Por qué:** para que el Pulso sea creíble fuera de este repositorio, quien lo lee debe poder ver cómo se calcula y qué dijo antes.

- Página **"Cómo se calcula"**: método KLR, los 9 indicadores con sus umbrales y pesos, la regla de mayoría, la histéresis, el rezago de publicación, las fuentes con sus licencias y los límites conocidos (por ejemplo, el déficit del FMI frente al del MEFP). Se genera con los contratos y el motor, para que no envejezca.
- **Archivo de informes**: todos los informes semanales, cada uno con su sello de verificación.
- **"Qué sabía el sistema el día X"**: elegir una fecha y ver el índice y los datos de ese día (salen de `data/indice.csv` y del historial de git).

**Listo cuando:** desde el Pulso se llega a la metodología y al archivo, y una prueba confirma que la página de metodología refleja los umbrales reales del motor.

**Hecho** (`engine/paginas.py`; el robot genera las páginas en cada corrida y no se guardan en git):
- **`metodologia.html`, "Cómo se calcula"**: qué es el índice (método KLR, con su referencia), estados, histéresis, regla de mayoría y los dos regímenes. Incluye:
  - la tabla de los 9 indicadores con sus umbrales, sus pesos en cada régimen y las series que los alimentan;
  - el resumen de la prueba histórica (años en alerta);
  - las fuentes de las 22 series, con su frecuencia, frescura y rezago;
  - los controles de calidad y los límites conocidos.

  Todo sale del motor y de `config/series.json`.
- **`archivo.html`**:
  - todos los informes semanales que pasan el verificador contra la ficha de su fecha; los que no pasan figuran como "no publicado";
  - **"¿Qué decía el índice el día…?"**: se elige una fecha desde el 29-jun-2026 y se ve el índice, el estado, cuántos votaron, el origen (en vivo o reconstruido) y la señal de cada indicador. Sale de `data/indice.csv`.
- Usan los mismos estilos del Pulso, con modo oscuro, y desde la cabecera del Pulso hay enlaces a las dos.
- 5 pruebas nuevas (107 en total). Una exige que cada umbral y cada peso de la página coincidan con el motor.

## 13. Compartir y accesibilidad

- **Vista previa al compartir** (Open Graph): título, estado e índice del día al pegar el enlace en WhatsApp o redes. La imagen se genera cada día.
- **Fuente RSS** de los informes semanales, para quien quiera recibirlos.
- **Tablas de datos** para los cuatro gráficos de "Cómo se movieron", y tooltips accesibles con teclado.
- Revisar el contraste y los textos alternativos con una herramienta automática.

**Listo cuando:** al compartir el enlace se ve el estado del día, y la página pasa una revisión automática de accesibilidad sin errores graves.

**Hecho** (`engine/compartir.py`):
- **Vista previa al compartir** (Open Graph y Twitter):
  - el título y la descripción del día, por ejemplo "Pulso · Economista Boliviano: índice 48/100, vigilancia (25 nov 2026)";
  - una imagen `og.png` de 1200×630 que se genera cada día: el índice grande, el estado con su color y su nombre, y la barra con los umbrales.

  La imagen necesita Pillow, que se instala solo en GitHub Actions. Si falta, el Pulso se publica sin imagen. La URL lleva la fecha (`og.png?v=AAAA-MM-DD`) para que WhatsApp no muestre la imagen de otro día.
- **RSS** (`informes.xml`): los informes verificados (los no verificados no se publican), cada uno enlazado a su ancla en el archivo. Las tres páginas lo anuncian con `<link rel="alternate">`.
- **Gráficos accesibles**:
  - tabla "Ver los datos" debajo de los 4 gráficos de "Cómo se movieron";
  - los 6 gráficos se recorren con teclado (Tab, flechas, Mayúscula para saltos, Inicio, Fin y Esc), con `role="slider"` y una etiqueta que explica cómo usarlos.
- **Revisión de accesibilidad.** La auditoría con axe-core, una herramienta externa, quedó **bloqueada por el control de permisos**, porque ejecutaba código descargado en el navegador. Se hizo en cambio una revisión propia, sin código de terceros: idioma declarado, textos alternativos, campos con etiqueta, ids únicos, orden de títulos y contraste WCAG de cada color de texto sobre cada fondo, en modo claro y oscuro. Se encontró y corrigió lo siguiente:
  - el gris de los textos chicos daba entre 3,8 y 4,3 de contraste en modo claro; pasó a `#6c6a65`, que da 4,5 o más sobre los tres fondos;
  - los títulos del informe salían como `h4` debajo de un `h2`; ahora son `h3`.

  Queda una advertencia aceptada: el amarillo de "vigilancia" tiene poco contraste como color, pero nunca va solo, siempre lleva su ícono y su palabra.
- 4 pruebas nuevas (111 en total).

## 14. "A un paso de cambiar"

**Por qué:** saber qué indicadores están **cerca de su umbral** ayuda a anticipar movimientos del índice sin hacer predicciones.

- Calcular para cada indicador la distancia a su próximo umbral, por ejemplo "la inflación a 12 meses está a 4,9 puntos del rojo".
- Mostrar en el Pulso cuáles cambiarían de color con un movimiento chico, y cuánto cambiaría el índice si lo hicieran.
- Agregar esas distancias a la ficha de hechos, para que el informe semanal pueda citarlas verificadas.

**Listo cuando:** el Pulso muestra las distancias a los umbrales, y una prueba confirma que coinciden con los umbrales del motor.

**Hecho** (`engine/cercania.py`):
- Para cada indicador que vota se calculan el umbral siguiente hacia peor y hacia mejor, la distancia y **el índice si cambiara de color**. Este índice se recalcula con los pesos, y el estado resultante respeta la histéresis.
- **"A un paso"** = le falta menos de **un cuarto de su franja amarilla** (|rojo − amarillo|). Así se comparan indicadores con unidades distintas.
- **Hoy (25-nov):**
  - la brecha (1,44 %, verde) está a 1,56 puntos de pasar a amarillo, y el índice subiría a 54,3;
  - las reservas líquidas (21,57 %, rojo) están a 3,43 puntos del amarillo, y el índice bajaría a 43,5;
  - el riesgo país (494, amarillo) está a 94 pb del verde, y el índice bajaría a 43,5.

  Ninguno cambiaría el estado: seguiría en vigilancia.
- En el Pulso, la sección "A un paso de cambiar" trae una frase por cada indicador cercano y una tabla con las distancias de todos. Aclara que no es una predicción.
- **Ficha de hechos:** los cercanos agregan su distancia, su umbral y el índice si cambiara, así el informe semanal los puede citar verificados. Se actualizaron las instrucciones del informe.
- 6 pruebas nuevas (117 en total). Comprueban que cruzar el umbral cambia la señal en el motor y que el índice "si cambiara" coincide con `evaluar`.

## 15. Nuevos indicadores con prueba histórica

**Candidatos con fuente oficial automatizable:** exportaciones e importaciones mensuales (INE), depósitos y bolivianización (BCB/ASFI) y crédito al sector privado.

- Cada candidato entra **solo si mejora la prueba retrospectiva desde 1980**: debe anticipar mejor las crisis sin encender falsas alarmas en los años buenos.
- Si no la mejora, se muestra como contexto y no vota en el índice.

**Listo cuando:** cada candidato tiene su resultado documentado (entra o no entra, y por qué) y las pruebas históricas siguen pasando.

**Hecho** (`engine/candidatos.py` y `reports/candidatos.md`, que se regenera en cada corrida):
- **Reglas fijadas antes de ver los resultados:**
  - umbrales tomados de la literatura de alerta temprana;
  - períodos de crisis y su año previo: 1981-1985, 2001-2003 y 2022-2025; neutros: 1980, 1986, 2015-2016 y 2019-2021; el resto es calma;
  - para entrar, un candidato debe cumplir las cuatro condiciones: ruido/señal menor a 1, mejor separación entre crisis y calma, ninguna falsa alarma nueva y las pruebas históricas en verde.
- **Resultado: ninguno entra.**

  | Candidato | Ruido/señal | Al agregarlo al índice |
  |---|---|---|
  | M2/reservas | **0,0** (rojo en 2023-2025, nunca en calma) | Diluye la hiperinflación: en los 80 el cociente era bajo porque la inflación había destruido el dinero. 1981-1985 dejan de estar todos en alerta. |
  | Exportaciones | **0,41** | Diluye 1981-1985 y el aviso de 2022 (en 2022 crecieron 25,6 %). |
  | Cuenta corriente | 1,33 | Empeora la separación y rompe 3 pruebas. |
  | Crédito privado | 1,78 | Empeora la separación y rompe 3 pruebas. |

  Con el índice actual la separación es de 46,7 puntos; con cualquiera de los candidatos baja.
- **Contexto que no vota:** M2/reservas (10,04 veces en 2025, rojo) y exportaciones (+0,33 % en 2024, verde) se muestran en el Pulso porque avisan bien por sí solos. "Cómo se calcula" incluye la tabla de candidatos.
- **Depósitos y bolivianización:** no tienen serie pública desde 1980, así que no se pudieron probar.
- Series nuevas: cuenta corriente (FMI), crédito privado, M2 en bolivianos y tipo de cambio promedio (Banco Mundial).
- 5 pruebas nuevas (122 en total).

## 16. Revisión de umbrales del régimen flotante (jun-2027)

**Preinscrita el 20-dic-2026** (`engine/revision.py`, `tests/test_revision.py`). Como la decisión debe tomarse con datos
que todavía no existen, las reglas se fijaron antes de verlos y el robot hace la revisión solo:
- Ventana: 21-dic-2026 a 30-jun-2027. Corre desde el 31-jul-2027 → `reports/revision_umbrales.md` y un aviso (issue)
  durante 30 días. Antes, el informe dice cuántos días faltan.
- Revisa depreciación a 30 días, brecha y variación de reservas. Sin evidencia si votó menos del 80 % de los días.
  Si un umbral deja 95 % o más de los días en un color, propone un candidato KLR (percentiles 80/90, o 20/10 si
  "menos es peor") que deje entre 5 y 25 % de días en rojo.
- Un cambio vale solo para el régimen flotante y se aplica a mano, con la prueba histórica en verde.
- Sesión 15 (M2/reservas y exportaciones): se decide solo si hubo un episodio de tensión (30 días seguidos en alerta);
  si no, se posterga otro año.

- Con 12 meses de flotación, revisar si los umbrales de depreciación, brecha y reservas siguen siendo razonables, usando la memoria del índice (`data/indice.csv`).
- Cada cambio se documenta y debe seguir pasando las pruebas históricas.
- **Propuesta pendiente de la sesión 15:** M2/reservas y exportaciones avisan bien por sí solos, pero diluyen el índice en crisis de otro tipo. Se puede probar un **peso según su calidad** (proporcional a 1 / ruido-señal, como en Kaminsky-Lizondo-Reinhart), o que voten solo en el régimen flotante. Para no acomodar las reglas a los datos, la decisión debe tomarse con los **datos nuevos de dic-2026 a jun-2027**, que no se usaron para diseñar la propuesta.

### Auditoría del 13-dic-2026

Tres semanas de funcionamiento solo, del 25-nov al 13-dic:
- **Datos:** sanos. No hubo fuentes con error ni datos en cuarentena, y no venció ninguna serie del índice. El índice bajó de 47,8 a 43,5 y sigue en vigilancia.
- **Rutinas:** comentaron todos los lunes en la bitácora.
- **Revisión de propuestas:** los informes #9 y #10 pasaron la verificación. El aviso de "propuesta sin revisar" (#11) se abrió solo, como estaba diseñado.
- **Problema encontrado y corregido:** GitHub atrasó las corridas programadas **hasta 17 horas**. El robot fechaba en UTC, así que los datos del lunes quedaban como martes y la rutina del informe del lunes no encontraba la ficha del día. Ahora el robot fecha con la **hora de Bolivia** y hace **tres intentos diarios** (07:17, 09:17 y 11:17); la primera corrida trabaja y las demás se saltan.
- **Detalle menor:** la base monetaria vence, porque el BCB todavía no publicó el Programa Monetario de noviembre y la dirección de sus PDF cambió. No vota en el índice. *(20-dic-2026: cargado el de noviembre, −6.152 millones de Bs en el año.)*

### Fase 3: entender la economía boliviana en el tiempo y en el mundo

**Idea:** convertir el Pulso en una **aplicación de aprendizaje**:
- a la izquierda, una barra de navegación;
- a la derecha, la ventana principal;
- **línea de tiempo de Bolivia desde 1900**, en lo económico, lo político, lo social y lo externo;
- **episodios** presentados como tarjetas estilo YouTube: título y miniatura; al abrir una, el contexto y gráficos sencillos;
- **hilos** de "los problemas que arrastramos";
- **Bolivia y el mundo** (Estados Unidos, China, Brasil, Argentina, Chile, Perú y las materias primas);
- un **modo video**, para grabar explicaciones para un canal.

**Lo que se buscó antes de diseñar (13-dic-2026):**
- **No existe una plataforma interactiva de historia económica boliviana.** Hay textos y cronologías estáticas (BCB, IISEC-UCB, prensa). Es una oportunidad.
- **Ideas para rescatar:**
  - [TimelineJS](https://timeline.knightlab.com) (Knight Lab, código abierto): narrar por "diapositivas" con imagen y texto.
  - Histography: cada evento es un punto en el tiempo.
  - Our World in Data: cada gráfico con su fuente y su tabla.

  Las líneas de tiempo y los gráficos se dibujan con el SVG propio del Pulso, para mantener el estilo, el modo oscuro y la accesibilidad.
- **Datos de largo plazo:**
  - [MOxLAD](https://ideas.repec.org/a/taf/rehdxx/v33y2018i3p209-224.html), la base de historia económica de América Latina de Montevideo y Oxford: Bolivia en el siglo XX (PIB, comercio, precios, población). Hay que confirmar su acceso y su licencia.
  - [Maddison Project 2023](https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023): PIB por habitante de largo plazo, CC-BY 4.0.
  - UDAPE (Dossier de estadísticas) y la serie histórica del INE.
  - Lo que ya está en el sistema: Banco Mundial desde 1960, FMI desde 1980 y BCB.
- **Mundo:**
  - precios mensuales de materias primas del Banco Mundial (*Pink Sheet*) desde 1960: gas, petróleo, estaño, zinc, plata, oro y soya;
  - FMI WEO y Banco Mundial para Estados Unidos, China, Brasil, Argentina, Chile y Perú;
  - la tasa de la Reserva Federal (FRED).

**Aclaraciones del usuario (13-dic-2026):**
- "Estilo YouTube" se refiere a **la organización de la pantalla**: barra a la izquierda y grilla de tarjetas con miniatura en la ventana principal; un clic abre el suceso con sus gráficos. **No se generan videos** (costo altísimo).
- El "modo video" queda como una presentación **vertical 9:16** que el usuario graba con su pantalla. Es opcional y va al final.
- Se hace **todo**, Bolivia y el mundo.
- La forma de presentar se basa en **estudios**: ver [docs/diseno-presentacion.md](docs/diseno-presentacion.md). Títulos-conclusión, anotaciones, pasos al ritmo del lector, "prediga antes de ver", guiado y luego libre, y preguntas para recordar.
- Los países y factores del mundo se eligen **con datos**: participación en el comercio de Bolivia y relación estadística (correlaciones y regresiones simples, 1980-2025) con el crecimiento y las exportaciones bolivianas. Entra lo que pese, documentado.

**Principios que siguen valiendo:** cada hecho lleva su fuente; cada cifra de un episodio se verifica contra las series; pronósticos y escenarios con probabilidades **sí**, desde el 19-dic-2026 (decisión del usuario), pero siempre fuera de muestra, con su banda de incertidumbre, la tasa base al lado y un registro público de aciertos; antes de esa fecha la regla era "nada de predicciones"; la IA redacta borradores como *pull request* y una persona aprueba.

| # | Sesión | Qué deja funcionando |
|---|---|---|
| 17 ✅ | La aplicación con barra lateral (hecha el 13-dic-2026: barra izquierda estilo YouTube con modo compacto, barra inferior en el celular, direcciones `#/hoy`, `#/episodios`, `#/episodio/AAAA`; grilla de episodios con miniaturas generadas desde la prueba histórica y ficha de cada uno con título-conclusión, "En 1 minuto", gráfico ±10 años, valores con su fuente y episodios cercanos; las secciones que vienen dicen qué traerán y en qué sesión; 4 pruebas nuevas, 127 en total) | Barra de navegación (Hoy, Línea de tiempo, Episodios, Bolivia y el mundo, Cómo se calcula, Archivo); el Pulso actual pasa a ser "Hoy"; direcciones que se pueden compartir (`#/episodio/...`); en el celular, barra inferior |
| 18 ✅ | Datos de largo plazo (hecha el 14-dic-2026; ver "Sesión 18" más abajo: 20 series en `data/historico/` desde Maddison, Clio Infra y el Atlas de Harvard, cada una con ficha, licencia comprobada al descargar, empalme con el Banco Mundial y control cruzado; `site/historico.json` para la línea de tiempo) | Series históricas con fuente y contrato: PIB por habitante, inflación, exportaciones y su composición (plata → estaño → gas → minerales y soya), tipo de cambio, deuda y población |
| 19 ✅ | Catálogo de episodios (hecha el 14-dic-2026: formato y revisor automático en `engine/episodios.py`; 27 episodios 1899-2026 en `data/episodios/`, cada cifra atada a una serie o a una fuente con enlace; entran como **borrador** y una persona los marca "revisado") | Formato de cada episodio (qué pasó, causas, consecuencias, qué arrastramos, cifras clave verificadas y fuentes) y los primeros ~25 episodios de 1900 a 2026, revisados por una persona |
| 20 ✅ | La línea de tiempo (hecha el 14-dic-2026: `#/linea` y `#/linea/<era>`; serie larga a elección detrás, 4 carriles con barra llena para el tema principal y contorno para los demás, 8 eras ancladas a episodios con prueba automática, título-conclusión calculado, lista de episodios del período; en el celular se desplaza de lado) | 1900-2026 con carriles (económico, político, social, mundo), eras de fondo, series detrás y zoom por década; un clic abre el episodio |
| 21 ✅ | Episodios estilo YouTube (hecha el 14-dic-2026: miniaturas generadas, duración de lectura, filtros Sin ver / Todos / Vistos, tema, hilo, época y orden; "visto" guardado en el navegador y contador en la barra; detalle con "prediga antes de ver", gráficos anuales con escala log automática, causa → consecuencia, cifras, lo que marcaba el índice y relacionados) | Tarjetas con miniatura generada (mini gráfico, años y título), filtros por tema y década, y una vista de detalle con "en 1 minuto", un tablero de 3 o 4 gráficos alrededor del episodio, una cadena causa → efecto y episodios relacionados |
| 22 ✅ | Los problemas que arrastramos (hecha el 19-dic-2026: `engine/hilos.py`, `data/hilos/` con los 9 hilos como borrador → `site/hilos.json`; vista `#/hilos` y `#/hilos/<id>`; las etiquetas de hilo de cada episodio llevan a su hilo) | Cada hilo: título-conclusión, "En 1 minuto", sus episodios en orden (se arma sola con las etiquetas), gráficos de largo plazo, "Cómo está hoy" con los indicadores y tarjetas de contexto del Pulso y "Qué lo empeoraría y qué lo mejoraría", con cada condición enlazada a su indicador del día. Regla del revisor: los textos no llevan cifras, salvo años (las cifras salen de los gráficos y del Pulso, así nunca quedan viejas); al menos dos fuentes, series e indicadores que existan. Series nuevas del robot: empleo vulnerable de la OIT (`wb_empleo_vulnerable`, para informalidad) y Gini del Banco Mundial (`wb_gini`). Afirmaciones comprobadas contra los datos: los años de superávit (2006 y 2008-2013) caen en la bonanza; la deuda sube cada año desde 2014; el Gini tocó su máximo cerca de 2000 y bajó a la zona de 41 |
| 23 ✅ | Bolivia y el mundo (hecha el 19-dic-2026: vista `#/mundo`; datos en `data/mundo/` con `python -m collectors.mundo` (Pink Sheet CC BY 4.0, Atlas de Harvard CC0, crecimiento del Banco Mundial); cálculo y reglas prerregistradas en `engine/mundo.py`; 7 sucesos borrador en `data/mundo/sucesos/`; `site/mundo.json` y `reports/mundo.md`; pruebas en `tests/test_mundo.py`. Resultado: entran Brasil, Argentina, China, Chile, Perú, EE.UU. e India por comercio, y Colombia y Emiratos por estadística; entran las 8 materias primas) | **Análisis de incidencia**: participación de cada socio en el comercio y relación de su crecimiento y de cada materia prima con la economía boliviana desde 1980; se incluye lo que pese. Precios de materias primas desde 1960, socios elegidos con ese análisis y grandes sucesos mundiales (1929, 1973, 1982, 2008, 2014, 2020, 2022), cada uno con su **canal de transmisión** hacia Bolivia |
| 24 ✅ | Modo vertical (9:16) (hecha el 20-dic-2026) | Vista `#/vertical/episodio/<id>` o `#/vertical/hilo/<id>` (botón «Modo vertical 9:16» en cada episodio, cada hilo y en «Para video»). Escenario fijo de 540 × 960 escalado a la ventana (todo crece parejo al grabar). Las diapositivas siguen el orden de la página: portada, en 1 minuto, «prediga» antes de los gráficos, qué pasó, causas, consecuencias, hasta 4 cifras con su origen, hasta 3 preguntas para recordar (la respuesta en la diapositiva siguiente) y fuentes con el aviso de borrador; el hilo: sus episodios numerados de 4 en 4, gráficos, qué lo empeoraría y qué lo mejoraría. Textos cortados por frase (nunca en «5.200»), sin perder ni repetir nada. Teclas: → espacio j siguiente, ← k anterior, Inicio/Fin, F pantalla completa, H oculta la ayuda y el contador (modo limpio para grabar), Esc sale; tocar el tercio izquierdo vuelve. El número de diapositiva queda en la dirección (al recargar se vuelve a la misma). Lógica pura entre `<vertical-logica>`, probada con node en `tests/test_vertical.py` con todos los episodios e hilos reales. No se generan videos |
| 21b ✅ | Novedades del día (hecha el 14-dic-2026) | En "Hoy": solo **cambios** desde la corrida anterior (estado, semáforo, "a un paso", informe, datos mensuales o anuales nuevos, episodios nuevos o corregidos); máx. 5 arriba, ✓ Visto con deshacer, "Está al día", historial, contador, "Copiar explicación" con la fuente, exportar e importar el avance. `engine/novedades.py` → `site/novedades.json` |
| 25 ✅ | ¿Hay un modelo mejor? (hecha el 14-dic-2026) | `engine/evaluacion.py`: el índice contra señales ponderadas, logit de Firth y su promedio, fuera de muestra, con reglas fijadas antes. Ver "Sesión 25" más abajo |
| 26 ✅ | Criterio del economista: ¿alcanzan las reservas? (hecha el 14-dic-2026: `engine/criterio.py`, métrica ARA del FMI parcial con pesos de tipo fijo y flotante, meses de importaciones y Greenspan-Guidotti, prueba con la historia, control cruzado BCB/Banco Mundial; tarjeta de contexto en Hoy, sección en "Cómo se calcula", `reports/criterio.md`; resultado 2024: 42,5 %, rojo) | Reglas de análisis que usa un economista además de las señales (sostenibilidad de la deuda r-g, suficiencia de reservas, etc.), cada una con fuente y prueba con la historia. Sale de la investigación del 14-dic-2026 |
| 26b ✅ | Deuda y dominancia fiscal (hecha el 15-dic-2026: `engine/fiscal.py`, `reports/fiscal.md`, sección "#deuda" en "Cómo se calcula" y dos tarjetas de contexto en Hoy; dos rondas de revisión escéptica contra las fuentes, con las correcciones anotadas en el código) | Resultados con datos reales: deuda del gobierno general de 30 % (2011) a 83 % del PIB (2025); brecha fiscal 2025 medida −1,3 (verde) pero solo porque la inflación de 19,9 % licuó 14 puntos: sin la inflación que pasa de 5 % es 9,2 (rojo); prueba: 3 de 7 crisis en rojo y 0 de 13 calmas (2 de 7 con la regla original). Crédito interno al gobierno medido como FLUJO (no cambio del cociente, que escondía 1983-84): 7,5 puntos del PIB en 2025 (66 % del déficit), rojo en 6 de 12 crisis y 1 de 26 calmas; 2005 no se mide (cambio de cobertura). Zona de seguridad desde 1985 (exige 4 de 5 señales): 18 años, ninguno seguido de un inicio de crisis; 1986, 1987 y 1989 seguidos de minidevaluaciones del bolsín; 2003 y 1986 en la zona en plena crisis o con hiperinflación. También corrige la sesión 26: deuda de corto plazo por vencimiento residual (cuotas IDS), exportaciones de balanza de pagos, M2 "no comparable" con inflación de más de 50 %; la tarjeta ARA pasa a 2025: 68,4 % (techo, amarillo), con 505 millones en divisas (el resto es oro); Greenspan-Guidotti 2023: 101 % (rojo). Pendiente: señoreaje (Δbase/PIB) necesita la base monetaria del BCB; M2/reservas de `candidatos.py` también convierte con el tipo promedio |
| 28 ✅ | Nuestras fechas de crisis y un panel de países (hecha el 19-dic-2026: `collectors/panel.py` a mano → `data/panel/`, 30 países fijados antes en `paises.json`; `engine/crisis.py` → `reports/crisis.md`, sección "#crisis" en metodología y cuatro filas de crisis en la línea de tiempo) | Regla cambiaria de Laeven y Valencia (30 % y 10 puntos más, tipo de fin de año del FMI) verificada en sus PDF de 2012 y 2018; recupera 85 % de sus 82 fechas de 1970-2017 en el panel y 81 % de las nuestras están en su lista (pasa el 80 % fijado antes). La lectura de la ventana de 5 años se eligió después de comparar (la literal: 90 % y 63 %) y queda anotada. Bolivia: crisis cambiarias 1953, 1958, 1972 y 1982 (Laeven y Valencia: 1973 y 1981); inflación ≥ 20 % en 1973-74, 1980-86 y 1991; presión cambiaria extrema 1982, 1984-85 y 2023; 2026 provisional: el dólar oficial subió 70 %, cumple la regla. Fechas nuevas desde 2018: Argentina 2018 y 2023, Nigeria 2023, Angola 2023, Ghana 2022, Zambia 2020, Egipto 2022. No cambia el índice (sesión 16). Pendiente: Reinhart y Rogoff solo con permiso; Venezuela sin tipo de cambio del FMI después de 2017; el panel se actualiza a mano (`python -m collectors.panel`; la API del Banco Mundial puede tardar minutos) |
| 29 ✅ | Comparación de modelos en panel (hecha el 19-dic-2026: `engine/alerta_panel.py`, que se corre a mano → `data/panel/alerta.json` y `reports/alerta_panel.md`; sección "#alerta" en "Cómo se calcula" con dos gráficos; el panel suma importaciones, cuenta corriente e inflación de EE. UU.) | Pregunta: ¿empieza una crisis cambiaria en 1-2 años? 1503 país-años, 206 positivos (13,7 %). Señales KLR, logit de Firth con 5 variables (reservas en meses de importaciones, su cambio, apreciación real en 3 años, inflación, cuenta corriente) y su promedio, contra la tasa base; reglas fijadas antes. **Ninguno pasa** (pedía BSS > 0 y AUROC > 0,5 con IC del 95 % por países, en las dos validaciones): el logit da AUROC 0,66 [0,60; 0,74] dejando un país fuera, pero su BSS [-0,02; 0,11] incluye 0 y en tiempo real (2000-2023) baja a 0,58; por eso no hay tarjeta de "segunda opinión". Tasas base: inflación ≥ 20 % → 30 % (sin ella, 8,5 %); reservas que caen más de 20 % → 30 % (11 %); 2 o más condiciones → 19 % (ninguna, 6 %). Bolivia (modelo que no la vio): 1980 → 30 %; 2024 → 27 % [banda del 90 %: 15-38 %], y la crisis llegó en 2026 (provisional); 2025 no se calcula: faltan las importaciones de Bolivia y la inflación de EE. UU. de 2025 en el Banco Mundial. Pendiente: volver a correrlo cuando el Banco Mundial publique 2025 |
| 27 ✅ | Repasar (hecha el 19-dic-2026: sección `#/repaso` en la barra, con contador y aviso en Hoy; 2 o 3 preguntas en cada uno de los 27 episodios, en el campo `repaso`, como borrador; tarjeta "Preguntas para recordar" en cada episodio; el avance entra en "Exportar mi avance") | Las preguntas de cada episodio visto vuelven al día siguiente, a los 7 y a los 30 días; si no la recordó, vuelve a empezar (Cepeda et al. 2006). Se usó una escalera fija y no SM-2: con tres repasos, su factor de facilidad no tiene margen para ajustarse. Rondas de 10, teclado (Espacio, 1, 2), guardado en el navegador (`eb.v1.repaso`). El revisor de episodios exige 2 o 3 preguntas y rechaza una respuesta con un número que no esté en el propio episodio (no entran datos nuevos). Agregar preguntas no marca el episodio como "corregido" en Novedades. La lógica del calendario se prueba con node (`tests/test_repaso.py`, también revisa que el script de la aplicación compile) |
| 30 ✅ | Laboratorio de pronósticos frente al ingenuo (hecha el 19-dic-2026: vista `#/laboratorio` con el marcador y, a pedido, `#/laboratorio/modelos`; `engine/laboratorio.py` → `site/laboratorio.json` y `reports/laboratorio.md`; registro mensual en `data/laboratorio/registro.csv`; pruebas en `tests/test_laboratorio.py`. Resultado: en 7 pruebas (PIB e inflación a 1 año; reservas a 1, 3 y 12 meses; paralelo a 1 y 30 días) nadie le gana al ingenuo; la maquinaria sí detecta a un ganador real en datos sintéticos (19 de 20) y da falso ganador en 1 de 20 caminatas aleatorias) | Autorizada por el usuario el 19-dic-2026: ingenuo, suavizado exponencial, AR(p), VAR(1) y promedio, con MASE fuera de muestra; por defecto solo el marcador "¿le gana alguien al ingenuo?" |
| 31 ✅ | Ficha de juicio y registro de aciertos (hecha el 19-dic-2026: vista `#/juicio` en la barra; `engine/juicio.py` → `site/juicio.json` y `reports/juicio.md`; el robot anota cada mes la tasa base en `data/juicios/registro.csv` y puntúa las fichas que el usuario publique en `data/juicios/fichas/`; lógica de la página entre `<juicio-logica>`, probada con node contra la de Python en `tests/test_juicio.py`. Cuatro preguntas fijas a 12 meses (estado del índice; color de inflación, reservas y déficit) que se resuelven solas con `data/indice.csv`. Prueba con la historia 1990-2025: la tasa base apenas mejora el reparto por tercios (Brier 0,57-0,66 frente a 0,667)) | Autorizada por el usuario el 19-dic-2026: tasa base, lista de control, tres escenarios con probabilidades que pone el usuario, pre-mortem y Brier a los 12 meses |
| 32 ✅ | Origen de cada cifra y Biblioteca de fuentes (hecha el 19-dic-2026: `engine/biblioteca.py` → `site/fuentes.html`, en la barra como "Biblioteca de fuentes"; `collectors/licencias.py`, a mano → `data/licencias_bm.json`) | Etiqueta de origen en cada cifra (tarjetas de Hoy y de contexto, cifras de los episodios, gráficos de episodios e hilos, línea de tiempo): **BCB ✓ / INE ✓ / MEFP ✓** (oficial), **FMI / Banco Mundial** (organismo), **P2P** (paralelo.bo), **prensa**, **proyección / estimado** (proyecciones del PIB y empleo vulnerable modelado por la OIT), **cálculo propio** (tarjetas de contexto), **Maddison / Clio Infra / Atlas** (reconstrucción histórica) y **documento**; reglas fijadas en el código, cada etiqueta lleva a su explicación. Biblioteca: licencias leídas el 19-dic-2026 en cada institución (Banco Mundial CC BY 4.0; FMI: reutilización con cita, uso comercial y descarga masiva automatizada solo con permiso; BCB "Derechos Reservados", INE Ley 1405 art. 23.I, sin licencia abierta), la licencia de **cada indicador del Banco Mundial leída en su ficha** (18 de 18 con CC BY 4.0; la de IDS sale de la ficha WDI del mismo código), las 39 series del robot, las 20 de largo plazo, el panel y los 114 documentos que citan episodios e hilos. Aviso al estilo de la ESRB en Hoy (bajo el índice), en "Cómo se calcula" y en la Biblioteca: "señal estadística con prueba retrospectiva: no es un pronóstico". Nombre completo de la app en títulos, RSS e imagen de vista previa ("Economista Boliviano", ya no "Pulso · ..."), para no confundirse con el Pulso de INESAD. Pruebas: toda cifra visible tiene etiqueta y toda serie tiene institución y licencia comprobada; si se agrega un indicador del Banco Mundial sin correr `python -m collectors.licencias`, falla |
| 33 ✅ | Pulido estilo YouTube (hecha el 19-dic-2026: vistas `#/ajustes` y `#/video` en la barra; lógica pura entre las marcas `<pulido-logica>` de la plantilla, probada con node en `tests/test_pulido.py`) | **Barra roja de progreso** bajo cada miniatura: partes del episodio que se vieron (cada tarjeta cuenta cuando se ve la mitad; "Leyó 4 de 9 partes"), 100 % al marcarlo visto; en los hilos, episodios vistos sobre el total. **Lo ya visto: normal / atenuado / oculto** en cada lugar (grilla con "Todos", relacionados, hilos, línea de tiempo), por omisión atenuado como antes. **Suscripciones:** cada indicador (y cada tarjeta de contexto) se puede silenciar en Ajustes o desde su novedad; sus cambios de color, "a un paso" y datos nuevos dejan de aparecer en Novedades y en el contador, pero sigue votando; el cambio de estado del índice siempre avisa (las novedades de datos ahora traen la lista `series`). **Avance guardado:** se pide `navigator.storage.persist()` la primera vez que se guarda algo (y con un botón); si pasan más de 6 días entre visitas, el navegador no prometió guardar y no exportó desde entonces, Hoy recuerda exportar (Safari borra tras 7 días sin uso). **"Marcar como visto todo lo anterior al [fecha]"** en Novedades. **Atajos** j / k (siguiente y anterior, en la grilla y dentro de un episodio) y v (visto). **"☆ Guardar para video"** en cada episodio e hilo, con la vista "Para video" y "Copiar la lista con enlaces". Todo entra en "Exportar mi avance" y se mezcla al importar (importar dos veces no cambia nada; lo que no tiene la forma esperada se ignora) |
| 16 | Revisión de umbrales | Junio de 2027, sin cambios (incluye decidir M1 solo con los datos de dic-2026 a jun-2027) |

**Orden recomendado por la investigación del 14-dic-2026:** 26 → 26b → 28 → 29 → 27 → 22 → 32 → 33 → 23 → 31 → 30 → 24, y la 16 en junio de 2027.

### Fase 4: que lo entienda cualquiera (pedido del usuario, 22-dic-2026)

El usuario probó la aplicación completa y pidió: entender qué significa "44 de 100" (su historia y una comparación con
países que estuvieron mal), gráficos que expliquen al pasar el ratón, un lenguaje para quien tiene nociones básicas
de economía (quiere difundir en su canal), una línea de tiempo con zoom libre, y el petróleo de 2026 en "Bolivia y el
mundo". **Para quién escribimos:** en la evaluación ERCE 2023 de la UNESCO, solo el 18,5 % de los estudiantes de
sexto de primaria de Bolivia alcanzó el nivel mínimo en lectura y el 9 % en matemáticas (17.231 estudiantes, 348
escuelas; [Correo del Sur, 22-nov-2026](https://correodelsur.com/sociedad/20261122/informe-sobre-rezago-escolar-expone-crisis-de-la-educacion.html)).
Escribimos para alguien que lee con esfuerzo y no maneja porcentajes: frases cortas, una idea por frase, cada palabra
técnica explicada la primera vez y cifras con comparaciones ("de cada 10", "como en 2019").

| # | Sesión | Qué hace |
|---|---|---|
| 34 ✅ | ¿Qué tan grave es 44? (hecha el 22-dic-2026) | En Hoy, justo después de "En pocas palabras": un **termómetro** de 0 a 100 con el índice de hoy y años que todos recuerdan (hiperinflación de 1985, bonanza, pandemia, 2025); **años parecidos** al de hoy y qué pasó en los dos años siguientes (cuántos llegaron a alerta); y **Bolivia frente a otros países** con cuatro preguntas simples (¿para cuántos meses de compras al exterior alcanzan los dólares del Banco Central?, ¿cuánto subieron los precios?, ¿creció la economía?, ¿le faltan dólares en su trato con el mundo?), comparando con países un año antes de su crisis, con vecinos que están bien y con la propia Bolivia en la bonanza. Reglas fijadas antes de calcular, en `engine/comparar.py` |
| 35 ✅ | Explicaciones al pasar el ratón (hecha el 22-dic-2026: 29 palabras en `engine/glosario.py`, también en Cómo se calcula › Palabras, en simple; la página marca la primera aparición de cada una y abre la explicación al pasar el ratón, al tocar o con el teclado; cada tarjeta compara el valor de hoy con el año parecido de la serie anual desde 1980; los gráficos dicen "no estaba tan alto desde…"; recorrido con Edge 12 de 12) | Glosario en palabras simples (qué es, por qué importa, con qué compararlo y un ejemplo de bolsillo) en cada indicador, palabra técnica y gráfico; la ventanita compara el punto con la historia ("como en 2019"); en el celular, al tocar |
| 36 ✅ | Lenguaje claro (hecha el 22-dic-2026: medida en `engine/legibilidad.py`, regla INFLESZ ≥ 65 "bastante fácil" para lo nuevo; Fernández-Huerta se informa pero no se usa como regla porque casi no castiga las oraciones largas, decidido después de medir y anotado en el docstring; el verificador la exige a los informes desde el 23-dic-2026 y el revisor de episodios a `en_simple`; regla de escritura en `agentes/lenguaje_claro.md`, enlazada desde las dos rutinas; "En pocas palabras" pasó de INFLESZ 68,7 a 82,8; los 27 episodios tienen su versión simple como borrador, mediana 62,5 → 77,1, 27 de 27 sobre 65) | Regla de escritura (nivel de sexto de primaria) en las instrucciones de las rutinas y de los episodios, en "En pocas palabras" y en los textos de la página; medida automática de legibilidad en español (Fernández-Huerta / INFLESZ) que el revisor exige al contenido nuevo; reescritura de los 27 episodios como borrador |
| 37 ✅ | Línea de tiempo con zoom libre (hecha el 22-dic-2026: lógica de la ventana en el bloque `<linea-logica>` de `site/plantilla.html`, probada en `tests/test_linea.py`; recorrido con Edge: rueda, arrastre, doble clic, teclado, botones, miniatura, pellizco táctil y volver atrás, 21 de 21) | Rueda del ratón, pellizco del touchpad o del celular, arrastre, doble clic y botones + / −; el eje se adapta (décadas → años) y aparecen más detalles al acercarse; minimapa con la ventana; la dirección guarda lo que se está viendo |
| 38 ✅ | Precios de 2026 y la castaña (hecha el 22-dic-2026: `python -m collectors.mundo mensual` → `data/mundo/precios_mensual.csv`; promedio parcial en `engine/mundo.py` `anio_parcial`, fuera de la incidencia; punto hueco "parcial" en el gráfico; castaña: 252,5 M USD ene-oct 2026, INE vía Correo del Sur) | Promedio parcial de 2026 (enero al último mes publicado) de la Pink Sheet mensual, marcado como parcial; explicar por qué la castaña no tiene precio internacional público y mostrar su peso en las exportaciones |

**Extra de la fase 4 (pedido del usuario, 22-dic-2026): aplicación instalable.** ✅ Archivo de instalación
(`site/manifest.webmanifest`), íconos en `site/iconos/`, modo sin internet (`site/sw.js`: primero la red; sin conexión,
lo último guardado) y botón «Instalar app» en la barra común (`engine/navegacion.py`), más la tarjeta en Ajustes con
las instrucciones para Android, computadora y iPhone. Edge la da por instalable y abre sin internet (prueba con CDP).

### Auditoría de datos reales (20-dic-2026)

Pedido del usuario: la aplicación trabaja solo con datos reales; buscar fuentes reales y actuar sobre ellas.
- **Lo que se comprobó:** ninguna cifra publicada es inventada. El azar del código solo vuelve a muestrear datos reales
  para medir la incertidumbre (bootstrap). Los datos sintéticos están solo en 4 archivos de `tests/`, para comprobar
  que los métodos funcionan; nunca llegan a la página. Los textos de episodios, hilos y sucesos son borradores de IA
  con fuentes, marcados como tales.
- **Fuente real nueva:** Global Economic Monitor del Banco Mundial (CC BY 4.0, "Public"; dataset 0037798): IPC
  mensual desde 1987, tipo de cambio oficial mensual desde 1987, reservas, exportaciones e importaciones mensuales desde
  1990 (`gem_*` en el robot). Controles cruzados: el IPC coincide con la inflación del INE en todos los meses
  comparables y las reservas con las RIN brutas del BCB desde 2002. Salvedad anotada: sus metadatos dicen "World Bank
  staff calculations based on Datastream data".
- **Aproximación reemplazada por dato publicado:** la brecha cambiaria de 1985 era una aproximación (200 %); ahora
  1982-1985 usan los promedios del Cuadro 1 de Morales (1986, IISEC-UCB, datos del BCB y UDAPE): 110, 162, 197 y 59 %.
  La decisión de la sesión 25 no cambia (BSS del índice 0,60).
- **Laboratorio:** nuevo objetivo con datos reales largos, la inflación a 12 meses mensual desde 1988: el AR le gana al
  ingenuo a 1 mes (p < 0,001); a 3 y 12 meses, nadie.
- **Sigue sin fuente pública:** EMBI (JP Morgan, propietario: solo cifras citadas por la prensa), paralelo antes de
  2024 (solo citas), series completas del INE/BCB/UDAPE (Ley 1405 y "derechos reservados": pedir permiso escrito es
  decisión del usuario), IFS del FMI (descarga automatizada masiva solo con permiso). Sustituto que queda, documentado:
  en la prueba con la historia, el crecimiento observado reemplaza a la proyección del PIB.

**Segunda parte (20-dic-2026), pedido del usuario:** juntar el EMBI real desde muchas fuentes (aunque no sean
oficiales: el número es real y el uso es análisis y educación) y copiar las series del INE, el BCB y UDAPE.
- **EMBI:** 27 cifras nuevas con fecha, fuente y enlace en `data/manual/entradas.csv` (35 en total, de 2017 a 2026):
  mínimo histórico 38 (9-mar-2017), 249 (abr-2019), 275 (feb-2020), cierres de 2021 (412), 2022 (563), 2023 (2.233) y
  2024 (2.087), el cruce de 1.000 (15-mar-2023), el tramo de 2024 (1.701 a 2.318) y 2026 (688 máximo, 325 mínimo, 415 al
  17-ago). Leídas en Bloomberg Línea, El Deber, Visión 360, Datápolis, Economy, La Razón y La Nación; cada fila dice
  "JP Morgan (EMBI) vía <medio>". Discrepancias anotadas en la fila (cierre 2022: 563 vs 463; máximo 2024: 2.328 el
  4-sep vs 2.318 el 10-sep). Una aprobación en `aprobados.csv` (249 tras el mínimo de 38) evita la cuarentena en cadena.
  Quedan sin fecha exacta y por eso fuera: 284 (2012), 461 (2020), 2.242 (abr-2025), 673 (cierre 2025, página caída).
- **UDAPE (con datos del MEFP, BCB e INE):** el Dossier tiene una API pública de catálogo
  (`bdossier.udape.gob.bo/api/cuadrossa`, 705 cuadros) y cada cuadro en .ods. `python -m collectors.historico udape`
  copia 6 series anuales a `data/historico/udape_*.csv`: balance fiscal y primario del SPNF (% del PIB, 1990-2025),
  cuenta corriente (% del PIB, 1980-2025), RIN a fin de año (1980-2025), deuda pública externa (1995-2025) e interna del
  TGN (1993-2025). Están en la línea de tiempo y en la Biblioteca con la etiqueta "UDAPE ✓" y su licencia ("sin
  licencia abierta, derechos reservados; copiadas para análisis y educación"). Control: el balance fiscal coincide con
  el FMI WEO al decimal en 2019-2024. Diferencia anotada: RIN 2025 3.713 (Dossier) vs 2.972 (planilla mensual del BCB).
  El INE ya publicó el PIB con base 2017 (2017-2025): desde 2017 el déficit se divide por el PIB nuevo.
- **FMI IFS (sí se pudo, con consultas chicas):** api.imf.org responde una serie por pedido. El robot baja ahora 4 tasas
  mensuales (interbancaria, letras del Tesoro, préstamos y depósitos en bolivianos, desde 1987-1995 hasta sep-2026) y el
  crecimiento del PIB real trimestral a 12 meses (2018-2025 T2, dato del INE): `fmi_tasa_*` y `fmi_pib_trim_crec`.
- **Efecto en el índice:** el de hoy no cambia (43,5). La reconstrucción de fines de jul a mediados de ago-2026 baja de
  "alerta" a "vigilancia" porque ahora se conoce el mínimo de 325 del 21-jul (antes la última cifra era 639 de mayo).

### Sesión 25: ¿hay un modelo matemático mejor? ✅ (14-dic-2026)

**Por qué:** el usuario preguntó cuántos modelos matemáticos hay para "tomar un valor acertado". La investigación
(14-dic-2026) revisó señales KLR, logit/probit, Markov-switching, aprendizaje automático, BMA y combinación de
pronósticos. Ninguno gana siempre fuera de muestra; con 45 años y 3 episodios solo tiene sentido comparar modelos
simples y medir la incertidumbre.

**Qué se hizo** (`engine/evaluacion.py`, reglas fijadas en el código antes de ver los resultados):
- Rivales: M1 señales con peso 1/(ruido/señal), M2 logit de Firth con FLIC (inflación, reservas, déficit), M3 promedio.
- Dos preguntas: A "tensión" (crisis y su año previo) y B "alerta temprana" (una crisis empieza en 1-2 años).
- Validación por bloques de 5 años con margen y recursiva desde 2000. Brier, BSS, AUROC (IC de Hanley-McNeil),
  pérdida de Alessi-Detken (mu = 0,5 y 0,7), bootstrap por bloques. Un rival reemplaza al índice solo si su ventaja
  en Brier es significativa, le gana al ingenuo y su AUROC está por encima de 0,5.

**Resultado (datos del 14-dic-2026):**
- A: el índice mide bien la tensión (BSS 0,59; AUROC 0,82 [0,67; 0,98]; avisó 1981-85 y 2022-25). **No vio 2001-03**
  (crisis política y corrida bancaria). Ningún rival lo supera de forma significativa: **se queda el índice**.
- B: ni el índice ni los rivales anticipan una crisis con 1-2 años (AUROC cerca de 0,5). El tablero no debe
  presentarse como pronóstico.

**Para después:** un **panel de países** (latinoamericanos y exportadores de materias primas) con crisis fechadas por
una regla publicada (Laeven y Valencia: depreciación ≥ 30 % y 10 puntos más que el año anterior) sobre datos del
Banco Mundial, para tener poder estadístico; con tipo de cambio fijo hace falta además una regla de presión
cambiaria (reservas + brecha). Comparar nuestras crisis con Reinhart-Rogoff (BFFS, tiene a Bolivia; sin licencia:
pedir permiso a bffs@hbs.edu) y con el FMI.

---

### Sesión 18: datos de largo plazo ✅ (14-dic-2026)

**Cómo se investigó:** cinco investigadores en paralelo (Maddison, MOxLAD, Clio Infra, fuentes oficiales y
exportaciones), cada uno revisado por un verificador escéptico que volvió a abrir las páginas y los archivos.

**Lo que entró** (20 series; fichas en `data/historico/fuentes.json`, licencias en `data/historico/LICENCIAS.md`):

| Fuente | Licencia (comprobada al descargar) | Series de Bolivia |
|---|---|---|
| Maddison Project Database 2023 | CC BY 4.0 | PIB por habitante 1890-2022 (dólares de 2011 PPA) y población 1900-2022 |
| Clio Infra (IISG) | CC BY-SA 4.0 (por indicador en DataverseNL) | inflación 1937-2010, tipo de cambio 1920-21 y 1952-2013, deuda/PIB 1914-2010, Polity2 1900-2012, esperanza de vida, estaño y plata 1900-2012, educación (decenal), Gini (7 años) |
| Atlas of Economic Complexity (Harvard) | CC0 | exportaciones de bienes 1962-2024, participación de minerales, gas, petróleo, oro, oleaginosas y resto; complejidad económica y diversidad |

**Controles:**
- Cada serie tiene un contrato (mínimo y máximo), y un año sin dato queda vacío.
- El recolector se niega a guardar un indicador si su licencia cambió.
- Donde una serie histórica se cruza con el Banco Mundial, se mide la coincidencia:
  - **Tipo de cambio:** coincide en 54 de 54 años.
  - **Inflación:** 0,02 puntos de diferencia mediana. Difieren 1960, que en Clio es un error (198 % contra 11,5 %), 1972-1979, sin explicación confirmada, y 1986. Clio parece medir el promedio del año, como el Banco Mundial: en 1985 coinciden (11.749,6 %), mientras el INE da 8.170,5 % de diciembre a diciembre.

**Lo que no entró, y por qué:**
- **INE ("Series históricas: 80 años", 2016), UDAPE (Dossier) y BCB:** trae inflación desde 1938, comercio desde 1929, PIB desde 1950, tipo de cambio desde 1956, reservas desde 1966 y deuda desde 1970.
  - Ninguna de las tres instituciones da una licencia abierta. La Ley 1405, art. 23.I, dice que el acceso "no supone cesión o licencia de derechos".
  - Se usan como **referencia y control**, no se transcriben.
  - ~~Pendiente del usuario: pedir autorización escrita al INE y a UDAPE.~~ **Decidido el 20-dic-2026:** el usuario
    eligió copiar las cifras para análisis y educación, citando cada cuadro (ver "Auditoría de datos reales").
- **Composición de exportaciones 1900-1961** (plata → estaño → goma): no hay base con licencia abierta.
  - Peres-Cajías y Carreras-Marín, y Muriel (2017), tienen derechos reservados.
  - UN Comtrade/WITS prohíbe redistribuir.
  - En la línea de tiempo irán como **hitos citados** (texto con su referencia), no como serie.
- **Antes de 1937 no hay inflación ni tipo de cambio continuos** en ninguna fuente abierta: también se cubren con hitos.

**Redenominaciones** (en `engine/largo_plazo.py`):
- D.S. 06161 del 13-jul-1962, vigente el 1-ene-1963: 1 $b = 1.000 bolivianos antiguos.
- Ley 901 del 28-nov-1986, vigente el 1-ene-1987: 1 Bs = 1.000.000 $b.

**Para después** (propuestas de la síntesis, sin hacer):
- Banco Mundial: población (`SP.POP.TOTL`), esperanza de vida (`SP.DYN.LE00.IN`), crecimiento del PIB por habitante
  (`NY.GDP.PCAP.KD.ZG`) y deuda externa (`DT.DOD.DECT.CD`), para extender las series de Clio y Maddison después de 2010-2022.
- Dossier Minero 1980-2024 del Ministerio de Minería, que autoriza reproducirlo citando la fuente. Trae estaño, zinc, plata
  y oro por separado, en kilos y en dólares. Está en PDF.
- MOxLAD (exportaciones 1900-2010, transporte y otras series) no tiene licencia: haría falta un permiso escrito de la FCS-UdelaR.

**Cómo se actualiza:** `python -m collectors.historico maddison|clio|atlas`. Se corre a mano, porque estas bases
se actualizan cada pocos años. El robot diario solo vuelve a empalmar con el Banco Mundial y genera `site/historico.json`.

---

## 1. Fuentes que no fallan ✅

**Por qué:** en la primera corrida, el Banco Mundial y el FMI respondieron "403 Forbidden" y 7 series quedaron sin datos.

**Hallazgos:**
- **Banco Mundial:** la tilde de "económico" en la identificación del programa (User-Agent) hacía que la API rechazara la conexión. Sin la tilde responde bien.
- **FMI:** su API vieja (DataMapper) bloquea a los servidores de GitHub, aunque desde una PC responde. La API oficial nueva (`api.imf.org`, SDMX 3.0) responde y además trae solo Bolivia, unos 5 KB en vez de 120 KB.

**Hecho:**
- La identificación del programa usa solo caracteres ASCII, y una prueba lo exige.
- El FMI se lee de la API nueva y, si falla, de la vieja.
- Si un indicador falla, los demás de esa fuente se conservan (`FallaParcial`).
- Los errores 4xx ya no se reintentan; antes cada uno costaba unos 18 segundos de espera.
- Hay 3 pruebas nuevas, entre ellas una con una respuesta real del FMI guardada.

**Listo cuando:** la corrida en GitHub termina con 0 fuentes con error.

## 2. Un robot que avisa ✅

**Por qué:** hasta ahora, si una fuente se caía o un dato manual se vencía, nadie se enteraba salvo que abriera `reports/salud.md`.

**Hecho:**
- `pipeline/avisos.py` abre un *issue* con la etiqueta `robot` en cuatro casos:
  - una fuente falla 2 corridas seguidas;
  - una serie que alimenta el índice se vence;
  - una serie manual vence en 7 días o menos;
  - un indicador no vota por otra razón.

  Si el aviso sigue al día siguiente, el issue se actualiza sin mandar otro correo. Cuando el problema se resuelve, el robot lo cierra.
- Si la corrida entera falla, se abre el issue "La corrida del robot falló". Las fallas siguientes se comentan en ese mismo issue.
- La cuenta de fallas de cada fuente se guarda en `data/estado_fuentes.json`.
- El workflow usa los componentes con Node 24 (checkout v7, setup-python v7, Pages v5) y hace `git pull --rebase --autostash` antes del push.
- Al lanzar el workflow a mano se puede marcar *Simular una falla* para probar el aviso.
- `python -m tests` corre las pruebas sin instalar nada. Hay 14 pruebas nuevas, 37 en total.

**Comprobado en GitHub:**
- La primera corrida abrió dos avisos reales: el dólar paralelo vencido (#3) y el EMBI por vencer (#2).
- La falla simulada comentó en el issue #1 sin duplicarlo.
- La corrida repetida actualizó los avisos sin abrir issues nuevos.
- Ya no hay advertencias de Node.

## 3. Memoria del índice ✅

**Por qué:** el Pulso mostraba el índice de hoy, pero no cómo llegó ahí.

**Hecho:**
- `engine/memoria.py` guarda en `data/indice.csv` una fila por día desde el 29-jun-2026, con el índice, el estado, cuántos indicadores votaron y la señal de cada uno.
  - Las filas **en vivo** son lo que el robot calculó ese día y quedan congeladas.
  - Las filas **reconstruidas** se recalculan en cada corrida, así un dato histórico cargado después mejora la reconstrucción.
- Rezago de publicación: cada serie tiene `rezago_dias` en `config/series.json`. Al reconstruir el pasado, un dato cuenta recién desde su fecha más el rezago. Por ejemplo, la inflación de octubre cuenta desde el 7-nov.
- Regla de mayoría: un día en que vota menos de la mitad de los indicadores no se dibuja ni cuenta como cambio de estado. Con pocos votos, el índice depende más de cuáles votaron que de la economía; el 29-jun solo votaban el déficit y el PIB, y daba 100.
- El Pulso muestra la línea del índice, una franja con los indicadores que votaron cada día (mismo eje de fechas), los cambios de estado y la tabla día por día.
- Hay 7 pruebas nuevas, entre ellas una que exige que agregar datos posteriores a un día no cambie el índice reconstruido de ese día.

**Error encontrado y corregido:** el recolector del BCB guardaba el tipo de cambio con la **fecha de corte**, que es el día anterior, en vez de la fecha de vigencia. La página escribe "VIGENCIA: MIÉRCOLES 25…" sin el "DEL" que esperaba el programa, y este tomaba en silencio la fecha de corte. Ahora acepta los dos formatos, y si no encuentra la vigencia, falla y avisa en vez de adivinar. Se borró el dato mal fechado del 24-nov.

**Lo que la reconstrucción mostró:** entre julio y octubre el índice aparece casi siempre en "alerta". Esto se debe en buena parte a que los indicadores que suelen estar en verde (depreciación, brecha) no tienen datos: el dólar oficial se cargó a mano con saltos de semanas entre un dato y otro. La solución es de datos (sesiones 4 y 5), no de fórmula.

## 4. Dólar paralelo automático ✅

**Por qué:** era la serie que más se vencía. Tenía 33 días con un límite de 10, así que la brecha cambiaria no votaba.

**Fuente elegida:** la [API pública de paralelo.bo](https://paralelo.bo/api).
- Sin clave ni registro, con datos bajo **CC-BY 4.0**.
- Metodología publicada: la mediana de las mejores ofertas de USDT/BOB en Binance, Bybit y Bitget, como promedio entre compra y venta.
- Serie diaria continua desde agosto de 2024, sin huecos, marcada `illustrative: false`, es decir, datos observados.
- Coincide con lo que se había cargado a mano desde la prensa: 11,42 frente a 11,43 el 15-ago, y 11,99 frente a 11,93 el 23-oct.
- **En contra:** lo opera un equipo anónimo y el sitio tiene enlaces de referido. Por eso el recolector exige el formato esperado y rechaza una serie marcada como ilustrativa, y el contrato de datos sigue filtrando saltos imposibles.
- **Descartada:** `mauforonda/dolares` (GitHub). Está activa, pero no declara licencia, así que no corresponde volver a publicar sus datos.

**Hecho:**
- Recolector `paralelo`. Solo guarda días completos: el día en curso tiene un valor parcial y se guarda completo al día siguiente.
- Contrato: frescura de 5 días (antes 10, cuando se cargaba a mano) y rezago de publicación de 1 día.
- Se quitaron los 3 datos manuales del paralelo, que quedan en el historial de git, para que la serie tenga una sola fuente.
- Regla general: si dos fuentes traen la misma serie y fecha, gana la automática (`store.deduplicar`). Sin ella, los dos datos se pisaban en cada corrida.
- La atribución CC-BY aparece en el pie del Pulso, en el gráfico del dólar y en cada dato.
- Las series diarias se dibujan sin un punto por día.
- Hay 6 pruebas nuevas, 49 en total, con una respuesta real de la API guardada.

**Resultado:** entraron 841 días del paralelo sin ninguno en cuarentena. Por primera vez votan los 9 indicadores. La brecha es de 1,4 % (verde) y el índice pasó de 55,0 a 47,8, en vigilancia.

## 5. Más series oficiales automáticas ✅

**Por qué:** el dólar oficial, las reservas y la inflación se cargaban a mano desde la prensa.

**Hecho:**
- **Dólar oficial diario** (BCB, [tabla por períodos](https://www.bcb.gob.bo/librerias/indicadores/dolar/periodos.php)): trae cada día desde el 27-jun-2026, fines de semana incluidos.
  - Se contrasta con la página de la cotización del día. Si las dos traen el mismo día con valores distintos, el robot avisa.
  - De los 20 datos cargados a mano desde la prensa, 19 coincidían exactamente. El del 1-ago decía 12,15 y el BCB registra 12,13.
- **Inflación** (INE): se leen los comunicados mensuales del IPC a través de la API pública del sitio del INE, desde los datos de abril de 2026.
  - El signo mensual sale de las palabras del título ("disminuyó", "negativa").
  - Ese signo se comprueba con la inflación acumulada del mes anterior. Si no hay signo ni forma de comprobarlo, el dato no se guarda.
  - Se llenaron los meses que faltaban: abril, mayo y julio (−2,79 %).
- **Reservas** (BCB, Excel oficial "RIN por componentes", mensual desde 2002): ahora hay tres series separadas, **RIN neta**, **reservas brutas** y **divisas**.
- **Aprobación de datos en cuarentena:** cuando una persona revisa un dato en cuarentena y confirma que es real, lo anota en `data/manual/aprobados.csv` con el motivo y un enlace. Ese dato se salta el control de salto, pero no el de rango posible, y la aprobación vale solo para ese valor exacto. Un dato en cuarentena ahora abre un aviso (issue) que explica cómo aprobarlo. El registro de cuarentena ya no repite filas.
- Hay 17 pruebas nuevas, 66 en total, con archivos reales del BCB y del INE.

**Hallazgos:**
1. **La serie manual de reservas mezclaba dos conceptos.** Hasta 2024 tenía la RIN **neta**; desde 2025, las reservas **brutas**, que son la cifra que citan los informes y la prensa. En 2025-2026 la diferencia llegó a unos 750 millones de dólares en pasivos de operaciones con oro. Además, la liquidez (divisas sobre total) solo tiene sentido sobre las brutas, y ahora se calcula así.
2. **Septiembre de 2026 fue un episodio real de volatilidad del tipo de cambio oficial**: de 12,64 (9-sep) bajó a 9,83 (17-sep) y rebotó a 12,06 (23-sep), poco antes de que el BCB cambiara la forma de calcularlo. La cuarentena frenó dos saltos diarios mayores al 8 %. Se confirmaron con la prensa (Bloomberg Línea) y se aprobaron.
3. **Con datos completos, la historia del índice cambió.** Antes parecía en "alerta" casi todo el tiempo desde julio. Ahora muestra alerta en julio, calma a fines de agosto y vigilancia desde septiembre. Votan la mayoría de los indicadores los 150 días, frente a 116 antes.
4. **El índice oscila alrededor de los umbrales.** Hubo 7 cambios de estado en dos meses, como alerta↔vigilancia o calma↔vigilancia de un día para otro. Queda para la sesión 6.

**Siguen a mano:** el EMBI, las proyecciones del PIB, el déficit fiscal y la base monetaria. Pasan a la sesión 8 (carga semanal asistida).

## 6. El motor con datos reales ✅

**Hecho:**
- **Prueba retrospectiva con datos oficiales** (`engine/historia.py` y `reports/historia.md`, que se regenera en cada corrida). Calcula el índice año por año desde 1980 con:
  - inflación a fin de año, balance fiscal y crecimiento del FMI WEO;
  - RIN neta del BCB desde 2003 (antes, reservas totales del Banco Mundial);
  - liquidez del BCB desde 2002;
  - brecha de paralelo.bo desde 2024. Para 1985 se usa una aproximación documentada.

  Cada valor cita su fuente. Se eliminaron los valores aproximados que el motor tenía escritos a mano (`HISTORIA`).
- **Resultado:** alerta desde **1981** (la hiperinflación, con 4 años de anticipación); calma en 1987-2001 y en todo el auge 2005-2014; vigilancia en 2002, 2016 y 2019; alerta en 2020 (pandemia); **vigilancia con 57,7 en 2022, un año antes de la escasez de dólares**; alerta en 2023-2025.
- **Las pruebas de regresión usan los datos oficiales del repositorio.** Siguen reconociendo 1985, 2016, 2019, 2023 y 2024, y se agregaron 1981-1985, el auge 2005-2014 y la anticipación de 2022. Si una revisión de datos del FMI o el BCB las rompe, la corrida falla y avisa.
- **Histéresis asimétrica:** subir de estado es inmediato; bajar exige quedar 3 puntos por debajo del umbral. La reconstrucción de 2026 pasó de 7 cambios de estado a 3, todos con sentido.
- **Mayoría en el índice diario:** si vota menos de la mitad de los indicadores, la página lo advierte. El índice se sigue calculando, porque las pruebas históricas anteriores a 2002 tienen solo 4 de 8.
- **Cambio de metodología del BCB (RD 142/2026)**: desde el 26-sep-2026 el dólar oficial es una mediana ponderada en vez de un promedio. Quedó registrado en el contrato del TCO, y la nota de la depreciación lo menciona si su ventana lo cruza.
- 7 pruebas nuevas (73 en total).

**Decisiones:**
- **Señales de depreciación de sep-oct 2026: se mantienen.** El cambio de metodología solo bajó el valor un 1,4 % (de 12,22 a 12,05). Los grandes vaivenes (12,64 → 9,83 → 12,26) fueron anteriores y se calcularon con el método antiguo, así que son movimientos del mercado.
- **Umbrales del régimen flotante: no se cambian todavía.** Cinco meses de flotación no alcanzan para recalibrar. Lo que se vio es coherente: la depreciación > 5 % en 30 días se encendió en el episodio real de septiembre y la brecha cercana a 0 marca confianza. Se revisarán al cumplir 12 meses (jun-2027).
- **Déficit fiscal:** la prueba histórica usa el del gobierno general (FMI), que es algo menor que el del sector público no financiero que publica el MEFP. Por ejemplo, para 2016 el motor usaba 7,2 % y el FMI da 6,0 %. Se eligió la serie oficial consistente aunque sea más benigna.

## 7. El Pulso para el lector ✅

**Hecho:**
- **"En pocas palabras"**, al inicio de la página: tres o cuatro frases en lenguaje simple, armadas cada día con los datos del día. Dicen el estado y qué significa, lo que más preocupa, lo que ayuda, cómo se movió la semana y qué no votó. Cada indicador tiene su frase, por ejemplo "el déficit del Estado (11,0 % del PIB)".
- **"Qué cambió esta semana"**: compara con hace 7 días el índice, el estado y los indicadores que cambiaron de color.
- **Gráficos al ancho real de la pantalla.** Se dibujaban a 540 o 1.080 px y se achicaban; en un celular las letras del gráfico del índice medían 4 px, y ahora son de tamaño normal. Se redibujan si cambia el ancho y responden al dedo, no solo al mouse.
- **Notas de los gráficos generadas con los datos** (`notas_graficos`), en lugar del texto fijo que envejecía. Por ejemplo, la nota de la inflación decía que había repuntado "en octubre".
- **"¿Habría avisado? El índice desde 1980"**: barras por año con el color del estado, los umbrales, un punto en los años de crisis conocida, barras claras donde votó menos de la mitad de los indicadores, y una tabla año por año.
- En el celular, las barras de "Qué empuja el índice" usan el ancho disponible, y las tablas tienen desplazamiento horizontal propio.
- 4 pruebas nuevas (77 en total).

**Corrección:** el "desborde a la derecha en el celular" anotado en la sesión 3 **no existía**. Edge en modo headless no achica la ventana por debajo de unos 500 px, así que la captura se dibujaba a ~500 px y se recortaba a 390. Medido en un marco de 360 px, la página no se desborda. El problema real era el tamaño de las letras de los gráficos, que sí se corrigió.

~~Pendiente menor: los gráficos de dólar, reservas, inflación y EMBI no tienen tabla de datos.~~ Resuelto en la sesión 13: cada gráfico de Hoy trae «Ver los datos» (`tablaDatos`), y su línea se recorre con el teclado.

## 8. Carga semanal asistida por IA ✅

**Por qué:** algunos datos no tienen API: el EMBI, las proyecciones del PIB, el déficit fiscal y la base monetaria.

**Hecho:**
- **Rutina semanal de Claude en la nube** ("Economista Boliviano: carga semanal de datos manuales"), los **lunes a las 08:00 de Bolivia**, con el modelo `claude-sonnet-5-5`, sin conectores. Se administra en https://claude.ai/code/routines/trig_01Q34rbt31RKXUyuFrLVxRiM.
  - Sigue `agentes/carga_semanal.md`: busca en la web las series que vencen en 14 días o menos, o que tienen publicación nueva, y las agrega con fuente y enlace.
  - Abre un *pull request* "Carga semanal AAAA-MM-DD" con la cita textual de cada dato. **Nunca hace merge.** Si no encuentra nada con fuente clara, no abre nada.
- **Revisión automática de cada propuesta** (`.github/workflows/revisar-propuesta.yml` y `pipeline/propuesta.py`). En cada *pull request* que toca `data/manual/`, GitHub corre las pruebas y revisa fila por fila:
  - fuente y enlace obligatorios;
  - fecha no futura;
  - que la serie no sea una de las automáticas;
  - el rango y el salto creíble de la serie.

  Comenta el resultado en el *pull request* y falla si alguna fila no pasa. Una persona abre los enlaces y aprueba.
- `python -m pipeline.propuesta pendientes` lista las series manuales de la más urgente a la menos.
- La rutina necesita la **app de Claude en GitHub** instalada en el repositorio para poder hacer push y abrir el *pull request*. Se instaló el 25-nov-2026.
- **Primera corrida de prueba (25-nov-2026):** descargó el repositorio, corrió `pendientes` y buscó en la web. Terminó bien y **no abrió ningún *pull request***, lo cual fue correcto.
  - Para el EMBI solo halló una cifra posterior (595 pb hacia el 20-nov, en MarketData), pero apareció solo en el resumen del buscador y no pudo abrir la página para verificarla.
  - El Programa Monetario de noviembre todavía no estaba publicado.
  - Todavía no se probó el push ni la creación del *pull request*, porque no hubo dato que proponer.
- **Red del entorno:** la nube de Claude solo abre los dominios permitidos en el entorno "Default" (claude.ai/code → entornos → acceso a la red: "Limitado", un dominio por línea, cada uno con y sin `*.`).
  - El 25-nov se agregaron 14 fuentes.
  - En la segunda prueba aparecieron fuentes útiles fuera de la lista: `larazon.bo` (el riesgo país del 22-nov) y `economiayfinanzas.gob.bo`, que es el dominio real del MEFP; `economia.gob.bo` era un error.
  - Si una fuente falla, la rutina lo dice en su resumen.
- 8 pruebas nuevas (85 en total).

## 9. Informe semanal verificado ✅

**El problema del verificador de la fase 1:** comparaba cada número contra **todo el historial** (miles de valores de 20 series desde 1960), así que casi cualquier cifra inventada coincidía con algún valor viejo. Por ejemplo, "la inflación es 5,7 %" pasaba porque 5,7 fue la de septiembre. Además, no miraba de qué hablaba cada cifra.

**Hecho:**
- **Ficha de hechos del día** (`engine/hechos.py` y `data/hechos/AAAA-MM-DD.json`): la escribe el robot en cada corrida. Son unas 25 cifras citables (índice, cada indicador, dólar oficial y paralelo, reservas, proyecciones, el cambio de la semana), cada una con las palabras clave de su tema.
- **Verificador por afirmación** (`engine/verificador.py`): cada número del informe debe cumplir dos condiciones.
  1. Coincidir con un hecho de la ficha **de esa fecha**, con el redondeo con que está escrito: "47,8" exige 47,75-47,85.
  2. Estar en una oración que **nombre su tema**: "la inflación llegó a 59,6 %" se bloquea porque 59,6 es el cambio de las reservas.

  Las fechas y los años no cuentan como cifras. Los períodos ("12 meses", "30 días") solo valen junto a su unidad.
- **Rutina "Economista Boliviano: informe semanal verificado"** de Claude en la nube, los **lunes a las 10:00 de Bolivia**, después del robot de las 09:17. Es `trig_012hN8ub6FmPFmvfBtuc5797`. **No tiene acceso a la web**: solo lee la ficha. Sigue `agentes/informe_semanal.md`: 200 a 350 palabras, para cualquier persona, sin opiniones, recomendaciones ni predicciones. Corre el verificador hasta que todo pase y abre un *pull request* "Informe semanal AAAA-MM-DD".
- **Revisión del *pull request***: GitHub verifica de nuevo las cifras del informe y **rechaza cualquier cambio a `data/hechos/`**, porque un informe no puede traer su propia ficha. Comenta el resultado.
- **Publicación:** al aprobarlo, el Pulso se publica enseguida. La página muestra el informe más reciente (de hasta 14 días) **solo si todas sus cifras pasan** contra la ficha de su fecha, con el sello "las N cifras fueron verificadas". El markdown se escapa, así que no puede inyectar HTML.
- 9 pruebas nuevas (94 en total). Una exige que un informe con una sola cifra inventada quede bloqueado entero.
