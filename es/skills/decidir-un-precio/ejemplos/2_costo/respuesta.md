# Subió la resina (caso inventado)

**Lo que se le pidió al asistente:** «Subió la resina 18%. ¿Cuánto subo y cuándo?»

**Lo que contestó:**

Sube $160 por tarima el 1 de febrero, no 18%. La resina representa $600 de los $1,560 que cuesta una tarima, así que tu costo subió $110. Con $160 ganas $13.7 millones más que si no subes en los doce meses después del aumento: $9.4 millones cubren la resina y $4.3 millones son ganancia neta.

No esperes a junio. Aunque la otra planta tiene dos líneas paradas en febrero, gana más si sube contigo ($7.7 millones) que si te quita clientes ($5.4 millones). Esperar te cuesta $3.1 millones: en los mismos 16 meses, subir en febrero deja $18.3 millones y en junio, $13.7 millones. Si me equivoco y la otra planta no sube, todavía ganas $6.4 millones más que si no subes.

El precio de reserva de Refrescos La Sierra es su límite: acepta pagarte hasta $176 por tarima arriba de lo que cobre la otra planta. Con más diferencia le sale más barato pagar moldes y pruebas que quedarse contigo. Dice que se va «si suben un peso», pero irse le cuesta $2.5 millones y quedarse con tu aumento, $2.3 millones. Es poca diferencia: háblale antes de mandar la carta.

Ventas dice que con el aumento de 2025 no se fue nadie, pero en realidad se fue 14% de la venta. Cloros del Norte compra menos de la mitad que antes; pregunta si fue por el precio.

El contrato pide 45 días de aviso, así que la carta sale antes del 18 de diciembre. No comentes el aumento con la otra planta, porque es ilegal.

Lo que supuse: las líneas que trabajan en la otra planta, según contó un cliente, y lo que cuesta parar la línea de La Sierra.

**Cómo se llegó ahí**

```bash
python3 decidir.py medir ventas_por_cliente.csv --desde 2025-09-01
python3 decidir.py caso.json
```
