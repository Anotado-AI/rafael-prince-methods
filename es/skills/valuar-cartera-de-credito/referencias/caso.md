# Datos que lee el motor

Acepta CSV y Excel, en archivos separados o en hojas del mismo libro. Si una tabla viene en varios archivos, pásalos todos juntos. Reconoce los nombres de columna usuales en español e inglés.

| Tabla | Un renglón por | Indispensable | Ayuda mucho |
|---|---|---|---|
| Créditos | crédito | folio, saldo de capital, mensualidad, días de atraso | tasa anual, plazo, apertura, importe otorgado, cliente, tipo de empleo, patrón, estado, `canal`, `excepcion`, `llamadas`, `contactos` |
| Historial | crédito, con una columna por mes (`2026-11`) | folio y días de atraso de cada mes | `L` si el cliente terminó de pagar o cerró con un arreglo, `C` si se castigó; 24 meses o más, con los que ya no existen |
| Pagos | depósito del banco | folio, fecha y monto | quién ordenó el depósito (`ordenante`) |
| Expedientes, cuando ya los revisaste | crédito revisado | folio y al menos dos documentos: `ine`, `contrato_firmado`, `pagare`, `transferencia`, `domicilio` | los cinco documentos, cada uno con `bien`, `leve` o `grave` |

El saldo es solo capital. Si el vendedor mezcla intereses, comisiones o IVA, pide que los separe.

Cuatro columnas de la lista de créditos sirven para las revisiones de llamadas y de aprobación. Pídelas también para los créditos que ya se cerraron, porque con ellos se compara:

- `canal`: por dónde entró el crédito, como sucursal, promotor o en línea.
- `excepcion`: qué regla no cumplía el cliente cuando le aprobaron el crédito. En blanco quiere decir que las cumplía todas.
- `llamadas` y `contactos`: cuántas veces le marcaron por atraso y cuántas contestó. En blanco cuenta como cero llamadas; si el registro no cubre un crédito, anótalo, porque no es lo mismo que no haberlo buscado.

En `expedientes.csv` califica los cinco documentos de cada crédito. El motor calcula la proporción de fallas solo con los expedientes que tienen todos sus documentos revisados. Si un documento queda en blanco o no se puede leer, el motor avisa y no cuenta ese expediente. Si ese expediente ya tiene una falla grave, lo lista aparte con su folio en `folios_graves_incompletos`: pide igual que el vendedor recompre ese crédito o lo saque de la venta. Si al archivo le falta la columna de un documento, el motor avisa cuál y sigue con los demás. Un folio repetido cuenta una vez, y el motor avisa si sus copias no coinciden.

## Avisos

