# Jornada, vacaciones y seguro de gastos médicos

## Jornada semanal

Pide las horas semanales actuales de cada persona y marca qué puestos requieren relevo. La nómina reconoce `Horas semanales` y `Requiere relevo` (escribe 1 cuando necesita relevo y 0 cuando el área reorganiza el trabajo con la misma plantilla).

En la cláusula usa `{"tipo":"jornada","horas":{"2027":44,"2028":42,"2029":40}}` o un solo número para todos los años. El motor respeta horarios actuales más cortos y aplica el calendario legal de 46 horas en 2027, 44 en 2028, 42 en 2029 y 40 desde 2030. En cada puesto con relevo divide las horas por cubrir entre la semana pactada y repite la cuenta con la jornada legal; la diferencia son los puestos equivalentes de tiempo completo que cuesta adelantarse a la ley. Si la empresa contratará personas enteras, agrega el costo del redondeo.

En el Hotel, la oferta pide 29 puestos frente a la plantilla de hoy; como la ley ya exige 13 en 2027, adelantar la reducción cuesta 16 puestos adicionales frente a la ley (29 menos 13). Las jornadas de 42 horas no cambian en 2027 ni en 2028. Confirma con Operaciones si el sueldo diario del relevo difiere del promedio de los puestos que cubre; si tienes ese dato, captúralo en `sueldo_relevo`. [Decreto publicado en el Diario Oficial](https://dof.gob.mx/abrirPDF.php?anio=2026&archivo=01052026-VES.pdf&repo=#page=4).

## Vacaciones adicionales y aguinaldo

Para valuar un día adicional usa `{"tipo":"vacaciones","dias":1,"prima":0.25,"dias_relevo":294}`. `dias_relevo` son los días que trabaja al año quien cubre ausencias (365 menos descansos, días festivos y vacaciones). El motor suma el relevo solo en los puestos marcados y la prima para todas las personas cubiertas. Confirma prima, calendario y sueldo de relevo con Recursos Humanos.

Un día adicional de aguinaldo se escribe `{"tipo":"aguinaldo","dias":1,"grava":true}`. Confirma cuántos días paga hoy la empresa y si queda parte exenta.

## Seguro y compensación

Usa la columna `Familiares a asegurar` (cero si el empleado no tiene familiares). Para asegurar al empleado y sus familiares escribe `{"tipo":"servicio","prima":11500,"incremento":0.10,"cobertura":"familia"}`. La prima es anual por persona y lleva su propia alza. `titular` cubre solo a empleados y `sin_familia` selecciona a quienes tienen cero familiares.

Para dar una compensación en dinero a quienes no aseguran familiares agrega `"efectivo":true`. En ese caso, `prima` es el costo total por empleado para la empresa, con cualquier carga social encima (el motor no le agrega carga social). En `neto` indicas qué parte de ese costo recibe la persona después de impuestos; si lo dejas vacío, el motor aplica cerca de 0.81. Usa `"aportacion":true` para distinguir una aportación fija de la promesa de una póliza. Pide las edades solo para cotizar con la aseguradora y confirma deducible, red de hospitales y personas cubiertas.

En Autobuses, la oferta aporta $7,475 por asegurado y sube 5% al año. Si la póliza de menor costo sube 10% al año, en el año diez la aportación paga cerca de 66% de esa póliza. Para comprobarlo, corre la misma cláusula con prima de $7,475 dos veces, una con incremento de 0.05 y otra con 0.10, y divide el costo del año diez de la primera entre el de la segunda. Muestra aparte la compensación de $7,500 para cada uno de los 130 empleados sin familiares.

## Lo que la empresa ya paga

Usa `"vigente":[{"id":"fondo","tipo":"fondo_ahorro","puntos":0.10}]`. El motor descuenta el costo actual de ese fondo y suma lo que crece al subir el sueldo. Si la oferta agrega un punto nuevo, escribe una cláusula de 0.01 y captura también lo que ya se da en `ya` (0.10) para que el motor revise el tope legal total. Si la oferta pacta el 11% completo, escribe `{"tipo":"fondo_ahorro","puntos":0.11,"reemplaza":"fondo"}` sin `ya`. Asigna un identificador distinto a cada prestación vigente y separa el gasto actual del cambio negociado.

Si capturas aguinaldo o prima vacacional vigentes en su propia cláusula, baja la carga social para no contarlos dos veces.

## Los días de huelga

`huelga_diez` divide la diferencia de costos de diez años en pesos de hoy entre el costo de un día de huelga (margen perdido menos los sueldos que no se pagan). El apartado después de ISR estima esa misma cuenta con deducción parcial para seguro, vales y fondo de ahorro; preséntala como supuesto sujeto a revisión del fiscalista.

Muestra siempre lado a lado cuánto gasta la empresa y qué recibe la gente. Antes de firmar, confirma calendario, turnos, proyección de primas y trato fiscal con los especialistas de la lista de preguntas para verificar.
