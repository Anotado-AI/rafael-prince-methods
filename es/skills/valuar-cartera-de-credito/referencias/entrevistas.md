# Preguntas para las entrevistas

Pide un caso concreto con folio y fecha, y compruébalo ese mismo día en el sistema. Entrevista a cada área por separado.

| Área | Pregunta | Respuesta que preocupa | Qué compruebas |
|---|---|---|---|
| Riesgos | ¿Cuántas fechas de pago se movieron el mes pasado, por la razón que sea? | «Aquí no damos prórrogas» | Cambios de fecha por mes y por usuario |
| Riesgos | ¿Cuándo cambió por última vez la definición de atraso? | «Fue solo un ajuste del sistema» | El atraso calculado con el calendario original |
| Riesgos | ¿A qué tipo de cliente le prestan hoy que hace dos años no aprobaban? | «A los mismos de siempre» | Los dos manuales de crédito y los aprobados por empleo, edad, patrón y estado |
| Riesgos | ¿Cuántos créditos aprobaron el mes pasado fuera de política y quién los autorizó? | «Son contados» | La lista de excepciones contra `como_se_aprobaron` |
| Riesgos | ¿Cómo vienen las cosechas? ¿Qué porcentaje de cada semestre llegó a 90 días de atraso en su primer año? | «Las nuevas todavía no maduran» | `cosechas`, comparando todas a la misma antigüedad |
| Cobranza | ¿Qué hacen el último día del mes con los créditos que están por caer en vencido? | «Les recorremos la fecha» | Movimientos de los últimos tres días del mes, por usuario |
| Cobranza | ¿Nos pueden compartir la lista de atrasados enviados a despachos y marcarle a uno juntos? | Trae créditos que la base reporta al corriente | La lista contra la base del mismo día. Llamar a clientes al corriente antes de su fecha es normal |
| Cobranza | ¿Un crédito con fecha de pago movida cuenta para el bono del área? | «Sí, cuenta como al corriente» | El tabulador de bonos |
| Cobranza | ¿A qué créditos vencidos ya dejaron de llamarles y quién toma esa decisión? | «A todos se les marca» | El registro de llamadas contra `vencidos_por_llamadas`, y grabaciones de veinte |
| Originación | ¿Qué hacen cuando un cliente que ya tiene un crédito aquí pide otro? | «Le damos uno nuevo» | Cuánto dinero recibió de verdad. Menos de una mensualidad significa que solo pagó el atrasado |
| Originación | ¿Cuándo se le paga al promotor y qué pasa con su comisión si el cliente deja de pagar? | «En cuanto se deposita el crédito» | La tabla de comisiones y el atraso por promotor |
| Originación | ¿Quién autoriza una excepción de crédito y cómo se calcula su bono? | «El jefe de promotores» | La firma de cada excepción y el bono de quien autoriza |
| Sistemas | ¿Quién tiene permiso para mover una fecha de pago sin que entre dinero? | «Solo con un ticket», pero no hay registro de tickets | Quién capturó y autorizó cada cambio |
| Sistemas | ¿Nos pueden compartir el respaldo de la base de hace doce meses tal como cerró ese día? | «Ahorita te lo genero» | Que el saldo cuadre con lo reportado entonces |
| Sistemas | ¿Qué reportaron al buró de crédito cada mes? | «Eso sale en automático» | Archivos enviados en 24 meses contra el historial |
| Tesorería | ¿A qué cuentas bancarias llega la cobranza? | Primero dicen una y luego aparecen cuatro | La lista confirmada por el banco |
| Tesorería | ¿Hay algún acreedor o fondeador con derechos o garantías sobre estos créditos? | «Ya se está liberando» | La carta de liberación |
| Contabilidad del vendedor | ¿Cuánto tienen reservado para estos créditos y en cuánto los traen en libros? | Una reserva chica con mucho vencido, o «eso lo ve el auditor» | Balance y estados financieros dictaminados. Si es entidad regulada, lo reportado a la CNBV |
| Contabilidad del vendedor | ¿Han castigado, vendido o recomprado créditos de esta cartera en los últimos doce meses? | «Solo lo normal» | Las pólizas de castigo contra los folios que ya no aparecen |
| Quien va a cobrar | ¿Quién va a cobrar desde el día siguiente a la firma, con cuánta gente y hasta cuándo? | «Eso lo vemos ya después» | Nombres, contrato de servicio y cuota mensual |
| Quien va a cobrar | ¿Qué cambia para el cliente: cuenta de depósito, referencia, despacho o día de pago? | «Nada, todo sigue igual» | La cuenta de depósito y el convenio con cada patrón |
| Quien va a cobrar | ¿Cómo y cuándo se le avisa a cada cliente que ahora paga a otra cuenta, y quién guarda la constancia? | «Les mandamos un mensaje» | El formato, la fecha y la constancia de cada aviso |

Haz la misma pregunta a todas las áreas: «¿Cuántas fechas de pago movieron el mes pasado?». Muchos no le dicen prórroga. Si salen tres números distintos, pide el registro completo.

A Contabilidad pregúntale por las reservas antes de que sepa tu precio, y no se lo digas.

Para cada respuesta anota quién la dio, la fecha, la frase exacta y si ya la comprobaste.
