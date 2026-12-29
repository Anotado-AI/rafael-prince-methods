# How to fill in case.json

The sector, sales, and profit are enough to calculate a value. **Leave anything unknown as `null`:** the program shows what it assumed and how much it matters. The keys stay in Spanish because the app opens the same file. Enter amounts in `unidad`, in Mexican pesos for each year (including inflation), and percentages in points (15 means 15%).

| Key | What goes in |
|---|---|
| `unidad`, `fecha` | Unit: `"millones"` (millions), `"miles"` (thousands), or `"pesos"`. Date: `"2026-12"` |
| `para` | `"comprar"` (buying), `"vender"` (selling), or `"socio"` (bringing in a partner) |
| `empresa` | `nombre`, the name; `que_hace`, what it does in one sentence; `sector`: `alimentos` (food), `agencias_de_autos` (car dealers), `internet`, `cines` (cinemas), `software`, `abarrotes` (groceries), `tiendas` (stores), `distribucion`, `manufactura`, `materiales`, `construccion`, `restaurantes`, `hoteles`, `transporte`, `servicios`, `escuelas_clinicas` (schools and clinics), `campo` (farming), or `otro` (other) |

## `negocio` (the business)
| Key | What goes in |
|---|---|
| `ventas` | Last full year’s sales, excluding VAT. Required |
| `crece_cantidad_pct`, `crece_precio_pct` | Next year’s growth, split into volume (units or customers) and price |
| `crece_despues_pct` | Annual growth after year ten, indefinitely |
| `mercado_crece_pct` | How fast the market grows in volume |
| `cliente_mayor_pct`, `cliente_mayor_deja_pct` | Share of sales from the largest customer, and profit left per $100 of sales before overhead |
| `se_va_con_el_dueno_pct` | Share of sales that would leave with the owner |
| `por_que_se_quedan`, `protege` | Why customers come back and what stops competitors from taking them |

## `efectivo` (cash)
| Key | What goes in |
|---|---|
| `utilidad_operacion`, `depreciacion`, `ajustes` | Operating profit from the income statement, depreciation, and each adjustment separately: `{"que": "Market salary for whoever runs it", "suma": -2}`. Use a negative number if it lowers profit. If you checked and none apply, enter `[]` |
| `ebitda` | Only if the documents do not report operating profit and depreciation. Enter it already adjusted |
| `ebitda_en_10_anos_pct` | EBITDA per $100 of sales in year ten. Leave `null` if there is no reason for it to change |
| `costos_fijos` | Costs that do not fall when sales drop |
| `invierte_al_ano` | Normal annual capital spending on equipment and premises, for maintenance and growth. Large one-time projects go in `obras`: `{"que": "", "ano": 1, "monto": 6}` |
| `por_cobrar`, `inventario`, `por_pagar`, `anticipos`, `otros_de_trabajo` | From the balance sheet: receivables, inventory, payables, customer prepayments, and other operating items such as VAT credits (negative for payroll or current taxes owed) |

## `valor` (value) and `precio` (price)
| Key | What goes in |
|---|---|
| `tasa_pct` | Cost of capital. Leave `null` unless the person has their own rate; the program estimates it from sector and size |
| `deuda` | Debt: bank loans, leases, factoring, shareholder loans, and overdue taxes |
| `caja_libre` | Only cash not needed for operations |
| `capital_al_cierre` | Expected working capital at closing. Any shortfall below the normal level is deducted from what the owner receives |
| `pasivos_laborales`, `inmuebles_aparte`, `impuestos_y_gastos_de_la_venta` | Labor liabilities, real estate sold separately, and taxes and sale expenses. They also adjust what the owner receives; taxes come from their accountant |
| `precio.monto`, `precio.incluye_deuda` | The price; `true` if that money pays off the debt, `false` if it is for the shares and the debt stays in the company |

## `mejoras` (improvements), `comprador` (buyer), and `socio` (partner)
- **Each improvement:** `que` (description); `deja_al_ano` (annual EBITDA gain) or `libera_de_una_vez` (one-time cash release); `en_anos` (years to deliver); `cuesta` (cost); `repone_cada_anos` (replacement cycle, if equipment); and `en_el_plan` (`"no"`, `"en_parte"`, or `"si"`). Include it active only with evidence; anything unverified gets `"activa": false` and moves to the questions. If an improvement is already in the plan without its cost, put that cost in `obras`.
- **`comprador`** (only when buying, or selling to a buyer in the same industry): `quien` (phrased to fit a sentence, such as “another roaster”); `ahorra_al_ano` (annual savings); `cuesta_unir` (integration cost); and `pierde_de_una_vez` (value of departing customers). If you only know the overlapping costs (`costos_repetidos`), the program estimates the rest. If no combination is planned, set `null`.
- **`socio`** (when `"para": "socio"`): `entra_a` (`"a_la_empresa"` into the company, or `"al_dueno"` to the owner), plus `pct` (stake) or `dinero` (cash invested). Set `precio.monto` to the pre-money valuation before the new cash comes in.

## `fuentes` (sources) and `falta` (missing)
- `fuentes`: `"negocio.ventas": "2026 income statement, line 3"`. Use the key path; an improvement is `"mejoras.1.deja_al_ano"`. If you calculated the figure, show the math.
- `falta`: a list of items, most important first: `"Contract with the largest customer, from Sales: it buys 31% and expires in March"`.

The app saves and opens this same file. If the person already has one, start from it and keep their entries unless a document contradicts them.
