# Súper Nogal pide $12 por botella (caso inventado)

**Lo que se le pidió al asistente:** «Súper Nogal quiere $12 por botella en factura y contestamos el viernes 18. ¿Se los damos?»

**Lo que contestó:**

No des los $12 en factura. Ofrece $8 por cada botella que se venda a $99 o menos, y págalos con nota de crédito después de ver la venta. Así ganas $3.4 millones más al trimestre que hoy, aunque la otra marca te iguale. Con los $12 pierdes $7.9 millones contra lo que ganas hoy, porque a Súper Nogal le conviene dejar el precio cerca de $107 y quedarse con la diferencia. Si dices que no, la otra marca puede tomar la promoción y pierdes $8.3 millones.

Tu límite es $9.69 por botella vendida a $99: con más, ganas menos que hoy. El precio de reserva de Súper Nogal es su límite: con menos de $6.44 prefiere quedarse sin acuerdo. Los dos suponen que la otra marca te iguala. Si quieres empezar con menos, a Súper Nogal todavía le convienen $7. Pruébalo en 40 tiendas y detente si la venta sube menos de 31%, porque con menos pierdes tú.

Tres cosas del correo no se sostienen. En septiembre el puro precio no subió la venta 80%, sino 57%: las tiendas sin cabecera subieron 63% (contra 84% con cabecera) y a eso hay que descontarle cerca de 7% de compras adelantadas. Además, esa promoción se pagó por botella vendida, no en factura, y un trimestre normal son 1.4 millones de botellas, no 1.6.

Usé un costo de $40 y no los $52 de Finanzas, porque $12 son renta, sueldos y depreciación. Mi supuesto más débil es que el precio baja $0.66 por cada $1 en factura, ya que sale de una sola promoción. Si fueran menos de $0.42, Súper Nogal ya no aceptaría $8 y habría que ofrecer más.

El correo también cuenta lo que la otra marca planea para marzo. No lo usé: hablar de precios con un competidor es ilegal, también a través de un cliente. Enséñaselo a un abogado.

El convenio se renueva solo si no avisan por escrito antes del 31 de diciembre. Falta la venta de la otra marca en esas tiendas; pídesela a Súper Nogal.

**Cómo se llegó ahí**

```bash
python3 decidir.py medir ventas_por_tienda.csv --traslado "(116-109.9)/1.16/8"
python3 decidir.py caso.json
```
