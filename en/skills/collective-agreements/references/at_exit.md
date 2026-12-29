# Advanced case: exit benefits

A pension costs almost nothing in year one and pays out for decades. Comparing it with other clauses requires bringing those payments to present value using assumptions not found in the union demands. A certified actuary is essential here.

| Proposal wording | `tipo` | Fields |
|---|---|---|
| Lifetime pension | `jubilacion` | `puntos` of final pay per year of service (0.01 is 1%), minimum `servicio`, `tope` (cap), `incremento` (annual increase) |
| Lump sum at retirement | `retiro_unico` | `dias` per year of service, minimum `servicio` |
| Months of pay on death | `defuncion` | `meses` |

If you omit `incremento`, the pension tracks inflation. If the demand is silent, calculate both: 0 and inflation.

## How to run it

1. **With all other clauses.** `python3 motor/motor.py case.json` includes the pension in annual cost as the level reserve needed each year. It is not year-one cash outflow: state that clearly.
2. **Alone, in present value.** Build a separate `case.json` with only the exit clause and any replacement benefit offered in exchange. Remove raises, vouchers, `vigente`, and any workweek, vacation, or health insurance clauses, because `valor`, `mapa`, and `busca` do not accept them together. Add `autorizado_valor` (the approved budget in today's pesos) and run `python3 motor/motor.py case.json valor`. Without `autorizado_valor`, those commands will not run. Never run `valor` on a case without exit clauses.
3. **Splitting the workforce.** With a `jubilacion` clause, `python3 motor/motor.py case.json mapa faltan` finds who should get the pension and who gets a savings fund, where `corte` is years left until retirement. Instead of `faltan`, it accepts `antiguedad`, where `corte` is starting seniority for pension eligibility. It requires a `jubilacion` clause.
4. **The full deal.** Put the chosen split as proposal two and run `valor`. For a six-year cutoff, give the pension `"quien": {"falta_max": 6}` (up to six years, inclusive) and the fund `"quien": {"falta_min": 6}` (more than six years, exclusive). If each person chooses between both, omit `quien` on both clauses and add `"elige": true` next to `nombre`.

With an exit clause, `busca` also evaluates in present value.

## Main assumptions

| Key | Meaning | Who owns it |
|---|---|---|
| `tasa` | Company discount rate for future payments | Finance; benchmark against Mexico's 30-year government bond |
| `tasa_persona` | Rate at which people discount future money | Assumption; test 10%, 12%, and 15% and report how results shift |
| `renuncia`, `despido` | Turnover before retirement | Last five years of departures |
| `edad_retiro`, `servicio_retiro` | Retirement requirements (set `servicio_retiro` equal to `servicio` in the clause unless the clause states a different minimum) | The clause |
| `se_jubila` | Share of eligible people retiring each year | Company history |
| `edad_obligada` | Age by which everyone retires | Company history |
| `mujeres` | Share of staff who are women | Human Resources |
| `altas` | Years of future hires included | 0 for current staff only; 10 to include future hires |

`factor_rotacion`, `factor_mortalidad`, and `factor_invalidez` scale departures, mortality, and disability (0.5 is half). Mortality uses Mexico's official EMSSA-15 table adjusted for longevity gains; disability uses EISS-97.

## What to review in the output

- `valor` is present-value cost; `caja_inicial`, year-one cash payout; `año_mas_caro`, peak annual cash payout and its year; `balance`, liability already earned from past service.
- `costo_con_fecha_de_nomina`: recognizing prior seniority can double pension cost.
- `cabe_en_futuros`: share of four thousand simulated scenarios where each proposal stays within budget (0.5 is half). Fitting only half leaves no cushion.
- `costo_con_10_años_de_contrataciones`: use when the approved budget also covers future hires.
- `a_favor_segun_tasa_personal`: how many people prefer the offer across different personal discount rates.
- `sensibilidad`: how much cost shifts with each assumption. If a reasonable shift flips the conclusion, lead with it in sentence one.

Also ask whether the company will fund a reserve or pay out of cash each year, which employee roster the last actuarial valuation used, and whether anyone retired without meeting formal rules ("special cases" make real cost higher than written terms).
