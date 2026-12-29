# Las cláusulas que el motor sabe calcular

| Lo que dice el papel | `tipo` | Campos |
|---|---|---|
| Aumento al sueldo | `sueldo` | `puntos`: 0.08 es 8%. Ya lleva carga social e impuestos |
| Vales, ayuda de transporte o útiles: pesos fijos al mes | `monto` | `pesos` al mes por persona. Sube con la inflación, salvo que pongas `incremento` |
| Fondo de ahorro | `fondo_ahorro` | `puntos`: solo lo que aporta la empresa |
| Días de sueldo cada año desde cierta antigüedad | `pago_antiguedad` | `dias`, `cumple`, `repite: true` |
| Días de sueldo al llegar a cierta antigüedad y otra vez cada tantos años | `pago_antiguedad` | `dias`, `cumple`, `repite: true`, `cada`: 5 si es cada cinco años |
| Días de sueldo una sola vez, al llegar a cierta antigüedad | `pago_antiguedad` | `dias`, `cumple`, `repite: false` |
| Días adicionales de aguinaldo | `aguinaldo` | `dias`, `grava: true` |
| Prima vacacional más alta | `prima_vacacional` | `puntos` adicionales sobre las vacaciones de ley: pasar de 25% a 50% es 0.25 |
| Reducir horas semanales | `jornada` | `horas` o calendario por año |
| Días adicionales de vacaciones | `vacaciones` | `dias`, `prima` y `dias_relevo` |
| Seguro de gastos médicos | `servicio` | `prima`, `incremento` y `cobertura` |
| Pago único al firmar | `pago_unico` | `pesos` por persona, una sola vez |
| Jubilación, pago al jubilarse, pago por fallecimiento | | Están en `al_salir.md` |

`pago_antiguedad` paga también a quien cumple los años durante el primer año (a diferencia de `ant_min` en `quien`, que solo cuenta a quien ya los tenía al inicio).

El aumento al sueldo sube las cláusulas nuevas que dependen del salario, y el motor lo suma solo: con 8% de aumento, un bono de 20 días cuesta 8% más.

En `prima_vacacional`, el motor calcula sobre los días de vacaciones de ley. Si la empresa ya da más días que la ley, el costo real será mayor; adviértelo en la respuesta.

Puedes capturar solo la diferencia contra lo que ya se paga, o registrar la prestación actual en `vigente` y marcar su sustitución. Si los vales pasan de $600 a $900, `pesos` es 300.

Reconocer antigüedad no tiene tipo propio: modifica la nómina y mueve todas las cláusulas ligadas a los años de servicio.

Para los campos, bases y prestaciones vigentes de jornada, vacaciones y seguro, consulta [jornada, vacaciones y seguro](tiempo_y_cobertura.md).

## Campos para pagos en dinero

- `grava: true`: el pago lleva carga social e impuestos, así que la empresa gasta más y la persona recibe menos. Nunca lo pongas en `sueldo`, que ya los incluye y los contaría dos veces.
  - **Bonos en efectivo:** casi siempre llevan `grava: true`.
  - **Vales y fondo de ahorro:** no lo llevan mientras respeten los topes legales. Si `pasan` avisa que alguien excede el tope, corre con y sin `grava`: el costo real queda entre ambos.
  - **Aguinaldo adicional:** usa `grava: true`. Lo exento son 30 UMA al año ($3,519 con la de 2026) y 15 días de salario mínimo ya lo rebasan. Pregunta al fiscalista, porque la ley habla de 30 días de salario mínimo y hay quien lo interpreta así.
  - **Prima vacacional adicional:** lo exento son 15 UMA ($1,760). La prima vigente de 25% suele consumirlo con cinco años de antigüedad y $352 diarios; si es el caso, usa también `grava: true`.
- `quien`: define a quién cubre. `ant_min` y `ant_max` son antigüedad al inicio del contrato (desde y menos de); `edad_min` y `edad_max`, la edad. Ejemplo: `"quien": {"ant_min": 5}`. En diez años, quien alcanza el corte empieza a cobrar. Un trato distinto por edad se puede impugnar: llévalo al abogado.
- `salario`: cuántas veces el sueldo de la nómina se usa para pagar. Si la nómina trae el base, la cláusula paga con el integrado y este es 6% mayor, pon 1.06.
- `solo_actuales: true`: excluye a quienes entren después de la firma. Combinado con `quien`, excluye también a quien cumpla el requisito después. Cambia la cuenta de diez años.
- `ya`: vales (pesos al mes) o fondo de ahorro (`0.02` es 2%) que ya se pagan hoy. No cambia el costo: solo permite que `pasan` revise el tope legal sobre el total. El motor no suma lo que está en `vigente` al medir el tope; si pusiste la prestación en `vigente` y agregas una cláusula con el incremento, pon también `ya` con lo que ya se da. Si usas `reemplaza` con el total, no pongas `ya`.
- `activa: false`: conserva la cláusula escrita pero la saca del cálculo.

**Aumentos distintos por antigüedad.** Escribe una cláusula `sueldo` por grupo con su propio `quien`, sin traslapes. No uses `acuerdos`, porque prueba un aumento general encima: compara cada oferta por separado o usa `busca`.

**Aumentos distintos por categoría.** El motor no distingue puestos. Haz un caso por categoría con su propia nómina y suma costos y personas. No uses `cabe` ni `acuerdos`, porque compararían una sola categoría contra todo lo autorizado.

**Dos cláusulas del mismo tipo en `busca`.** El resultado las numera en el orden escrito: `sueldo[1].puntos` y `sueldo[2].puntos`.

**Aumento pactado para el segundo año.** El motor no lo calcula: desde el segundo año aplica el supuesto `aumento`. Compara el primer año y dilo en la respuesta. Un aumento a 24 meses se compara por año.

## Palabras que cambian el costo

- **«Al cumplir», «a los que cumplan».** Se paga una sola vez.
- **«Cada año», «anualmente», «a partir de».** Se paga todos los años.
- **«Por cada año» o «por año de servicio».** Puede significar cada año que pasa o multiplicar por toda la antigüedad. Pregunta cuál aplica y si tiene tope.
- **«Salario integrado».** Incluye aguinaldo, prima vacacional y otras prestaciones. Saca de un recibo real cuánto supera al sueldo base.
- **«Los que ingresaron antes de» o «a partir de».** Divide a la plantilla en dos grupos con prestaciones distintas.
- **«Como se acostumbra», «usos y costumbres», «como hasta hoy».** No agrega costo hoy, pero así redactado puede volver exigible un pago voluntario. Pide la lista real del año pasado y propón dejarla cerrada en el contrato.

## Lo que no entra en el motor

El motor no calcula uniformes, equipo, becas, préstamos, permisos ni cláusulas sindicales. Pide el gasto real del año pasado, muéstralo en un renglón aparte de la tabla y captúralo en `aparte` para que se reste de lo autorizado. Haz lo mismo con útiles o lentes comprados por la empresa y con cualquier gasto vigente que deba caber en lo autorizado. No lo metas en otro tipo de cláusula.

Las obligaciones de ley (prima de antigüedad, indemnización, aguinaldo de 15 días, vacaciones) ya existen y no son costo de la negociación.
