# How to write `case.json`

```json
{
  "fecha": "2027-03-01",
  "padron": "clean_list.csv",
  "base_antiguedad": "reconocida",
  "autorizado": 9000000,
  "huelga": {"margen_dia": 600000, "caidos": 0.5},
  "supuestos": {"carga": 0.33, "neto_sueldo": 0.88, "inflacion": 0.04, "salario_minimo": 348.12},
  "propuestas": [
    {"nombre": "Union's demand", "clausulas": [
      {"tipo": "sueldo", "puntos": 0.07},
      {"tipo": "monto", "pesos": 250},
      {"tipo": "pago_antiguedad", "dias": 12, "cumple": 10, "repite": true, "grava": true}]},
    {"nombre": "Company's offer", "clausulas": [
      {"tipo": "sueldo", "puntos": 0.05},
      {"tipo": "monto", "pesos": 250},
      {"tipo": "fondo_ahorro", "puntos": 0.015},
      {"tipo": "pago_antiguedad", "dias": 12, "cumple": 10, "repite": true, "grava": true}]}
  ]
}
```

These figures only illustrate the format; do not copy them. All amounts with $ are in Mexican pesos.

- `fecha`: agreement start date. Ages and seniority are measured to this date.
- `padron`: path to a CSV or Excel file next to the case, or a list of `[age, recognized seniority, payroll seniority, daily wage]`.
- `base_antiguedad`: `reconocida` (recognized seniority) or `nomina` (payroll hire date). The engine outputs costs under both.
- `autorizado`: the approved budget, in Mexican pesos **per year**, before income tax, including the raise and payroll charges. If the approved figure covers the full contract term or excludes payroll charges, ask for it on this basis.
- `huelga`: strike inputs. `margen_dia` is the permanent margin lost per strike day before wages; `caidos` is the share of back wages the company ends up paying. Both are required. If `caidos` is unknown, run 0 and 1 and report the range. If the daily margin is unknown, omit `huelga` to skip strike metrics.
- `aparte`: annual deal costs the engine does not price, such as uniforms. The engine subtracts this from the approved budget.
- `cubiertas`: total covered people if your list has fewer because you set rows aside. The majority target comes from this count, and the engine reserves an average cost share of the approved budget for those missing rows.

## The employee list

One person per row. The engine scans the first twelve rows for headers and recognizes:

| Data | Recognized headers |
|---|---|
| ID | `Employee ID`, `Employee no`, `Employee number` |
| Age | `Date of birth` or `Age` |
| Payroll hire date | `Hire date`, `Start date`, or `Payroll seniority` (years) |
| Recognized seniority | `Recognized seniority date`, `Seniority date`, or `Recognized seniority` (years). If blank, uses hire date |
| Wage | `Daily wage`, `Daily base wage`, `Daily pay`, `Monthly wage`, or `Monthly pay`. A header saying only `Wage`, `Pay`, or `Salary` is read as monthly |

The engine detects date order and reports it in `fechas`. A single date like 03/25/2021 sets the whole file to month/day/year. If no date resolves it, the engine reads day/month/year and flags `no se distingue`. If both orders appear (`mezclado`), it reads day/month/year, drops invalid dates, and may misread the rest. In either case, confirm the export format with payroll and rewrite dates as 2021-03-04.

The engine reads figures with a decimal point and commas for thousands, as in Mexico: 1,250.50. If any cell uses a decimal comma, such as 512,30 or 1.250,50, the whole column is read that way and flagged in `cifras`. If every wage has three digits after the period, such as 1.250, the engine reads them as decimals and flags the column too. The engine skips figures with words, such as “18 thousand” or “1.2 million”, and flags the row. Enter the full number.

For Excel files, the engine reads only the sheet active when the file was saved.

## Assumptions (`supuestos`)

