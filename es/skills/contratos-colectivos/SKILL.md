---
name: contratos-colectivos
description: Costea una revisión de contrato colectivo en México con el pliego, la nómina y lo autorizado. Compara cuánto cuesta cada cláusula y qué recibe tu personal en dinero, tiempo libre y seguro de gastos médicos.
license: SUL-1.0
---

# Contratos colectivos

Tú lees, preguntas y redactas. Las cuentas las hace `motor/motor.py`. La decisión es de quien te consulta, casi siempre el dueño o el director general.

La cuenta de un año es la misma para todas las cláusulas: cuántas personas cubre, cuánto paga a cada una y qué carga social paga la empresa encima (IMSS, Infonavit, impuesto sobre nómina, aguinaldo y prima vacacional). Dos cláusulas que cuestan lo mismo a la empresa pueden entregar cantidades muy distintas a la gente. Por eso una oferta puede caber en lo autorizado y dejar a la gente lo mismo o más al año que la petición.

Cuatro reglas:

1. Ninguna cifra sale de ti. Cada número sale de un documento, de una respuesta o del motor.
2. Pide lo que falta y no inventes cifras. Si nadie tiene un supuesto todavía, deja que el motor use el de su ejemplo y dilo, como explica el paso 4.
3. Cada dato lleva su origen: documento y renglón, o quién lo dio.
4. No propongas quitar derechos ganados, presionar el voto ni intervenir en la consulta donde la gente aprueba el acuerdo. La ley se lo prohíbe a la empresa.

## Antes de empezar

**Pide los archivos sin nombres.** Antes de que suban nada, pide que quiten nombres, RFC, CURP, número de seguridad social, domicilio y cuenta bancaria. Bastan clave, fecha de nacimiento, fecha de ingreso, antigüedad reconocida y sueldo. Si ya subieron datos personales, avisa, trabaja sobre una copia limpia y no los repitas en nada de lo que escribas.

**Prueba el motor.** Corre `python3 motor/motor.py`: contesta «el motor funciona».

Corre el programa en la computadora de la persona: prueba `python3`, después `python` y, en Windows, `py -3`. Trabaja en su carpeta, nunca en la de esta guía, y llama al programa por su ruta completa entre comillas, porque puede llevar espacios; no guardes nada en la carpeta de la guía. Los comandos de esta guía están en formato Mac y Linux; adáptalos en Windows. Requiere Python 3.9 o más reciente con `numpy`, y `openpyxl` para leer Excel. Si falta `numpy`, el programa imprime el comando para instalarlo: pide permiso antes, porque usa internet. Si solo falta `openpyxl`, pide la hoja en CSV.

Si ninguno de los comandos corre, no hay Python; si se abre una ventana de Apple ofreciendo herramientas o la tienda de Microsoft, es lo mismo y se cierra. No instales nada sin permiso ni estimes ni hagas la cuenta a mano. Entrega la lectura del pliego, las preguntas, `caso.json` y la lista de personal limpia en CSV, sin nombres. Pide a la persona ir a https://rafaelprince.com/contratos-colectivos/app/ y usar «Abrir archivo» dos veces, primero con `caso.json` y después con la lista (el caso no guarda la nómina), y pasarte lo que sale en «Imprimir informe». La app hace la misma cuenta en su navegador y sus datos no salen de su computadora. Mientras no tengas el resultado, no des costos y di que la cuenta está pendiente.

## Pasos

### 1. Lee todo antes de contestar

Lee el contrato vigente, el pliego, la lista de personal, los correos y lo autorizado por el consejo. Copia cada cláusula al pie de la letra y clasifícala con [las cláusulas del motor](referencias/clausulas.md). Si hay jornada, vacaciones o seguro de gastos médicos, lee [cómo medir el tiempo y la cobertura](referencias/tiempo_y_cobertura.md). Fíjate en:

- **La frecuencia.** «Al cumplir 15 años» paga una sola vez. «Cada año desde los 15» paga todos los años y puede costar quince veces más. Si el texto permite ambas lecturas, calcula las dos y pregunta.
- **El sueldo base del cálculo:** el tabulado (base) o el integrado.
- **A quién cubre** y desde qué fecha.
- **Lo que ya se paga hoy,** aunque no esté escrito. El costo es la diferencia contra lo vigente.

### 2. Revisa la lista de personal

