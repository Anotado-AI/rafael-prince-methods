# Cómo revisar lo que entregó la IA

## 1. Las decisiones que nadie aprobó
Pídele a la herramienta que programó la lista de decisiones que tomó por su cuenta, pero compruébala directo en el código: en un estudio de 2026, 44% de esas decisiones no aparecía en el reporte de la IA. Busca en particular cinco frentes:

- **Valores por omisión:** tiempos límite, cantidad de reintentos, montos máximos, zonas horarias y reglas de redondeo.
- **Errores que se silencian:** bloques `catch` o `except` (donde el código atrapa una falla) que dejan seguir la operación, o un dato vacío convertido en 0, falso o «aprobado».
- **Orden de los pasos:** qué información se guarda en la base antes de llamar al proveedor y cuál después. Comprueba qué queda registrado si la app se cae justo a la mitad.
- **Datos inventados:** respuestas de prueba, cuentas inventadas o textos fijos que se quedaron olvidados en la versión final.
- **Permisos reales:** revisa qué puede hacer cada llave técnica en el sistema, no solo lo que el documento dice que debería hacer.

Documenta cada hallazgo con cuatro datos: en qué archivo y línea está, qué decidió la IA, qué pasa en el negocio si está mal y quién debe decidirlo.

## 2. Lo que una persona debe leer
Una persona del equipo debe revisar todo cambio que toque dinero, permisos, datos personales o borrados. Entrégale únicamente esos fragmentos con dos renglones de contexto; si le mandas el repositorio completo, nadie lo va a leer a fondo.

## 3. Pruebas prácticas antes de abrir
Ejecuta estas pruebas en una copia de prueba y pide permiso antes de apagar un servicio o restaurar una base:

- Desconecta cada sistema externo, uno por uno, y anota cómo responde el producto.
- Envía la misma operación dos veces al mismo tiempo, desde dos dispositivos o sesiones distintas, para verificar que el número único de operación impide duplicarla.
- Entra con la sesión de un cliente y cambia el identificador en la dirección de la página (URL) para comprobar que no puede ver los datos de otra persona.
- Intenta rebasar el tope diario para confirmar que el sistema bloquea el exceso.
- Apaga el producto y regresa a la versión anterior para medir cuánto tarda el regreso.
- Restaura el respaldo (copia de seguridad) del día anterior en una copia y compara los saldos contra los originales.

## 4. Los errores de prueba
Mete al menos diez errores de prueba en una copia del código, repartidos en tres tipos: fallas que ya costaron dinero en el pasado, conexiones que no contestan y reglas de negocio mal interpretadas. Mantén en secreto cuántos errores metiste y dónde están.

Cuenta cuántos atrapa un modelo de IA de otra empresa (distinto al que escribió el código, porque modelos de la misma empresa suelen repetir los mismos errores), cuántos atrapan las pruebas automáticas del negocio y cuántos encuentra la revisión humana. Anota esos conteos en `revision` para que el programa estime cuántos errores reales podrían seguir ocultos. Con menos de diez errores de prueba, el programa no autoriza abrir.

Al terminar el ejercicio, verifica que todos los errores de prueba hayan salido del código.

## 5. Repetir un día real
El archivo del día real necesita dos columnas con las decisiones: `decision_banco` (o `actual`) y `decision_app` (o `nueva`). Aportan mucho contexto estas columnas opcionales: `hora`, `monto`, `monto_app` (lo que pagó el sistema nuevo, si puede diferir), `sin_respuesta` (qué conexión falló en ese momento) y `resultado` (si después resultó fraude).

- **Conserva las demoras y las caídas reales.** Si el archivo solo guarda la respuesta final ya resuelta, la falla que buscas nunca va a aparecer.
- **Revisa qué marca `malas`.** Son las operaciones que la app dejó pasar sin respuesta de una conexión o en contra de la decisión actual. La meta es explicar todas las diferencias con el negocio, no forzar que ambos sistemas coincidan siempre, porque a veces el nuevo acierta mejor.
- **Lee `tope95` con cautela.** Indica el porcentaje máximo al que podría llegar la tasa real de error con 95% de confianza: cero fallas en 2,000 casos solo demuestra que el error real está por debajo de 0.15%.
- **Revisa `monto_de_mas`.** Cuenta los casos en que el sistema nuevo pagó más que el proceso actual, porque también son errores que cuestan dinero. Este conteo y el de `monto_de_menos` solo incluyen diferencias mayores a 1%.
- **Revisa `monto_menor`.** Cuenta las operaciones aprobadas en las dos partes cuyo monto difiere 1% o menos, aunque sea un centavo; `dinero_menor` las suma y `montos_menores` enseña las primeras diez. Salen en la nota, pero no frenan la autorización: pide que alguien del negocio explique cada una o corrige el cálculo.
- **Revisa cómo se leyeron los montos.** `lecturas` avisa cuando el archivo usa coma decimal (`512,30` se lee 512.30) o cuando sus puntos podrían ser de miles (`68.000` se lee 68); confírmalo con quien mandó el archivo. Si una celda no se puede leer como cifra, el programa se detiene y dice cuál es.
- **Revisa `sin_monto`.** Cuenta las operaciones por aclarar que vienen sin monto o en cero. En `dinero` entran con el monto promedio del caso, que sale en `promedio`; si no pasas el caso, no suman.
- **Reúne volumen suficiente.** Si un solo día tiene menos de 300 solicitudes, junta varios días en el mismo archivo.
- **Incluye un día difícil.** Un día tranquilo no alcanza: repite también el peor día de carga o caídas que recuerde la operación.
