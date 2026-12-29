---
name: collective-agreements
description: Costs a union contract renewal in Mexico using the union demands, payroll, and approved budget. Compares what each clause costs and what employees get in pay, time off, and health insurance.
license: SUL-1.0
---

# Union contracts

You read, ask, and write. `motor/motor.py` (the engine) runs the numbers. The user, usually the owner or CEO, makes the decision. All amounts with $ are in Mexican pesos.

Every clause follows the same annual math: how many people it covers, how much it pays each person, and the payroll charges the company pays on top (social security, housing contributions, payroll tax, year-end bonus, and vacation premium). Two clauses with the same employer cost can put very different amounts in people's pockets. That is why an offer can fit the approved budget and still leave people with as much over the year as the demand, or more.

Four rules:

1. No figure comes from you. Every number comes from a document, an answer, or the engine.
2. Ask for what is missing and never invent a figure. If an assumption is not available yet, let the engine use its example value and say so, as step 4 explains.
3. Cite the source for every number: document and line, or who provided it.
4. Never propose removing earned rights, pressuring voters, or interfering in the employee ratification vote. Mexican law forbids employer interference.

## Before you start

**Ask for anonymized files.** Before the user uploads anything, ask them to remove names, tax IDs (RFC and CURP), social security numbers, home addresses, and bank accounts. You only need an employee ID, date of birth, hire date, recognized seniority, and wage. If personal data is already in the file, flag it, work on a stripped copy, and never repeat personal details in your output.

**Test the engine.** Run `python3 motor/motor.py`: it responds `el motor funciona` (the engine works).

Run the script on the person's computer: try `python3`, then `python`, and `py -3` on Windows. Work in their folder, never in this guide's folder, and call the script by its full path in quotes, because the path may contain spaces; save nothing inside the guide's folder. The commands in this guide are written for Mac and Linux; adapt them on Windows. It requires Python 3.9 or later with `numpy`, plus `openpyxl` for Excel files. If `numpy` is missing, the script prints the install command: ask for permission first, since it uses the internet. If only `openpyxl` is missing, ask for the sheet as CSV. Its field names and output keys are in Spanish; `references/case.md` explains them.

If none of those commands work, there is no Python; if an Apple prompt for developer tools or the Microsoft Store opens, that means the same thing and should be closed. Do not install anything without permission, and never estimate or do the math by hand. Deliver the clause review, open questions, `case.json`, and the cleaned employee list as CSV with no names. Ask the person to go to https://rafaelprince.com/en/collective-agreements/app/, use “Open file” twice, first for `case.json` and then for the employee list (the saved case does not store payroll), and send you the output from “Print report”. The app runs the same math in their browser and their data never leaves their computer. Until you have the result, give no cost figures and say the calculation is pending.

## Steps

### 1. Read everything before answering

Read the current agreement, the union demands, the payroll file, any emails, and the approved budget. Copy each clause word for word and classify it with `references/clauses.md`. For workweek hours, vacation, or health insurance, read [the operating inputs](references/time_and_coverage.md). Watch for:

- **Frequency.** "On reaching 15 years" pays once. "Every year from year 15 on" pays annually and can cost fifteen times as much. If the wording allows both readings, calculate both and ask.
- **Wage basis:** base pay or the integrated wage (which includes statutory benefits).
- **Eligibility** and effective date.
- **Benefits already paid today,** even if unwritten. Only the increase above current spending is a negotiation cost.

### 2. Review the employee list

Run `python3 motor/motor.py padron payroll.csv 2027-01-01`, using the agreement start date. Check `sin_reconocer` (unrecognized columns): one of them may hold key data, such as a hire date with a prior employer.

Then review these flags:

- `fechas_repetidas`: hire dates shared by many people. That almost always signals a transfer whose seniority goes further back. Ask for the transfer or severance agreement. If the file lists years instead of dates, check `mismo_ingreso` (rounded to tenths of a year).
- `difiere`: people whose recognized seniority differs from the payroll hire date.
- `fechas`: how day and month were parsed (`día/mes` is day first, `mes/día` is month first). If it reports `no se distingue` (ambiguous) or `mezclado` (mixed), ask how the payroll system exports dates before continuing.
- `cifras`: columns where a comma was read as the decimal point (512,30 is 512.30), or where a period might separate thousands. Compare `escrito` (as written) with `leido` (as read) and confirm with the person before continuing. `mezclada` means the column uses both styles.
- `cifras_ilegibles`: rows with a figure the engine could not read. For seniority, it used the hire date instead. Ask for the correct value.
- `motivos`: why each row was excluded (`edad` age, `antiguedad` seniority, `sueldo` wage), by row number.
- `integrado_entre_diario`: integrated wage divided by daily base pay. With 12 first-year statutory vacation days and a 25% vacation premium, the floor is 1.0493 for 15 days of year-end bonus and 1.0630 for 20 days; with longer seniority, the median rises by a few thousandths. If it does not match the demand, ask how many bonus days are paid. A low ratio indicates underpayment of social security.
- `renglones_repetidos`, `renglones_sueldo_alto`, `renglones_bajo_minimo`, and `entro_menor`: duplicate IDs, outlier wages, wages below minimum, and hires before age 15.