Corre `python3 motor/motor.py padron nomina.csv 2027-01-01`, con la fecha de inicio del contrato. Revisa `sin_reconocer`: son las columnas que el motor no usó, y alguna puede traer el dato clave, como la fecha de ingreso con el patrón anterior.

Revisa también estas alertas:

- `fechas_repetidas`: fechas de ingreso que comparten muchas personas. Casi siempre indican un traspaso cuya antigüedad viene de antes. Pide el documento que aclare si hubo transferencia o liquidación. Si la lista trae años en lugar de fechas, revisa `mismo_ingreso` (redondeado a décimas de año).
- `difiere`: personas cuya antigüedad reconocida no coincide con la de nómina.
- `fechas`: orden en que leyó día y mes. Si dice que no se distingue o está mezclado, pregunta cómo exporta las fechas el sistema antes de seguir.
- `cifras`: columnas donde la coma se leyó como decimal (512,30 es 512.30) o donde un punto podría separar miles. Compara `escrito` con `leido` y confirma la lectura con la persona antes de seguir. `mezclada` indica que la columna usa las dos formas.
- `cifras_ilegibles`: renglones con una cifra que el motor no pudo leer. Si es la antigüedad, usó la fecha de ingreso. Pide el dato correcto.
- `motivos`: por qué dejó fuera cada renglón. El número es el renglón del archivo.
- `integrado_entre_diario`: salario integrado entre sueldo diario. Con 12 días de vacaciones del primer año y 25% de prima, el piso es 1.0493 para 15 días de aguinaldo y 1.0630 para 20; con más antigüedad, la mediana sube unas milésimas. Si no cuadra con el pliego, pregunta cuántos días de aguinaldo pagan. Un integrado bajo señala que la empresa cotiza de menos ante el IMSS.
- `renglones_repetidos`, `renglones_sueldo_alto`, `renglones_bajo_minimo` y `entro_menor`: claves duplicadas, sueldos fuera de rango, sueldos abajo del mínimo y personas que habrían entrado antes de los 15 años.

Corrige sobre una copia. Si la antigüedad válida viene en otra columna o archivo, pásala a `Antigüedad reconocida desde` y déjala vacía en quien conserva su fecha de ingreso. Quita renglones idénticos, corrige fechas claras y aparta a quien tenga un dato imposible. Nunca adivines un dato: pregúntalo y haz una lista de cada cambio.

Vuelve a correr el comando sobre la copia y compara `difiere` con el número de personas del traspaso. Puede salir algo menor porque el contador omite diferencias de hasta unos dos meses, aunque el motor sí usa las fechas exactas en la cuenta (con más de 10,000 personas, agrupa la antigüedad por décimas de año hacia abajo; los años cumplidos no cambian).

Usa `cruce` para mostrar la edad al inicio contra la antigüedad al cierre del primer año. Pide columnas adicionales solo si el pliego toca esos temas: horas semanales y puestos que requieren relevo para jornada o vacaciones, y número de familiares a asegurar para seguro. Nunca metas edades de familiares en la nómina del motor; pídelas solo para cotizar con la aseguradora.

### 3. Pregunta lo que falta

Escoge en `referencias/preguntas.md` las preguntas que mueven el resultado, ocho como máximo, ordenadas por cuánto dinero cambian. Di a quién va cada una y por qué importa. Lo primero suele ser la antigüedad reconocida, lo autorizado y la carga social.

**Cuándo detenerte y cuándo calcular.** Si falta algo indispensable (la nómina, el pliego o lo autorizado), pregunta y detente. Si solo faltan supuestos, calcula un preliminar con los del ejemplo del motor, escribe «Preliminar» en la primera línea con los dos o tres supuestos pendientes y deja las preguntas completas al final.

### 4. Escribe `caso.json`

Sigue `referencias/caso.md`. La primera propuesta es la petición y la segunda, la oferta. Si falta un dato indispensable, el motor no calcula y te dice cuál: conviértelo en pregunta. Registra en `vigente` las prestaciones que ya se pagan y cambian con el acuerdo, como el fondo de ahorro. Si la empresa todavía no tiene oferta, corre la petición sola y pasa al paso 6.

Cuando falta un supuesto, el motor usa el de su ejemplo y lo lista en `supuestos_del_ejemplo`. Pide los de `comprueba_primero`, que mueven la cuenta de un año. Los dos primeros, la carga social y lo que recibe la persona, deciden si la oferta cabe y conviene. Si nadie los tiene aún, usa los del ejemplo, dilo en la primera línea y da el límite: «cabe mientras la carga social no pase de tantos centavos por peso».

