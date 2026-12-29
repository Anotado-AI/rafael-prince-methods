# Qué pedir, qué preguntar y qué delata la respuesta

## Orden

Empieza siempre por los documentos. Después entrevista a almacén y tesorería, luego al contralor y al director comercial, y deja al dueño para el final. Con los clientes se habla cerca de la firma, con permiso del vendedor, y los escoge el comprador. El cliente cuya permanencia es condición para cerrar va primero. Si el vendedor solo ofrece tres nombres, pregunta por los que dejó fuera.

Casi nadie en la empresa sabe que está en venta. Antes de cada entrevista, acuerda con el vendedor cómo explicar la visita, sin mentir. Pide siempre un hecho reciente y no una opinión: pregunta «¿cuál fue el último cliente que se fue?» y no «¿se han ido clientes?».

## Preguntas

Nunca cambies el precio por una respuesta suelta: confírmala primero con un documento. La última columna indica a dónde va cada hallazgo en `caso.json`. Si todavía no hay oferta, lo que marca `precio` se corrige directo en `ebitda`.

| A quién | Pregunta | Lo que delata | Lo que lo confirma | Qué cambia |
|---|---|---|---|---|
| Contralor | ¿Qué ajuste del último cierre no te gustó hacer? | Silencio, o que diga «eso lo pidió el director» | Pólizas manuales de los últimos cinco días de cada mes | `precio` si se hace cada año |
| Contralor | ¿Qué gastos de la lista de extraordinarios ya están en el presupuesto del próximo año? | Cualquiera que aparezca ahí | Presupuesto por cuenta | `precio` |
| Contralor | De las máquinas compradas en los últimos cinco años, ¿qué fue para vender más y qué para seguir igual? | Que todo se reporte como ampliación, o que las compras bajen cada año | Registro de altas y bajas de activo fijo, con facturas | La inversión anual de `--sola` |
| Contralor | ¿Cuántas balanzas complementarias mandaste al SAT y por qué? | Que diga «ninguna» cuando los acuses dicen otra cosa | Acuses del SAT | Se revisa el periodo completo |
| Tesorería | ¿A quién le pagaste tarde el mes pasado? | Que retrasan pagos para inflar la caja | Antigüedad de saldos por proveedor | Capital de trabajo |
| Tesorería | ¿Qué pagos haces solo porque los pide el dueño? | Gastos personales, préstamos o pagos a empresas de la familia | Estados de cuenta y deudores diversos | Los gastos salen del EBITDA y los préstamos se cobran o se descuentan al cierre |
| Tesorería | ¿Quién es aval ante el banco? | El dueño, en todas las líneas | Contratos de crédito | No mueve el precio máximo, pero hay que liberar esos avales al cierre y sumar el costo del crédito nuevo al financiamiento de la compra |
| Director comercial | ¿Qué cliente compra hoy menos que hace un año, y desde qué mes? | Que responda «todos van bien» | Pedidos mensuales por cliente | `precio`, con lo que deja ese cliente después de costos variables |
| Director comercial | Si el dueño se va el lunes, ¿a qué clientes hay que llamar ese día? | Qué clientes compran por el dueño y no por la empresa | Quién autorizó los últimos descuentos | `garantia`, o `condicion` si es el cliente principal |
| Director comercial | ¿Qué acuerdos manejan con clientes que no están en su contrato? | Bonificaciones, devoluciones o precios congelados | Notas de crédito posteriores al cierre del año | `precio` |
| Jefe de almacén | ¿Qué mercancía ya está facturada pero sigue aquí? | Ventas sin entrega | Factura contra remisión firmada | Se quita del EBITDA |
| Jefe de almacén | ¿Qué producto no se ha movido desde que llegaste? | Inventario que en libros vale completo | Últimos movimientos por artículo | Se resta del capital de trabajo (`faltante`), o va a `precio` si pasa cada año |
| Jefe de planta | ¿De qué año es cada máquina y cuánto dura una nueva? | Máquinas que ya cumplieron su vida útil sin presupuesto de reemplazo | Placas de las máquinas y cotización de una nueva | La inversión anual de `--sola`, y lo ya vencido se suma a `deuda` |
| Jefe de planta | ¿Qué máquina te preocupa y qué reparación pediste y no te autorizaron? | Mantenimiento aplazado | Bitácora de paros y cotización del proveedor | Se suma a `deuda` |
| Jefe de almacén | En el último incendio, robo o inundación, ¿qué se perdió y qué se ha repuesto? | Daños sin reparar o siniestros que ya habían ocurrido | Póliza, ajuste del seguro y pagos | `nada` si ya se pagó, lo pendiente se suma a `deuda`, y va a `precio` si ya había pasado antes |
| Clientes | Si cambia el dueño, ¿qué necesitan para renovar su contrato? | Que no han decidido, o que ya hablan con otro proveedor | Contrato renovado o renuncia por escrito a terminarlo | `condicion` si es el cliente principal |
| Clientes | ¿A quién buscan cuando algo sale mal? | El nombre del dueño | Quién atiende la cuenta | `garantia`, o `condicion` si es el cliente principal |
| Clientes | ¿Quién más les cotizó este año y por qué? | Un cambio que la empresa no conoce | Volumen de los últimos seis meses | `garantia` |
| Clientes que se fueron | ¿Cuándo decidieron dejar de comprarles y a quién se lo avisaron? | Que la empresa ya lo sabía y no lo contó | Correos y fecha del último pedido | `precio`, y obliga a volver a comprobar lo demás que dijo el vendedor |
| El dueño | ¿De quién es el inmueble y cuánto le cobrarías de renta a un tercero? | Renta familiar por debajo o por arriba del mercado | Contrato de arrendamiento y avalúo de rentas | `precio`, por la diferencia |
| El dueño | ¿Qué vas a hacer el año que entra? | Planes en el mismo giro, o prisa sin explicación | Lo que acepta firmar | `garantia` y contrato de no competencia |
| Responsable de una mejora | ¿Me firmas tu presupuesto con el ahorro ya descontado? | Acepta la meta de palabra, pero no en el presupuesto | Presupuesto firmado | Baja lo que suma esa razón |

