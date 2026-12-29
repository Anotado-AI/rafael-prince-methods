# Cómo se escribe `caso.json`

```json
{
  "fecha": "2027-03-01",
  "padron": "lista_limpia.csv",
  "base_antiguedad": "reconocida",
  "autorizado": 9000000,
  "huelga": {"margen_dia": 600000, "caidos": 0.5},
  "supuestos": {"carga": 0.33, "neto_sueldo": 0.88, "inflacion": 0.04, "salario_minimo": 348.12},
  "propuestas": [
    {"nombre": "Petición del sindicato", "clausulas": [
      {"tipo": "sueldo", "puntos": 0.07},
      {"tipo": "monto", "pesos": 250},
      {"tipo": "pago_antiguedad", "dias": 12, "cumple": 10, "repite": true, "grava": true}]},
    {"nombre": "Oferta de la empresa", "clausulas": [
      {"tipo": "sueldo", "puntos": 0.05},
      {"tipo": "monto", "pesos": 250},
      {"tipo": "fondo_ahorro", "puntos": 0.015},
      {"tipo": "pago_antiguedad", "dias": 12, "cumple": 10, "repite": true, "grava": true}]}
  ]
}
```

Los números de arriba solo muestran el formato; no los copies.

- `fecha`: día en que empieza el contrato. De ahí salen edad y antigüedad.
- `padron`: ruta a un CSV o Excel junto al caso, o lista de `[edad, antigüedad reconocida, antigüedad en nómina, sueldo diario]`.
- `base_antiguedad`: `reconocida` o `nomina`. El motor calcula el costo con las dos.
- `autorizado`: lo autorizado por el consejo, en pesos **por año**, antes de ISR y con el aumento y la carga social incluidos. Si el límite cubre toda la vigencia o viene sin carga social, pide que lo confirmen en esta forma.
- `huelga`: `margen_dia` es el margen antes de pagar sueldos que se pierde cada día de huelga y no se recupera; `caidos`, la parte de salarios caídos que termina pagando la empresa. Hacen falta ambos. Si no conoces `caidos`, corre con 0 y con 1 y da el rango. Si no conoces el margen, quita `huelga` y el motor omite el cálculo de huelga.
- `aparte`: lo que cuesta el acuerdo al año y el motor no calcula, como uniformes. El motor lo resta de lo autorizado.
- `cubiertas`: cuántas personas cubre el contrato si tu lista tiene menos por renglones apartados. De ahí sale la mayoría y el motor reserva de lo autorizado el costo promedio de esas personas.

## La lista de personal

Una persona por renglón. El motor busca los encabezados en los primeros doce renglones y reconoce estos:

| Dato | Títulos que reconoce |
|---|---|
| Clave | `Clave`, `No. empleado`, `Empleado` |
| Edad | `Fecha de nacimiento` o `Edad` |
| Ingreso según la nómina | `Fecha de ingreso`, `Fecha de alta` o `Antigüedad nómina` (en años) |
| Antigüedad reconocida | `Antigüedad reconocida desde` (fecha), `Fecha de antigüedad` o `Antigüedad reconocida` (en años). Si está vacía, usa la fecha de ingreso |
| Sueldo | `Sueldo diario`, `Sueldo diario base`, `Salario diario`, `Sueldo mensual` o `Salario mensual`. Un título que solo dice `Sueldo` o `Salario` se lee como mensual |

El motor deduce el orden de las fechas y lo reporta en `fechas`. Basta una como 03/25/2021 para leer todo el archivo como mes/día/año. Si ninguna lo aclara, lee día/mes/año y avisa que no se distingue. Si el archivo mezcla ambos órdenes, también lee día/mes/año, deja fuera las fechas imposibles y puede leer mal las demás. En esos dos casos pregunta el formato al área de nómina y cambia las fechas a 2021-03-04.

El motor lee las cifras con punto decimal y coma de miles, como en México: 1,250.50. Si una celda usa coma decimal, como 512,30 o 1.250,50, toda la columna se lee así y sale en `cifras`. Si todas las cifras de un sueldo traen tres dígitos después del punto, como 1.250, el motor las lee como decimales y también avisa. El motor no lee cifras con palabras, como «18 mil» o «1.2 millones», y avisa en qué renglón están. Escribe la cantidad completa.

En Excel lee solo la hoja que quedó abierta al guardar.

## Supuestos

