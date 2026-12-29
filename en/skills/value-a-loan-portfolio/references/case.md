# Data the engine reads

It takes CSV and Excel, as separate files or as sheets of one workbook, and recognizes the usual column names in English and Spanish. If a table is split across several files, pass them all together.

| Table | One row per | Required | Very useful |
|---|---|---|---|
| Loans | loan | loan ID, principal balance, monthly payment, days past due | annual rate, term, origination date, original amount, customer, type of job (`segment`), employer, state, `channel`, `exception`, `calls`, `answered` |
| History | loan, with one column per month (`2026-11`) | loan ID and days past due each month | `L` when the borrower paid off the loan or settled it, `C` for charged off; 24 months or more, including loans that no longer exist |
| Payments | bank deposit | loan ID, date and amount | who sent the deposit (`sender`) |
| Loan files, once you have reviewed them | loan reviewed | loan ID and at least two documents: `ine` (photo ID), `contrato_firmado` (signed contract), `pagare` (promissory note), `transferencia` (disbursement), `domicilio` (proof of address) | all five, each graded `bien` (good), `leve` (minor) or `grave` (serious) |

The balance is principal only. If the seller mixes in interest, fees or VAT, ask for them separately.

Four columns in the loan list feed the reviews of calls and approvals. The example has them in Spanish: `canal`, `excepcion`, `llamadas` and `contactos`. Ask for them on closed loans too, because those are the benchmark:

- `channel`: how the loan came in, such as branch, sales agent or online.
- `exception`: which rule the borrower didn’t meet when the loan was approved. Blank means they met them all.
- `calls` and `answered`: how many times the borrower has been called about past-due payments, and how many times they picked up. Blank counts as zero calls, so if the log doesn’t cover a loan, note it: that isn’t the same as nobody calling.

In the loan file table, grade all five documents for each loan. The engine calculates the defect rate only from files with every document reviewed. If a document is blank or unreadable, the engine warns you and leaves that file out. If that file already has a serious defect, the engine lists it separately by loan ID in `folios_graves_incompletos`: still ask the seller to buy that loan back or take it out of the sale. If the table is missing the column for a document, the engine tells you which one and continues with the rest. A repeated loan ID counts once, and the engine warns you if its copies don’t match. The engine also takes headings and grades in English, such as `photo ID`, `signed contract`, `promissory note`, `minor` and `serious`. Don’t head the photo ID column just `ID`, because the engine reads that as the loan ID.

## Warnings

