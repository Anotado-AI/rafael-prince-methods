# Cómo revisar las llamadas y la aprobación de los créditos

## Llamadas a los vencidos

El registro de llamadas dice a quién todavía se le puede cobrar y a quién nadie ha buscado.

**Qué pides.** El registro de cada crédito atrasado, con fecha, teléfono marcado, si contestó, qué dijo y quién llamó. Debe incluir los vencidos ya cerrados, con arreglo o castigados. Cuenta solo las llamadas hechas mientras estuvo atrasado y antes de cerrarse: una llamada posterior no explica cómo terminó. Suma por folio cuántas veces le marcaron y cuántas contestó, y agrega las columnas `llamadas` y `contactos` en una copia de la lista de créditos. Compara la fecha de la primera llamada con la fecha en que cerraron los créditos. Si muchos cerraron antes, su porcentaje de arreglo no sirve para estimar lo que se recuperará hoy: dilo en la nota y pide el registro completo.

**Cómo lo revisas.** El motor separa en tres grupos a los créditos que el vendedor reporta vencidos, en `vencidos_por_llamadas`. En el ejemplo son 236. `arreglo` es la parte de los cerrados en ese grupo que liquidó con descuento. `por_peso` es lo recuperado por cada peso que debían todos los cerrados del grupo, incluidos los castigados, antes de la comisión de cobranza. Como ya promedia a los que no arreglaron, no multipliques uno por el otro. Ambos salen vacíos si hay menos de veinte cerrados.

| Grupo | Quiénes son | En el ejemplo | Qué hace el comprador |
|---|---|---|---|
| `contesta` | Contestaron al menos una vez | 92 créditos. De los ya cerrados se arregló 62% y se recuperaron $25 de cada $100 | Les ofrece un arreglo por escrito en el primer mes después de la compra |
| `sin_buscar` | Tienen menos de diez llamadas y ninguna respuesta | 31 créditos, con 2 llamadas en promedio. De los ya cerrados se arregló 43% y se recuperaron $19 de cada $100 | Los busca primero, con otro teléfono, en su trabajo y en su domicilio. Antes pregunta por qué casi no les llamaron |
| `no_contesta` | Tienen diez llamadas o más y ninguna respuesta | 113 créditos, con 68 llamadas en promedio. De los ya cerrados se arregló 14% y se recuperaron $6 de cada $100 | Comprueba que el teléfono sea del cliente. Si lo es, pide que salgan de la venta o paga por ellos menos de lo que se recupera de clientes así |

En el ejemplo, los 113 que no contestan deben $2.4 millones. Al precio pedido pagarías $2.2 millones por ellos, y de clientes así se recuperan $0.1 millones.

El precio máximo ya incluye lo que se recupera de los vencidos en promedio, así que no lo restes dos veces. Si los sacas de la venta, réstale al precio máximo lo que valen y pide que el vendedor quite del precio lo que cobra por ellos. No los borres de las tablas, o el motor calculará que menos clientes dejan de pagar.

**Veinte llamadas con el vendedor.** Escoge al azar veinte vencidos y guarda la semilla. `--sortea` escoge entre todos los créditos, así que aquí usa código. Pide las grabaciones de esos veinte. Antes del cierre la deuda y los datos todavía son del vendedor: alguien de su Cobranza marca desde su línea mientras quien te consulta escucha, en los horarios permitidos por la CONDUSEF, la comisión que protege a los usuarios de servicios financieros. Nadie habla de la deuda con otra persona que no sea el cliente.

En la llamada conviene confirmar cinco cosas con tono neutral: si reconoce el crédito, si ya hizo algún pago y a quién, si le habían marcado antes para cobrarle, si alguna vez le movieron una fecha de pago y cuánto podría pagar hoy para ponerse al corriente o cerrar la deuda. Compara cada respuesta con el registro. Si dice que nunca le llamaron y el registro trae cuarenta llamadas, el registro no sirve. Si el teléfono es de otra persona, lo buscaron en un número equivocado y todavía puede pagar.

## Cómo se aprobaron los créditos

El proceso de crédito explica por qué unos fallan más que otros. Una excepción es un crédito aprobado aunque el cliente no cumplía las reglas: no comprobó ingreso, la mensualidad rebasaba lo que podía pagar o tenía mal historial en el buró. El promotor es un vendedor a comisión que trae a los clientes.

**Qué pides.**

- El manual de crédito de hoy y el de hace dos años.
- La lista de excepciones, con fecha, motivo y quién autorizó cada una.
- El canal de cada crédito y, si entró por un promotor, cuál.
- La tabla con la que se le paga al promotor y a quien autoriza.

Pide el canal y las excepciones también de los créditos que ya se cerraron. Si la lista solo trae a los vivos, el motor no ve a los que ya se castigaron y las excepciones parecen mejores de lo que son.

**Cómo lo revisas.**

1. Compara los dos manuales regla por regla: ingreso mínimo, mensualidad contra ingreso, antigüedad en el empleo y buró. Anota qué se aflojó y desde qué mes, y busca ese mes en `cosechas`.
2. Lee `como_se_aprobaron`. `politica` son los que cumplían las reglas y `excepcion`, los que no. `tipos` separa las excepciones por motivo y `canales`, por dónde entró el crédito. `cae` es la parte que en su primer año llegó a 90 días de atraso, se castigó o recibió una prórroga: no todos esos créditos se pierden. Se mide en los que tienen un año o más. `por_peso` indica cuánto vale cada peso que deben.
3. Sortea veinte créditos que no traen excepción y revisa en su expediente si cumplían el manual de su fecha. Si alguno no cumplía, hay excepciones que nadie registró.
4. Busca quién autorizó cada excepción. Si es alguien que gana por crédito colocado, nadie estaba cuidando el riesgo.

| En el ejemplo | Créditos | 90 días de atraso o prórroga en su primer año | Cada $100 valen |
|---|---|---|---|
| Cumplían las reglas | 3,234 | 13% | $89 |
| Con excepción | 766 | 24% | $74 |

Por promotor entraron con excepción 29% de los créditos; en línea, 17%, y en sucursal, 9%.

**Qué haces con lo que salga.**

- **Bajar el precio.** Suma lo que valen los dos grupos: `saldo` por `por_peso` de cada uno, en la corrida con la tasa del comprador. Esa suma no resta los gastos ni el descuento por expedientes, así que compárala con un precio máximo que tampoco los reste. Si la suma queda abajo del precio máximo, usa la suma. En el ejemplo da $86.4 millones, casi lo mismo que el precio máximo de $86.3 millones: las excepciones ya están en la cuenta y sirven como argumento para negociar.
- **Dejar fuera un canal o los créditos con excepción.** Conviene cuando cada $100 de ese grupo valen bastante menos de lo que piden. Quita esos folios de las tres tablas en una copia, también los ya cerrados, y corre el motor. En el ejemplo quedan 3,234 créditos que valen $72.0 millones.
- **Pedir que los recompre.** Sirve si faltan firmas o encontraste excepciones sin registrar: el vendedor recompra los que lleguen a 90 días de atraso en el plazo que se pacte. Revísalo con `contrato.md`, porque un banco necesita permiso para recomprar.
