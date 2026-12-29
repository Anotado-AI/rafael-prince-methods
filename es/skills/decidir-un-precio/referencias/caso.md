# El archivo `caso.json`

`python3 decidir.py nuevo descuento caso.json` lo crea vacío. Lo que no sepas se queda en `null`: el guion pide lo indispensable y avisa qué estimó.

## Cómo se escribe un dato

```
"costo": {"valor": 40, "de": "correo_finanzas.txt, primer párrafo"}
"volumen": {"valor": "7294*15*13", "supuesto": "Venta normal de 12 tiendas, por 180 tiendas y 13 semanas"}
```

- `de` es documento y renglón. `supuesto` es cómo lo estimaste. Usa uno de los dos en cada dato: con eso se arma la tabla que va atrás de la nota, y solo lo que lleva `supuesto` cuenta como supuesto.
- `valor` acepta un número o una cuenta entre comillas: `"9*4000000"`, `"(116-109.90)/1.16/8"`, `"31%"`.
- Las partes van de 0 a 1 o con signo de porcentaje: `0.31` o `"31%"`.
- Todos los volúmenes van en la misma unidad y por el mismo periodo.
- Los costos y precios van por pieza y sin IVA. La excepción es el precio en la tienda, que lleva su propio `iva`.
- Las cifras van dentro de `datos`; en cambio, `grupos`, `fechas` y `cliente_clave` van afuera, al mismo nivel que `datos` (si quedan adentro, el programa se detiene).

## Para las tres situaciones

| Dato | Qué es |
|---|---|
| `empresa`, `producto`, `unidad`, `cliente`, `competidor` | Como quieres que se lean en la nota. `unidad` va en singular: bolsa, caja, socio |
| `periodo`, `moneda`, `fecha` | «trimestre» o «año»; `MXN`, `USD`; la fecha de la nota |
| `lista` y `descuentos` | Precio de lista y todo lo que se le resta siempre, cada uno con `nombre`, `monto` y `de`. Lo que queda es el precio neto (o precio de bolsillo), lo que cobras de verdad. Si solo tienes ese, usa `precio_neto` |
| `costo` | Lo que cuesta producir y entregar una pieza más. Sin renta, sueldos ni depreciación. Lo que cobras menos este costo es el margen de contribución, lo que te deja cada venta |
| `volumen` | Lo que vendes en el periodo, sin promociones |
| `prueba` | `donde`, `dura`, `aviso`, `decide`. El guion calcula qué resultado la detiene; si quieres otro, escríbelo en `detener` |
| `contradicciones` | Lista de `texto` y `fuente`. Caben tres en la nota |
| `faltan` | Lista de `dato`, `a_quien` y `decide_que`. Caben tres |
| `titulo` | Solo si el que escribe el guion no sirve |

Lo que no cabe en la nota sale al final de la pantalla. Pásalo a tu respuesta si importa.

## Descuento

| Dato | Qué es | Si falta |
|---|---|---|
| `precio_publico`, `iva` | Precio de hoy en la tienda, y 0.16 si trae IVA | Se ve en la tienda o en línea |
| `pide`, `precio_prometido` | Lo que pide por pieza y el precio al que promete bajar | Está en su correo |
| `pago_pedido` | `factura` si lo quiere sobre lo que compra, `venta` si es sobre lo que vende | Si no lo dice, casi siempre es `factura`. Pregúntalo |
| `ofreces` | Tu oferta por pieza vendida | Déjalo en `null`: el guion propone un número redondo a la mitad entre el precio de reserva del cliente y tu límite |
| `precio_condicion` | El precio en la tienda que pides a cambio | Es el prometido |
| `alza` y `alza_con_precio` | Cuánto subió la venta por el puro precio y a qué precio. Los da `medir` | Usa `elasticidad` |
| `elasticidad` | El porcentaje que sube la venta si el precio baja 1%. Escríbela en positivo | 2.6, el promedio de 1,851 mediciones publicadas de muchos productos |
| `traslado` | Cuánto baja el precio en la tienda por cada $1 en factura | 0.67, la mediana de comercios de Estados Unidos. Mejor: divide lo que bajó el precio sin IVA en una promoción pasada entre lo que pagaste |
| `del_competidor` | De cada 10 piezas extra, cuántas salen del competidor (0.30 son tres) | 0.30, criterio prudente. Se mide con la venta de los dos en las mismas tiendas |
| `propias` | Cuántas salen de tus otros productos o clientes | 0. Pregunta si tienes otra presentación junto a esta |
| `compraria` | Lo que compraría en total con el descuento, si cobra sobre lo que compra | Úsalo si en la promoción pasada compró más de lo que vendió |
| `margen_prometido` | El margen que le garantiza el convenio | Búscalo: puede costar más que la oferta |