| Warning | What it means | What to ask for |
|---|---|---|
| `sin_historial` | The month-by-month status is missing and there is no price | Days past due month by month, 24 months or more |
| `sin_pagos` | Nothing was checked and there is no price | Bank statements for the account receiving payments, with references, for the same months as the history |
| `solo_sobrevivientes` | Paid-off and charged-off loans are missing, and there is no price | The full tape as it stood 12 and 24 months ago |
| `meses_sin_deposito:n` | n months have almost no deposits, so the seller’s report was taken as is | The bank statements for those months |
| `pagos_sin_folio` | Deposits aren’t tied to a loan ID | A list that ties each deposit to a loan ID |
| `sin_ordenante` | The file doesn’t say who made each deposit, so it doesn’t prove that the money reached the bank or that the borrower sent it | The statements, straight from the bank |
| `atraso_sin_leer:x, y` | The engine doesn’t understand those words in the history and left them blank | What each one means. Replace them in a copy with days past due, `L`, or `C` |
| `documento_sin_leer:x, y` | The engine doesn’t understand those words in the loan files and left those documents as not reviewed | What each one means. Replace them in a copy with `bien`, `leve`, or `grave` |
| `expediente_incompleto:n` | n loan files still have a document to review and don’t count in the sample | The missing documents, with a deadline. For files that already have a serious defect, the buyback or removal from the sale: `folios_graves_incompletos` names them |
| `falta_documento:x, y` | The loan file table has no column for those documents. The engine continues with the rest and can’t tell whether those fail | Those documents. Add their column in a copy and run the engine again. Until they arrive, note in the memo which ones were not reviewed |
| `expediente_repetido:n` | n loan IDs are repeated in the loan file table and their copies don’t match. Each one counts once, with the most serious result among its copies. `folios_repetidos_distintos` lists them | Which copy is right. Keep only that one and run the engine again |
| `expediente_sin_credito:n` | n loan IDs in the loan file table aren’t in the loan list and don’t count in the sample | That the IDs are written the same way in both files. If they are, the list those loans belong to |
| `saltos_de_atraso:n` | n loans fall behind by more than one payment in a single month, such as going from 30 days to default, or are charged off without having defaulted. Only one payment comes due each month: the history has errors, someone moved dates or there was an early charge-off | The original history of those loans and who changed each date. The first fifteen loan IDs are in `saltos_en_el_historial` |
| `saldo_con_intereses` | The balance column seems to include interest or VAT | The principal balance on its own |
| `saldo_de_mas:x` | The typical loan’s balance is x% above the principal its schedule calls for. If it includes interest, the value comes out too high by about the same share | The principal balance on its own, then run the engine again with it |
| `iva_en_la_mensualidad` | The monthly payment already includes VAT on the interest. The engine takes it out of what the buyer collects, because it goes to the tax authority | Nothing, but say so in the appendix. Check that the balance has no VAT in it |
| `liquidados_sin_deposito:n` | n loans are listed as paid off, but not enough money came in. The engine doesn’t count them as paid | Proof of the last payment on each one |
| `historial_corto:n` | There are only n months of history. With fewer than 24, borrowers with old extensions get mixed in with those who always paid | The earlier months |
| `columnas_sin_usar:a, b` | The engine didn’t recognize those columns | Nothing: rename them in a copy if you need them |
| `depositos_repetidos:n` | n deposits appeared in two files and were counted once | Nothing, just note it |
| `meses_faltantes` | There are gaps between months | The missing months |
| `historial_sin_credito:n` | n loans drop out of the history without saying whether they were paid off or charged off | Whether they were sold, charged off or removed |
| `credito_sin_historial:n` | n open loans are in the loan list but not in the last month of the history. They count with the status in the list, unchecked | The history of those loans |
| `atraso_no_cuadra:n` | Today’s status differs from the last month of history | An explanation for each loan |
| `folio_repetido:n` | Repeated loan IDs | Whether it is the same loan twice |
| `sin_tasa`, `tasa_rara:n` | The rate is missing and the engine used 36% a year, or it is impossible and the engine used the median | The rate in each contract. Add it to a copy and run the engine again |
| `coma_decimal:x\|a\|b` | In column x, the comma is the decimal point: the engine read a as b and read the whole column that way | Nothing if b is right. Otherwise, fix the file in a copy |
| `punto_de_miles:x\|a\|b` | Every figure in column x has three digits after the period. The engine read a as b, with a decimal point | Whether the period separates thousands. If so, remove it in a copy and run the engine again |
| `mensualidad_no_alcanza:n` | The payment doesn’t cover the interest | The payment schedule |
| `pagos_despues_del_corte:n` | Money was collected after the cutoff | That money, handed over at closing |
| `deposito_mayor:x` | Among borrowers who stayed current, monthly deposits typically run x% above the installment | Whether that is VAT on interest |
| `mismo_ordenante:n` | n accounts pay for ten borrowers or more and don’t match the listed employer. `--detalle` lists their names | Who owns each account. Step 3 says which ones to take out with `--excluir` until they answer |

## Engine options

- `--precio 90000000` and `--tasa 0.24`: asking price and the buyer’s annual minimum return.
- `--gastos 1500000`: what the purchase costs on top of the price. It comes off the three values and the counteroffer, and lowers the return. It is saved with the case.
- `--costo 42`: pesos a month the servicer charges for each current loan. The fee for past-due loans goes up in the same proportion.
- `--comision 0.18`: the share of recoveries from a defaulted loan that the servicer keeps.
- `--administra 0.1624`: the share of all collections that the servicer keeps, VAT included. If the quote is a single fee on all collections, add `--costo 0 --comision 0`: otherwise the engine also deducts its own cost per loan and its 25% commission on recoveries from defaulted loans.
- `--detalle`: everything explained below, in JSON. Pass all four files so it includes the loan files too.
- `--expediente 23018`: one loan, month by month, with what the seller reported (`reporte`), what was deposited and the status after checking (`comprobado`).
- `--firma 2027-01-22`: portfolio value on that day if the seller keeps everything collected since the cutoff. Run it on its own, without `--caso`.
- `--sanos 0.1` and `--traspaso 0.3`: the share of current borrowers who fall behind in each of the first two months, and the share of past-due borrowers who would have caught up but fail to do so for four months, because servicing changes hands.
- `--excluir "NAME"`: leaves out the deposits from that sender. Write the name as it appears in `mismo_ordenante`, and repeat the option to take out several. The value using the seller’s report doesn’t change.
- `--sortea 59`: random loan IDs for the file review. It prints a seed (`semilla`); `--semilla` repeats the draw.
- `--revisados 59 --graves 2`: result of the random sample, leaving out pending files. `loan_files.md` says what to do with files on loans already in default.
- `--caso case.json`: saves the case. It has no names or phone numbers, but includes IDs, balances to review and your notes: read it before sharing. `python3 motor/motor.py case.json` opens it again.

## What the engine prints

