"""Las frases del resultado, en español e inglés."""
FRASES = {
 "es": {
  "veredicto": {
   "aguanta": "Tu caja aguanta. El proyecto empieza a operar en el mes {abre}: no bajas de {promedio} con el promedio ni de {minima} con lo peor (mes {mes}), contra un mínimo de {minimo}.",
   "aguanta_el_promedio": "Aguanta en promedio, no con lo peor. El proyecto empieza a operar en el mes {abre}: no bajas de {promedio}, pero con lo peor llegas a {minima} en el mes {mes} (mínimo {minimo}).",
   "no_aguanta": "En papel aguanta, pero no con tu historial. Con el promedio, el proyecto empieza a operar en el mes {abre} y tu caja baja a {minima} en el mes {mes} (mínimo {minimo}).",
   "no_aguanta_ni_en_plan": "Tu caja no aguanta ni aunque todo salga como dice el plan: baja a {minima} en el mes {mes}, por debajo de tu mínimo de {minimo}.",
   "sin_caja": "Con el promedio de tu historial, el proyecto empieza a operar en el mes {abre} y cuesta {costo}; con lo peor, en el mes {abre_peor} y {peor}. Agrega tu caja para ver si aguanta.",
   "no_aguanta_mismo_mes": "En papel aguanta, pero no con tu historial. Con el promedio, el proyecto empieza a operar en el mes {abre}, cuando tu caja baja a {minima} (mínimo {minimo})."
  },
  "cambios": {
   "monto_maximo": "El proyecto más grande que aguanta tu caja es de {promedio} con el promedio y de {peor} si se repite lo peor.",
   "monto_cero": "No cabe ningún proyecto: tu caja ya baja del mínimo aunque no inviertas.",
   "posponer_alcanza": "Si pospones {nombre}, alcanza con el promedio: tu caja baja a {minima} contra {minimo}, y a {peor} con lo peor.",
   "posponer_no_alcanza": "Si solo pospones {nombre}, no basta: tu caja baja a {minima} con el promedio (mínimo {minimo}) y a {peor} con lo peor.",
   "primer_pago_alcanza": "Mover {meses} el primer pago (al mes {primer_pago}) alcanza con el promedio: tu caja baja a {minima} contra {minimo}, y a {peor} con lo peor.",
   "primer_pago_no_alcanza": "Si solo mueves {meses} el primer pago (al mes {primer_pago}), no basta: baja a {minima} con el promedio (mínimo {minimo}) y a {peor} con lo peor.",
   "juntos_alcanza": "Si mueves {meses} el primer pago y pospones {nombre}, alcanza en promedio: {minima} contra {minimo} y {peor} con lo peor.",
   "juntos_no_alcanza": "Si mueves {meses} el primer pago y pospones {nombre}, no basta: {minima} contra {minimo} en promedio y {peor} con lo peor.",
   "etapa_aguanta": "Una etapa de {costo} aguanta en ambos casos: no bajas de {minima} con el promedio ni de {peor} con lo peor (mínimo {minimo}).",
   "etapa_aguanta_el_promedio": "Una etapa de {costo} aguanta con el promedio ({minima} contra {minimo}), pero con lo peor tu caja baja a {peor}.",
   "etapa_no_aguanta": "Una etapa de {costo} tampoco aguanta: tu caja baja a {minima} en promedio (mínimo {minimo}) y a {peor} con lo peor."
  },
  "supuestos": {
   "historia_se_repite": "Suponemos que este proyecto repite lo que pasó en tu historial ({proyectos}).",
   "retraso_en_meses": "Contamos el retraso en meses, tal cual, porque este plan dura parecido a los anteriores (promedio de {plan_promedio}).",
   "retraso_en_proporcion": "Como este plan ({meses}) no se parece al promedio anterior ({plan_promedio}), contamos el retraso en proporción: {pct} del plazo.",
   "sin_dato_de_tiempo": "Ningún proyecto anterior trae sus meses; suponemos que terminas a tiempo. Si agregas esos plazos, ajustamos la fecha.",
   "sin_dato_de_costo": "Ningún proyecto anterior trae su costo; suponemos que gastas lo planeado. Si agregas esos costos, ajustamos el presupuesto.",
   "no_mejora_el_plan": "Tus proyectos anteriores salieron en promedio antes o más baratos que su plan, pero aquí no contamos con terminar antes ni gastar menos.",
   "peor_de_dos_proyectos": "Para el peor caso juntamos el mayor retraso ({nombre_retraso}) con el mayor sobrecosto ({nombre_sobrecosto}), aunque fueron proyectos distintos.",
   "sobrecosto_sin_separar": "Contamos todo el sobrecosto como falla. Si el consejo decidió ampliar algún proyecto, escribe el monto de esa ampliación para separarla.",
   "extra_de_tu_caja": "Suponemos que el sobrecosto ({monto} con el promedio) sale de tu caja y que el banco no presta más.",
   "al_abrir_se_sostiene": "No dijiste cuánto deja el proyecto; suponemos {monto} al mes ya en operación para que tu caja no siga bajando. Si tienes el dato, escríbelo.",
   "minimo_cero": "No pusiste un mínimo de caja; suponemos que basta con no bajar de cero. Si el banco o el consejo exigen un piso, escríbelo.",
   "operacion_cero": "No dijiste cuánto deja tu operación actual al mes; contamos cero. Si genera o consume caja cada mes, escribe esa cifra.",
   "operacion_igual": "Suponemos que tu operación actual mantiene un flujo de {monto} cada mes durante todo el periodo.",
   "obra_por_avance": "Suponemos que el proyecto se paga conforme avanza, en partes iguales del mes 1 hasta que empieza a operar. Si pagas todo al firmar, cámbialo.",
   "sin_credito": "Suponemos que pagas todo el proyecto con tu caja, sin crédito. Si vas a financiar una parte, agrega los datos del crédito.",
   "credito_al_firmar": "Suponemos que el banco te entrega todo el crédito el día que firmas. Si lo libera conforme avanza el proyecto, cámbialo.",
   "sin_comision": "Suponemos que el banco no cobra comisión. Si te cobra comisión por apertura, escribe el porcentaje.",
   "primer_pago_inmediato": "No indicaste cuándo empieza el pago del crédito; suponemos que pagas desde el mes 1. Si tienes gracia, escribe en qué mes empiezas.",
   "intereses_al_saldo": "Suponemos que no pagas intereses antes del mes {primer_pago} porque se suman al saldo. Si tu banco los cobra cada mes, escribe ese pago.",
   "pago_sin_intereses": "Sin tasa ni mensualidad, repartimos el crédito en {n} pagos iguales de {pago}. Con intereses será más; escribe la tasa o la mensualidad.",
   "pago_calculado": "Calculamos una mensualidad de {pago} con {n} pagos y tasa anual de {pct}. Si el banco te dio otra mensualidad, escríbela.",
   "solo_lo_escrito": "Contamos solo las salidas de caja que escribiste; quedan fuera otros dividendos, inversiones o impuestos. Agrégalos si ya los prevés.",
   "misma_proporcion": "Para calcular el monto máximo, suponemos que el crédito sigue siendo {pct} del costo y que los plazos no cambian.",
   "mismo_pago_al_mover": "Al mover el primer pago, suponemos que la mensualidad sigue en {pago}. Pregúntale al banco, porque los intereses de esos meses se suman.",
   "etapa_se_puede_partir": "Suponemos que el proyecto se puede partir así y esa parte funciona sola; la cuenta solo dividió el monto.",
   "etapa_mismo_plazo": "Suponemos que la etapa tarda lo mismo que el proyecto completo ({meses}). Si toma menos tiempo, escribe su plazo.",
   "etapa_sin_la_segunda": "Contamos solo la primera etapa; la segunda queda fuera y se decide aparte, con el costo y la caja reales de entonces.",
   "credito_sin_plazo": "No pusiste cuántos pagos son y la mensualidad no se cubre; contamos {meses} desde que empieza a operar. Escribe el número de pagos para contar hasta el último.",
   "peor_igual_al_promedio": "Con el mayor retraso, los pagos se reparten en más meses y tu caja quedaría más holgada. Para no confiarnos, en el peor caso usamos la caja del promedio."
  },
  "avisos": {
   "caja_ya_corta": "Aunque no hagas el proyecto, tu caja baja a {minima} y rompe el mínimo de {minimo} desde el mes {mes}.",
   "margen_corto": "Aguanta, pero con margen muy corto: tu caja llega a {minima} contra un mínimo de {minimo}.",
   "no_se_paga_solo": "Ya en operación, lo que deja el proyecto más tu operación actual no cubre la mensualidad; faltan {monto} cada mes.",
   "pago_no_liquida": "Con {n} pagos de {pago} el crédito no se liquida; al final todavía deberías {saldo}.",
   "pagas_antes_de_abrir": "Con el promedio, pagas {mensualidades} ({monto}) antes de que el proyecto deje dinero; empieza a operar en el mes {abre}.",
   "credito_mayor": "El crédito ({monto}) supera el costo del proyecto ({costo}); revisa si esa diferencia se va a usar en otra cosa.",
   "pocos_proyectos": "Solo registraste {proyectos}; con una muestra tan corta no se ve qué tan mal puede salir. Agrega al menos tres.",
   "mucho_mas_grande": "Este proyecto ({costo}) cuesta más del doble que el mayor que has hecho ({mayor}). Tu historial no cubre esa escala: exige que aguante lo peor.",
   "ampliacion_separada": "Lo que el consejo decidió ampliar no cuenta como falla, pero promedió {pct} del presupuesto. Si amplían igual, este proyecto costaría {costo}."
  },
  "errores": {
   "falta": "Falta escribir {campo}.",
   "no_es_numero": "{campo} debe ser un número.",
   "muy_chico": "{campo} debe ser por lo menos {limite}.",
   "muy_grande": "{campo} no puede pasar de {limite}.",
   "tasa_en_puntos": "{campo} va en porcentaje, como 15 en vez de 0.15.",
   "falta_pago": "Si hay crédito, escribe la mensualidad, o bien el número de pagos y la tasa.",
   "anterior_sin_datos": "El proyecto anterior ({nombre}) no trae meses ni costo. Escribe al menos uno de los dos.",
   "etapa_con_credito": "La etapa incluye crédito, pero el proyecto completo no. Escribe primero el crédito del proyecto.",
   "mayor_que_cero": "{campo} debe ser mayor que cero.",
   "formato": "El archivo del caso trae «{campo}» en un formato que no podemos leer. Debe ser: {esperado}."
  },
  "campos": {
   "anteriores": "al menos un proyecto anterior",
   "anteriores.meses_plan": "el plazo planeado del proyecto anterior",
   "anteriores.meses_real": "el plazo real del proyecto anterior",
   "anteriores.costo_plan": "el costo planeado del proyecto anterior",
   "anteriores.costo_real": "el costo real del proyecto anterior",
   "anteriores.ampliacion": "el monto de ampliación del proyecto anterior",
   "anteriores.meses_ampliacion": "el tiempo de ampliación del proyecto anterior",
   "proyecto.meses": "el plazo del proyecto",
   "proyecto.costo": "el costo del proyecto",
   "proyecto.deja_al_mes": "lo que deja el proyecto al mes",
   "caja.hoy": "tu caja de hoy",
   "caja.minimo": "el mínimo de caja",
   "caja.operacion_al_mes": "lo que deja tu operación al mes",
   "credito.monto": "el monto del crédito",
   "credito.comision_pct": "la comisión del crédito",
   "credito.primer_pago": "el mes del primer pago",
   "credito.pago_al_mes": "la mensualidad del crédito",
   "credito.pago_en_gracia": "el pago mensual en gracia",
   "credito.numero_pagos": "el número de pagos del crédito",
   "credito.tasa_anual_pct": "la tasa anual del crédito",
   "salidas.monto": "el monto de la salida de caja",
   "salidas.mes": "el mes de la salida de caja",
   "etapa.costo": "el costo de la etapa",
   "etapa.meses": "el plazo de la etapa",
   "etapa.deja_al_mes": "lo que deja la etapa al mes",
   "etapa.monto": "el monto del crédito de la etapa",
   "etapa.pago_al_mes": "la mensualidad de la etapa",
   "etapa.otro": "ese dato del crédito de la etapa"
  },
  "cuenta": {
   "hoy": "Empiezas hoy",
   "aportacion": "Aportación propia",
   "comision": "Comisión del banco",
   "sobrecosto": "Sobrecosto",
   "operacion": "Operación actual ({meses})",
   "pagos": "Primeras {mensualidades}",
   "queda": "Quedan al mes {mes}",
   "pagos_uno": "Primera mensualidad",
   "pagos_gracia": "Pagos del crédito (con gracia)",
   "credito": "Crédito recibido",
   "obra": "Pagado del proyecto",
   "deja": "Proyecto en operación ({meses})",
   "salida": "Otro pago"
  },
  "sin_nombre": "ese pago",
  "y": " y ",
  "unidades": {
   "millones": {
    "uno": " millón",
    "varios": " millones"
   },
   "miles": {
    "uno": " mil",
    "varios": " mil"
   },
   "pesos": {
    "uno": "",
    "varios": ""
   }
  },
  "cuantos": {
   "meses": {
    "uno": "mes",
    "varios": "meses"
   },
   "proyectos": {
    "uno": "proyecto",
    "varios": "proyectos"
   },
   "mensualidades": {
    "uno": "mensualidad",
    "varios": "mensualidades"
   }
  },
  "uno": {
   "veredicto": {
    "aguanta": "Tu caja aguanta. Si pasa lo mismo que en tu proyecto anterior, este empieza a operar en el mes {abre} y no bajas de {minima} (mes {mes}), contra un mínimo de {minimo}.",
    "no_aguanta": "En papel aguanta, pero no si pasa lo mismo que en tu proyecto anterior: empieza a operar en el mes {abre} y tu caja baja a {minima} en el mes {mes} (mínimo {minimo}).",
    "sin_caja": "Si pasa lo mismo que en tu proyecto anterior, este empieza a operar en el mes {abre} y cuesta {costo}. Agrega tu caja para ver si aguanta.",
    "no_aguanta_mismo_mes": "En papel aguanta, pero no si pasa lo mismo que en tu proyecto anterior: empieza a operar en el mes {abre}, cuando tu caja baja a {minima} (mínimo {minimo})."
   },
   "cambios": {
    "monto_maximo": "Con el resultado de tu proyecto anterior, el proyecto más grande que aguanta tu caja es de {peor}.",
    "posponer_alcanza": "Si pospones {nombre}, tu caja aguanta: no baja de {minima}, contra un mínimo de {minimo}.",
    "posponer_no_alcanza": "Si solo pospones {nombre}, no basta: tu caja baja a {minima}, contra un mínimo de {minimo}.",
    "primer_pago_alcanza": "Si mueves {meses} el primer pago (al mes {primer_pago}), tu caja aguanta: no baja de {minima}, contra un mínimo de {minimo}.",
    "primer_pago_no_alcanza": "Si solo mueves {meses} el primer pago (al mes {primer_pago}), no basta: tu caja baja a {minima}, contra un mínimo de {minimo}.",
    "juntos_alcanza": "Si mueves {meses} el primer pago y pospones {nombre}, aguanta: tu caja no baja de {minima} (mínimo {minimo}).",
    "juntos_no_alcanza": "Si mueves {meses} el primer pago y pospones {nombre}, no basta: tu caja baja a {minima} (mínimo {minimo}).",
    "etapa_aguanta": "Una etapa de {costo} sí aguanta: tu caja no baja de {minima}, contra un mínimo de {minimo}.",
    "etapa_no_aguanta": "Una etapa de {costo} tampoco aguanta: tu caja baja a {minima}, contra un mínimo de {minimo}."
   },
   "supuestos": {
    "historia_se_repite": "Suponemos que a este proyecto le pasa lo mismo que a tu proyecto anterior.",
    "retraso_en_meses": "Contamos el retraso en meses, tal cual, porque este plan dura parecido al anterior ({plan_promedio}).",
    "retraso_en_proporcion": "Como este plan ({meses}) no se parece al de tu proyecto anterior ({plan_promedio}), contamos el retraso en proporción: {pct} del plazo.",
    "extra_de_tu_caja": "Suponemos que el sobrecosto ({monto}) sale de tu caja y que el banco no presta más.",
    "no_mejora_el_plan": "Tu proyecto anterior salió antes o más barato que su plan, pero aquí no contamos con terminar antes ni gastar menos.",
    "sin_dato_de_tiempo": "Tu proyecto anterior no trae sus meses; suponemos que terminas a tiempo. Si agregas esos datos, ajustamos la fecha.",
    "sin_dato_de_costo": "Tu proyecto anterior no trae su costo; suponemos que gastas lo planeado. Si agregas esos datos, ajustamos el presupuesto.",
    "sobrecosto_sin_separar": "Contamos todo el sobrecosto como falla. Si el consejo decidió ampliar tu proyecto anterior, escribe el monto de esa ampliación para separarla."
   },
   "avisos": {
    "pocos_proyectos": "Con un solo proyecto anterior no se ve qué tan mal puede salir. Agrega al menos dos más.",
    "mucho_mas_grande": "Este proyecto ({costo}) cuesta más del doble que tu proyecto anterior ({mayor}). Un solo caso más chico no alcanza para medir este riesgo.",
    "pagas_antes_de_abrir": "Pagas {mensualidades} ({monto}) antes de que el proyecto deje dinero; empieza a operar en el mes {abre}.",
    "ampliacion_separada": "Lo que el consejo decidió ampliar en tu proyecto anterior ({pct}) no cuenta como falla. Si amplían igual, este proyecto costaría {costo}."
   }
  }
 },
 "en": {
  "veredicto": {
   "aguanta": "Your cash holds. The project starts operating in month {abre}: cash never drops below {promedio} on average or {minima} in the worst case (month {mes}), against your {minimo} minimum.",
   "aguanta_el_promedio": "Cash holds on average, not at worst. The project starts operating in month {abre}: cash drops to {promedio} on average, and {minima} in month {mes} in the worst case ({minimo} minimum).",
   "no_aguanta": "It works on paper, not with your history. On average, the project starts operating in month {abre} and cash drops to {minima} in month {mes}, below your {minimo} minimum.",
   "no_aguanta_ni_en_plan": "Your cash does not hold even if everything goes to plan: it drops to {minima} in month {mes}, below your {minimo} minimum.",
   "sin_caja": "Based on your average history, the project starts operating in month {abre} and costs {costo}; in the worst case, month {abre_peor} and {peor}. Add your cash data to see if it holds.",
   "no_aguanta_mismo_mes": "It works on paper, not with your history. On average, the project starts operating in month {abre} with cash down to {minima}, below your {minimo} minimum."
  },
  "cambios": {
   "monto_maximo": "The largest project your cash can handle is {promedio} on average and {peor} in the worst case.",
   "monto_cero": "No project fits: your cash already drops below the minimum even without investing.",
   "posponer_alcanza": "Deferring {nombre} works on average: cash drops to {minima} against {minimo}, and {peor} in the worst case.",
   "posponer_no_alcanza": "Deferring {nombre} alone is not enough: cash drops to {minima} on average ({minimo} minimum) and {peor} in the worst case.",
   "primer_pago_alcanza": "Moving the first payment {meses} (to month {primer_pago}) works on average: cash drops to {minima} against {minimo}, and {peor} in the worst case.",
   "primer_pago_no_alcanza": "Moving only the first payment {meses} (month {primer_pago}) falls short: {minima} on average ({minimo} minimum) and {peor} in the worst case.",
   "juntos_alcanza": "Moving the first payment {meses} and deferring {nombre} works on average: {minima} against {minimo}, and {peor} in the worst case.",
   "juntos_no_alcanza": "Moving the first payment {meses} and deferring {nombre} falls short: {minima} against {minimo} on average, {peor} in the worst case.",
   "etapa_aguanta": "Phase one at {costo} holds in both cases: cash never drops below {minima} on average or {peor} in the worst case ({minimo} minimum).",
   "etapa_aguanta_el_promedio": "Phase one at {costo} holds on average ({minima} against {minimo}), but cash drops to {peor} in the worst case.",
   "etapa_no_aguanta": "Phase one at {costo} still falls short: cash drops to {minima} on average ({minimo} minimum) and {peor} in the worst case."
  },
  "supuestos": {
   "historia_se_repite": "We assume this project follows your track record ({proyectos}).",
   "retraso_en_meses": "We count past delays directly in months because this plan has a similar length to past ones (averaging {plan_promedio}).",
   "retraso_en_proporcion": "Since this plan ({meses}) differs from past ones (averaging {plan_promedio}), we apply the delay as a percentage: {pct} of the timeline.",
   "sin_dato_de_tiempo": "No past project includes timeline data, so we assume you finish on schedule. Add past timelines to adjust the date.",
   "sin_dato_de_costo": "No past project includes cost data, so we assume you stay on budget. Add past costs to adjust the estimate.",
   "no_mejora_el_plan": "Your past projects averaged early or under budget, yet we still assume this one will not finish early or cost less than planned.",
   "peor_de_dos_proyectos": "For the worst case, we combine the longest delay ({nombre_retraso}) with the largest overrun ({nombre_sobrecosto}), though they were separate projects.",
   "sobrecosto_sin_separar": "We count every cost overrun as a miss. If the board chose to expand any past project, enter that expansion amount to separate it.",
   "extra_de_tu_caja": "We assume any cost overrun ({monto} on average) comes out of your cash and the bank will not lend more.",
   "al_abrir_se_sostiene": "You did not enter monthly project cash flow; we assume {monto} once operating so cash stops dropping. Enter your estimate if you have it.",
   "minimo_cero": "You did not set a cash minimum, so we assume staying above zero is enough. Enter one if your bank or board requires a floor.",
   "operacion_cero": "You did not enter monthly cash flow from current operations, so we assume zero. Add it if the business generates or burns cash.",
   "operacion_igual": "We assume your current operations keep a cash flow of {monto} every month throughout the period.",
   "obra_por_avance": "We assume the project is paid as work progresses, in equal amounts from month 1 until it starts operating. Change this if you pay upfront.",
   "sin_credito": "We assume you fund the entire project from cash, with no loan. Add loan details if you plan to borrow.",
   "credito_al_firmar": "We assume the bank disburses the full loan at signing. Change this if funds are released as the project progresses.",
   "sin_comision": "We assume the bank charges no fee. If your loan has an origination fee, enter the percentage.",
   "primer_pago_inmediato": "You did not say when loan payments begin, so we assume month 1. Enter the first payment month if you have a grace period.",
   "intereses_al_saldo": "We assume no interest is paid before month {primer_pago} and it rolls into the balance. If your bank bills interest monthly, enter that amount.",
   "pago_sin_intereses": "With no rate or payment, we split the loan into {n} equal payments of {pago}. Interest will raise it; enter your rate or payment.",
   "pago_calculado": "We calculated a monthly payment of {pago} over {n} payments at {pct} a year. Enter your bank's quoted payment if it differs.",
   "solo_lo_escrito": "We only count the cash outflows you entered; other dividends, investments, or taxes are left out. Add any you already expect.",
   "misma_proporcion": "To find the maximum project size, we assume the loan stays at {pct} of cost and timelines do not change.",
   "mismo_pago_al_mover": "When shifting the first payment, we assume the monthly payment stays at {pago}. Check with your bank, since grace-period interest adds up.",
   "etapa_se_puede_partir": "We assume the project can be split this way and the first part works on its own; this only sized it by budget.",
   "etapa_mismo_plazo": "We assume this phase takes as long as the full project ({meses}). Enter its timeline if it finishes sooner.",
   "etapa_sin_la_segunda": "We only count the first phase; the second is left out and decided separately, with actual costs and cash later.",
   "credito_sin_plazo": "With no payment count and a monthly shortfall, we count {meses} after the project starts operating. Enter the number of payments to count through the final one.",
   "peor_igual_al_promedio": "With the longest delay, payments spread over more months and leave you with more cash. To stay on the safe side, we use the average cash figure in the worst case."
  },
  "avisos": {
   "caja_ya_corta": "Even without this project, your cash drops to {minima}, breaking the {minimo} minimum starting in month {mes}.",
   "margen_corto": "It holds, but with a thin cushion: your cash gets down to {minima} against your {minimo} minimum.",
   "no_se_paga_solo": "Once operating, the project plus your current operations do not cover the monthly payment; you are short {monto} each month.",
   "pago_no_liquida": "At {pago} over {n} payments, the loan is not paid off; you would still owe {saldo} at the end.",
   "pagas_antes_de_abrir": "On average, you make {mensualidades} ({monto}) before the project brings in cash; it starts operating in month {abre}.",
   "credito_mayor": "The loan ({monto}) exceeds the project cost ({costo}); check whether the difference is meant for something else.",
   "pocos_proyectos": "You only entered {proyectos}; that is too little history to gauge how badly things can go. Add at least three.",
   "mucho_mas_grande": "This project ({costo}) is over twice your largest past one ({mayor}). Your history does not cover that scale; require it to hold in the worst case.",
   "ampliacion_separada": "Board-approved scope expansions do not count as overruns, yet they averaged {pct} of budget. Expand the same way and this project would cost {costo}."
  },
  "errores": {
   "falta": "Enter {campo}.",
   "no_es_numero": "{campo} must be a number.",
   "muy_chico": "{campo} must be at least {limite}.",
   "muy_grande": "{campo} cannot exceed {limite}.",
   "tasa_en_puntos": "Enter {campo} as a percentage, like 15 instead of 0.15.",
   "falta_pago": "If there is a loan, enter the monthly payment, or the number of payments and interest rate.",
   "anterior_sin_datos": "Past project ({nombre}) is missing both timeline and cost. Enter at least one of them.",
   "etapa_con_credito": "The first phase includes a loan, but the full project does not. Enter the full project's loan first.",
   "mayor_que_cero": "{campo} must be greater than zero.",
   "formato": "The case file has “{campo}” in a format we cannot read. Expected: {esperado}."
  },
  "campos": {
   "anteriores": "at least one past project",
   "anteriores.meses_plan": "the planned timeline for past project",
   "anteriores.meses_real": "the actual timeline for past project",
   "anteriores.costo_plan": "the planned cost for past project",
   "anteriores.costo_real": "the actual cost for past project",
   "anteriores.ampliacion": "the scope expansion cost for past project",
   "anteriores.meses_ampliacion": "the scope expansion time for past project",
   "proyecto.meses": "the project timeline",
   "proyecto.costo": "the project cost",
   "proyecto.deja_al_mes": "the project's monthly cash flow",
   "caja.hoy": "today's cash balance",
   "caja.minimo": "the minimum cash balance",
   "caja.operacion_al_mes": "the monthly cash flow from current operations",
   "credito.monto": "the loan amount",
   "credito.comision_pct": "the loan origination fee",
   "credito.primer_pago": "the first payment month",
   "credito.pago_al_mes": "the monthly loan payment",
   "credito.pago_en_gracia": "the monthly grace-period payment",
   "credito.numero_pagos": "the number of loan payments",
   "credito.tasa_anual_pct": "the annual interest rate",
   "salidas.monto": "the amount for cash outflow",
   "salidas.mes": "the month for cash outflow",
   "etapa.costo": "the phase cost",
   "etapa.meses": "the phase timeline",
   "etapa.deja_al_mes": "the phase's monthly cash flow",
   "etapa.monto": "the phase loan amount",
   "etapa.pago_al_mes": "the phase's monthly payment",
   "etapa.otro": "that phase loan field"
  },
  "cuenta": {
   "hoy": "Starting cash",
   "aportacion": "Your contribution",
   "comision": "Bank fee",
   "sobrecosto": "Cost overrun",
   "operacion": "Current operations ({meses})",
   "pagos": "First {mensualidades}",
   "queda": "Cash left in month {mes}",
   "pagos_uno": "First monthly payment",
   "pagos_gracia": "Loan payments (with grace)",
   "credito": "Loan received",
   "obra": "Project spend to date",
   "deja": "Project operating ({meses})",
   "salida": "Other payment"
  },
  "sin_nombre": "that payment",
  "y": " and ",
  "unidades": {
   "millones": {
    "uno": " million",
    "varios": " million"
   },
   "miles": {
    "uno": " thousand",
    "varios": " thousand"
   },
   "pesos": {
    "uno": "",
    "varios": ""
   }
  },
  "cuantos": {
   "meses": {
    "uno": "month",
    "varios": "months"
   },
   "proyectos": {
    "uno": "project",
    "varios": "projects"
   },
   "mensualidades": {
    "uno": "monthly payment",
    "varios": "monthly payments"
   }
  },
  "uno": {
   "veredicto": {
    "aguanta": "Your cash holds. If this goes like your past project, it starts operating in month {abre} and cash never drops below {minima} (month {mes}), against your {minimo} minimum.",
    "no_aguanta": "It works on paper, not if this goes like your past project: it starts operating in month {abre} and cash drops to {minima} in month {mes}, below your {minimo} minimum.",
    "sin_caja": "If this goes like your past project, it starts operating in month {abre} and costs {costo}. Add your cash data to see if it holds.",
    "no_aguanta_mismo_mes": "It works on paper, not if this goes like your past project: it starts operating in month {abre} with cash down to {minima}, below your {minimo} minimum."
   },
   "cambios": {
    "monto_maximo": "Based on your past project, the largest project your cash can handle is {peor}.",
    "posponer_alcanza": "Deferring {nombre} is enough: cash never drops below {minima}, against your {minimo} minimum.",
    "posponer_no_alcanza": "Deferring {nombre} alone is not enough: cash drops to {minima}, below your {minimo} minimum.",
    "primer_pago_alcanza": "Moving the first payment {meses} (to month {primer_pago}) is enough: cash never drops below {minima}, against your {minimo} minimum.",
    "primer_pago_no_alcanza": "Moving only the first payment {meses} (to month {primer_pago}) falls short: cash drops to {minima}, below your {minimo} minimum.",
    "juntos_alcanza": "Moving the first payment {meses} and deferring {nombre} holds: cash never drops below {minima} ({minimo} minimum).",
    "juntos_no_alcanza": "Moving the first payment {meses} and deferring {nombre} falls short: cash drops to {minima} ({minimo} minimum).",
    "etapa_aguanta": "Phase one at {costo} holds: cash never drops below {minima}, against your {minimo} minimum.",
    "etapa_no_aguanta": "Phase one at {costo} still falls short: cash drops to {minima}, below your {minimo} minimum."
   },
   "supuestos": {
    "historia_se_repite": "We assume this project turns out the same way as your past project.",
    "retraso_en_meses": "We count the delay directly in months because this plan has a similar length to your past one ({plan_promedio}).",
    "retraso_en_proporcion": "Since this plan ({meses}) differs from your past project ({plan_promedio}), we apply the delay as a percentage: {pct} of the timeline.",
    "extra_de_tu_caja": "We assume the cost overrun ({monto}) comes out of your cash and the bank will not lend more.",
    "no_mejora_el_plan": "Your past project finished early or under budget, yet we still assume this one will not finish early or cost less than planned.",
    "sin_dato_de_tiempo": "Your past project has no timeline data, so we assume you finish on schedule. Add its timeline to adjust the date.",
    "sin_dato_de_costo": "Your past project has no cost data, so we assume you stay on budget. Add its cost to adjust the estimate.",
    "sobrecosto_sin_separar": "We count the entire overrun as a miss. If the board chose to expand your past project, enter that expansion amount to separate it."
   },
   "avisos": {
    "pocos_proyectos": "With only one past project, you cannot see how badly things can go. Add at least two more.",
    "mucho_mas_grande": "This project ({costo}) is over twice your past project ({mayor}). One smaller project is not enough to gauge the risk at this scale.",
    "pagas_antes_de_abrir": "You make {mensualidades} ({monto}) before the project brings in cash; it starts operating in month {abre}.",
    "ampliacion_separada": "What the board chose to expand on your past project ({pct}) does not count as an overrun. Expand the same way and this project would cost {costo}."
   }
  }
 }
}
