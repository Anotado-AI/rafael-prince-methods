# Qué va en `caso.json`

Todo campo que dejes en `null` (vacío) aparece como pendiente en los documentos. Las proporciones y tasas se escriben como decimales entre 0 y 1: por ejemplo, 3% se anota `0.03`.

Las cifras van como números, sin comillas ni separador de miles. Si un documento trae dos signos, el último es el decimal: `1,250.50` y `1.250,50` son `1250.5`. Con un solo signo, `1,234` son miles, `512,30` es `512.3` y `2.400` es `2.4`, salvo que otras cifras del mismo documento usen coma decimal. Si la cifra se puede leer de dos formas, pregunta antes de anotarla.

| Campo | Qué guarda |
|---|---|
| `producto` | El nombre del producto tal como lo leerá el comité |
| `tipo` | `prestamo`, `reserva` u `otro`. Con `otro`, la nota habla de operaciones en general y usa `deja` y `cuesta` |
| `moneda` | Signo o código que va antes de cada monto, como `$`, `US$`, `€` o `CAD`. Si los documentos no dicen la moneda, pregúntala; sin este dato los montos salen con `$` en español y «MXN» (pesos mexicanos) en inglés |
| `preguntas` | Lista de objetos `{pregunta, responde, respuesta, propuesta}`. En `propuesta` escribes tu recomendación. Si `respuesta` está vacía o dice «No sé», la nota no autoriza |
| `piezas` | Lista de módulos del sistema: `[nombre, qué recibe y qué entrega, qué guarda, quién responde]` |
| `conexiones` | Lista de sistemas externos: `{id, nombre, da, falla, rechaza, fraude, provoca, reserva, otro, firma}` |
| `que` | Qué hace la app cuando una conexión no contesta, por ejemplo `{"id": "espera"}`. Valores generales: `pendiente`, `sigue`, `espera`, `otro`, `persona`, `detiene` (para `reserva` hay tres valores adicionales explicados al final). Anota aquí solo lo que el negocio ya decidió |
| `casos` | Casos de aceptación en palabras del negocio, uno por renglón |
| `ia` | Qué hace cada modelo de IA dentro del producto, uno por renglón |
| `controles` | `true` solo cuando ya se probaron el tope diario y el apagado de emergencia. Es distinto de `c.controles`, que guarda el costo mensual en dinero |
| `supuestos` | Lista de datos que supusiste porque aún no se miden; aparecen visibles en la nota |
| `rev`, `sal` | Opcionales: cómo se revisa el código y qué condiciones deben cumplirse antes de subir el tope. Si los omites, el programa usa los textos por defecto de esta guía |
| `revision` | `{sembrados, modelo, casos, persona, reales}`: cuántos errores de prueba se metieron a propósito, cuántos atrapó cada filtro y cuántos errores reales se encontraron y corrigieron. Cuenta cada error de prueba una sola vez, en el primer filtro que lo detectó |
| `explicadas` | Diferencias del día real que el negocio ya revisó y aceptó: `{folio, quien, razon}`. Al volver a correr `sombra`, esas operaciones dejan de contarse como error |
| `sombra` | Resumen del día real que escribe automáticamente el comando `sombra`. No lo llenes a mano |

## Conexiones
- `da`: qué dato confirma ese sistema, en una oración.
- `falla`: proporción de consultas que no reciben respuesta a tiempo. Pide una medición real, no la promesa comercial del proveedor.
- Si todavía no existe medición, deja `falla` en `null`: el expediente imprimirá «Sin medir».
- `rechaza`: proporción de solicitudes que únicamente esa consulta logra detener.
- `fraude`: `true` si lo que esa consulta detiene es fraude.
- `provoca`: `true` si la persona que usa el producto puede provocar la caída o la falta de respuesta para saltarse el control.
- `reserva`: proporción del crédito que la autoridad exige apartar como reserva si se otorga sin acreditar esa consulta. En productos distintos a préstamos regulados, anota `0`.
- `otro`: costo mensual de contratar un segundo proveedor de respaldo.
- `firma`: nombre de quien aceptó que el sistema siga adelante sin esa respuesta. Si `que` vale `sigue` y `firma` está vacía, la nota no autoriza.

