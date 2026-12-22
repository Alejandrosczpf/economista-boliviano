"""Glosario en palabras simples (sesión 35, fase 4 "que lo entienda cualquiera").

Para quién: alguien que lee con esfuerzo y no maneja porcentajes (ERCE 2023: solo el 18,5 % de los estudiantes de
sexto de primaria de Bolivia alcanzó el nivel mínimo en lectura). Cada palabra trae cuatro cosas:
  que      qué es, en una o dos frases cortas;
  importa  por qué importa en la vida diaria;
  bolsillo un ejemplo de bolsillo (cuentas inventadas para explicar, nunca un dato del país);
  buscar   las formas en que aparece en los textos (la página la marca la primera vez que sale).
Opcional: indicadores, las tarjetas del índice que miden esa palabra (la ventanita muestra el valor de hoy y el año
parecido de la historia, con los datos del día; aquí no se escribe ninguna cifra de Bolivia).

Regla: los ejemplos de bolsillo usan números redondos y dicen que son un ejemplo. Las cifras reales salen solo de los
datos, con su fuente.
"""
from html import escape as E

TERMINOS = [
    {"clave": "indice", "termino": "Índice de riesgo", "buscar": ["índice de riesgo", "índice"],
     "que": "Un número de 0 a 100 que junta varias señales de peligro para la economía. Cero es calma; cien es todo en rojo.",
     "importa": "Muestra de un vistazo si los problemas crecen o bajan.",
     "bolsillo": "Es como un termómetro: no dice cuál es la enfermedad, pero avisa si sube la fiebre."},
    {"clave": "reservas", "termino": "Reservas internacionales",
     "buscar": ["reservas internacionales", "reservas netas", "reservas brutas", "reservas"],
     "que": "Los dólares, otras monedas y el oro que guarda el Banco Central.",
     "importa": "Con ellas el país paga lo que compra afuera, como combustible y medicinas.",
     "bolsillo": "Son como los ahorros de una familia para una emergencia. Si se acaban, cualquier gasto se vuelve un problema.",
     "indicadores": ["rin_var_12m"]},
    {"clave": "liquidez", "termino": "Reservas líquidas",
     "buscar": ["reservas líquidas", "divisas listas para usar", "liquidez"],
     "que": "La parte de las reservas que está en monedas listas para usar, y no en oro.",
     "importa": "El oro no paga las compras de inmediato: primero hay que venderlo.",
     "bolsillo": "Es como tener ahorros en joyas: valen, pero para pagar en la tienda hay que venderlas antes.",
     "indicadores": ["liquidez_rin"]},
    {"clave": "meses", "termino": "Meses de compras al exterior",
     "buscar": ["meses de compras", "meses de importaciones"],
     "que": "Para cuántos meses de compras al exterior alcanzarían las reservas si no entrara ni un dólar más.",
     "importa": "Se suele decir que menos de tres meses es poco.",
     "bolsillo": "Es como preguntarse: si me quedo sin sueldo, ¿para cuántos meses me alcanzan los ahorros?"},
    {"clave": "inflacion", "termino": "Inflación", "buscar": ["inflación"],
     "que": "Cuánto suben los precios en general.",
     "importa": "Si los precios suben más rápido que los sueldos, el dinero alcanza para menos.",
     "bolsillo": "Ejemplo: con una inflación de 10 % en un año, lo que costaba Bs 100 pasa a costar Bs 110.",
     "indicadores": ["inflacion_12m", "inflacion_mensual"]},
    {"clave": "hiperinflacion", "termino": "Hiperinflación", "buscar": ["hiperinflación"],
     "que": "Una inflación sin control: los precios cambian de una semana a otra.",
     "importa": "La gente deja de confiar en su moneda y el sueldo pierde valor en pocos días.",
     "bolsillo": "Es cuando conviene gastar el sueldo el mismo día que se cobra, porque mañana alcanza para menos."},
    {"clave": "pib", "termino": "PIB", "buscar": ["producto interno bruto", "PIB"],
     "que": "El valor de todo lo que el país produce en un año: cosas y servicios.",
     "importa": "Cuando crece, en general hay más trabajo y más ventas. Cuando cae, hay menos.",
     "bolsillo": "Es como sumar lo que venden en un año todos los puestos de un mercado.",
     "indicadores": ["pib_proy"]},
    {"clave": "recesion", "termino": "Recesión", "buscar": ["recesión"],
     "que": "Cuando la economía produce menos que el año anterior.",
     "importa": "Suele traer menos empleo y menos ventas.",
     "bolsillo": "Un negocio que este año vende menos que el año pasado vive, a su escala, una recesión."},
    {"clave": "deficit", "termino": "Déficit fiscal",
     "buscar": ["déficit fiscal", "déficit del estado", "déficit"],
     "que": "Lo que el Estado gasta por encima de lo que recauda en un año.",
     "importa": "Ese faltante se cubre con deudas o imprimiendo billetes, y lo segundo sube los precios.",
     "bolsillo": "Es como una familia que gasta más de lo que gana y cubre la diferencia con préstamos.",
     "indicadores": ["deficit_fiscal"]},
    {"clave": "deuda", "termino": "Deuda pública",
     "buscar": ["deuda pública", "deuda externa", "deuda interna", "deuda"],
     "que": "Lo que el Estado debe a bancos, a otros países o a quienes le prestaron.",
     "importa": "Hay que pagar intereses. Si la deuda crece mucho, cuesta conseguir nuevos préstamos.",
     "bolsillo": "Es como una tarjeta de crédito: ayuda en un apuro, pero los intereses se acumulan."},
    {"clave": "tipo_cambio", "termino": "Tipo de cambio",
     "buscar": ["tipo de cambio", "dólar oficial"],
     "que": "Cuántos bolivianos hay que pagar por un dólar.",
     "importa": "Si sube, todo lo que viene de afuera cuesta más en bolivianos.",
     "bolsillo": "Ejemplo: si el dólar pasa de Bs 10 a Bs 12, un repuesto de 50 dólares pasa de Bs 500 a Bs 600.",
     "indicadores": ["depreciacion_30d"]},
    {"clave": "paralelo", "termino": "Dólar paralelo", "buscar": ["dólar paralelo", "paralelo"],
     "que": "El precio del dólar entre personas, fuera de los bancos.",
     "importa": "Si es mucho más caro que el oficial, es una señal de que faltan dólares.",
     "bolsillo": "Es como comprar un producto escaso en la reventa: se paga más porque en la tienda no hay."},
    {"clave": "brecha", "termino": "Brecha cambiaria", "buscar": ["brecha cambiaria", "brecha"],
     "que": "La diferencia entre el dólar paralelo y el dólar oficial.",
     "importa": "Una brecha grande dice que al precio oficial no se consiguen dólares.",
     "bolsillo": "Ejemplo: si el oficial está a Bs 10 y en la calle a Bs 12, la brecha es de 20 %.",
     "indicadores": ["brecha"]},
    {"clave": "flotacion", "termino": "Flotación del dólar",
     "buscar": ["régimen flotante", "flotación", "flotante"],
     "que": "Cuando el precio del dólar no lo fija el Banco Central: sube y baja según cuánta gente vende y compra.",
     "importa": "Evita gastar las reservas en defender un precio fijo, pero el dólar se mueve más.",
     "bolsillo": "Es como el precio del tomate en el mercado: cambia según cuánto hay y cuánto se pide."},
    {"clave": "depreciacion", "termino": "Depreciación",
     "buscar": ["depreciación", "devaluación"],
     "que": "Cuando el boliviano pierde valor frente al dólar: hacen falta más bolivianos por cada dólar.",
     "importa": "Encarece todo lo que se compra afuera, y eso empuja los precios hacia arriba.",
     "bolsillo": "Ejemplo: si antes un dólar costaba Bs 10 y ahora Bs 11, el boliviano se depreció.",
     "indicadores": ["depreciacion_30d"]},
    {"clave": "crisis_cambiaria", "termino": "Crisis cambiaria", "buscar": ["crisis cambiaria"],
     "que": "Cuando el dólar sube de golpe y mucho, porque faltan dólares.",
     "importa": "Suele venir con precios más altos y con ahorros que pierden valor.",
     "bolsillo": "Es como cuando un producto escasea de repente y su precio se dispara en pocos días."},
    {"clave": "riesgo_pais", "termino": "Riesgo país", "buscar": ["riesgo país", "EMBI"],
     "que": "El interés extra que piden los inversionistas para prestarle a Bolivia y no a Estados Unidos.",
     "importa": "Si es alto, al país le cuesta mucho pedir prestado afuera.",
     "bolsillo": "A una persona con deudas atrasadas el banco le cobra más interés. Con los países pasa lo mismo.",
     "indicadores": ["embi"]},
    {"clave": "puntos_basicos", "termino": "Puntos básicos", "buscar": ["puntos básicos"],
     "que": "Una forma de contar intereses en pedacitos: cien puntos básicos son 1 %.",
     "importa": "Así se mide el riesgo país.",
     "bolsillo": "Ejemplo: 500 puntos básicos quieren decir pagar 5 % más de interés que Estados Unidos."},
    {"clave": "cuenta_corriente", "termino": "Cuenta corriente", "buscar": ["cuenta corriente"],
     "que": "Los dólares que entran al país por ventas y envíos de familiares, menos los que salen por compras y pagos.",
     "importa": "Si salen más de los que entran, el país usa sus reservas o se endeuda.",
     "bolsillo": "Es como el saldo de una familia con el resto del mundo: lo que cobra menos lo que paga."},
    {"clave": "importaciones", "termino": "Importaciones",
     "buscar": ["importaciones", "importación", "importar"],
     "que": "Lo que el país compra afuera: combustible, máquinas, medicinas y alimentos.",
     "importa": "Se pagan en dólares. Si faltan dólares, cuesta traerlas.",
     "bolsillo": "Cada litro de diésel que viene de afuera se paga con dólares."},
    {"clave": "exportaciones", "termino": "Exportaciones",
     "buscar": ["exportaciones", "exportación", "exportar"],
     "que": "Lo que el país vende afuera: gas, minerales, soya, castaña y más.",
     "importa": "Son la principal forma de que entren dólares al país.",
     "bolsillo": "Es como el sueldo del país: lo que cobra por lo que vende."},
    {"clave": "banco_central", "termino": "Banco Central de Bolivia",
     "buscar": ["banco central de bolivia", "banco central", "BCB"],
     "que": "La institución que emite los billetes, guarda las reservas y cuida el valor del boliviano.",
     "importa": "Sus decisiones mueven el precio del dólar y los precios de todo.",
     "bolsillo": "Es como la caja fuerte y la imprenta de billetes del país, a la vez."},
    {"clave": "fmi", "termino": "FMI", "buscar": ["fondo monetario internacional", "FMI"],
     "que": "El Fondo Monetario Internacional: un organismo que presta a países en apuros y publica datos de todos.",
     "importa": "Sus cifras permiten comparar a Bolivia con otros países con la misma regla.",
     "bolsillo": "Es como una cooperativa de países: todos ponen, y presta al que está en problemas, con condiciones."},
    {"clave": "subsidio", "termino": "Subvención", "buscar": ["subvención", "subsidio"],
     "que": "Cuando el Estado paga parte del precio de algo, como la gasolina, para que la gente pague menos.",
     "importa": "Le cuesta mucho al Estado. Si el producto viene de afuera, también cuesta dólares.",
     "bolsillo": "Ejemplo: si la gasolina cuesta Bs 8 y el Estado pone Bs 4, en el surtidor se paga Bs 4."},
    {"clave": "bonanza", "termino": "Bonanza", "buscar": ["bonanza"],
     "que": "Años en que lo que el país vende afuera tiene precios altos, y entran muchos dólares.",
     "importa": "Lo que se hace con ese dinero define cómo se llega a los años malos.",
     "bolsillo": "Es como un año de buena cosecha: conviene guardar una parte para cuando venga la sequía."},
    {"clave": "bonos", "termino": "Bonos", "buscar": ["bonos soberanos", "bonos"],
     "que": "Papeles de deuda: quien los compra le presta dinero al Estado y cobra intereses.",
     "importa": "Si nadie quiere comprarlos, el Estado no consigue préstamos o los paga muy caros.",
     "bolsillo": "Es como un pagaré. Ejemplo: hoy le presto Bs 100 y usted me devuelve Bs 110 en un año."},
    {"clave": "mediana", "termino": "Mediana", "buscar": ["mediana"],
     "que": "El valor del medio: la mitad de los casos está por encima y la otra mitad por debajo.",
     "importa": "Un caso extremo no la mueve tanto como al promedio.",
     "bolsillo": "Ejemplo: de cinco sueldos de 1, 2, 3, 4 y 100, la mediana es 3; el promedio sería 22."},
    {"clave": "puntos_porcentuales", "termino": "Puntos porcentuales", "buscar": ["puntos porcentuales"],
     "que": "La resta entre dos porcentajes.",
     "importa": "No es lo mismo que un cambio en porcentaje, y se confunden mucho.",
     "bolsillo": "Ejemplo: si la inflación pasa de 5 % a 8 %, subió 3 puntos porcentuales."},
    {"clave": "escala_log", "termino": "Escala logarítmica", "buscar": ["escala logarítmica", "escala log"],
     "que": "Un eje donde cada raya multiplica por diez en vez de sumar.",
     "importa": "Deja ver en un mismo gráfico números muy chicos y muy grandes.",
     "bolsillo": "Las rayas dicen 1, 10, 100 y 1.000: cada paso es diez veces más."},
]


def para_pagina() -> list[dict]:
    """Lo que la página necesita (va dentro de pulso.json)."""
    return [{k: t[k] for k in ("clave", "termino", "buscar", "que", "importa", "bolsillo")}
            | {"indicadores": t.get("indicadores", [])} for t in TERMINOS]


def html_metodologia() -> str:
    filas = "".join(
        f'<div class="glosa-item" id="glosa-{E(t["clave"])}"><dt>{E(t["termino"])}</dt>'
        f'<dd>{E(t["que"])} <b>Por qué importa:</b> {E(t["importa"])} <b>Ejemplo:</b> {E(t["bolsillo"])}</dd></div>'
        for t in sorted(TERMINOS, key=lambda t: t["termino"].lower()))
    return f"""
<h2 id="glosario">Palabras, en simple</h2>
<p>Las palabras técnicas que usa esta página, explicadas como a un vecino. En la página, aparecen subrayadas con puntos:
al pasar el ratón o al tocarlas, se abre esta misma explicación.</p>
<details><summary>Ver las {len(TERMINOS)} palabras</summary><dl class="glosario">{filas}</dl></details>
"""
