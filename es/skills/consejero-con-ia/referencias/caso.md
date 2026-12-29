# Cómo llenar caso.json

`python3 motor/motor.py --ejemplo` enseña un caso lleno. Guarda el tuyo en la carpeta de la persona. Los montos van todos en la misma unidad y los porcentajes en puntos: 1 es 1%. **Lo que no sepas va en `null`:** el motor dice qué supuso en su lugar.

| Campo | Qué es |
|---|---|
| `unidad` | `"millones"`, `"miles"` o `"pesos"` |
| `anteriores[]` | Proyectos terminados y parecidos: `nombre`, `meses_plan`, `meses_real`, `costo_plan`, `costo_real`. Con uno basta; si falta el costo o el plazo de uno, pon lo que haya |
| `anteriores[].ampliacion`, `.meses_ampliacion` | Qué parte del costo o del plazo creció porque el consejo decidió ampliar el proyecto. Eso no es una falla. Si se revisó y no hubo, 0; si no se sabe, `null` y pídelo |
| `proyecto` | Lo que promete la propuesta: `nombre`, `meses`, `costo` y `deja_al_mes` ya en operación, antes de pagar el crédito. `se_paga`: `"conforme_avanza"` o `"al_firmar"` |
| `caja` | `hoy`: lo disponible, no el total en bancos. `minimo`: lo que exige el banco o el consejo. `operacion_al_mes`: lo que deja la empresa de hoy |
| `credito` | `monto`, `comision_pct`, `primer_pago`, `pago_al_mes`, `numero_pagos`, `tasa_anual_pct`, `pago_en_gracia`. Si no hay crédito, quita el bloque. El programa supone que el crédito entra completo al firmar (`"al_firmar"`); si el banco lo entrega conforme avanza la obra, pon `"conforme_avanza"` en `entrega` |
| `salidas[]` | Dividendos y otros pagos grandes ya acordados: `nombre`, `monto`, `mes`, `se_puede_posponer` |
| `etapa` | Una versión más chica, si está sobre la mesa: `nombre`, `costo`, `meses`, `deja_al_mes` y `credito` con lo que cambie |

## Meses
- **Los anteriores** se cuentan de mes a mes, sin días: se autorizó en junio de 2016 y prometía abril de 2017, son 10; empezó en agosto de 2017, son 14.
- **El mes 0 es el de la firma.** Con 14 meses de gracia el primer pago cae en el mes 15: `"primer_pago": 15`. Un dividendo en febrero, si se firma en diciembre, va en el mes 2. Para posponerlo, cambia ese `mes` por el de la fecha nueva.

## Qué leer del resultado
- `textos.veredicto` y `textos.cuenta`: la caja más baja si se repite el promedio de los proyectos anteriores, renglón por renglón.
- `resultado.escenarios.peor`: el mayor retraso junto con el mayor sobrecosto. Da siempre las dos cifras, la del promedio y la del peor.
- `textos.cambios`: qué alcanza con posponer una salida, con mover el primer pago, con las dos cosas o con una etapa, y el monto más grande que cabe. De ahí sale lo que pides.
- `textos.supuestos` y `textos.avisos`: la página pone los supuestos atrás. Si un aviso cambia la decisión, súbelo a la postura.

Sin el bloque `caja`, el motor solo corrige la fecha y el costo. Es útil, pero pide la caja: sin ella no se sabe si la empresa aguanta.
