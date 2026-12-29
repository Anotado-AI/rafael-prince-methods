# How to fill in case.json

`python3 motor/motor.py --ejemplo --en` prints a completed case. Save yours in the person's folder. Field names are in Spanish because the program is the same in both languages. Keep every amount in the same unit and percentages in points: 1 means 1%. **Whatever you don't know is `null`:** the program says what it assumed instead.

| Field | What it is |
|---|---|
| `unidad` | Unit: `"millones"` (millions), `"miles"` (thousands) or `"pesos"` (units). Add `"idioma": "en"` |
| `anteriores[]` | Similar projects already finished: `nombre` (name), `meses_plan` and `meses_real` (planned and actual months), `costo_plan` and `costo_real` (planned and actual cost). One is enough; if one lacks its cost or its months, enter what you have |
| `anteriores[].ampliacion`, `.meses_ampliacion` | The part of the cost or time that grew because the board decided to expand the project. That is not a miss. If it was checked and there was none, 0; if unknown, `null`, and ask |
| `proyecto` | What the proposal promises: `nombre`, `meses` (months), `costo` (cost) and `deja_al_mes` (monthly cash it brings in once operating, before loan payments). `se_paga` (paid): `"conforme_avanza"` (as work progresses) or `"al_firmar"` (at signing) |
| `caja` | Cash. `hoy`: what is available today, not the total in banks. `minimo`: what the bank or the board requires. `operacion_al_mes`: what the current business brings in each month |
| `credito` | Loan: `monto` (amount), `comision_pct` (fee), `primer_pago` (month of the first payment), `pago_al_mes` (monthly payment), `numero_pagos` (number of payments), `tasa_anual_pct` (annual rate), `pago_en_gracia` (payment during grace). No loan: remove the block. By default the script assumes the full loan arrives at signing (`"al_firmar"`); if the bank disburses it as work progresses, set `entrega` to `"conforme_avanza"` |
| `salidas[]` | Dividends and other large payments already agreed: `nombre`, `monto`, `mes` (month), `se_puede_posponer` (can be deferred: true or false) |
| `etapa` | A smaller version, if one is on the table: `nombre`, `costo`, `meses`, `deja_al_mes` and `credito` with whatever changes |

## Months
- **Past projects** are counted month to month, ignoring days: approved in June 2016 and promised for April 2017 is 10; started in August 2017 is 14.
- **Month 0 is the month of signing.** With a 14-month grace period the first payment falls in month 15: `"primer_pago": 15`. A February dividend, if you sign in December, goes in month 2. To defer it, change that `mes` to the new date.

## What to read in the result
- `textos.veredicto` and `textos.cuenta`: the lowest cash point if the average of past projects repeats, row by row.
- `resultado.escenarios.peor`: the longest delay together with the largest overrun. Always give both figures, average and worst.
- `textos.cambios`: whether it is enough to defer a payment, move the first loan payment, do both or approve a first phase, and the largest amount that fits. This is where your conditions come from.
- `textos.supuestos` and `textos.avisos`: the page prints the assumptions on the back. If a warning changes the decision, move it up to your position.

Without the `caja` block the program only corrects the date and the cost. That helps, but ask for the cash position: without it nobody knows whether the company can carry the project.