| Key | Meaning | Who owns it |
|---|---|---|
| **Drive the one-year cost** | | |
| `carga` | Payroll charges: what the company pays on top of each peso of raise (0.35 is 35 cents). Includes social security (IMSS), housing (Infonavit), state payroll tax, and the extra year-end bonus and vacation premium already paid | Payroll, from last year's actuals |
| `neto_sueldo` | What a person takes home over the year per peso of raise, including year-end bonus and vacation premium, after contributions and tax. Workers near minimum wage take home more because they pay little income tax | Payroll, from payslips at three wage levels |
| **Drive employee value and after-tax cost** | | |
| `en_el_recibo` | Share of net take-home from a raise that arrives in monthly pay; the rest comes in year-end bonus and vacation premium | Payroll, from the same payslips |
| `al_ahorro` | Deposit into retirement and housing accounts (Afore and Infonavit) per gross peso of raise: 0.17 is 17 cents | Payroll |
| `isr` | Corporate income tax rate. Enter 0 if the company will not owe income tax that year | Tax adviser |
| `deducible` | Deductible share of vouchers and savings fund: 0.53, or 0.47 if tax-exempt benefits shrink as a share of total compensation. Raising pay with flat benefits can trigger that drop (tax rule 3.3.1.29) | Tax adviser |
| `tope_vales`, `tope_fondo` | Tax-exempt caps for monthly vouchers and annual savings fund, in pesos per person. Updated every February with the UMA | Tax adviser |
| **Drive the ten-year projection** | | |
| `aumento`, `merito` | Annual pay growth from year two on, from general reviews and merit increases | Company history |
| `inflacion` | Converts future payments to today's pesos and indexes vouchers | Bank of Mexico survey |
| `renuncia` | Resignations: `[[years of seniority from, share who resign each year], …]`. With `[[0, 0.30], [1, 0.12]]`, 30% quit in year one and 12% thereafter | Last five years of resignations by seniority |
| `despido` | Dismissals, same format | Dismissal records |
| `sueldo_entrada`, `entrada` | Daily wage and age mix, `[[age, share], …]`, of replacement hires | Last year's hires |
| **Used only to validate payroll** | | |
| `salario_minimo` | Daily minimum wage for the zone and year. Defaults to $348.12 (2027 general rate); $462.91 on the northern border | Mexico's minimum wage commission (CONASAMI) |

Assumptions for exit benefits are in `at_exit.md`.

Enter the full raise requested: 8% is 0.08. Do not subtract a raise already in the budget, and confirm the approved budget includes it.

Verify that `carga` includes the lift in year-end bonus and vacation premium. If it covers only social security and payroll tax, costs will be understated because the engine does not add the rest.

With a raise, anyone crossing the monthly income threshold loses the entire employment subsidy. In 2027 the cap is $12,699.39 a month and the subsidy is about $635 (DOF, December 28, 2026). In 2026 they were $11,492.66 and $536. Use the figures for the year the contract starts; the cap changes by decree, and the subsidy also moves with the UMA each February. The engine does not model this: multiply daily pay by 30.4 to check monthly pay, count how many cross the cap under each proposal, and report it.

`neto_sueldo` and `en_el_recibo` come from the same calculation. If a $100 raise puts $81 into monthly pay and $4 into year-end bonus and vacation premium, `neto_sueldo` is 0.85 and `en_el_recibo` is 0.95 (81 ÷ 85 = 0.95). The engine also uses `en_el_recibo` for `grava: true` payments, which carry payroll taxes and contributions but do not lift year-end bonus or vacation premium. With `carga` at 0.35, a bonus costs $1.28 per peso (1.35 × 0.95 = 1.28).

For `vigente` and optional columns for hours, relief staffing, and dependents, see [workweek, vacation and health coverage](time_and_coverage.md).

## What the engine returns