| Clave | Qué es | Quién lo tiene |
|---|---|---|
| **Mueven la cuenta de un año** | | |
| `carga` | Carga social: lo que paga la empresa encima de cada peso de aumento (0.35 son 35 centavos). Incluye IMSS, Infonavit, impuesto sobre nómina, aguinaldo y prima vacacional vigentes | Nómina, con el gasto del año pasado |
| `neto_sueldo` | Lo que recibe la persona al año por cada peso de aumento, ya con aguinaldo y prima vacacional y después de cuotas e impuestos. Quien gana cerca del mínimo recibe más porque paga casi nada de ISR | Nómina, con recibos de tres sueldos distintos |
| **Mueven lo que recibe la persona y el costo después de ISR** | | |
| `en_el_recibo` | De lo neto que recibe por el aumento, la parte que llega en el pago de cada mes. El resto llega con aguinaldo y prima vacacional | Nómina, con los mismos recibos |
| `al_ahorro` | Lo que entra a Afore e Infonavit de la persona por cada peso bruto de aumento: 0.17 son 17 centavos | Nómina |
| `isr` | Tasa de ISR de la empresa. Si no pagará ISR ese año, pon 0 | Fiscalista |
| `deducible` | Parte de vales y fondo de ahorro que deduce la empresa: 0.53, o 0.47 si las prestaciones exentas bajan como proporción de todo lo pagado a la plantilla. Un aumento de sueldo con prestaciones fijas puede provocar esa baja (RMF, regla 3.3.1.29) | Fiscalista |
| `tope_vales`, `tope_fondo` | Topes exentos de vales al mes y fondo de ahorro al año, en pesos por persona. Cambian cada febrero con la UMA | Fiscalista |
| **Mueven los diez años** | | |
| `aumento`, `merito` | Alza anual de sueldos desde el segundo año, por revisión y por ascensos | Historia de la empresa |
| `inflacion` | Trae los pagos a pesos de hoy y actualiza los vales | Encuesta de Banco de México |
| `renuncia` | `[[años de antigüedad desde, parte que renuncia al año], …]`. Con `[[0, 0.30], [1, 0.12]]`, renuncia 30% de quien no cumple un año y 12% del resto | Renuncias de los últimos cinco años por antigüedad |
| `despido` | Mismo formato que `renuncia` | Bajas por despido |
| `sueldo_entrada`, `entrada` | Sueldo diario y edades, `[[edad, parte], …]`, de los reemplazos que entran por salidas | Contrataciones del último año |
| **Solo revisa la lista de personal** | | |
| `salario_minimo` | Salario mínimo diario de la zona y año. Si se omite, usa $348.12 (general de 2027). En la frontera norte es $462.91 | Comisión Nacional de los Salarios Mínimos |

Los supuestos para pagos al salir están en `al_salir.md`.

Captura completo el aumento del pliego: 8% es 0.08. No restes lo que la empresa ya planeaba dar y confirma que lo autorizado lo incluye.

Confirma si el porcentaje de `carga` ya incluye lo que suben el aguinaldo y la prima vacacional. Si solo trae cuotas e impuesto sobre nómina, el costo saldrá bajo porque el motor no los suma aparte.

Con un aumento, quien rebasa el límite de ingreso mensual pierde completo el subsidio para el empleo. En 2027 el límite es $12,699.39 al mes y el subsidio, unos $635 (DOF, 28 de diciembre de 2026). En 2026 eran $11,492.66 y $536. Usa los del año en que empieza el contrato; el límite cambia por decreto y el subsidio, además, con la UMA de cada febrero. El motor no lo calcula: compara el sueldo mensual (sueldo diario × 30.4), cuenta cuántas personas cruzan el límite con cada propuesta y dilo.

`neto_sueldo` y `en_el_recibo` salen de la misma cuenta. Si de un aumento de $100 llegan $81 en el pago de cada mes y $4 con aguinaldo y prima vacacional, `neto_sueldo` es 0.85 y `en_el_recibo` es 0.95 (81 ÷ 85 = 0.95). El motor usa `en_el_recibo` también en pagos con `grava: true`: llevan cuotas e impuestos, pero no hacen crecer aguinaldo ni prima vacacional. Con `carga` de 0.35, un bono cuesta $1.28 por peso (1.35 × 0.95 = 1.28).

Para `vigente` y las columnas opcionales de horas, relevo y familiares, consulta [jornada, vacaciones y seguro](tiempo_y_cobertura.md).

## Qué contesta el motor

