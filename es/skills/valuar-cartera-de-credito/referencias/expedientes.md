# Cómo revisar un expediente

Un expediente reúne los documentos de un crédito. Con ellos compruebas que el cliente existe, que recibió el dinero y que se le puede cobrar en un juicio.

Avisa cuántos expedientes vas a revisar, sin decir cuáles. Entrega los folios el día de la revisión, de preferencia en el archivo del vendedor. Si pide más días, pregunta en qué fecha sacaron cada expediente del archivo y avísalo en la nota. Con 59 al azar tienes 95% de probabilidad de ver al menos una falla, si la tiene uno de cada veinte. Con 200 ya puedes estimar qué parte de la cartera falla.

## Los cinco documentos

Una falla es leve si se arregla antes del cierre y hoy no impide cobrar. Es grave si hoy impide cobrar.

| Documento | Contra qué lo comparas | Leve | Grave |
|---|---|---|---|
| INE | Nombre, foto y firma del contrato, y la base de créditos | Está vencida | Es falsa, es de otra persona o no está |
| Contrato | INE y base: monto, tasa, plazo y mensualidad | Falta un anexo o un dato que el cliente puede completar | No está firmado, la firma no es del cliente, o las cifras no son las de la base y nadie lo explica |
| Pagaré | INE, contrato y que sea original | Falta un dato que se llena antes de cobrarlo. Pregunta a un abogado cuáles | No está, la firma no es del cliente, trae tachaduras o un error que exige firmar otro, lo tiene otro acreedor, o el vendedor compró el crédito sin endoso del dueño anterior |
| Transferencia | Cuenta a nombre del cliente y monto del contrato | El comprobante no trae el folio | No hay comprobante o el dinero salió a la cuenta de otra persona |
| Domicilio | Dirección de la base y del contrato | El comprobante es viejo | La dirección no existe |

Si falta el pagaré pero hay contrato firmado, pregunta a un abogado: el contrato con el estado de cuenta certificado también puede servir para demandar. Mientras contesta, cuenta como falla grave. El endoso a favor del comprador se firma en el cierre: si hoy no está, no es una falla.

Revisa además tres cosas que no van en `expedientes.csv`, porque son hallazgos y no fallas del documento:

- **Convenios y prórrogas.** Compáralos con el historial. Un convenio que la base no marca es una prórroga escondida.
- **Crédito nuevo que pagó otro atrasado.** Compara el cliente y el mes de apertura con la base y con `--expediente`. Pregunta cuánto dinero recibió de verdad el cliente.
- **Créditos que ya no se pueden cobrar.** Busca defunciones, demandas, fraude reconocido y créditos dados en garantía a otro acreedor.

Dos expedientes con la misma firma, el mismo teléfono o la misma foto son una señal de fraude. Detén la revisión y avisa: ahí ya no se trata de bajar el precio.

## Cómo capturarlo

Escribe un renglón por crédito de la muestra al azar en `expedientes.csv`:

```
folio,ine,contrato_firmado,pagare,transferencia,domicilio
20002,bien,bien,bien,bien,bien
20462,leve,bien,bien,bien,bien
27260,bien,bien,grave,bien,bien
```

Si algo no se lee, o el expediente dice «en trámite», pide el documento con fecha límite y deja esa casilla en blanco. El motor no cuenta el expediente en la muestra hasta que la llenes. En la nota va como pendiente. Si ya tiene una falla grave en otro documento, el motor lo lista aparte en `folios_graves_incompletos`: pide desde ahora que el vendedor recompre ese crédito o lo saque de la venta. La excepción es el pagaré «en trámite» porque lo tiene otro acreedor: es grave hasta que veas el original.

Pasa el archivo al motor junto con las otras tres tablas. `expedientes_revisados` cuenta los completos, los leves y los graves, y dice cuáles son. También da un `tope`, el precio máximo si toda la cartera falla igual que la muestra y el vendedor no recompra nada. En el ejemplo son $83.7 millones; anótalo en la nota junto al precio máximo de $86.3 millones, que supone la recompra.

Esa cuenta incluye a los créditos que ya están vencidos, y su pérdida ya está restada del valor. Casi siempre cambia poco, pero compruébalo. Esta orden dice cuáles de la muestra son:

```
python3 motor/motor.py creditos.csv historial.csv pagos.csv expedientes.csv --muestra-vencida
```

Quítalos de los revisados y de los graves, y corre el motor con `--revisados`, `--graves` y las mismas opciones de antes. Si quitaste cuentas con `--excluir`, repite esa misma opción (`--excluir "NOMBRE"`) en el comando de arriba. En el ejemplo son 15 de los 200, y uno de ellos, el 20994, es de los 6 graves. Quedan 5 graves de 185 y el precio máximo sube de $83.7 a $84.0 millones: es mucho menos que el margen de error de una muestra de 200, así que se queda $83.7. Si en tu cartera las dos cifras se separan más de 1%, usa la que excluye vencidos y dilo en la nota.

## Qué hacer con lo que salga

- **Los completos** no requieren nada.
- **Los leves** van en una lista con fecha límite para que el vendedor los corrija antes del cierre. El que no llegue pasa a grave si ese documento hace falta para cobrar. Una INE que venció después de abrir el crédito o un comprobante viejo no lo impiden.
- **Los graves** los recompra el vendedor o salen de la venta. Como los demás créditos no se revisaron y pueden fallar igual, el contrato debe obligarlo a pagar cada uno que salga falso o sin documentos. Si no acepta, el precio máximo baja a esa cifra.

Entrega una tabla con folio, qué revisaste, qué encontraste y qué pides. Junto a cada grave indica si ya cuenta como vencido, si se arregla antes del cierre o no tiene arreglo. En la nota di cuántos salieron graves, cuántos pendientes y por qué, separando la muestra al azar de los expedientes escogidos.