| Output | Meaning |
|---|---|
| `padron_leido` | Rows read, excluded rows and reasons, unrecognized columns, repeated hire dates, and how ambiguous figures were read |
| `limite` | Shown when `aparte` or missing headcount applies: approved budget, deductions, and remaining room for clauses. `cabe` and deals test against what remains |
| `falta` | Missing required inputs; nothing calculates until filled |
| `supuestos_del_ejemplo` | Defaults borrowed from the engine's example |
| `comprueba_primero` | Borrowed defaults that move the one-year cost, ranked by impact |
| `revision` | Same flags returned by the `padron` command |
| `cruce` | Headcount by starting age and seniority completed during year one |
| `poco` | Marginal cost of one small move per clause, with `costo`, `llega`, and `persona` |
| `propuestas[].costo`, `cabe` | Full-year employer cost with today's staff, and whether it fits the approved budget |
| `propuestas[].cabe_hasta_cargos_de` | Highest payroll charge rate at which the proposal fits (0.38 is 38 cents per peso; 0 means it fails even with zero charges) |
| `propuestas[].costo_total` | Shown with `limite`: total cost including `aparte` and excluded headcount. Compare this to the full approved budget and report it |
| `propuestas[].despues_isr` | Cost minus corporate income tax savings. Returned only in pay cases; never compute it by hand for workweek or health insurance cases |
| `propuestas[].clausulas[]` | Per clause: `costo` to company, `llega` to people, `personas` covered, and `pasan` exceeding legal caps on vouchers or savings fund |
| `propuestas[].llega`, `promedio` | Total and per-person annual gain. The savings fund counts only the company's contribution |
| `propuestas[].mes` | Average monthly pay increase: adds raise and vouchers, subtracts the employee's savings fund deposit. Excludes annual bonuses |
| `propuestas[].ahorro` | Average extra annual deposit into retirement and housing accounts (Afore and Infonavit). Separate from `llega` and `promedio` |
| `por_antiguedad` (inside each proposal) | Per-person results by seniority bracket (under 5, 5 to 9, 10 to 14, 15 or more) in cash, hours off, days off, and insured people |
| `propuestas[].grupos`, `mes_grupos`, `ahorro_grupos` | Annual gain, monthly pay change, and retirement/housing deposits by age group: under 30, 30 to 49, and 50 or older. Group sizes are in `comparacion.grupos` |
| `costo_con_fecha_de_nomina` | Cost if seniority is counted from payroll hire dates |
| `diez_años_a_precios_de_hoy`, `por_año_a_precios_de_hoy` | Ten-year total and annual series in today's pesos assuming same-day replacement hires. Year one is slightly below `costo` because new hires earn less and do not yet collect seniority bonuses |
| `mas`, `igual`, `menos`, `a_favor` | People receiving more, the same, or less under the offer compared with the demand. `a_favor` sums more plus same |
| `con_ahorro` | People coming out even or ahead once retirement and housing accounts are added. Inside `acuerdos`, the same key names a deal |
| `mayoria` | Majority target: more than half of covered people |
| `pierden` | Profile of those receiving less: average annual loss, seniority, age range, and how many have 15+ years (the 15-year cutoff is fixed in the engine) |
| `diferencia` | One-year pre-tax cost gap between demand and offer |
| `huelga_diez` | Ten-year cost gap in today's pesos, daily strike cost, and equivalent strike days; `despues_isr` gives after-tax `dif`, `dia`, and `dias`. This is the primary strike metric |
| `huelga.costo_dia`, `huelga.dias` | Pay cases only: daily strike cost and equivalent strike days for the one-year pre-tax gap. If `dias` is blank, check the margin input |
| `huelga.diferencia_isr`, `huelga.dias_isr` | Secondary one-year after-tax strike metric (pay cases only). Zero or negative means the offer costs as much as or more than the demand |
| `huelga.persona_dia` | Informational: share of annual pay each person loses per strike day (useful context on the vote) |
| `acuerdos` | Fitting combinations of raise and savings fund (see step 6) |
| `peticion_con_un_recorte` | Demand with one clause trimmed: `queda_en` is the highest fitting value and `menos_que_la_peticion` the annual loss per person. Blank `queda_en` means it fails even without that clause |
| `por_aumento`, in `busca` | For each fitting raise, the mix with the fewest people below the demand and, if tied, the highest average annual pay (`mas_en_el_año`), and the one with the highest monthly pay (`mas_cada_mes`) |
| `riesgos` | Costs, budget fit, and `a_favor` with payroll charges 5 cents higher, net pay 5 cents lower, and the alternate seniority date |