El guion supone que el competidor vende lo mismo que tú y con costos parecidos. Si es mucho más grande o más chico, dilo en tu respuesta.

## Costo

| Dato | Qué es | Si falta |
|---|---|---|
| `lo_que_subio` | «el papel más caro», «la gasolina» | |
| `sube_costo` | Cuánto subió el costo de una pieza. Solo la parte del material que subió, no el porcentaje del material sobre todo el costo | Kilos por pieza, por lo que subió el kilo en tus facturas |
| `sube_precio` | Lo que quieres subir | Prueba varios con `--tabla sube_precio=…` |
| `grupos` | `nombre`, `volumen` y `se_irian`: la parte de ese grupo que se iría si subes y el competidor no | Mide el aumento anterior con `medir --desde`. Si no hubo, pide a cada vendedor la lista de los clientes que ya tienen otro proveedor aprobado, y cuenta esos |
| `fechas` | Dos fechas para subir. En cada una: `vende`, lo que vende el competidor al año; `cabe`, lo que todavía puede tomar al año; `espera`, los meses que pagas el costo nuevo sin cobrarlo | Número de líneas o equipos por lo que hace cada uno. Pregúntales a tus clientes en cuánto tiempo les entrega: si pasó de dos semanas a seis, está llena |
| `cliente_clave` | `nombre`, `volumen` y `cambiar`: lo que le cuesta irse con otro (moldes, pruebas, paros), cada cosa con `nombre` y `monto` | Pide una cotización de lo que tendría que comprar |
| `margen_competidor` | Lo que gana el competidor por pieza | Se toma el tuyo ya con el costo nuevo |

Los clientes que se van, se van por un año, porque así se firman los contratos. Si los tuyos compran pedido por pedido, dilo. Cada fecha se mide en los doce meses después de subir, y el guion también las compara en los mismos meses: entre dos parecidas gana la más cercana, porque esperar cuesta. Si se van clientes, el aumento se cobra solo a los que se quedan.

El precio de reserva del cliente clave es una diferencia: lo más que le puedes cobrar arriba del competidor antes de que al cliente le convenga cambiarse. Si hoy tú y el competidor cobran lo mismo y el competidor no sube, también es tu aumento máximo. Si el competidor ya cobra menos que tú, réstale esa diferencia. Si el competidor también sube, el cliente acepta un aumento mayor, pero no cuentes con eso.

## Rival