`TODAVÍA NO HAY UN PRECIO`: there is no price yet, and the line says what is missing. `Falta el historial`: the history. `El historial solo trae créditos vivos`: the history includes only active loans and leaves out the ones that were paid off or charged off. `Faltan los depósitos`: the deposits.

`Vale con lo que reporta el vendedor`: value using the seller’s report. `Vale con los depósitos`: value using the deposits. `Vale con recesión`: value in a recession. `A ese precio rinde`: return at that price. `Los tres ya restan … de gastos`: all three values already have purchase costs taken out. `De mil economías, a ese precio pierde dinero en N y gana menos de T en M`: out of 1,000 simulations, that price loses money in N and earns less than T in M. `Si paga el precio máximo`: the same count when the buyer pays the maximum price, which is not the first offer. `Con ISR de 30%`: returns after tax. `Contraoferta`: counteroffer, with one payment at closing (`al cierre`) and another two years after the cutoff: a share of what is collected above a floor, up to a cap. In the JSON, `al corriente` is current, `vencido` is in default and `prorroga` is extended.

What `--detalle` contains:

- `cotejo_doce_meses`: for each bucket, how many times it occurred (`veces`), how many went back to current (`mejora`), how many without their payments in full (`sin_dinero`) and how many were paid off with another loan (`credito_nuevo`). A borrower who paid only part of it counts in `sin_dinero`. Sometimes the seller makes that payment itself so the loan looks current.
- `perdida_esperada`: the expected loss. With the seller’s report and with the deposits, how many loans are paid in full (`pagan`) and how many are not (`pierden`, including those already in default). `expuesto` is the principal they will owe when they stop paying, and `pierde` the part of it that is never recovered. It doesn’t take out collection costs or discount the money to today.
- `saltos_en_el_historial`: how many loans fall behind by more than one payment in a month (`brincan`) or are charged off without having defaulted (`castigados_antes`). Zero is normal, as in the example.
- `como_se_aprobaron` and `vencidos_por_llamadas`: explained in `calls_and_approvals.md`. They come out empty if the loan list doesn’t have their columns.
- `expedientes_revisados`: the result of the loan file table. `completos`, `leves`, and `graves` are complete files, minor flaws, and serious defects. `tope` is the maximum price if the seller doesn’t buy back the serious ones: $83.7 million in the example. It includes loans already in default, and `loan_files.md` explains how to check whether that changes the result. If some unfinished files already have a serious defect, `graves_incompletos` says how many and `folios_graves_incompletos` which ones; they don’t count in `falla` or `tope`.
- `calendario`: loans reported as current today that owe more payments than their opening date and term allow. It doesn’t use the deposits. In the example it flags 323 loans, close to the 337 that turn out to be on extensions when matched with the bank. `de_mas` is how far the typical loan’s balance is above schedule.
- `liquidados_sin_deposito`: loan ID and month of each loan listed as paid off without enough money coming in.
- `mismo_ordenante`: every account that pays for ten borrowers or more, with its number of deposits, loans and pesos, the month it started (`desde`) and the share that went to past-due loans (`a_atrasados`, where 1 is all of it).
- `creditos_tocados`: open loans with money the borrower didn’t put in. `con_depositos_excluidos` received money from the accounts you took out; `liquidaron_a_un_atrasado` were created to pay off another loan. `sin_repetir`, `deben` and `parte_del_saldo` give both together: how many, what they owe and their share of the balance.
- `creditos_por_revisar`: open loans cleared of past-due status without full payment. It covers the whole history, so there are more of them than in the twelve-month match. Type `nace` is a new loan that paid off a past-due one for the same borrower.
- `recaidas`: of the borrowers who missed a payment after an extension six months ago or more, how many resumed paying, even briefly (`retomaron`), settled or paid off (`liquidaron`), were charged off (`castigados`) or are still in default (`siguen_vencidos`). In the example 1,024 missed and 18 resumed. `sin_la_regla_de_prorroga` is what the portfolio would be worth if that miss counted as 30 days past due. If you excluded accounts with `--excluir`, delinquency comes only from what borrowers paid.
- `de_los_que_hoy_estan_al_corriente`: over two years, what share of today’s current borrowers stops paying (`vence`), what share stops paying after going through 60 days (`por60`, already included in the first) and what share finishes paying (`termina`). It counts the payments each one has left. `por_estado` is the share that is current a month later, for loans that are current, 30, 60 or 90 days past due today.
- `margen_del_valor`: how far the value can move because of the size of the history (`historial`), the luck of each borrower (`azar`) and both together (`junto`). Twice `junto` up and down covers 95% of cases.
- `despues_de_isr`: the minimum return (`exigido`) and the return at the asking price (`rinde`), after 30% tax on what is earned each month.
- `patrones`: employers. `parte` is the share of the balance and `si_deja` is how much value is lost if that employer stops sending deductions and all its loans default. That is the extreme case: a one-month delay costs far less. The engine doesn’t merge similar names: if a company is spelled three ways, fix it in a copy.
- `cosechas`: of the loans made in each half-year, the share that within a year reached 90 days past due, was charged off or, in the checked data, got an extension. If the newest ones fall behind faster, the maximum price comes out too high. `cosechas_a_seis_meses` runs the same count at six months, so it reaches the newest ones.
- `que_puede_salir_mal`: how many pesos each risk takes off, one at a time. It has two figures for a change of servicer: if 10% of current borrowers fall behind in each of the first two months, and if, on top of that, 30% of past-due borrowers who would have caught up also fail to do so for four months.
- `prueba_doce_meses`: last year’s collections as forecast from year-old data, against actual collections (`cobrado`). In the example, $73.0 million was collected. The forecast was $73.3 million with the deposits (`comprobado`) and $76.8 million with the seller’s report (`vendedor`). The engine rebuilds what each loan owed a year ago from today’s tape and the payments. If you have the list from that day, compare them. It comes out empty if more than 10% of the loans open then are missing from today’s tape, since their balances aren’t known. Compare the error with twice `junto` divided by the value: if it is larger, something changed in the last year, and you need to find it before making an offer.
- `que_tendrias_que_creer`: what you would have to believe. How far a single assumption would have to move for the asking price to earn the minimum return. An empty `pide` means that assumption is not enough even at its limit.
- `de_mil_economias`: in how many of 1,000 simulations you earn the minimum return paying the asking price all cash and with the two-payment offer, in how many you lose money at the asking price (`pierden_dinero`), and in how many you earn less than your target even at the maximum price (`ganan_menos_si_pagas_el_tope`).
- `expedientes`: what you entered with `--revisados` and `--graves`. `descuento` is already taken out of the value; `retencion` is what to hold back until the review is finished.
- `maneras_de_cerrar`: the annual return if the economy holds steady (`rinde`) and in a recession (`recesion`) when paying the maximum price all cash (`contado`), with a second payment (`dos_pagos`), or without extended loans (`sin_prorroga`). For the last option, `fuera` is how many loans are excluded; `debe_fuera` and `vale_fuera` are what they owe and what they are worth. `valor` is what the rest are worth, and `igual` is what you would pay for them at the same price per peso owed that the seller asks for the whole portfolio. The maximum price for the rest is `valor`, and `de_mas` is how much `igual` exceeds it: if it is not zero, that price does not deliver your required return. In the example `valor` is $82.8 million and `igual` is $83.0 million, earning 23.6% rather than 24%.
- `oferta`: `cierre` is paid at closing. The second payment is `parte` (a share) of collections before costs, above `piso` (the floor), over the 24 months after the cutoff (not the signing), up to `contingente` (the cap). `vale` is what both payments are worth today if the second hits its cap: the portfolio value, or the asking price if lower. Don’t add `cierre` and `contingente` to compare with the maximum price: in the example the second payment caps at $8.2 million, paid two years out and worth $5.3 million today.