Make all fixes on a copy. If valid seniority sits in another column or file, copy it into `Recognized seniority date` and leave it blank for anyone keeping their payroll hire date. Drop exact duplicates, fix unambiguous dates, and set aside rows with impossible values. Never guess a missing value: ask for it and list every change.

Run the command again on the cleaned copy and compare `difiere` with the number of transferred employees. The count can be slightly lower because `difiere` ignores gaps under about two months, though the engine still uses exact dates in calculations (above 10,000 people, it groups seniority by tenths of a year, rounded down; completed years do not change).

Use `cruce` to show starting age against seniority completed by the end of year one. Request optional columns only when the demands involve those topics: weekly hours and relief staffing for workweek or vacation, and number of dependents for health insurance. Never put dependent ages in the payroll file; ask for them only to get an insurer quote.

### 3. Ask for what is missing

Select the questions from `references/questions.md` that move the numbers, eight at most, ranked by financial impact. State who should answer each one and why it matters. Recognized seniority, the approved budget, and payroll charges usually come first.

**When to pause and when to run a preliminary estimate.** If essential inputs are missing (payroll, union demands, or approved budget), ask your questions and stop. If only assumptions are missing, run a preliminary estimate using the engine's defaults, label line one "Preliminary" with the two or three missing assumptions, and put the full questions at the end.

### 4. Write `case.json`

Follow `references/case.md`. Proposal one is the demand and proposal two is the offer. If required data is missing, the engine refuses to calculate and lists what it needs: turn those items into questions. Put existing benefits that change with the deal, such as a savings fund, in `vigente`. If the company has no offer yet, run the demand alone and go to step 6.

When an assumption is missing, the engine borrows from its example and lists it under `supuestos_del_ejemplo`. Ask for the items in `comprueba_primero`, which drive the one-year cost. The first two, payroll charges and what reaches the employee, decide whether an offer fits and makes sense. If neither is confirmed yet, use the defaults, say so on line one, and state the threshold: "fits as long as payroll charges stay at or below X cents per peso."

### 5. Run the engine and question the result

`python3 motor/motor.py case.json` compares both proposals. The end of `references/case.md` explains every output key. Before writing, check:

- **Order of magnitude.** The raise times annual payroll, plus payroll charges, should land near the `sueldo` clause.
- **Seniority.** Compare `costo` with `costo_con_fecha_de_nomina`. If a proposal fits under one date and fails under the other, lead with that finding.
- **Headroom.** Subtract cost from the approved budget. `cabe_hasta_cargos_de` gives the highest payroll charge rate at which each proposal still fits (0.38 means 38 cents per peso). Always report it.
- **Monthly pay.** People compare monthly pay first, and an offer can deliver more over the year while paying less each month. `mes` already includes grocery vouchers and deducts what employees put into the savings fund.
- **Retirement and housing accounts (Afore and Infonavit).** `ahorro` shows the extra annual deposit into those accounts. Vouchers and the savings fund carry no social security or housing contributions while under statutory caps, so a smaller base raise puts less money into those accounts. Add it to annual pay to see whether people come out ahead, behind, or even.
- **After-tax cost.** The company fully deducts raises but only partially deducts vouchers and the savings fund. Compare `despues_isr` when the engine provides it (pay cases only; never compute it by hand). Compare the approved budget against pre-tax cost.
- **Who receives less.** Check `menos` and `pierden`. Count those people and describe their profile.
- **Legal caps.** If `pasan` is above zero, those people exceed statutory caps on vouchers or the savings fund. The engine does not price taxes or contributions on the excess: flag it for the tax adviser.
- **Ten-year cost.** Raises compound in base pay, seniority bonuses grow as seniority rises, and one-time payments end.