| Aviso | Qué significa | Qué pides |
|---|---|---|
| `sin_historial` | Falta el atraso de cada mes y no hay precio | Atraso mes por mes, 24 meses o más |
| `sin_pagos` | No se comprobó nada y no hay precio | Estado de cuenta donde llegan los pagos, con referencias y de los mismos meses que el historial |
| `solo_sobrevivientes` | Faltan los créditos pagados y los castigados, y no hay precio | La base completa como estaba hace 12 y 24 meses |
| `meses_sin_deposito:n` | En n meses casi no hay depósitos y ahí se le creyó al vendedor | El estado de cuenta de esos meses |
| `pagos_sin_folio` | No se sabe a qué crédito corresponde cada depósito | La relación de cada depósito con su folio |
| `sin_ordenante` | El archivo no dice quién depositó, así que no prueba que el dinero llegó al banco ni que lo puso el cliente | Estados de cuenta, directo del banco |
| `atraso_sin_leer:x, y` | El motor no entiende esas palabras del historial y las dejó en blanco | Qué quiere decir cada una. Cámbialas en una copia por días de atraso, `L` o `C` |
| `documento_sin_leer:x, y` | El motor no entiende esas palabras de los expedientes y dejó esos documentos sin revisar | Qué quiere decir cada una. Cámbialas en una copia por `bien`, `leve` o `grave` |
| `expediente_incompleto:n` | A n expedientes les falta revisar algún documento y no cuentan en la muestra | Los documentos que faltan, con fecha límite. Para los que ya tienen una falla grave, la recompra o que salgan de la venta: `folios_graves_incompletos` los nombra |
| `falta_documento:x, y` | El archivo de expedientes no trae la columna de esos documentos. El motor sigue con los demás y no puede verificar si esos fallan | Esos documentos. Agrega su columna en una copia y vuelve a correr el motor. Mientras llegan, di en la nota cuáles quedaron sin revisar |
| `expediente_repetido:n` | n folios vienen repetidos en los expedientes y sus copias no coinciden. Cada uno cuenta una vez, con la falla más grave de sus copias. Los folios salen en `folios_repetidos_distintos` | Cuál copia es la correcta. Deja solo esa y vuelve a correr el motor |
| `expediente_sin_credito:n` | n folios de los expedientes no están en la lista de créditos y no cuentan en la muestra | Que los folios estén escritos igual en los dos archivos. Si están bien, la lista a la que pertenecen esos créditos |
| `saltos_de_atraso:n` | n créditos se atrasan más de una mensualidad en un solo mes, como pasar de 30 días a vencido, o se castigan sin haber vencido. En un mes solo vence una mensualidad: el historial está mal armado, alguien movió fechas o hubo un castigo anticipado | El historial original de esos créditos y quién cambió cada fecha. Los primeros quince folios salen en `saltos_en_el_historial` |
| `saldo_con_intereses` | La columna del saldo parece traer intereses o IVA | El saldo de capital por separado |
| `saldo_de_mas:x` | El saldo del crédito típico es x% más alto que el capital que le toca por calendario. Si trae intereses, el valor sale alto en la misma proporción | El saldo de capital por separado, y vuelve a correr el motor con él |
| `iva_en_la_mensualidad` | La mensualidad ya trae el IVA de los intereses. El motor lo quita de lo que cobra el comprador, porque va al SAT | Nada, pero dilo en el anexo. Revisa que el saldo no traiga IVA |
| `liquidados_sin_deposito:n` | n créditos aparecen como pagados y no entró dinero suficiente. El motor no los cuenta como pagados | El comprobante del último pago de cada uno |
| `historial_corto:n` | Solo hay n meses de historial. Con menos de 24, los clientes con prórrogas viejas se confunden con los que siempre pagaron | Los meses anteriores |
| `columnas_sin_usar:a, b` | El motor no reconoció esas columnas | Nada: cambia el nombre en una copia si hacen falta |
| `depositos_repetidos:n` | n depósitos venían en dos archivos y se contaron una vez | Nada, solo anótalo |
| `meses_faltantes` | Hay huecos entre meses | Los meses que faltan |
| `historial_sin_credito:n` | n créditos del historial dejaron de aparecer sin decir si se pagaron o se castigaron | Si se vendieron, se castigaron o se quitaron |
| `credito_sin_historial:n` | n créditos vivos están en la lista y no en el último mes del historial. Cuentan con el atraso de la lista, sin comprobar | El historial de esos créditos |
| `atraso_no_cuadra:n` | El atraso de hoy no es el del último mes | Una explicación por folio |
| `folio_repetido:n` | Folios repetidos | Si es el mismo crédito dos veces |
| `sin_tasa`, `tasa_rara:n` | Falta la tasa y el motor usó 36% al año, o trae un dato imposible y usó la de en medio | La tasa de cada contrato. Agrégala en una copia y vuelve a correr el motor |
| `coma_decimal:x\|a\|b` | En la columna x la coma es el punto decimal: el motor leyó a como b, y así leyó toda la columna | Nada, si b es correcto. Si no, corrige el archivo en una copia |
| `punto_de_miles:x\|a\|b` | Todas las cifras de la columna x traen tres dígitos después del punto. El motor leyó a como b, con punto decimal | Si el punto separa miles. En ese caso quítalo en una copia y vuelve a correr |
| `mensualidad_no_alcanza:n` | La mensualidad no cubre los intereses | La tabla de pagos |
| `pagos_despues_del_corte:n` | Cobraron después del corte | Que entreguen ese dinero al cierre |
| `deposito_mayor:x` | Entre quienes siguieron al corriente, lo que se deposita al mes suele ser x% más que la mensualidad | Si es el IVA de los intereses |
| `mismo_ordenante:n` | n cuentas pagan por diez clientes o más y no coinciden con el patrón registrado. Sus nombres salen con `--detalle` | De quién es cada cuenta. El paso 3 dice cuáles se quitan con `--excluir` mientras contestan |

