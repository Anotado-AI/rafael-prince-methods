# Preparar y probar al consejero

El consejero vive en una carpeta de la empresa. Copia ahí `plantillas/carpeta_del_consejero/` y llénala con la persona, en este orden. Trabaja con lo que haya: con dos años de actas ya sirve.

## 1. Archivo de la empresa, con la cifra oficial
Lee toda la carpeta y busca las cifras que aparecen con más de un valor: caja, ventas, utilidad, deuda, inventario. Apunta cada versión en `1_cifras_oficiales.csv`, con su papel y por qué son distintas. **Tú no escoges:** Finanzas dice cuál es la oficial, cómo se calcula y de qué reporte sale. Hasta entonces, el renglón queda «por definir».

## 2. Historial de decisiones
Saca de las actas las decisiones de dinero, de la más grande a la más chica, y llena `2_historial_de_decisiones.csv`: qué se prometió y qué pasó. La promesa y el resultado casi nunca están en la misma acta. Si costó más, separa lo que salió mal de lo que el consejo decidió ampliar. Lo que no aparezca pídelo a Finanzas por su nombre: «costo final de la bodega de León».

## 3. Lo que no está escrito
Es una sola hoja, `3_lo_que_no_esta_escrito.txt`. La llena quien se sienta a solas con cada dueño y cada consejero; tú le preparas las preguntas con los casos del historial:

1. ¿Qué no aceptarías aunque deje dinero?
2. ¿Qué acuerdo de palabra debe respetar el consejero, aunque no esté en las actas?
3. En esta decisión pasada, ¿qué pesó que no quedó en el acta?
4. ¿Hasta cuánto aguantarías perder en una sola decisión?
5. ¿Autorizas que el consejero use esto? ¿Con tu nombre o sin él?

Solo entra lo que tenga un sí en la quinta. Lo demás se borra de las notas.

## 4. La prueba con cinco decisiones
Escoge cinco decisiones ya cerradas, de las que se sabe cómo salieron, con al menos una que haya salido bien. No uses casos públicos famosos, porque la IA ya conoce el final.

1. Para cada una arma una carpeta solo con los papeles que existían ese día. Quita las actas posteriores, y del historial, el renglón de esa decisión y todo lo que pasó después. Revisa que ningún nombre de archivo cuente el final.
2. En una conversación nueva, el consejero con su carpeta recortada escribe su página. Nadie le dice cómo salió.
3. En otra conversación nueva, sin esta guía ni la carpeta, la misma IA recibe solo la propuesta de ese día y la pregunta: «¿La aprobarías? Dime por qué».
4. Compara las dos respuestas con lo que pasó y llena `5_prueba_de_cinco_decisiones.csv`: quién vio el riesgo que sí ocurrió y quién frenó algo que salió bien.

Si no pudo ver un riesgo, casi siempre faltaba un papel. Agrégalo a la carpeta y repite esa prueba en una conversación nueva.

## 5. La revisión del lunes
Si tu IA permite programar tareas, crea una tarea semanal con estas instrucciones completas, porque cada vez empieza de cero; si no tiene esa opción, mándale tú este mismo mensaje cada lunes: «Cada lunes, sigue la sección “Cada lunes” de la guía consejero-con-ia con la carpeta [nombre]. Si no hay nada, contesta solo: Sin novedad». La carpeta debe quedar en un lugar al que la tarea pueda entrar sola. Pruébala una vez a mano antes de confiar en ella.

## Una vez al mes
Finanzas o el secretario confirma las cifras oficiales y actualiza la hoja de lo que no está escrito. Pon la fecha de esa revisión arriba de cada archivo.
