# Conexiones: qué confirma cada una y qué no

Información vigente a diciembre de 2026. Confirma las reglas regulatorias y los precios directo con cada proveedor antes de firmar un contrato.

## Regla general
Toda conexión con un sistema externo devuelve tres respuestas posibles: sí, no y **sin respuesta**. Cada llamada debe llevar cuatro protecciones:
- **Tiempo límite:** cuántos segundos espera la app antes de dar la llamada por fallida.
- **Reintentos con pausa creciente:** repetir la consulta dejando cada vez más segundos entre intentos para no saturar un sistema caído.
- **Corte automático (circuit breaker):** freno que deja de llamar temporalmente a un proveedor que falla seguido, para que no trabe el resto de la app.
- **Cola:** lista de espera que guarda las solicitudes pendientes hasta que el sistema externo vuelva a contestar.

Cuando la conexión mueve dinero, cada orden lleva además un **número único de operación** (un identificador irrepetible que acompaña esa orden en todos sus intentos). Si se pierde la respuesta, la app consulta ese mismo número en lugar de mandar una orden nueva.

## Identidad en México

| Conexión | Qué confirma | Qué no confirma | Qué hacer si no contesta |
|---|---|---|---|
| INE (Instituto Nacional Electoral), servicio con convenio | Que los datos de la credencial coinciden con su padrón, y valida huella o rostro contra ese registro | Que haya una persona viva frente a la cámara | Esperar, o usar otra vía con prueba de vida. Si la falla es del INE, la CNBV (el regulador bancario en México) permite a los bancos validar con una conversación grabada de al menos 30 segundos, con diálogo distinto cada vez y un tope de 60,000 UDIs (unidades de inversión ligadas a la inflación) |
| RENAPO (Registro Nacional de Población) | Que la CURP (clave única de población) existe y corresponde a esos datos | Que quien la captura sea el titular | Guardar la solicitud y esperar |
| Prueba de vida (Incode, Amazon Rekognition y otros) | Que hay una persona real frente a la cámara, no una foto ni un video | Quién es esa persona | Pasar a un segundo proveedor o esperar |
| Antifraude | Señales de riesgo del teléfono, la cuenta y la red | La identidad legal de la persona | Esperar o enviar el caso a revisión manual |
| IMSS (Instituto Mexicano del Seguro Social) | El cliente solicita su constancia de semanas cotizadas y salario base, y la comparte desde la app | No existe un servicio para que un banco consulte el salario por su cuenta; además, el salario base registrado puede no reflejar el ingreso real | Comprobar ingresos con depósitos de nómina |
| Buró de crédito, con autorización del titular | Cómo ha pagado sus créditos | La identidad de quien pide el préstamo | Esperar. Si un banco otorga un crédito sin acreditar la consulta, la CNBV le exige apartar hasta 100% del monto en reservas. Las libera tres meses después de integrar al expediente la documentación que faltaba (artículo 39 de sus disposiciones). El artículo 41 exceptúa, entre otros, los créditos de hasta 1,000 UDIs y los que el banco cobra por nómina a sus propios empleados |
| Lista de bloqueados | Si el nombre aparece en listas de lavado de dinero o sanciones | Que la persona sea realmente quien dice ser | Detener el flujo y evitar cualquier movimiento de dinero |

Ten en cuenta dos límites de servicios de Amazon: Amazon Fraud Detector (su herramienta antifraude) ya no acepta clientes nuevos, y Amazon Textract (su servicio para leer documentos) solo documenta la lectura de identificaciones de Estados Unidos.

## Otros sistemas externos
Para cualquier conexión fuera de la tabla, como un registro vehicular, un catálogo de precios o el sistema interno de otra área, arma la misma tabla de cuatro columnas. Tres preguntas te dan el panorama completo:
- ¿El dato que entrega está al día o viene de una copia retrasada?
- ¿Quién contesta el teléfono cuando el servicio se cae?
- ¿Qué responde exactamente cuando no encuentra un registro?

Un modelo de IA que lee fotos o documentos también cuenta como conexión externa: puede tardarse, no contestar o equivocarse con total seguridad. Pídele que devuelva tanto el dato que leyó como la zona de la imagen de donde lo sacó, y valida contra otra fuente cualquier dato que mueva dinero.

## Pagos
- **SPEI (el sistema de transferencias inmediatas en México):** una empresa común opera como cliente de un participante, ya sea su banco o una institución como STP. Una captura de pantalla no demuestra un pago; la única prueba es el abono confirmado.
- **Cuenta de destino:** comprueba que el titular coincida con quien debe recibir el dinero, y vuelve a comprobarlo cada vez que alguien cambie la cuenta.
- **Tarjetas:** la app nunca guarda el número completo de tarjeta; el proveedor de pagos lo captura directo y devuelve solo una referencia.
- **Avisos automáticos (webhooks):** son notificaciones que el proveedor envía a tu sistema cuando ocurre un evento, como un pago aprobado. Pueden llegar tarde, repetidos o en desorden, así que valida siempre su firma digital y procesa cada aviso una sola vez.

## Publicación y datos
- Para arrancar rápido un piloto, una plataforma como Vercel publica la aplicación web, mientras la base de datos relacional (donde viven las tablas ordenadas de la operación) se contrata aparte con proveedores como Neon o Supabase.
- Si los datos se guardan o procesan fuera del país, consulta al área legal qué autorización exige la ley. Un banco en México debe revisarlo con la CNBV antes de contratar.
- Un respaldo (copia de seguridad) solo sirve cuando el equipo ya probó restaurarlo con éxito. Guárdalo en un lugar donde la llave de producción no tenga permiso para borrarlo.

## MCP y modelos de IA
- **MCP (Model Context Protocol)** es un estándar para que un asistente de IA consulte o use otros sistemas. No reemplaza a las API (las conexiones directas entre programas) ni agrega seguridad por sí solo: como la autorización es opcional en la norma, exígela siempre.
- Empieza otorgando permisos solo de lectura. Cualquier acción que mueva dinero o borre información debe pasar por la aprobación de una persona.
- El texto que viene de fuera, como un correo o un documento del cliente, puede esconder órdenes maliciosas para desviar al asistente. El modelo que lee contenido externo debe operar sin permisos para ejecutar acciones.
- Elige el modelo más barato que pase tus casos de aceptación: un clasificador ligero para escoger entre opciones fijas al ordenar mensajes, un modelo chico para leer documentos o entender búsquedas y uno mediano para redactar explicaciones.