## Órdenes del motor

- `--precio 90000000` y `--tasa 0.24`: precio que piden y rendimiento anual que exige el comprador.
- `--gastos 1500000`: costos adicionales de la compra. Se restan de los tres valores y de la contraoferta, y bajan el rendimiento. Se guardan en el caso.
- `--costo 42`: pesos al mes que cobra quien administra por crédito al corriente. En los atrasados sube en la misma proporción.
- `--comision 0.18`: parte de lo recuperado de un vencido que se queda quien cobra.
- `--administra 0.1624`: parte de toda la cobranza que se queda quien cobra, con IVA. Si cotizan una sola cuota sobre toda la cobranza, agrega `--costo 0 --comision 0`; sin eso el motor resta además su costo por crédito y su comisión de 25% sobre lo recuperado de vencidos.
- `--detalle`: todo lo que se explica abajo, en JSON. Pasa los cuatro archivos para que traiga también los expedientes.
- `--expediente 23018`: un crédito mes por mes, con lo que reportó el vendedor, lo que se depositó y el atraso que queda.
- `--firma 2027-01-22`: cuánto vale la cartera ese día si el vendedor se queda lo cobrado desde el corte. Córrelo aparte, sin `--caso`.
- `--sanos 0.1` y `--traspaso 0.3`: qué parte de los clientes al corriente se atrasa en cada uno de los dos primeros meses, y qué parte de los atrasados que se habrían puesto al corriente deja de hacerlo durante cuatro meses, por el cambio de quien cobra.
- `--excluir "NOMBRE"`: no cuenta los depósitos de ese ordenante. Usa el nombre exacto de `mismo_ordenante` y repítela para varios. El valor con el reporte del vendedor no cambia.
- `--sortea 59`: folios al azar para pedir expedientes. Imprime una semilla; con `--semilla` salen los mismos.
- `--revisados 59 --graves 2`: resultado de la muestra al azar, sin contar los expedientes pendientes. `expedientes.md` dice qué hacer con los de créditos ya vencidos.
- `--caso caso.json`: guarda el caso. No trae nombres ni teléfonos, pero sí folios, saldos por revisar y tus notas: léelo antes de compartirlo. `python3 motor/motor.py caso.json` lo vuelve a abrir.

## Qué dice `--detalle`

