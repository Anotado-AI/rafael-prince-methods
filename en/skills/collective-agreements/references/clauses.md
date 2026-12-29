# Clauses the engine can calculate

All amounts with $ are in Mexican pesos.

| Proposal wording | `tipo` | Fields |
|---|---|---|
| Base pay raise | `sueldo` | `puntos`: 0.08 is 8%. Payroll charges and taxes are built in |
| Vouchers, transit, or school aid: fixed monthly pesos | `monto` | `pesos` per person per month. Tracks inflation unless you set `incremento` |
| Savings fund | `fondo_ahorro` | `puntos`: company contribution only |
| Days of pay every year from a given seniority | `pago_antiguedad` | `dias` (days), `cumple` (years), `repite: true` |
| Days of pay at a seniority milestone and every N years after | `pago_antiguedad` | `dias`, `cumple`, `repite: true`, `cada`: 5 for every five years |
| One-time days of pay on reaching a seniority milestone | `pago_antiguedad` | `dias`, `cumple`, `repite: false` |
| Extra days of year-end bonus (aguinaldo) | `aguinaldo` | `dias`, `grava: true` |
| Higher vacation premium | `prima_vacacional` | `puntos` added on statutory vacation days: 25% to 50% is 0.25 |
| Shorter workweek | `jornada` | `horas` or a year-by-year schedule |
| Extra vacation days | `vacaciones` | `dias`, `prima`, and `dias_relevo` |
| Health insurance | `servicio` | `prima`, `incremento`, and `cobertura` |
| One-time signing bonus | `pago_unico` | `pesos` per person, once |
| Pension, retirement lump sum, death benefit | | See `at_exit.md` |

`pago_antiguedad` also pays anyone who hits the milestone during year one (unlike `ant_min` in `quien`, which only counts people who already had those years at the start).

The raise automatically lifts new pay-linked clauses: with an 8% raise, a 20-day bonus costs 8% more.

For `prima_vacacional`, the engine uses statutory vacation days. If the company already grants more vacation days than the law requires, the real cost will be higher; note this in the report.

You can enter just the increase above current pay, or log existing benefits in `vigente` and mark replacements. If monthly vouchers rise from $600 to $900, `pesos` is 300.

Recognizing seniority has no clause type: it updates the employee list and moves every seniority-linked clause.

For fields, bases, and existing benefits on workweek, vacation, and health insurance, see [workweek, vacation and health coverage](time_and_coverage.md).

## Fields for cash clauses

- `grava: true`: the payment carries payroll charges and taxes like wages, raising employer cost and lowering take-home pay. Never set it on `sueldo`, which already includes them.
  - **Cash bonuses:** almost always take `grava: true`.
  - **Vouchers and savings fund:** exempt while within statutory caps. If `pasan` flags anyone above the cap, run with and without `grava`; the true cost lies between the two.
  - **Extra year-end bonus days:** use `grava: true`. The exemption is 30 UMA a year ($3,519 in 2026), which 15 days at minimum wage already exceeds. Verify with the tax adviser because the statute says 30 days of minimum wage and some read it literally.
  - **Extra vacation premium:** the exemption is 15 UMA ($1,760). An existing 25% premium usually uses it up at five years of seniority and a $352 daily wage; if so, use `grava: true` here too.
- `quien`: eligibility filter. `ant_min` and `ant_max` filter starting seniority (from and under); `edad_min` and `edad_max` filter age. Example: `"quien": {"ant_min": 5}`. Over ten years, people start collecting as they cross the threshold. Age-based distinctions carry legal risk in Mexico: have a labor lawyer review them.
- `salario`: wage multiplier against payroll pay. If payroll lists base pay and the clause pays on an integrated wage 6% higher, enter 1.06.
- `solo_actuales: true`: excludes anyone hired after signing (and, with `quien`, anyone who qualifies later). Affects the ten-year projection.
- `ya`: existing monthly vouchers (pesos) or savings fund (`0.02` is 2%). Does not change cost; it lets `pasan` check the statutory cap on total benefits. The engine does not add `vigente` when checking caps: if you put a benefit in `vigente` and add an incremental clause, also set `ya` to the existing level. If you use `reemplaza` with the full new rate, omit `ya`.
- `activa: false`: keeps the clause in the file but excludes it from calculations.

**Different raises by seniority.** Add one `sueldo` clause per bracket with non-overlapping `quien` filters. Do not use `acuerdos`, which tests a flat raise on top: compare offers directly or use `busca`.

**Different raises by job category.** The engine does not track job titles. Run one case per category with its own payroll file and sum costs and people. Ignore `cabe` and `acuerdos`, which would compare one category against the full approved budget.

**Two clauses of the same type in `busca`.** Output numbers them in order: `sueldo[1].puntos` and `sueldo[2].puntos`.

**Second-year scheduled raise.** The engine does not model it: from year two on, pay grows by `aumento`. Compare year one and state this clearly. Compare a 24-month raise on an annual basis.

## Wording that changes the cost

- **"On reaching", "those who complete" (al cumplir).** Paid once.
- **"Every year", "yearly", "from ... on" (cada año, a partir de).** Paid annually.
- **"For each year" or "per year of service" (por cada año).** Can mean annually or multiplied by total seniority. Ask which applies and whether there is a cap.
- **"Integrated wage" (salario integrado).** Includes year-end bonus, vacation premium, and other benefits. Check a real payslip to see how far it sits above base pay.
- **"Hired before" or "hired on or after".** Splits staff into two benefit tiers.
- **"As is customary" (usos y costumbres), "same as today".** Adds no cost today, but that wording can make a voluntary payment legally binding. Ask for last year's actual payout list and propose closing the list in the contract.

## What stays outside the engine

The engine does not price uniforms, equipment, scholarships, loans, paid leave, or union clauses. Get last year's actual cost, show it on its own table line, and enter it under `aparte` so the engine deducts it from the approved budget. Do the same for employer-bought school supplies or eyeglasses, and for any existing spend that must fit inside the approved budget. Do not force these into another clause type.

Statutory obligations (seniority premium, severance, 15 days of year-end bonus, statutory vacation) already exist and are not negotiation costs.