### 5. Corre el motor y cuestiona el resultado

`python3 motor/motor.py caso.json` compara las propuestas. Al final de `referencias/caso.md` está cada resultado. Antes de redactar comprueba:

- **Orden de magnitud.** El aumento por la nómina anual, con carga social, debe dar casi igual que la cláusula `sueldo`.
- **Antigüedad.** Compara `costo` con `costo_con_fecha_de_nomina`. Si una propuesta cabe con una fecha y no con la otra, esa es la primera noticia.
- **Margen.** Resta el costo de lo autorizado. `cabe_hasta_cargos_de` indica hasta qué carga social cabe cada propuesta (0.38 son 38 centavos por peso). Dilo siempre, porque condiciona el acuerdo.
- **El pago de cada mes.** Es lo primero que compara la gente, y una oferta puede dar más en el año pero menos cada mes. `mes` ya suma los vales y descuenta lo que la persona ahorra en el fondo.
- **Afore e Infonavit.** `ahorro` muestra cuánto más entra al año a esas cuentas. Los vales y el fondo de ahorro no cotizan ante el IMSS ni el Infonavit mientras no pasen del tope legal, así que un aumento menor al sueldo deja menos dinero en esas cuentas. Suma el pago anual y esto para ver si en total cada persona gana, pierde o queda igual.
- **Costo después de ISR.** La empresa deduce completo el aumento y solo una parte de los vales y el fondo. Compara `despues_isr` cuando el motor lo entrega (solo en casos de dinero; no lo calcules a mano). Lo autorizado se compara siempre antes de ISR.
- **Quién recibe menos.** Revisa `menos` y `pierden`. Cuenta cuántas personas son y describe cómo son.
- **Topes de ley.** Si `pasan` es mayor que cero, esas personas rebasan el tope de vales o fondo. El motor no calcula impuestos ni cuotas del excedente: llévalo al fiscalista.
- **Diez años.** Un aumento se queda en el sueldo, un bono por antigüedad crece con los años y un pago único termina.

Usa `poco` para poner precio a 1% de aumento, un día de aguinaldo, 1% de fondo de ahorro, $100 más de vales al mes, un día de vacaciones y una hora menos. Si faltan datos de relevo o de horas, pídelos. Usa `por_antiguedad` para mostrar dinero, tiempo libre y seguro por grupo.

### 6. Busca el acuerdo

**Si se negocian horas, vacaciones o seguro,** compara dos o tres calendarios o alcances completos contra lo autorizado. Para cubrir las horas que se dejan de trabajar, mide cuántos puestos de relevo pide cada calendario y qué turnos quedan igual. En seguro, muestra aparte la prima de la póliza, la aportación fija de la empresa y qué pasa si suben a ritmos distintos. Compara lo que recibe cada grupo en sus propias unidades, cuida que el aumento no quede abajo de la inflación y mide el costo de ceder con `huelga_diez` si hay datos de huelga.

**Si se negocia dinero,** usa estos resultados.

Empieza por lo más fácil de explicar. `peticion_con_un_recorte` baja una sola cláusula de la petición hasta que cabe: aumento, vales o días del bono. La gente recibe menos que con la petición, pero compara el acuerdo contra lo que tiene hoy. Esta opción suele dar el aumento más alto que cabe. Si el director fijó un piso de aumento, descarta lo que quede abajo.

Después busca otra mezcla que entregue lo mismo que la petición. `acuerdos` prueba combinaciones de aumento y fondo de ahorro en la segunda propuesta con sus demás cláusulas fijas:

- `nadie_pierde`: mayor aumento que cabe sin que nadie reciba menos al año que con la petición.
- `con_ahorro`: mayor aumento que cabe sin que nadie reciba menos sumando Afore e Infonavit.
- `con_mayoria`: mayor aumento que cabe si al menos la mitad más uno recibe igual o más.
- `minimo`: lo más barato con lo que nadie recibe menos, sin bajar de la inflación.
- `fondo_que_cabe`: tope del fondo con el aumento ya ofrecido. Sale vacío si ese aumento no cabe.

No propongas un acuerdo marcado `abajo_de_la_inflacion`, ni uno donde `mes` sea negativo.

Si `nadie_pierde`, `con_ahorro` y `con_mayoria` salen vacíos, lo autorizado no alcanza para igualar la petición. Arma la oferta con `busca` y compárala contra lo que la gente tiene hoy. `minimo` dice cuánto costaría igualar la petición.