| Dato | Qué es | Si falta |
|---|---|---|
| `lugar`, `lugares`, `enfrente` | «club», «sucursal»; cuántos tienes y cuántos tienen al competidor enfrente | |
| `precio_rival` | Lo que paga de verdad su cliente. Reparte la inscripción o la instalación en los meses | Su volante, su página, su letra chica |
| `precio_rival_baja` | Hasta dónde bajaría si respondes | Lo que cobró en otra apertura. Si no hay, tres cuartas partes de su precio |
| `plan`, `plan_nombre` | Precio y nombre de tu versión básica | Un poco arriba del competidor |
| `fijo_rival` | Su renta y sus sueldos por lugar al mes | Anuncios de locales iguales y la gente que se ve |
| `costo_rival` | Lo que le cuesta atender a un cliente más | Se toma el tuyo |
| `grupos` | `nombre`, `clientes` por lugar, `se_van` si no haces nada, `toman_plan`: los que se pasarían a la versión básica | Mide el lugar donde ya te abrieron contra los demás, con `--desde` y `--donde` |
| `nuevos`, `nuevos_baja` | Clientes que atrae por lugar sin contar los tuyos, con su precio y si baja más | Lo que se ve lleno, menos los que perdiste |
| `nuevos_igualas`, `tope_igualas` | Cuántos de ellos te escogerían al mismo precio, y con qué diferencia ya nadie | Criterio. El guion usa una parte de `nuevos` y lo avisa |
| `nuevos_plan`, `tope_plan` | Lo mismo con la versión básica | Igual |
| `le_quitas` | De tus clientes nuevos, qué parte le quitas al competidor | Criterio |
| `otro_precio` | Otro precio que quieras comparar | |

`toman_plan` decide más que ningún otro. Si la versión básica trae lo que tus mejores clientes valoran, se van a pasar a ella: quítale algo importante o no la vendas.

## Otro

Tú escribes los datos, las opciones y lo que cada quien gana. En las fórmulas usa los datos por su nombre. `gana_el` es lo que gana el otro contra hoy, y `ganas_tu`, lo que ganas tú contra hoy. El guion escoge en cada opción la mejor respuesta del otro, la del `gana_el` más alto. Si solo hay una respuesta posible, escribe una. Escribe también `titulo`, la decisión en una oración; `oferta_texto`, la oferta con el precio de reserva del otro (su límite: lo menos que acepta si le pagas, o lo más que paga si le cobras) y tu límite, y en `explica`, si hace falta, pasos con `nombre` y `texto` que quieras contar en la nota. A un dato con nombre raro ponle `nombre` para que se lea bien.

**Una licitación.** El otro no te responde, porque los sobres se abren el mismo día. Lo que cambia es qué tan seguido ganas con cada precio, y eso se saca de los fallos anteriores, que en Gobierno son públicos. La opción que más deja casi nunca es la que más veces gana.

```json
{
 "situacion": "otro", "empresa": "Uniformes Tres Ríos", "producto": "uniformes escolares", "unidad": "uniforme", "periodo": "año", "moneda": "MXN",
 "datos": {
  "costo": {"valor": 310, "de": "hoja de costos, renglón 8"},
  "uniformes": {"valor": 40000, "de": "bases de la licitación, anexo 1"},
  "gana_con_389": {"valor": 0.60, "nombre": "qué tan seguido ganas con $389", "supuesto": "De los últimos 10 fallos, en 6 el ganador ofreció más de $389"},
  "gana_con_419": {"valor": 0.35, "nombre": "qué tan seguido ganas con $419", "supuesto": "En 3 o 4 de los últimos 10 fallos el ganador ofreció más de $419"},
  "preparar": {"valor": 150000, "de": "lo que costaron las muestras y la fianza el año pasado"}
 },
 "opciones": [
  {"tu": "Ofreces $389", "respuestas": [{"el": "Ganas 6 de cada 10 veces", "ganas_tu": "gana_con_389*(389-costo)*uniformes-preparar"}]},
  {"tu": "Ofreces $419", "respuestas": [{"el": "Ganas 35 de cada 100 veces", "ganas_tu": "gana_con_419*(419-costo)*uniformes-preparar"}]},
  {"tu": "No participas", "respuestas": [{"el": "Se la lleva otro", "ganas_tu": 0}]}
 ],
 "titulo": "Ofrece $389 por uniforme",
 "oferta_texto": "Ofrece $389. Con menos de $317 no recuperas lo que cuesta participar.",
 "prueba": {"texto": "Este concurso es la prueba. Al conocer el fallo, anota quién ganó y con cuánto, y corrige qué tan seguido ganas con cada precio."}
}
```

**Un distribuidor.** Revende como una cadena, pero casi nunca comparte su venta. Si le das el descuento sobre lo que compra, le conviene llenar su bodega. Calcula su venta con lo que te compró y lo que le queda.