## What every $100 is worth, by status

Run this command with the buyer’s minimum return:

```
python3 motor/motor.py loans.csv history.csv payments.csv --tasa 0.24 --por-atraso
```

In the example, every $100 owed is worth almost $100 if the borrower is current, $73 at 30 days past due, $52 at 60, $36 at 90, $45 with an extension and $11 once in default.

## What the engine assumes

State these in the memo or ask for the real figure. Collecting costs $40 a month for a current loan, $85 at 30 days, $150 at 60, $220 at 90, $95 with an extension and $70 in default, plus 25% of what is recovered from a defaulted loan. The recession runs from month 4 to month 15: it nearly doubles the risk of a current borrower falling behind, halves the share of defaulted loans that settle and cuts settlement amounts by 21%. A borrower who misses after an extension counts as defaulted until they pay three months in a row. Returns are before tax, and purchase costs are zero unless you pass them with `--gastos`. In the 1,000 simulations the risk of falling behind changes at random every month; in a bad month it is multiplied by 1.4.

## What you add to `case.json`

Leave the other keys alone: they come from the engine. Put up to four rows in each list, the maximum the app copies into its own memo (the one-page memo you write takes at most three findings and three risks). The rest goes in the appendix. If there were no interviews, leave that list empty.

```json
"hallazgos": [{"que": "The rate in 30 contracts is not the one on the tape", "fuente": "contracts.pdf, pages 4 to 9"}],
"entrevistas": [{"quien": "Treasury", "respuesta": "said collections go to two accounts"}],
"peticiones": ["Payment schedule for those 30 loans, by March 15"]
```
