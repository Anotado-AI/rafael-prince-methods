# Qué da cada documento y en qué engaña

## Lista de precios y facturas

- **La lista no es lo que cobras.** Réstale todo lo que se da siempre: volumen, pronto pago, flete, exhibición permanente. Las promociones con fecha no se restan aquí.
- **Compara la lista contra tres facturas recientes.** Si no coinciden, manda la factura.
- **Revisa las unidades.** Una lista por caja, una venta por pieza y un costo por kilo no se pueden restar entre sí.

## Hoja de costos

Pide «lo que cuesta producir y entregar una pieza más». Casi siempre llega el costo completo.

| Entra | No entra |
|---|---|
| Material, envase, energía de la máquina, flete, comisiones, lo que se le da a cada cliente | Renta, sueldos fijos, depreciación, oficinas |

Si el costo viene junto y nadie lo separa, quita lo que se pagaría igual vendiendo la mitad. Apúntalo como supuesto.

**Cuando sube un material,** el costo sube solo por la parte que pesa ese material. Si la resina subió 18% y es $600 de un costo de $1,560, el costo subió $110. Compruébalo con facturas del proveedor de antes y después, no con una noticia.

## Correo o solicitud del cliente

Separa lo que **pide** (monto, sobre qué piezas, precio, fechas, día límite) de lo que **afirma**. Revisa en otro documento cada frase que sostenga el monto:

- **«Es la misma promoción de la vez pasada».** Mira en el convenio si se pagó sobre compra o sobre venta. Cambia todo.
- **«Subió 80% por el precio».** Ahí se juntan el precio, la exhibición y lo que la gente compró por adelantado. `medir` separa los tres.
- **«Ustedes ponen $12 y nosotros $5».** Quítale el IVA a la rebaja de la tienda antes de aceptar la cuenta.
- **«Si suben, me voy».** Calcula lo que le cuesta irse: moldes, pruebas, permisos, inventario, días parado.
- **«La otra marca ya aceptó».** No lo puedes comprobar y no debes usarlo. Si trae precios o planes que el competidor no ha publicado, déjalos fuera del caso, no los repitas y sugiere que lo vea un abogado.

## Convenio o contrato

Busca seis cosas y copia las palabras exactas:

1. **Sobre qué se paga.** «Sobre compra» paga lo que el cliente adquiere; «sobre venta», lo que pasa por la caja.
2. **Qué detiene el pago si el precio no baja.** «Procurará reflejar» no detiene nada.
3. **Si promete un margen.** Busca margen, compensar, complementar o ajuste. Puede costar más que toda la oferta.
4. **Cómo se cambia el precio.** Cuántos días de aviso, por escrito o no, y si hay un tope o una fórmula.
5. **Quién es dueño de moldes, equipos o diseños.** Es parte de lo que le cuesta cambiarse.
6. **Qué día vence y si se renueva solo.** Calcula la fecha y ponla en tu respuesta.

## Notas de crédito y facturas del cliente

- **Busca la misma promoción cobrada dos veces,** con dos claves o en dos documentos.
- **Liga cada cobro a un acuerdo firmado.** El que no lo tenga se reclama aparte, con folio y monto.
- **Cabecera, isla, folleto y demostradoras** muchas veces llegan como factura del cliente y se pagan del presupuesto de mercadotecnia. Pídelas: no salen en las notas de crédito.

## Ventas

| Para saber | Hace falta | Comando |
|---|---|---|
| Qué provocó una promoción | Tienda, semana, piezas y precio cobrado. Mejor con exhibición y existencia | `medir ventas.csv` |
| Quién se fue con un aumento | Cliente, mes y piezas, desde dos años antes del aumento (con año y medio alcanza). Si el programa avisa que no tiene contra qué comparar, no uses esa cifra. Mejor con giro o tamaño | `medir ventas.csv --desde fecha` |
| Cuánto te quitó un competidor | Lugar, mes y clientes, también de los lugares donde no abrió | `medir ventas.csv --desde fecha --donde "Lugar=Centro"` |

- **Una tienda sin producto parece una tienda donde el precio no funcionó.** Si no hay existencias, pídelas antes de concluir.
- **La temporada se confunde con el precio.** Por eso el guion compara contra los que no cambiaron o contra los mismos meses del año anterior. Si no tiene con qué comparar, lo dice: toma ese dato con cuidado.
- **Lo que el cliente compra no es lo que vende.** Si compró mucho más, llenó su bodega con tu descuento.
- **Un cliente grande que se va por calidad o por crédito no se fue por el precio.** El guion señala a los que bajaron más de la mitad. Pregunta por qué antes de contarlos.
- **Pocas tiendas o un solo evento no alcanzan para estar seguro.** Va como supuesto aunque salga de un archivo.

## Cotizaciones

- Puedes usar una cotización del competidor que te enseña tu cliente si él la recibió y te la da por su cuenta para negociar. No se la pidas al competidor ni intercambies precios con él, tampoco por medio del cliente. Revisa si trae flete, plazo de pago, cantidad mínima y vigencia: casi nunca es comparable renglón por renglón.
- Una cotización de moldes, equipo o pruebas dice cuánto le cuesta a tu cliente cambiarse.

## Lo que se ve del competidor

Precios en la calle, letra chica, anuncios de apertura, número de líneas o salones, vacantes, permisos y anuncios de renta. Tus clientes te pueden decir en cuánto tiempo les entrega. Suma la inscripción, la instalación y el flete a su precio: el volante enseña solo la parte barata.

## Pedidos cortos que sí contestan

- A Finanzas: «Costo de producir y entregar una pieza más, sin renta ni sueldos».
- A Compras: «Tres facturas del material: una de antes de que subiera y dos de después».
- Al cliente: «Venta por tienda y semana del producto, de tal a tal fecha, con piezas, precio cobrado y si tuvo cabecera».
- A cada vendedor: «De tus diez clientes más grandes, ¿cuáles ya le compran también a otro?».
- A quien visita clientes: «Foto de nuestro precio y del precio del competidor en diez lugares, el mismo día».