Use `poco` to price 1% more in base pay, one day of year-end bonus, 1% more in the savings fund, $100 more in monthly vouchers, one vacation day, and one hour less per week. Ask for missing hours or staffing data. Use `por_antiguedad` for each group's pay, time off, and health insurance.

### 6. Find the deal

**For workweek hours, vacation, or health insurance,** compare two or three complete schedules or coverage options against the approved budget. To cover reduced work hours, measure how many relief hires each schedule requires and which shifts remain unchanged. For health insurance, show the policy premium separately from the company’s capped contribution, and test what happens if they grow at different rates. Compare each group's gains in its own units, keep the raise at or above inflation, and measure the cost of conceding with `huelga_diez` if you have strike figures.

**For pay-focused negotiations,** use these outputs.

Start with the simplest option to explain. `peticion_con_un_recorte` trims a single clause from the demand until it fits: the raise, vouchers, or bonus days. People receive less than under the demand, but they compare the deal against today's pay. This option often yields the highest raise that fits. Drop any option below a CEO-set raise floor.

Next, look for a mix that matches the demand. `acuerdos` tests combinations of base raise and savings fund in proposal two while keeping its other clauses fixed:

- `nadie_pierde`: highest raise that fits with nobody receiving less over the year than under the demand.
- `con_ahorro`: highest raise that fits with nobody receiving less even after adding retirement and housing accounts.
- `con_mayoria`: highest raise that fits if at least half plus one receive as much or more.
- `minimo`: cheapest deal where nobody receives less, keeping the raise at or above inflation.
- `fondo_que_cabe`: maximum savings fund for the offered raise (blank if that raise does not fit).

Never propose a deal flagged `abajo_de_la_inflacion` (below inflation) or one with negative `mes`.

If `nadie_pierde`, `con_ahorro`, and `con_mayoria` are empty, the approved budget cannot match the demand. Build an offer with `busca` and compare it against today's pay. `minimo` shows what matching the demand would cost.

`fondo_que_cabe` returns full decimals. Round down to a tenth of a percentage point (`0.0287` becomes `0.028`) and rerun the case.

**If there is no offer yet,** build one with `busca`. Copy the demand as proposal two and supply lists of numbers in each clause, such as `"puntos": [0.04, 0.05, 0.06]` (`busca` tests lists of numbers, not year-by-year hour schedules):

- raise, from inflation up to the demand;
- days or pesos for each clause, from zero up to the demand;
- vouchers, including above the demand if new plus existing vouchers stay under the legal cap;
- savings fund, from zero to 5%.

Run `python3 motor/motor.py case.json busca` (up to 1,500 combinations; start coarse and refine). For each raise that fits, `por_aumento` gives two options. `mas_en_el_año` is the mix that leaves the fewest people below the demand and, if tied, pays the most over the year on average. `mas_cada_mes` is the mix with the highest monthly pay. You can also use `busca` to tune bonus days or vouchers in an existing offer.

For pay-focused cases, show two alternatives alongside the offer:

1. **The highest-raise deal,** the headline number the union must sell to its members. Compare `peticion_con_un_recorte` with `nadie_pierde` and state what people give up in each.
2. **The resilient option.** Add 0.05 to `carga`, rerun, and take `nadie_pierde`. It still fits if real payroll charges come in five cents higher.

Run each alternative in full as proposal two under the original `carga`, reporting its cost, who receives less, and what breaks the budget. While payroll charges remain unverified, recommend the resilient option if its raise is at least inflation and monthly pay rises for every group. Otherwise, recommend the best `busca` mix and state the payroll-charge limit as a condition. If `por_aumento` is empty too, state that nothing fits and show how much higher the approved budget would need to be.

Trading a raise for a savings fund has trade-offs: monthly pay rises less, the fund pays out once a year, employees must match the contribution from their pay, and pensionable wages grow less. Always show `mes` and `ahorro` next to the annual gain.

### 7. Write the one-page answer