## Cifras (`c`)
Para cualquier producto:
- `deja`: ganancia o ahorro neto que deja cada operación buena, ya descontados sus costos. No es la comisión bruta que se cobra.
- `cuesta`: cuánto se pierde con una operación falsa o fallida. Si lo dejas vacío, el programa usa `monto`.
- `monto`: importe promedio de la operación.
- `aprueba`: proporción de solicitudes que resultan aprobadas.
- `al_dia`: operaciones aprobadas al día que busca el negocio, no solicitudes totales recibidas.
- `acepta`: pérdida máxima que el comité tolera antes de apagar la operación. En un préstamo, el tope cuenta el dinero prestado; el costo de alta (`alta`) va aparte y la nota lo dice.
- `horas`: tiempo que hoy tarda la guardia en detectar una falla o un fraude y apagar la app, contado desde la primera operación mala.
- `abandona`, `persona`, `controles`: proporción de clientes que abandonan si tienen que esperar, costo de que una persona revise un caso a mano y costo mensual de mantener la vigilancia y los controles.

Para un préstamo (`tipo` igual a `prestamo`), deja `deja` y `cuesta` en `null` y llena estos campos adicionales: `tasa` (tasa de interés anual), `meses` (plazo del préstamo), `fondeo` (costo anual del dinero), `alta` (costo de originar cada préstamo), `servicio` (costo mensual de administrarlo), `generales` (proporción del margen que absorben los gastos generales), `incumple` (proporción que deja de pagar a 12 meses), `incumple_rechazado` (proporción que dejaría de pagar entre quienes el banco habría rechazado), `primer_ano` (peso relativo del impago en el primer año frente a los siguientes), `recupera` (proporción que se recupera tras un impago normal) y `recupera_fraude` (proporción que se recupera en un fraude). Todas las tasas son anuales y el incumplimiento es a doce meses.

## Qué contesta el programa
Antes de escribir código (cuando `sombra` y `revision` siguen en `null`):
- **Todavía no está listo para programar:** faltan cifras básicas, preguntas por responder, módulos con responsable, conexiones definidas o casos de aceptación.
- **Listo para programar:** todas esas decisiones ya quedaron firmes. Esta autorización permite programar, pero no abrir a clientes.

Cuando ya existe el código:
- **No abrir todavía:** falta resolver algún punto de la lista que muestra la nota. Un día real con menos de 300 solicitudes no basta para autorizar la apertura.
- **Abrir con un tope:** las pruebas pasaron, pero el tiempo actual de detección no alcanza para abrir al volumen completo sin rebasar la pérdida aceptada. Si detectar y apagar tarda más de 24 horas, el tope se fija por cada 24 horas; si tarda menos, se fija por ese mismo lapso contando las horas más cargadas del día.
- **Abrir completo:** con el tiempo actual de detección de la guardia, la pérdida máxima posible cabe dentro de lo que el comité acepta.
- **No abrir:** una operación buena no genera ganancia aunque nada falle, o ni una sola operación al día cabe dentro de la pérdida máxima aceptada.

## Reserva de boletos

El segundo ejemplo usa `tipo=reserva`. En este caso, `deja` es la ganancia de la aerolínea por cada boleto vendido y `cuesta` es lo que paga por reubicar a un pasajero que se quedó sin lugar. `al_dia` cuenta las compras que sí alcanzan asiento, y `horas` incluye tanto detectar el problema como detener las ventas.

Cuando `tipo` es `reserva`, el campo `que` acepta tres acciones específicas adicionales a las generales:
- Si el sistema de reservas no contesta, `espera` guarda la compra sin cobrar al cliente.
- Si se pierde la respuesta del banco, `consulta` pregunta por el cobro original con el mismo número único de operación antes de intentar cobrar otra vez.
- Para tarifas y horarios, `vigente` usa el último dato confirmado.
- En puntos de viajero, factura y aviso, `despues` deja avanzar el boleto y reintenta más tarde solo la tarea que faltó.

En el archivo del día real de una reserva va una fila por compra. La columna `pagos_extra` vale `1` si esa compra se cobró dos veces; el cobro duplicado cuenta como error de pago, no como una compra nueva.

En el ejemplo de reserva, los filtros miden únicamente errores de prueba: deja `reales` en `null` cuando todavía no se hayan medido errores reales. Al correr `sombra` con archivos propios de tu operación, el programa guarda el resumen en el caso y marca `origen_dia` como `archivo`, para distinguirlo del día inventado del ejemplo.
