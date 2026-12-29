# Las preguntas para los dueños

Escoge entre ocho y doce preguntas, primero las que más mueven el valor. Ancla cada una en cifras de esta empresa: «En marzo subieron 10% y se fue uno de cada cuatro clientes. ¿A quién le compran ahora?» exige una respuesta concreta, mientras «Háblenos de su competencia» solo produce un discurso.

La hoja de preguntas se manda a los dueños. No pongas en `pregunta` ni en `papel` tu precio máximo, tus sospechas ni el ahorro al unir ambas empresas. Eso va en `confianza` y `delata`, que solo aparecen en la nota.

| Tema | Pregunta | Da confianza | Delata un problema |
|---|---|---|---|
| Ventas | De lo que crecieron, ¿cuánto fue precio, cuánto los mismos clientes y cuánto clientes nuevos? | Tres cifras con su archivo | Los de antes compran menos |
| Ventas | ¿Qué clientes se fueron en tres años y a quién le compran hoy? | Lista con monto y motivo | «Ninguno importante» |
| Cliente grande | ¿Qué contrato hay, cuándo vence y qué rebajas ha pedido? | Un contrato vigente con fecha | Todo es de palabra |
| Dueño | ¿Quién más trata con los clientes grandes? | Varias personas con contrato | Solo quien vende |
| Ventaja | ¿Quién se fue la última vez que subieron el precio más que la inflación? | Fecha, porcentaje y nombres | «El mercado no aguanta otra alza» |
| Ventaja | ¿A nombre de quién están la marca, los permisos y los contratos? | De la empresa, con fecha de vencimiento | De un familiar, o terminan con la venta |
| Costos | ¿Cuánto pagaron por su insumo principal cada año y cuánto tardaron en pasarlo al precio? | Diez años con facturas | Venden en su mejor año |
| Utilidad | ¿Qué gastos e ingresos de este año no se repiten? | Lista con facturas | Solo los que suben la utilidad |
| Equipo | ¿Qué equipo hay que cambiar en tres años y cuánto cuesta? | Lista con edad y cotización | «Nada», aunque compran menos que antes |
| Bodega | ¿Qué inventario lleva más de un año sin moverse? | Lista con su valor | «Todo se vende» |
| Mejoras | ¿Por qué no han hecho ustedes esa mejora? | Una razón que se va con ellos | «No hemos tenido tiempo» |
| Plan | ¿Qué decían los presupuestos de tres años y qué pasó en realidad? | Desviaciones hacia ambos lados | Siempre quedan abajo |
| Precio | ¿Qué incluye el precio: deuda, caja, marca, locales? | Una lista por escrito | «Eso se ve en el cierre» |
| Personal | ¿Cuánto se debe por antigüedad, liquidaciones y demandas? | Un cálculo de un tercero | Nadie lo ha calculado |

Si la persona vende, son las preguntas que le harán: escríbelas igual y usa `confianza` y `delata` para que se prepare.

## Qué va en las otras partes de nota.json
- `negocio`: las tres oraciones del paso 1, con la cifra que mejor explica el negocio.
- `plan`: hasta seis promesas que no se sostienen, cada una con la ruta de su dato en el caso (`negocio.crece_cantidad_pct`, `efectivo.ebitda`, `efectivo.invierte_al_ano`, `mejoras.1.deja_al_ano`), lo que decía el plan en la misma unidad y qué papel lo contradice. Si no hay plan, `[]`.
- `condiciones`: tres como máximo. Si compra o entra como socio, anota lo que debe quedar firmado o comprobado antes de pagar. Si vende, tres razones con cifra para pedir más y, en `riesgos`, dos que harían bajar la oferta.
