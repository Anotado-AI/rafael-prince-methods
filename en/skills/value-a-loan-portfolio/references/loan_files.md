# How to review a loan file

A loan file is the set of documents behind one loan. It shows that the borrower exists, received the money and can be pursued in court.

Tell the seller how many files you will review, without saying which ones. Hand over the loan IDs on the day of the review, ideally on site at the seller’s file room. If it asks for extra days, find out when each file was pulled and note it in the memo. With 59 random files you have a 95% chance of spotting at least one defect if one in twenty loans has it. With 200 you can estimate what share of the portfolio is defective.

## The five documents

A flaw is minor if it can be fixed before closing and doesn’t stop you from collecting today. A defect is serious if it stops you from collecting today.

| Document | Check it against | Minor flaw | Serious defect |
|---|---|---|---|
| Photo ID (INE, the Mexican voter card) | Name, photo and signature on the contract, and the loan tape | Expired | Fake, belongs to someone else or missing |
| Contract | ID and tape: amount, rate, term and monthly payment | Missing an appendix or a detail the borrower can fill in | Unsigned, signature isn’t the borrower’s, or figures differ from the tape without explanation |
| Promissory note | ID, contract and the original document | Missing a detail that can be filled in before enforcing it. Ask a lawyer which ones | Missing, signature isn’t the borrower’s, has alterations or an error requiring a new note, held by another lender, or bought from another lender with no endorsement |
| Disbursement | Account in the borrower’s name and contract amount | Receipt doesn’t show the loan ID | No proof, or money went to someone else’s account |
| Proof of address | Address on the tape and in the contract | Out of date | Address doesn’t exist |

If the note is missing but there is a signed contract, ask a lawyer: the contract with a certified account statement may also allow a lawsuit. Until you know, count it as serious. The endorsement to the buyer is signed at closing, so not having it today is not a defect.

Check three more things that stay out of `expedientes.csv`, because they are findings rather than document defects:

- **Modifications and extensions.** Compare them with the history. An agreement missing from the tape is a hidden extension.
- **A new loan that paid off a past-due one.** Compare the customer and origination month with the tape and `--expediente`. Ask how much cash the borrower actually received.
- **Uncollectible loans.** Look for deaths, lawsuits, acknowledged fraud and loans pledged to another lender.

Two files with the same signature, phone number or photo are a red flag for fraud. Stop the review and report it: a lower price won’t fix that.

## How to record it

Write one row per loan in the random sample in `expedientes.csv`. The columns are photo ID, signed contract, note, disbursement and proof of address, and the grades are `bien` (good), `leve` (minor) and `grave` (serious):

```
folio,ine,contrato_firmado,pagare,transferencia,domicilio
20002,bien,bien,bien,bien,bien
20462,leve,bien,bien,bien,bien
27260,bien,bien,grave,bien,bien
```

If something is unreadable, or the file says “in process”, ask for the document with a deadline and leave that cell blank. The engine doesn’t count the file in the sample until you fill it in. List it as pending in the memo. If another document in it already has a serious defect, the engine lists the file separately in `folios_graves_incompletos`: ask the seller now to buy that loan back or take it out of the sale. The exception is a note “in process” because another lender holds it: that is serious until you see the original.

Pass the file to the engine with the other three tables. `expedientes_revisados` counts complete files, minor flaws, and serious defects, and lists which loans they are. It also gives a `tope`, the maximum price if the whole portfolio fails at the sample rate and the seller buys nothing back. In the example it is $83.7 million; show it in the memo next to the $86.3 million maximum price, which assumes the buyback.

That count includes loans already in default, whose loss is already deducted from the value. It rarely moves the result much, but check it. This command lists them:

```
python3 motor/motor.py loans.csv history.csv payments.csv expedientes.csv --muestra-vencida
```

Remove them from both the reviewed and serious counts, and rerun the engine with `--revisados`, `--graves` and the same options as before. If you excluded accounts with `--excluir`, add that same flag (`--excluir "NAME"`) to the command above. In the example there are 15 out of 200, and one, loan 20994, is among the 6 serious files. That leaves 5 serious out of 185, raising the maximum price from $83.7 million to $84.0 million. That is well within the margin of error of a 200-file sample, so $83.7 million stands. If the two figures differ by more than 1% in your portfolio, use the one excluding defaults and say so in the memo.

## What to do with the results

- **Complete files** need no action.
- **Minor flaws** go on a list with a deadline for the seller to fix before closing. Any that aren’t fixed become serious defects if you need that document to collect. An ID that expired after origination, or an old proof of address, doesn’t block collection.
- **Serious defects** are bought back by the seller or removed from the sale. Since the rest of the portfolio wasn’t reviewed and may fail at the same rate, the contract should make the seller pay for each loan that turns out fake or undocumented. If it won’t agree, your maximum price drops to that lower figure.

Deliver a table with the loan ID, what you checked, what you found and what you are asking for. Next to each serious one, write whether the loan already counts as defaulted, whether the defect can be fixed before closing, or whether it can’t be fixed. In the memo, say how many had serious defects, how many are pending and why, keeping the random sample separate from the files someone picked.
