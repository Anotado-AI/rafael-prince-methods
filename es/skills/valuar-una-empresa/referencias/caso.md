# Cómo llenar caso.json

Con el sector, las ventas y la utilidad ya se calcula un valor. **Lo que no sepas va en `null`:** el programa indica qué supuso y cuánto pesa. Escribe los montos en `unidad`, en pesos mexicanos de cada año y con inflación; los porcentajes van en puntos (15 es 15%).

| Llave | Qué va |
|---|---|
| `unidad`, `fecha` | `"millones"`, `"miles"` o `"pesos"`; `"2026-12"` |
| `para` | `"comprar"`, `"vender"` o `"socio"` |
| `empresa` | `nombre`, `que_hace` en una oración y `sector`: `alimentos`, `agencias_de_autos`, `internet`, `cines`, `software`, `abarrotes`, `tiendas`, `distribucion`, `manufactura`, `materiales`, `construccion`, `restaurantes`, `hoteles`, `transporte`, `servicios`, `escuelas_clinicas`, `campo` u `otro` |

## `negocio`
| Llave | Qué va |
|---|---|
| `ventas` | Ventas del último año completo, sin IVA. Obligatoria |
| `crece_cantidad_pct`, `crece_precio_pct` | Crecimiento del próximo año, separado en volumen (unidades o clientes) y precio |
| `crece_despues_pct` | Crecimiento anual después del año diez, para siempre |
| `mercado_crece_pct` | Lo que crece su mercado en cantidad |
| `cliente_mayor_pct`, `cliente_mayor_deja_pct` | Porcentaje de ventas que compra el cliente más grande y cuánto deja de cada $100, antes de gastos generales |
| `se_va_con_el_dueno_pct` | Porcentaje de ventas que se iría con el dueño |
| `por_que_se_quedan`, `protege` | Por qué regresan los clientes y qué impide que un competidor se los quite |

## `efectivo`
| Llave | Qué va |
|---|---|
| `utilidad_operacion`, `depreciacion`, `ajustes` | La utilidad del estado de resultados y cada corrección aparte: `{"que": "Sueldo de mercado para quien dirige", "suma": -2}`. Con signo menos si baja la utilidad. Si revisaste y no hay correcciones, pon `[]` |
| `ebitda` | Solo si los papeles no traen utilidad de operación y depreciación. Va ya corregido |
| `ebitda_en_10_anos_pct` | Pesos de EBITDA por cada $100 de venta en el año diez. `null` si no hay razón para que cambie |
| `costos_fijos` | Costos que no bajan aunque venda menos |
| `invierte_al_ano` | Inversión normal en equipo y locales para reponer y crecer. En `obras`, las grandes de una sola vez por pagar: `{"que": "", "ano": 1, "monto": 6}` |
| `por_cobrar`, `inventario`, `por_pagar`, `anticipos`, `otros_de_trabajo` | Del balance. En `otros_de_trabajo` va el IVA a favor y, con signo menos, nómina o impuestos corrientes por pagar |

## `valor` y `precio`
| Llave | Qué va |
|---|---|
| `tasa_pct` | `null`, salvo que la persona traiga su tasa. El programa la estima por sector y tamaño |
| `deuda` | Créditos bancarios, arrendamientos, factoraje, préstamos de socios e impuestos atrasados |
| `caja_libre` | Solo la caja que no usa la operación |
| `capital_al_cierre` | Capital de trabajo el día de la entrega. Lo que falte frente al normal se descuenta al dueño |
| `pasivos_laborales`, `inmuebles_aparte`, `impuestos_y_gastos_de_la_venta` | También ajustan lo que recibe el dueño. El impuesto lo calcula su contador |
| `precio.monto`, `precio.incluye_deuda` | `true` si con ese dinero se paga la deuda; `false` si es por las acciones y la deuda se queda en la empresa |

## `mejoras`, `comprador` y `socio`
- **Cada mejora:** `que`; `deja_al_ano` (EBITDA) o `libera_de_una_vez` (caja que se libera una vez); `en_anos` (cuánto tarda); `cuesta`; `repone_cada_anos` si es equipo; `en_el_plan`: `"no"`, `"en_parte"` o `"si"`. Entra solo con prueba; lo no comprobado va con `"activa": false` y pasa a las preguntas. Si la mejora ya viene en el plan pero su costo no, pon ese costo en `obras`.
- **`comprador`** (solo si se compra o vende a alguien del giro): `quien` (como «otra tostadora» o «un competidor», para que encaje en una frase), `ahorra_al_ano`, `cuesta_unir` y `pierde_de_una_vez` (lo que valen los clientes que se van). Si solo conoces `costos_repetidos`, el programa calcula lo demás. Si no se une con otra empresa, `null`.
- **`socio`** (con `"para": "socio"`): `entra_a` (`"a_la_empresa"` o `"al_dueno"`), y `pct` o `dinero`. En `precio.monto` va la valuación de la empresa antes de que entre ese dinero.

## `fuentes` y `falta`
- `fuentes`: `"negocio.ventas": "Estado de resultados 2026, renglón 3"`. Usa la ruta de la llave; una mejora es `"mejoras.1.deja_al_ano"`. Si calculaste la cifra, escribe la cuenta.
- `falta`: lista de textos, el más importante primero: `"Contrato con el cliente más grande, con Ventas: compra 31% y vence en marzo"`.

La app guarda y abre este mismo archivo. Si la persona ya trae uno, parte de él y conserva lo que escribió, salvo que un papel lo contradiga.