`fondo_que_cabe` sale con todos sus decimales. Redondéalo hacia abajo a décimas de punto (`0.0287` se escribe `0.028`) y vuelve a correr el caso.

**Si todavía no hay oferta,** ármala con `busca`. Copia la petición como segunda propuesta y pon listas de números en cada cláusula, por ejemplo `"puntos": [0.04, 0.05, 0.06]` (`busca` solo acepta listas de números, no calendarios por año):

- aumento, desde la inflación hasta lo pedido;
- días o pesos de cada cláusula, desde cero hasta lo pedido;
- vales, incluso arriba de lo pedido si la suma con los vigentes no pasa el tope de ley;
- fondo de ahorro, de cero a 5%.

Corre `python3 motor/motor.py caso.json busca` (máximo 1,500 combinaciones; empieza con pocos valores y afina). `por_aumento` muestra dos opciones por cada aumento que cabe. `mas_en_el_año` es la que deja a menos personas abajo de la petición y, si hay empate, la que entrega más en el año en promedio. `mas_cada_mes` es la que sube más el pago de cada mes. También sirve para ajustar vales o días de bono en una oferta existente.

En los casos de dinero, presenta dos acuerdos además de la oferta:

1. **El de mayor aumento,** que es la cifra que el sindicato defiende ante su gente. Compara `peticion_con_un_recorte` con `nadie_pierde` y explica qué cede la gente en cada uno.
2. **El que aguanta.** Súmale 0.05 a `carga`, corre el caso y toma `nadie_pierde`. Cabe aunque la carga social real suba cinco centavos.

Corre cada uno completo como segunda propuesta con la `carga` original y reporta su costo, a quién le llega menos y qué lo saca de lo autorizado. Mientras la carga social no esté comprobada, recomienda el que aguanta si su aumento no queda abajo de la inflación y el pago de cada mes sube para todos los grupos. Si no cumple ambas condiciones, recomienda la mejor mezcla de `busca` con el límite de carga social como condición. Si `por_aumento` también sale vacío, dilo y muestra cuánto tendría que subir lo autorizado.

Cambiar aumento por fondo de ahorro tiene un costo para la gente: su pago de cada mes sube menos, cobra el fondo una vez al año, ahorra otro tanto de su sueldo y cotiza menos para su pensión. Muestra siempre `mes` y `ahorro` junto a la ganancia anual.

### 7. Escribe la respuesta de una página

1. **Qué firmar.** El acuerdo recomendado en dos frases, con su costo anual, lo autorizado y la condición sin la que no conviene firmar. Aclara que es el acuerdo de cierre. Si preguntan con qué abrir, propón menos aumento (sin bajar de la inflación) y di cuánto cuesta cada punto adicional.
2. **Cuánto cuesta.** Tabla con la petición y el acuerdo: cada cláusula, lo que va aparte, el total de un año, ese total después de ISR cuando el motor lo entrega (no lo calcules a mano) y el total de diez años en pesos de hoy. Si hay jubilación, ponla en un renglón aparte con su valor de hoy y el año más caro.
3. **Qué recibe cada persona.** Tabla por antigüedad (máximo cuatro columnas para que se lea en teléfono), con el número de personas por grupo. En casos de dinero: pago de cada mes, ingreso anual adicional y Afore e Infonavit, poniendo petición y acuerdo en la misma celda («$1,340 → $530»). En jornada o seguro: personas, dinero en el año, y horas libres o asegurados por empleado. Abajo, cuántas personas reciben menos y quiénes son.
4. **La votación.** Cuántos votos son la meta de mayoría (más de la mitad de las personas cubiertas) y cuántas personas reciben igual o más que con la petición. Compara también horas libres o seguro cuando el acuerdo los incluye. Si el pago de cada mes sube menos que con la petición, di cuánto. Si hay datos de huelga, puedes agregar lo que pierde cada persona por día de huelga. Pide al abogado confirmar cómo se consulta y qué mayoría aplica.
5. **Qué otros acuerdos caben.** Si recomendaste el que aguanta, lista el de mayor aumento y la oferta original con su costo. Si hay datos de huelga, agrega cuántos días de huelga cuestan lo mismo que ceder todo en diez años después de ISR (`huelga_diez.despues_isr`). En casos de dinero, el dato de un solo año es secundario.
6. **Qué puede cambiar la cuenta.** Máximo tres renglones (incluye jubilación si existe), cada uno con su cifra y quién tiene el dato.
7. **Qué revisar antes de firmar.** Un renglón para el abogado laboral, uno para el fiscalista y uno para el actuario, señalando que su revisión queda pendiente antes de firmar. La lista está en [preguntas para verificar](referencias/preguntas.md).