## Documentos que más cambian el precio

- **Balanzas mensuales de tres años** y su acuse de envío, incluidas las complementarias.
- **Registro de facturas del SAT** (metadata), emitidas y recibidas, descargado con la opción «Todos» para ver las canceladas. Bájalo al empezar la revisión y otra vez antes del cierre, porque cualquier cambio entre una descarga y otra es un hallazgo. Quita toda venta cancelada que no tenga una factura nueva en su lugar y resta las notas de crédito: completas si son descuento o bonificación, y solo por su margen si la mercancía regresó y todavía se puede vender. Si no sabes cuál es el caso, réstalas completas y acláralo. El portal conserva cinco ejercicios y el año en curso.
- **Facturas de cada proveedor «extraordinario»**, buscadas por RFC en los últimos cinco años.
- **Presupuesto del próximo año**, por cuenta.
- **Venta y margen por cliente**, tres años, mes por mes.
- **Contratos de los veinte clientes y proveedores mayores**, revisando cambio de control, cesión, exclusividad y terminación.
- **Cuentas por cobrar, inventario y proveedores de 24 meses**, junto con los pagos a proveedores de los últimos 90 días.
- **Contratos de crédito, arrendamiento y factoraje**, con sus avales.
- **Nómina timbrada**, cuotas de seguridad social, participación de utilidades y juicios laborales.
- **Contratos con partes relacionadas**, su estudio de precios de transferencia y sus declaraciones.
- **Registro de activo fijo**, con altas y bajas de cinco años y sus facturas, marcando qué fue ampliación. Como referencia de un giro, nueve fabricantes de envases que no crecían invirtieron cada año entre 3.2% y 8.1% de sus ventas, con la mitad arriba de 4.9% y la mitad abajo.
- **Lista de máquinas y vehículos**, con año de compra, horas de uso y costo de uno nuevo.
- **Bitácora de mantenimiento**, reparaciones rechazadas y compras de equipo que se pidieron pero no se autorizaron.

