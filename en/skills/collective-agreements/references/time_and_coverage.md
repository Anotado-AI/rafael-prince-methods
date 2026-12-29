# Workweek, vacation, and health insurance

All amounts with $ are in Mexican pesos.

## Weekly hours

Ask for each person's current weekly hours and mark which jobs require relief staff. The payroll accepts `Weekly hours` and `Needs relief` (also recognizes `Needs cover`; enter 1 if the job needs relief staff, or 0 if the department can reorganize schedules with current headcount).

In the clause, enter `{"tipo":"jornada","horas":{"2027":44,"2028":42,"2029":40}}` or a single number for all years. The engine preserves shorter schedules already in place and applies Mexico's statutory schedule: 46 hours in 2027, 44 in 2028, 42 in 2029, and 40 from 2030. For each job needing relief staff, it divides required staffing hours by agreed weekly hours and compares against the statutory cap; the difference is the full-time equivalent relief hires needed to adopt the shorter week early. If the business must hire whole people, add the rounding cost.

In the hotel case, the offer requires 29 positions above today's headcount; because the law already requires 13 in 2027, moving ahead of the law costs 16 additional relief hires (29 minus 13). Employees on 42-hour shifts keep their schedules in 2027 and 2028. Confirm with Operations if daily relief pay differs from the average of covered jobs, and enter any known daily wage in `sueldo_relevo`. [Decree in the Official Gazette of Mexico](https://dof.gob.mx/abrirPDF.php?anio=2026&archivo=01052026-VES.pdf&repo=#page=4).

## Additional vacation and year-end bonus

To price one extra vacation day, enter `{"tipo":"vacaciones","dias":1,"prima":0.25,"dias_relevo":294}`. `dias_relevo` is the workdays per year for relief staff (365 minus rest days, holidays, and vacation). The engine adds relief staffing only for flagged jobs and pays the vacation premium for everyone covered. Confirm the premium, schedule, and relief wage with Human Resources.

For one extra day of year-end bonus, enter `{"tipo":"aguinaldo","dias":1,"grava":true}`. Confirm current bonus days paid and any remaining tax exemption.

## Health insurance and cash allowance

Use the `Dependents to insure` column (enter 0 for employees with no dependents). To insure employees and dependents, enter `{"tipo":"servicio","prima":11500,"incremento":0.10,"cobertura":"familia"}`. The premium is annual per insured person with its own growth rate. `titular` covers employees only, and `sin_familia` selects employees with zero dependents.

To pay a cash allowance to employees with no dependents, add `"efectivo":true`. Here the premium field is the total employer cost per employee including any taxes or charges on top (the engine adds no payroll charges). Use `neto` for the share the employee keeps after taxes; left blank, the engine applies about 0.81. Add `"aportacion":true` to mark a capped company contribution rather than an open-ended policy promise. Ask for ages only to request an insurer quote, and confirm deductible, hospital network, and covered members.

In the bus line case, the offer contributes $7,475 per insured person growing 5% a year. If the lower-cost policy grows 10% a year, by year ten the contribution covers about 66% of that policy. To verify, run the same clause with a $7,475 premium twice, once with a 0.05 increase and once with 0.10, and divide year ten of the first run by year ten of the second. Show the $7,500 cash allowance for each of the 130 employees without dependents separately.

## Benefits already paid

Use `"vigente":[{"id":"fund","tipo":"fondo_ahorro","puntos":0.10}]`. The engine deducts the existing fund cost and adds its lift from higher wages. To offer one extra point, add a 0.01 clause and also enter the existing 0.10 rate in the cap-check field (`ya`) so the engine checks the statutory cap on the total. To offer an 11% total rate, enter `{"tipo":"fondo_ahorro","puntos":0.11,"reemplaza":"fund"}` without `ya`. Give each current benefit its own ID and keep existing spending separate from negotiated changes.

If you enter an existing year-end bonus or vacation premium as its own clause, lower the payroll charge rate so it is not counted twice.

## Strike days

`huelga_diez` divides the ten-year cost difference in today's pesos by the daily strike cost (lost margin minus unpaid wages). Its after-tax section estimates the gap using partial deductions for health insurance, vouchers, and the savings fund; treat it as an assumption until the tax adviser reviews it.

Always show employer cost and what people receive side by side. Before signing, verify schedules, shifts, premium projections, and tax treatment with the specialists listed in the questions to verify file.