- `cotejo_doce_meses`: por atraso, cuántas veces lo hubo (`veces`), cuántos volvieron al corriente (`mejora`), cuántos sin las mensualidades completas (`sin_dinero`) y cuántos se pagaron con otro crédito (`credito_nuevo`). Quien solo abonó algo cuenta en `sin_dinero`. A veces ese abono lo hace el propio vendedor para que el crédito parezca al corriente.
- `perdida_esperada`: con el reporte del vendedor y con los depósitos, cuántos créditos terminan de pagar (`pagan`) y cuántos no (`pierden`, con los que ya están vencidos). `expuesto` es el capital que deberán al dejar de pagar y `pierde`, lo que de ahí no se recupera. No resta el gasto de cobranza ni trae los pesos a valor de hoy.
- `saltos_en_el_historial`: cuántos créditos se atrasan más de una mensualidad en un mes (`brincan`) o se castigan sin haber vencido (`castigados_antes`). Lo normal es cero, como en el ejemplo.
- `como_se_aprobaron` y `vencidos_por_llamadas`: se explican en `llamadas_y_aprobacion.md`. Salen vacíos si la lista no trae sus columnas.
- `expedientes_revisados`: el resultado de `expedientes.csv`. `tope` es el precio máximo si el vendedor no recompra los de falla grave: en el ejemplo, $83.7 millones. Incluye créditos que ya están vencidos, y `expedientes.md` dice cómo comprobar si eso cambia la cuenta. Si hay expedientes sin terminar que ya tienen una falla grave, `graves_incompletos` dice cuántos son y `folios_graves_incompletos`, cuáles; no entran en `falla` ni en `tope`.
- `calendario`: créditos que hoy aparecen al corriente y deben más mensualidades de las que tocan por su apertura y su plazo. No usa los depósitos. En el ejemplo señala 323 créditos, casi los mismos 337 que salen con prórroga al cotejar con el banco. `de_mas` es lo que sobra en el saldo del crédito típico.
- `liquidados_sin_deposito`: folio y mes de cada crédito que aparece como pagado sin que entrara dinero suficiente.
- `mismo_ordenante`: cada cuenta que paga por diez clientes o más: cuántos depósitos, por cuántos créditos, cuánto dinero, `desde` qué mes y qué parte fue a créditos atrasados (`a_atrasados`, donde 1 es todo).
- `creditos_tocados`: créditos vivos con dinero que no puso el cliente. `con_depositos_excluidos` son los que recibieron dinero de las cuentas que quitaste; `liquidaron_a_un_atrasado`, los que nacieron para pagar otro. `sin_repetir`, `deben` y `parte_del_saldo` los juntan.
- `creditos_por_revisar`: créditos vivos a los que les quitaron un atraso sin que entrara el pago completo. Cubre todo el historial, por eso son más que los del cotejo. El tipo `nace` es un crédito nuevo con el que se pagó otro atrasado del mismo cliente.
- `recaidas`: de los clientes que fallaron después de una prórroga hace seis meses o más, cuántos volvieron a pagar aunque fuera por un tiempo (`retomaron`), cuántos liquidaron, se castigaron o siguen vencidos. En el ejemplo fallaron 1,024 y volvieron a pagar 18. `sin_la_regla_de_prorroga` es lo que valdría la cartera si esa falla contara como un atraso de 30 días. Si usaste `--excluir`, el atraso sale solo de pagos de clientes.
- `de_los_que_hoy_estan_al_corriente`: en dos años, qué parte deja de pagar (`vence`), qué parte deja de pagar después de pasar por 60 días (`por60`, ya incluida en la anterior) y qué parte termina de pagar (`termina`). Cuenta las mensualidades que le quedan a cada uno. `por_estado` dice qué parte queda al corriente un mes después, según su situación de hoy: al corriente, 30, 60 o 90 días de atraso.
- `margen_del_valor`: cuánto puede moverse el valor por el tamaño del historial (`historial`), por la suerte de cada cliente (`azar`) y por las dos cosas juntas (`junto`). Con el doble de `junto` hacia arriba y hacia abajo se cubre 95% de los casos.
- `despues_de_isr`: el rendimiento exigido y el del precio pedido, con ISR de 30% sobre lo que se gana cada mes.
- `patrones`: `parte` es la proporción del saldo y `si_deja`, lo que baja el valor si ese patrón deja de entregar los descuentos y todos sus créditos se vencen. Es el caso extremo: un retraso de un mes cuesta mucho menos. El motor no junta nombres parecidos: si una empresa viene escrita de tres maneras, unifícala en una copia.
- `cosechas`: de los créditos de cada semestre, qué parte llegó en su primer año a 90 días de atraso, se castigó o, en los datos cotejados, recibió una prórroga. Si los más nuevos caen más, el precio máximo sale alto. `cosechas_a_seis_meses` hace la misma cuenta con seis meses y alcanza a ver las más nuevas.
- `que_puede_salir_mal`: cuántos pesos quita cada riesgo, uno por uno. Trae dos cifras del cambio de quien cobra: si se atrasa 10% de los clientes al corriente en cada uno de los dos primeros meses, y si además deja de ponerse al corriente 30% de los atrasados que sí lo habrían hecho, durante cuatro meses.
- `prueba_doce_meses`: la cobranza del último año calculada con datos de un año antes, contra la real (`cobrado`). En el ejemplo se cobraron $73.0 millones. Con los depósitos la cuenta daba $73.3 y con el reporte del vendedor, $76.8. Lo que debía cada crédito hace un año se reconstruye con la lista de hoy y los pagos. Si tienes la lista de aquel día, compárala. Sale vacía si falta más de 10% de los créditos de entonces en la base de hoy, porque no se sabe cuánto debían. Compara el error con el doble de `junto` entre el valor: si es más grande, algo cambió en el último año y hay que encontrarlo antes de ofrecer.
- `que_tendrias_que_creer`: cuánto tendría que cambiar un solo supuesto para que el precio pedido dé el rendimiento exigido. Si `pide` sale vacío, ese supuesto no alcanza ni llevándolo al extremo.
- `de_mil_economias`: en cuántas de mil simulaciones se logra el rendimiento exigido pagando el precio pedido de contado y con la oferta, en cuántas se pierde dinero al precio pedido (`pierden_dinero`) y en cuántas se gana menos de lo exigido aunque se pague el precio máximo (`ganan_menos_si_pagas_el_tope`).
- `expedientes`: lo que capturaste con `--revisados` y `--graves`. `descuento` ya está restado del valor; `retencion` es lo que conviene retener hasta terminar de revisar.
- `maneras_de_cerrar`: lo que se gana al año con la economía como hoy (`rinde`) y en una recesión (`recesion`) si pagas el precio máximo de contado (`contado`), en `dos_pagos`, o `sin_prorroga`. Esta última deja fuera los créditos con prórroga. `fuera` dice cuántos son; `debe_fuera` y `vale_fuera`, cuánto deben y cuánto valen. `valor` es lo que valen los demás, e `igual`, lo que pagarías por ellos al mismo precio por peso de deuda que piden por todos. `de_mas` es lo que `igual` pasa de `valor`: si no es cero, a ese precio ya no se gana el rendimiento exigido. El precio máximo por los demás es `valor`. En el ejemplo `valor` es $82.8 millones e `igual`, $83.0, que rinde 23.6% y no 24%.
- `oferta`: `cierre` se paga el día del cierre. El segundo pago es `parte` de lo que se cobre, antes de gastos, arriba de `piso` en los 24 meses que siguen al corte, no a la firma, hasta llegar a `contingente`. `vale` es el valor hoy de los dos pagos si el segundo llega a su máximo: igual al valor de la cartera, o al precio pedido si es menor. No sumes `cierre` y `contingente` para compararlos con el precio máximo: en el ejemplo el segundo pago llega a $8.2 millones, pagados a los dos años, que hoy valen $5.3.