| Resultado | Qué es |
|---|---|
| `padron_leido` | Renglones leídos, excluidos y motivos, columnas sin reconocer, fechas de ingreso repetidas y cómo se leyeron las cifras dudosas |
| `limite` | Sale si hay gastos `aparte` o personas apartadas: lo autorizado, lo que se resta y lo que queda para las cláusulas. `cabe` y los acuerdos se miden contra lo que queda |
| `falta` | Datos indispensables ausentes. Mientras falte algo, el motor no calcula |
| `supuestos_del_ejemplo` | Supuestos tomados del ejemplo porque tu caso no los incluyó |
| `comprueba_primero` | De esos, los que mueven la cuenta de un año, en orden de importancia |
| `revision` | Las mismas alertas del comando `padron` |
| `cruce` | Personas por edad al inicio y antigüedad al cierre del primer año |
| `poco` | Costo adicional de cada ajuste chico por cláusula, con `costo`, `llega` y `persona` |
| `propuestas[].costo`, `cabe` | Gasto anual de la empresa con la plantilla de hoy, y si cabe en lo autorizado |
| `propuestas[].cabe_hasta_cargos_de` | Tope de carga social con el que todavía cabe la propuesta (0.38 son 38 centavos por peso; cero indica que no cabe ni sin carga social) |
| `propuestas[].costo_total` | Sale junto con `limite`: suma lo que va aparte y las personas apartadas. Compáralo con lo autorizado completo y úsalo en la respuesta |
| `propuestas[].despues_isr` | Costo menos el ISR ahorrado por deducciones. Solo sale en casos de dinero; no lo calcules a mano en jornada o seguro |
| `propuestas[].clausulas[]` | De cada cláusula: `costo`, `llega`, `personas` cubiertas y `pasan` (quienes rebasan el tope legal de vales o fondo) |
| `propuestas[].llega`, `promedio` | Total que recibe la gente en el año y promedio por persona. El fondo cuenta solo lo que pone la empresa |
| `propuestas[].mes` | Cuánto sube el pago de cada mes por persona en promedio: suma aumento y vales y resta lo que ahorra la persona en el fondo. No incluye bonos anuales |
| `propuestas[].ahorro` | Cuánto más entra al año a Afore e Infonavit por persona en promedio. Va aparte de `llega` y `promedio` |
| `por_antiguedad` (dentro de cada propuesta) | Lo que recibe cada grupo de antigüedad (menos de 5, 5 a 9, 10 a 14, 15 o más) en dinero, horas libres, días libres y asegurados |
| `propuestas[].grupos`, `mes_grupos`, `ahorro_grupos` | Ingreso anual, pago de cada mes y Afore e Infonavit por grupo de edad: menores de 30, de 30 a 49 y de 50 o más. Su tamaño está en `comparacion.grupos` |
| `costo_con_fecha_de_nomina` | Costo si la antigüedad se cuenta desde la fecha de ingreso en nómina |
| `diez_años_a_precios_de_hoy`, `por_año_a_precios_de_hoy` | Total de diez años y cada año en pesos de hoy si cada baja se cubre con un reemplazo. El primer año suele ser menor que `costo` porque el reemplazo gana menos y no cobra bono |
| `mas`, `igual`, `menos`, `a_favor` | Personas que reciben más, igual o menos con la oferta que con la petición. `a_favor` suma más e igual |
| `con_ahorro` | Personas que quedan igual o mejor sumando Afore e Infonavit. Dentro de `acuerdos`, el mismo nombre designa un acuerdo |
| `mayoria` | Meta de votos: más de la mitad de las personas cubiertas |
| `pierden` | De quienes reciben menos: promedio anual de pérdida, antigüedad, rango de edad y cuántas tienen 15 años o más (el corte de 15 es fijo en el motor) |
| `diferencia` | Cuánto cuesta de más la petición que la oferta en un año, antes de ISR |
| `huelga_diez` | Diferencia de diez años en pesos de hoy entre petición y oferta, costo de un día de huelga y días equivalentes; `despues_isr` trae `dif`, `dia` y `dias` después de ISR. Es la cifra principal de huelga |
| `huelga.costo_dia`, `huelga.dias` | Solo en casos de dinero: costo de un día de huelga y días equivalentes a la diferencia de un año antes de ISR. Si `dias` sale vacío, revisa el margen |
| `huelga.diferencia_isr`, `huelga.dias_isr` | Dato secundario de un solo año después de ISR (solo casos de dinero). Si salen cero o negativos, la oferta cuesta igual o más que la petición |
| `huelga.persona_dia` | Dato informativo: qué parte de su sueldo anual pierde una persona por cada día de huelga (útil al hablar de la votación) |
| `acuerdos` | Combinaciones de aumento y fondo de ahorro que caben (ver paso 6) |
| `peticion_con_un_recorte` | Petición con una cláusula recortada: `queda_en` es el máximo que cabe y `menos_que_la_peticion`, lo que deja de recibir cada persona. Si `queda_en` sale vacío, no cabe ni quitando esa cláusula |
| `por_aumento`, en `busca` | Por cada aumento que cabe, la combinación con menos personas abajo de la petición y, si hay empate, con más dinero en el año en promedio (`mas_en_el_año`), y la que más sube el pago de cada mes (`mas_cada_mes`) |
| `riesgos` | Costo, si caben y `a_favor` con cinco centavos más de carga social, cinco centavos menos de neto y la otra fecha de antigüedad |