```json
{
 "situacion": "otro", "empresa": "Herrajes Olmo", "producto": "chapas", "unidad": "chapa", "cliente": "el distribuidor", "periodo": "trimestre", "moneda": "MXN",
 "datos": {
  "margen": {"valor": "180-105", "de": "lista de precios, renglón 4, menos hoja de costos"},
  "normales": {"valor": 60000, "de": "facturas de los últimos cuatro trimestres"},
  "pide": {"valor": 18, "de": "correo del distribuidor"},
  "guarda": {"valor": 15000, "supuesto": "Lo que compró de más en el descuento pasado y dejó de comprar después"},
  "extra": {"valor": 14000, "supuesto": "Lo que subió la venta de las ferreterías cuando les llegó el descuento"},
  "bono": {"valor": 18, "supuesto": "Los mismos pesos, pero contra factura a la ferretería"},
  "su_margen": {"valor": 22, "supuesto": "Diferencia entre lo que paga y lo que cobra, vista en su catálogo"}
 },
 "opciones": [
  {"tu": "Das $18 sobre lo que compra", "respuestas": [
   {"el": "El distribuidor guarda producto y no baja su precio", "gana_el": "pide*(normales+guarda)", "ganas_tu": "-pide*(normales+guarda)"},
   {"el": "El distribuidor pasa el descuento a las ferreterías", "gana_el": "su_margen*extra", "ganas_tu": "margen*extra-pide*(normales+extra)"}]},
  {"tu": "Pagas $18 por cada chapa extra que venda", "respuestas": [
   {"el": "El distribuidor no hace nada", "gana_el": 0, "ganas_tu": 0},
   {"el": "El distribuidor mueve más producto", "gana_el": "(su_margen+bono)*extra", "ganas_tu": "(margen-bono)*extra"}]},
  {"tu": "Dices que no", "respuestas": [{"el": "El distribuidor compra lo de siempre", "gana_el": 0, "ganas_tu": 0}]}
 ],
 "titulo": "Paga $18 por cada chapa adicional que venda el distribuidor",
 "oferta_texto": "Paga $18 por cada chapa arriba de 60,000 en el trimestre, contra copia de la factura a la ferretería. Con más de $75 pierdes en cada una.",
 "prueba": {"donde": "un distribuidor", "dura": "un trimestre", "detener": "vende menos de 5,000 chapas extra", "decide": "la Dirección de Ventas"}
}
```

**Un precio en línea.** Tú y tu competidor ven el precio del otro en minutos. Si bajas y tu competidor te sigue, los dos venden casi lo mismo a menor precio. Conviene más una oferta que no se pueda comparar renglón por renglón.