## Cuánto vale cada $100 según el atraso

Corre esta orden con la tasa del comprador:

```
python3 motor/motor.py creditos.csv historial.csv pagos.csv --tasa 0.24 --por-atraso
```

En el ejemplo, cada $100 valen casi $100 si el cliente está al corriente, $73 con 30 días de atraso, $52 con 60, $36 con 90, $45 con prórroga y $11 si ya venció.

## Supuestos del motor

Dilos en la nota o pide el dato real. Cobrar cuesta al mes $40 por un crédito al corriente, $85 en 30 días, $150 en 60, $220 en 90, $95 con prórroga y $70 vencido, más 25% de lo que se recupera de un vencido. La recesión va del mes 4 al 15: casi duplica el riesgo de que un cliente al corriente se atrase, reduce a la mitad los vencidos que llegan a un arreglo y baja 21% lo que pagan. Quien falla después de una prórroga cuenta como vencido hasta que pague tres meses seguidos. Los rendimientos son antes de impuestos, y los gastos de la compra son cero si no los pasas con `--gastos`. En las mil simulaciones el riesgo de atrasarse cambia al azar cada mes; en un mes malo se multiplica por 1.4.

## Lo que agregas a `caso.json`

No cambies las demás claves: salen del motor. En cada lista pon hasta cuatro renglones, el máximo que la app copia en su propia nota (la nota que redactas tú lleva máximo tres hallazgos y tres riesgos). Lo demás va en el anexo. Si no hubo entrevistas, deja esa lista vacía.

```json
"hallazgos": [{"que": "La tasa de 30 contratos no es la de la base", "fuente": "contratos.pdf, páginas 4 a 9"}],
"entrevistas": [{"quien": "Tesorería", "respuesta": "dijo que la cobranza llega a dos cuentas"}],
"peticiones": ["Tabla de pagos de esos 30 créditos, antes del 15 de marzo"]
```