Lleva una lista con fecha de todo lo que pediste y no ha llegado. Lo que falta también va en la nota para el consejo.

## Palabras que piden revisión

Único, no recurrente, extraordinario, transición, integración, proyecto especial, normalizado, pro forma, anualizado, bajo requerimiento de inversión, inversión no recurrente y «según la administración».

- **«Anualizado»** es el ritmo de hoy multiplicado por doce, no dinero que ya entró a resultados.
- **«Bajo requerimiento de inversión»** casi siempre describe solo el último año. Pide cinco años y la edad de las máquinas.
- Suma los gastos extraordinarios **por año** y no por concepto. Si cada año aparece uno distinto por un monto parecido, en realidad el gasto se repite.

## Partidas que funcionan como deuda

Impuestos vencidos, bonos que se pagan al vender la empresa, indemnizaciones acumuladas, mantenimiento aplazado, máquinas que ya había que cambiar, factoraje con recurso, rentas vencidas, anticipos de clientes a los que no se les ha entregado y dividendos decretados sin pagar. Súmalas a `deuda` aunque el gasto ya haya pasado por el EBITDA, porque siguen pendientes de pago. Cada partida va en un solo lugar y ninguna se vuelve a contar en el capital de trabajo.

## En México, para el abogado y el fiscalista

- **Competencia.** Existen tres umbrales y el precio es solo uno (Ley Federal de Competencia Económica, artículo 86). Con la UMA de 2026 de $117.31, se necesita permiso si la compra pasa de $1,877 millones, si se adquiere 30% o más de una empresa con ventas o activos en México arriba de $1,877 millones, o si se compran en México activos o capital social por más de $868 millones cuando las partes tienen ventas o activos arriba de $4,692 millones. La UMA cambia cada febrero, así que actualiza las cifras. Sin permiso, la operación no surte efectos y hay multa.
- **Compradores extranjeros.** Desde el 20 de noviembre de 2026, un extranjero que vaya a tener, directa o indirectamente, más de 49% del capital de una empresa mexicana necesita antes autorización por seguridad nacional de la Comisión Nacional de Inversiones Extranjeras si se cumplen dos condiciones: que la empresa opere en un giro sensible (infraestructura de energía, transporte, salud, comunicaciones, minería, datos, sistemas digitales, aeroespacial o defensa; tecnologías críticas y productos de doble uso, civil y militar; insumos básicos y alimentos; datos personales y otra información sensible; o los giros parecidos que agregue la Comisión) y que sus activos superen el monto que la Comisión debe publicar a más tardar el 18 de mayo de 2027. Con activos por debajo de ese monto, pedir el permiso es voluntario (Ley de Inversión Extranjera, artículo 30 Bis).
- **Acciones o activos.** Con acciones, los impuestos viejos se quedan dentro de la empresa. Si el comprador adquiere los activos de un negocio en marcha, también responde por esos impuestos hasta por el valor del negocio (Código Fiscal de la Federación, artículo 26, fracción IV), y si solo compra activos sueltos, conviene preguntar si aplica. Al comprar activos, casi todo causa IVA y el crédito mercantil no se deduce.
- **Vendedor persona física.** El comprador residente en México retiene 20% de lo que paga por las acciones, salvo que el vendedor avise al SAT y un contador público inscrito dictamine que le toca pagar menos. Como el dictamen llega después del cierre, conviene pedir antes el aviso y el cálculo, y retener el dinero hasta recibir la copia. Esto no cambia el precio máximo, solo lo que recibe el vendedor.
- **Seguro de declaraciones y garantías.** Este seguro no cubre lo que el comprador ya sabía al firmar. Esos problemas se atienden en el precio o con una indemnización específica.
- **Daño que se repite.** Si el contrato no aclara que la indemnización cubre lo que se pierde todos los años, ni cómo se calcula, el vendedor solo pagará un año.
- **Pagos condicionados.** Casi la mitad nunca se llega a pagar. No cuentes ninguno al 100%.