```json
{
 "situacion": "otro", "empresa": "Mochilas Zorzal", "producto": "mochila de viaje", "unidad": "mochila", "competidor": "la otra tienda", "periodo": "mes", "moneda": "MXN",
 "datos": {
  "precio": {"valor": 1290, "de": "reporte de ventas en línea"},
  "costo": {"valor": 760, "de": "factura del proveedor, más comisión y envío"},
  "ventas": {"valor": 900, "de": "reporte de ventas en línea, promedio de seis meses"},
  "baja": {"valor": 100, "supuesto": "Lo que hace falta para quedar $1 abajo de la otra tienda"},
  "le_quitas": {"valor": 380, "supuesto": "Lo que subió tu venta las semanas en que fuiste el más barato"},
  "le_quedan": {"valor": 45, "supuesto": "Lo que crece tu venta si los dos bajan"},
  "regalo": {"valor": 60, "de": "cotización del neceser"},
  "con_regalo": {"valor": 210, "supuesto": "La mitad de lo que logró la rebaja, porque el regalo no sale en el buscador"},
  "su_margen": {"valor": 430, "supuesto": "Su precio de hoy menos un costo igual al tuyo"}
 },
 "opciones": [
  {"tu": "Bajas $100", "respuestas": [
   {"el": "La otra tienda iguala el mismo día", "gana_el": "-baja*ventas", "ganas_tu": "(precio-baja-costo)*(ventas+le_quedan)-(precio-costo)*ventas"},
   {"el": "La otra tienda no se mueve", "gana_el": "-su_margen*le_quitas", "ganas_tu": "(precio-baja-costo)*(ventas+le_quitas)-(precio-costo)*ventas"}]},
  {"tu": "Regalas un neceser", "respuestas": [
   {"el": "La otra tienda no se mueve", "gana_el": "-su_margen*con_regalo*0.3", "ganas_tu": "(precio-costo-regalo)*(ventas+con_regalo)-(precio-costo)*ventas"},
   {"el": "La otra tienda baja $100", "gana_el": "-baja*ventas", "ganas_tu": "-(precio-costo)*le_quitas*0.5"}]},
  {"tu": "No haces nada", "respuestas": [{"el": "La otra tienda no se mueve", "gana_el": 0, "ganas_tu": 0}]}
 ],
 "titulo": "Regala un neceser y deja tu precio como está",
 "oferta_texto": "Regala un neceser de $60 durante cuatro semanas. No bajes el precio que sale en el buscador.",
 "prueba": {"donde": "la mochila azul", "dura": "cuatro semanas", "detener": "la venta sube menos de 13%", "decide": "la gerente de la tienda en línea"}
}
```

**Un cliente que usa lo que compra y pide un descuento.** No baja ningún precio al público, así que el descuento no te trae venta. Compara dar el descuento, decir que no y pagarle por comprarte lo que hoy le compra a otro.

```json
{
 "situacion": "otro", "empresa": "Resinas Mezquite", "producto": "resina", "unidad": "tonelada", "cliente": "el cliente", "competidor": "el importador", "periodo": "año", "moneda": "MXN",
 "datos": {
  "precio": {"valor": 32000, "de": "factura de noviembre"},
  "costo": {"valor": 25500, "de": "hoja de costos, sin gastos fijos"},
  "toneladas": {"valor": 1200, "de": "ventas de los últimos doce meses"},
  "descuento": {"valor": "32000*8%", "de": "correo del cliente"},
  "precio_importado": {"valor": 30500, "de": "cotización que enseñó el cliente"},
  "cambiar": {"valor": 2600000, "supuesto": "Pruebas en su planta y dos semanas de inventario extra"},
  "le_compra_a_otro": {"valor": 300, "supuesto": "Lo que consume su planta, menos lo que te compra"},
  "bono": {"valor": 1600, "supuesto": "Una cuarta parte de lo que ganas por tonelada"}
 },
 "opciones": [
  {"tu": "Das el 8%", "respuestas": [{"el": "El cliente se queda y no compra más", "gana_el": "descuento*toneladas", "ganas_tu": "-descuento*toneladas"}]},
  {"tu": "Dices que no", "respuestas": [
   {"el": "El cliente se queda", "gana_el": 0, "ganas_tu": 0},
   {"el": "El cliente se va con el importador", "gana_el": "(precio-precio_importado)*toneladas-cambiar", "ganas_tu": "-(precio-costo)*toneladas"}]},
  {"tu": "Pagas $1,600 por cada tonelada adicional", "respuestas": [
   {"el": "El cliente compra lo mismo", "gana_el": 0, "ganas_tu": 0},
   {"el": "El cliente te compra lo que hoy le compra a otro", "gana_el": "bono*le_compra_a_otro", "ganas_tu": "(precio-costo-bono)*le_compra_a_otro"}]}
 ],
 "titulo": "No des el 8%: paga $1,600 por cada tonelada adicional",
 "oferta_texto": "Paga $1,600 por cada tonelada arriba de 1,200 al año, al cierre y contra tus facturas. Con más de $6,500 pierdes en cada una.",
 "prueba": {"donde": "este cliente", "dura": "dos trimestres", "detener": "no compra ni 60 toneladas adicionales", "decide": "la Dirección Comercial"}
}
```
