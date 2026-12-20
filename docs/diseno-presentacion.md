# Cómo presentar la información para que se entienda y se recuerde

Guía de diseño de la fase 3 (línea de tiempo, episodios, Bolivia y el mundo). Cada regla sale de un estudio. La columna "Cómo lo aplicamos" es lo que se exige en cada pantalla. Investigación del 13-dic-2026.

## Qué dice la evidencia

| Principio | Qué encontraron | Cómo lo aplicamos |
|---|---|---|
| **El título dice la conclusión** | Los títulos mejoran el recuerdo de un gráfico, y también lo mejora repetir el mensaje principal de forma explícita ("redundancia de mensaje"). Los gráficos que se recuerdan de un vistazo son también los que transmiten mejor su mensaje. Borkin et al., [*Beyond Memorability*](https://vcg.seas.harvard.edu/publications/20150101-beyond-memorability-visualization-recognition-and-recall), IEEE TVCG 2015 (393 gráficos, 33 participantes con seguimiento ocular). | Cada gráfico y cada tarjeta lleva un **título-conclusión**, no un título neutro: "La inflación pasó de 296 % a 8.170 % en tres años", no "Inflación 1982-1985". El mensaje se repite en una línea bajo el gráfico. |
| **Señalar lo importante** (*signaling*) | Destacar la organización de lo esencial mejora el aprendizaje. Mayer reporta una mediana d = 0,70; un metaanálisis independiente de 29 estudios halla d = 0,38, un efecto real pero más modesto. [Mayer, principios](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf); [metaanálisis de señalización](https://www.doi.org/10.1007/S10648-018-9456-4). | **Anotaciones sobre el gráfico**: el punto del suceso marcado, una flecha o una franja ("DS 21060, ago-1985"). Colores solo para lo que importa; el resto en gris. |
| **Texto junto a lo que explica** (contigüidad espacial) | Palabras y gráficos funcionan mejor integrados que separados: Mayer, 9 de 9 pruebas positivas. | Las explicaciones van **dentro del gráfico o pegadas a él**, no en una leyenda aparte. |
| **Sin material de adorno** (coherencia) | Quitar lo que no aporta mejora el aprendizaje: Mayer, mediana d = 0,86. | Cada episodio abre con **"En 1 minuto"** (3 o 4 líneas). El detalle queda desplegable. Nada de imágenes decorativas. |
| **A ritmo del lector** (segmentación) | Dividir en partes que el lector avanza a su ritmo tiene efecto pequeño a mediano en retención y transferencia, según un metaanálisis de 56 estudios. | El episodio avanza por **pasos**: contexto → qué pasó → por qué → consecuencias → qué arrastramos hasta hoy. El lector pasa al siguiente cuando quiere. |
| **Predecir antes de ver** | Pedir a las personas que predigan un dato y luego compararlo con la realidad mejora el recuerdo y la comprensión frente a solo mirar. El efecto se mantiene con poco conocimiento previo. Kim, Reinecke y Hullman, [*Explaining the Gap*](https://idl.uw.edu/papers/explaining-the-gap), CHI 2017 (mejor artículo). | En los episodios clave: **"¿Cuánto cree que llegó la inflación en 1985?"**. El lector marca su estimación en el gráfico y luego se revela la serie real, con la diferencia. |
| **Guiado y después libre** | La narrativa con datos combina partes guiadas por el autor y partes que explora el lector (siete géneros: diapositivas, gráfico anotado, cómic y otros). Segel y Heer, [*Narrative Visualization*](https://idl.uw.edu/papers/narrative), InfoVis 2010. | Estructura de **copa de martini**: cada episodio y cada hilo empiezan guiados (pasos) y terminan en un tablero libre (los gráficos completos, con zoom y tabla). |
| **La interacción ayuda más a quien sabe menos** | Los ejercicios interactivos con gráficos fueron más útiles para estudiantes con menos base matemática. Es una percepción de utilidad, no una prueba de aprendizaje. Halliday et al., *International Review of Economics Education*, 2024. | Los gráficos se pueden **mover y comparar** (pasar el dedo, cambiar el período), pero el mensaje se entiende sin tocar nada. |

**Con cautela:** la "práctica de recordar" (responder preguntas después de estudiar mejora el recuerdo; Roediger y Karpicke, 2006) es un hallazgo clásico de la psicología del aprendizaje, pero no se verificó en esta búsqueda. Se aplica con moderación: **2 o 3 preguntas** al final de cada episodio, con su respuesta desplegable.

## Reglas para cada pantalla (lista de control)

1. Título-conclusión en cada gráfico y cada tarjeta.
2. El suceso anotado sobre el gráfico; el texto junto a lo que explica.
3. "En 1 minuto" arriba; el detalle desplegable.
4. Pasos que el lector avanza a su ritmo.
5. En los episodios clave, "prediga antes de ver".
6. Cada cifra con su fuente y verificada contra las series (como el informe semanal).
7. 2 o 3 preguntas para recordar al final.
8. Accesible: tabla de datos, teclado, contraste AA, el color nunca solo (ver sesión 13).

## La pantalla tipo YouTube

- **Barra izquierda:** Hoy (el Pulso) · Línea de tiempo · Episodios · Problemas que arrastramos · Bolivia y el mundo · Aprender (glosario) · Cómo se calcula · Archivo. En el celular se convierte en barra inferior.
- **Ventana principal: grilla de tarjetas.** Cada tarjeta tiene:
  - una **miniatura generada** con un mini gráfico de la serie clave, el período marcado y el color de la era;
  - **título-conclusión**, años y etiquetas (económico, político, social, mundo).

  Filtros arriba (década, tema) y una fila de "hilos" como las listas de reproducción de YouTube.
- **Al hacer clic:** el episodio en pasos (ver arriba), con un tablero de 3 o 4 gráficos alrededor del suceso (±10 años) y "episodios relacionados" a la derecha, como la columna de "siguientes" de YouTube.
- **Modo vertical 9:16** (opcional, al final): la misma presentación en formato vertical, para que usted la grabe con su pantalla. No se generan videos. Hecho en la sesión 24 (20-dic-2026): `#/vertical/episodio/<id>`, con la tecla H para ocultar la ayuda antes de grabar.