1. **What to sign.** The recommended deal in two sentences, with its annual cost, the approved budget, and the condition required to sign. State that this is the closing deal. If asked for an opening offer, suggest a smaller raise (not below inflation) and note what each extra point costs.
2. **What it costs.** A table comparing the demand and the deal: each clause, separate items, one-year total, after-tax total when the engine provides it (never compute it by hand), and ten-year total in today's pesos. If there is a pension, add a separate line with its present value and peak cash year.
3. **What each person gets.** A table by seniority (at most four columns so it reads on a phone), with headcount per group. For pay cases: monthly pay, extra annual pay, and retirement and housing accounts, placing demand and deal in one cell ("$1,340 → $530"). For workweek or health insurance cases: headcount, annual cash, and hours off or insured people per employee. Below the table, state how many receive less and who they are.
4. **The vote.** State the majority target (more than half of covered people) and how many receive as much or more than under the demand. Compare hours off or health insurance as well when included. If monthly pay rises less than under the demand, state by how much. When strike figures exist, you may note what each person loses per strike day. Ask a labor lawyer to confirm the voting procedure and required majority.
5. **Other deals that fit.** If you recommended the resilient option, list the highest-raise deal and the company's original offer with their costs. If strike figures exist, add how many strike days equal the ten-year after-tax cost of conceding (`huelga_diez.despues_isr`). In pay cases, the one-year strike figure is secondary.
6. **What could change the numbers.** Three lines at most (include pension risk if present), each with its figure and who holds the data.
7. **What to check before signing.** One line each for the labor lawyer, tax adviser, and actuary, stating their review is pending before signing. See [questions to verify](references/questions.md).

Put full questions, assumptions, borrowed defaults, pension details, and payroll edits on a separate sheet: a second section at the end of the same message, or a second file when delivering files.

Use short sentences, put $ on all amounts (noting they are in Mexican pesos), and explain Mexican labor terms the first time they appear. Never use the engine’s internal Spanish field names in your memo. Say “receive as much or more than under the demand,” never “will vote yes”: the engine counts money, not votes. Note on delivery that the memo shows the approved budget and is for internal use only.

## Advanced case: exit benefits

A pension costs almost nothing in year one and pays out for decades. If the demand includes a pension, retirement lump sum, or death benefit, follow `references/at_exit.md` and ask a certified actuary to review the figures before making an offer.

## What this AI guide does not do

- It does not replace a labor lawyer, tax adviser, or actuary.
- It does not rule on whether a clause is legal; it flags what to verify.
- It does not calculate taxes or social security contributions on vouchers or savings funds above legal caps.
- It does not price the effect of raises or recognized seniority on severance, overtime, or social security sick-leave payments.

## Practice cases

Each folder holds the union demands, an HR email, a payroll CSV, and a control case file. Read the three source documents first, then run the control case.

| Company | Folder | Demand | Offer | Approved budget |
|---|---|---:|---:|---:|
| Factory | [example/factory](example/factory/) | $28.3 M | $26.6 M | $27 M |
| Hotel | [example/hotel](example/hotel/) | $24.4 M | $13.3 M | $14 M |
| Bus line | [example/bus-line](example/bus-line/) | $26.6 M | $21.4 M | $22 M |

From the AI guide folder, run `python3 motor/motor.py example/hotel/case.json`. The hotel offer reaches 40 hours ahead of Mexico’s legal schedule and starts with the equivalent of 16 additional relief hires above the legal requirement in 2027. The bus line’s demand insures 1,540 people, while the offer gives a cash allowance to the 130 employees without dependents; the demand’s insurance premium rises from $17.7 million to $29.3 million a year in today’s pesos by year ten.

### Factory check figures

All amounts are in Mexican pesos. The original payroll keeps the prior employer's hire date in a separate column; the control case payroll already uses recognized seniority.

| | Demand | Offer |
|---|---|---|
| One-year cost, against a $27 million approved budget | $28.3 million | $26.6 million |
| That cost after income tax | $20.5 million | $20.1 million |
| Ten years, in today's pesos | $299 million | $281 million |
| Increase in monthly pay, per person | $1,340 | $530 |
| Extra received over the year, per person | $19,620 | $20,580 |
| Into retirement and housing accounts in the year | $2,960 | $2,060 |

All one thousand people receive more over the year under the offer: about $970 on average. About $910 less goes into retirement and housing accounts, leaving them nearly even overall. The bonus reaches 307 people, and the majority target is 501 votes.

The demand also fits with a single cut: a 7.4% raise, $280 in monthly vouchers, or a 14-day bonus. People would receive between $880 and $1,440 less per year than under the demand.

The offer fits while payroll charges stay at or below 38 cents per peso. At 40 cents, neither proposal fits; at 40 cents and a 5% raise, the savings fund would drop to 2.8%. The resilient option from step 6 is a 5.4% raise with a 2.3% savings fund. The demand costs $1.7 million more per year than the offer, and $0.4 million more after income tax in a single year: equal to half a strike day per year (or 5 strike days over ten years).

If the demand comes out to $24.2 million, you ran it on payroll hire dates.
