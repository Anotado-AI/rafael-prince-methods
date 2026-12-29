# What goes in `case.json`

Any field left as `null` (empty) shows up as pending in the generated files. Express shares and rates as decimals between 0 and 1: write 3% as `0.03`. All JSON field names stay in Spanish because `motor/motor.py` reads them directly.

Write figures as plain numbers, without quotes or thousands separators. If a document shows both signs, the last one is the decimal: `1,250.50` and `1.250,50` are both `1250.5`. With a single sign, `1,234` means thousands, `512,30` is `512.3`, and `2.400` is `2.4`, unless other figures in the same document use a decimal comma. If a figure can be read two ways, ask before recording it.

| Field | What it holds |
|---|---|
| `producto` | The product name as the committee will read it |
| `tipo` | `prestamo` (loan), `reserva` (flight booking), or `otro` (any other product). With `otro`, the memo refers to transactions and uses `deja` and `cuesta` |
| `moneda` | Symbol or code placed before each amount, such as `$`, `US$`, `€`, or `CAD`. If the documents do not state the currency, ask; when omitted, amounts default to `$` in Spanish and “MXN” (Mexican pesos) in English |
| `preguntas` | List of `{pregunta, responde, respuesta, propuesta}` objects: question, who answers, their answer, and your recommendation. If `respuesta` is blank or says “I don’t know”, the memo withholds approval |
| `piezas` | System modules: `[name, what it takes and returns, what it stores, who answers for it]` |
| `conexiones` | External systems: list of `{id, nombre, da, falla, rechaza, fraude, provoca, reserva, otro, firma}` |
| `que` | What the app does when a connection does not answer, such as `{"id": "espera"}`. Record only what the business has already decided. General values: `pendiente` (undecided), `sigue` (proceed anyway), `espera` (wait), `otro` (second provider), `persona` (a person reviews), `detiene` (reject). Flight bookings add three extra values explained below |
| `casos` | Acceptance tests in plain business language, one per line |
| `ia` | What each AI model does inside the product, one per line |
| `controles` | `true` only after the daily cap and off switch have been tested in practice. Distinct from `c.controles`, which is a monthly monetary cost |
| `supuestos` | Assumptions used where measurements are still missing; these appear visibly in the memo |
| `rev`, `sal` | Optional: how the code is reviewed and what criteria must be met before raising the cap. If omitted, the script uses this guide’s defaults |
| `revision` | `{sembrados, modelo, casos, persona, reales}`: test bugs planted on purpose, how many each filter caught (model, automated tests, person), and real bugs already fixed. Count each test bug once, under the first filter that caught it |
| `explicadas` | Differences from the real-day replay that the business reviewed and accepted: `{folio, quien, razon}` (unique order ID, who signed off, why). They stop counting as errors the next time you run `sombra` |
| `sombra` | Summary of the real-day replay written automatically by the `sombra` command. Leave this to the script rather than filling it in by hand |

## Connections
- `nombre`, `da`: the system’s name and what it verifies, in one sentence.
- `falla`: share of queries that do not answer in time. Ask for a measured rate rather than a vendor’s sales promise.
- If no measurement exists yet, leave `falla` as `null`: the coding brief prints “Not measured”.
- `rechaza`: share of applications that only this check catches and rejects.
- `fraude`: `true` if what this check stops is fraud.
- `provoca`: `true` if a customer or attacker can deliberately trigger the failure to slip through.
- `reserva`: share of a loan that regulators require the lender to hold in reserve if the loan goes out without this check. Set to `0` for non-regulated products.
- `otro`: monthly cost of a backup provider.
- `firma`: name of the lead who authorized proceeding anyway without a reply. If `que` is `sigue` and `firma` is empty, the memo withholds approval.

## Figures (`c`)
For any product:
- `deja`: net profit or savings from one approved transaction, after its direct costs. This is not the gross fee charged.
- `cuesta`: loss from one fake or failed transaction. If left blank, the script falls back on `monto`.
- `monto`: average transaction size.
- `aprueba`: share of applications that get approved.
- `al_dia`: target approved transactions per day requested by the business, not total incoming applications.
- `acepta`: maximum loss the committee accepts before shutting down. For a loan, the cap counts only the money lent; the origination cost (`alta`) is separate, and the memo says so.
- `horas`: hours the on-call team currently takes to detect a failure or fraud and switch off the app, measured from the first bad transaction.
- `abandona`, `persona`, `controles`: share of customers who drop off if asked to wait, cost of one manual review, and monthly cost of monitoring and controls.

For a loan (`tipo` set to `prestamo`), leave `deja` and `cuesta` as `null` and fill in `tasa` (annual interest rate), `meses` (term in months), `fondeo` (annual cost of funds), `alta` (origination cost), `servicio` (monthly servicing cost), `generales` (overhead share of margin), `incumple` (12-month default rate), `incumple_rechazado` (default rate among applicants the bank would reject), `primer_ano` (first-year default weight relative to later years), `recupera` (recovery rate on normal default), and `recupera_fraude` (recovery rate on fraud). Rates are annual; defaults are measured at twelve months.

## What the script answers
Before any code exists (while `sombra` and `revision` remain `null`):
- **Not ready for coding yet:** key figures, open questions, module leads, connections, or acceptance tests are still missing.
- **Ready for coding:** all design and architecture decisions are settled. This clears coding to begin, not customer launch.

Once the code exists:
- **Do not launch yet:** one or more items on the memo’s checklist remain unresolved. A real day with fewer than 300 applications is too small to clear launch.
- **Launch with a cap:** all checks passed, but current detection speed cannot cover full volume within what the committee accepts losing. If detection takes longer than a day, the cap applies over any 24 hours; if faster, it applies over that detection window during the busiest hours of the day.
- **Launch at full volume:** at the on-call team’s current detection speed, worst-case loss fits within what the committee accepts losing (for flight bookings, this prints “Launch for all … daily tickets, within the cap”).
- **Do not launch:** a good transaction loses money even when nothing fails, or not even a single daily transaction fits within what the committee accepts losing.

## Flight booking

The second example uses `tipo=reserva`. Here `deja` is what the airline earns on one ticket and `cuesta` is what it pays to rebook a passenger left without a seat. `al_dia` counts purchases that secure a seat, and `horas` covers both detecting the failure and stopping sales.

When `tipo` is `reserva`, `que` supports three booking-specific actions alongside the general ones:
- If the reservation system stays silent, `espera` holds the purchase without charging the customer.
- If the bank’s reply drops, `consulta` checks the original charge using the same unique order ID before charging again.
- For fares and flight times, `vigente` falls back on the last confirmed data.
- For loyalty points, invoices, and notifications, `despues` lets the ticket go through and retries only the pending task later.

The real-day replay file for a booking has one row per purchase. Set `extra_payments` to `1` if that purchase was charged twice; the duplicate charge counts as a payment error rather than a second purchase.

In the booking example, reviewers count test bugs only, so leave `reales` as `null` if real bugs were not measured. Running `sombra` on your own operational file saves the summary into the case and sets `origen_dia` to `archivo`, distinguishing your real day from the fictional example.