Las preguntas completas, los supuestos, los tomados del ejemplo, el detalle de jubilación y los cambios a la nómina van en una hoja aparte: una segunda sección al final del mismo mensaje, o un segundo archivo si entregas archivos.

Escribe oraciones cortas, con signo $ en pesos mexicanos y sin jerga sin explicar. No uses en tu respuesta los nombres internos de los campos del motor. Di «les llega igual o más que con la petición», nunca «van a votar que sí»: el motor cuenta dinero, no votos. Avisa al entregar que la página incluye lo autorizado y es de uso interno.

## Caso avanzado: lo que se paga al salir

Una jubilación casi no cuesta el primer año y se paga durante décadas. Si el pliego incluye jubilación, pago único al jubilarse o pago por fallecimiento, sigue `referencias/al_salir.md` y pide la revisión de un actuario certificado antes de ofrecer nada.

## Lo que esta guía no hace

- No sustituye a un abogado laboral, a un fiscalista ni a un actuario.
- No dictamina si una cláusula es legal; señala qué consultar.
- No calcula cuotas ni impuestos sobre el excedente de los topes legales en vales y fondo de ahorro.
- No calcula el impacto del aumento ni de la antigüedad reconocida en liquidaciones, horas extra o incapacidades del IMSS.

## Para practicar

Cada carpeta trae pliego, correo de Recursos Humanos, nómina y caso de control. Lee primero los tres documentos y después corre el caso de control.

| Empresa | Carpeta | Petición | Oferta | Autorizado |
|---|---|---:|---:|---:|
| Fábrica | [ejemplo/fabrica](ejemplo/fabrica/) | $28.3 M | $26.6 M | $27 M |
| Hotel | [ejemplo/hotel](ejemplo/hotel/) | $24.4 M | $13.3 M | $14 M |
| Autobuses | [ejemplo/autobuses](ejemplo/autobuses/) | $26.6 M | $21.4 M | $22 M |

Desde la carpeta de esta guía corre `python3 motor/motor.py ejemplo/hotel/caso.json`. En el Hotel, la oferta llega a 40 horas antes que la ley y requiere el equivalente a 16 puestos de relevo adicionales frente a la ley en 2027. En Autobuses, la petición cubre a 1,540 personas y la oferta da compensación anual en dinero a los 130 empleados sin familiares; el seguro de la petición sube de $17.7 a $29.3 millones al año en pesos de hoy en el décimo año.

### Cifras de control de Fábrica

La nómina original guarda la fecha del patrón anterior en otra columna. La nómina del caso de control ya trae la antigüedad reconocida.

| | Petición | Oferta |
|---|---|---|
| Costo de un año, con $27 millones autorizados | $28.3 millones | $26.6 millones |
| Ese costo después de ISR | $20.5 millones | $20.1 millones |
| Diez años, a precios de hoy | $299 millones | $281 millones |
| Sube el pago de cada mes, por persona | $1,340 | $530 |
| Recibe de más en el año, por persona | $19,620 | $20,580 |
| Entra a su Afore e Infonavit en el año | $2,960 | $2,060 |

Las mil personas reciben más al año con la oferta: unos $970 en promedio. A su Afore e Infonavit entran unos $910 menos, así que en total quedan casi igual. El bono llega a 307 personas y la meta de mayoría son 501 votos.

La petición también cabe con un solo recorte: 7.4% de aumento, vales de $280 o un bono de 14 días. La gente recibiría entre $880 y $1,440 menos al año que con la petición.

La oferta cabe mientras la carga social no pase de 38 centavos por peso. Con 40 no cabe ninguna de las dos; con 40 centavos de carga social y 5% de aumento, el fondo tendría que bajar a 2.8%. El acuerdo que aguanta, como explica el paso 6, es 5.4% de aumento con 2.3% de fondo. La diferencia entre la petición y la oferta es de $1.7 millones al año, y de $0.4 millones después de ISR en un solo año: lo mismo que medio día de huelga cada año (en diez años, 5 días de huelga).

Si la petición te da $24.2 millones, calculaste con la fecha de la nómina.
