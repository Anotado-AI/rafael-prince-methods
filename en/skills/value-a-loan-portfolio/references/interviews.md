# Interview questions

Ask for a concrete loan ID and date, and verify it in the system that same day. Interview each team separately.

| Team | Question | Worrying answer | What you check |
|---|---|---|---|
| Risk | How many due dates were moved last month, for any reason? | “We don’t do extensions” | Date changes by month and by user |
| Risk | When did your definition of delinquency last change? | “Just a system adjustment” | Days past due recalculated under the original schedule |
| Risk | What kind of borrower gets approved today who wouldn’t have two years ago? | “Same customers as always” | Both credit manuals, plus approvals by job, age, employer, and state |
| Risk | How many loans were approved outside policy last month, and who signed off on them? | “Just a handful” | The exception log against `como_se_aprobaron` |
| Risk | Can you walk me through the vintages: what share of each half-year cohort hit 90 days past due in its first year? | “The newer ones haven’t seasoned yet” | `cosechas`, comparing every vintage at the same age |
| Collections | On the last day of the month, what do you do with loans about to roll into default? | “We push their dates back” | Account changes in the last three days of the month, by user |
| Collections | Can you share the list of past-due accounts sent to collection agencies, and can we call one together? | It includes loans the tape shows as current | The list against the tape from the same day. Calling current borrowers before their due date is normal |
| Collections | Does a loan whose due date was moved count toward your team’s bonus? | “Yes, it counts as current” | The bonus plan |
| Collections | Which defaulted borrowers have you stopped calling, and who makes that call? | “We call every one of them” | The call log against `vencidos_por_llamadas`, plus recordings of twenty accounts |
| Origination | What do you do when a borrower who already has a loan here asks for another one? | “We give them a new one” | How much net cash they actually received. Less than one monthly payment means it only paid off the past-due loan |
| Origination | When do sales agents get paid, and what happens to their commission if the borrower stops paying? | “As soon as the loan funds” | The commission schedule and delinquency by agent |
| Origination | Who approves a credit exception, and how is that person compensated? | “The head of sales agents” | The signature on each exception and the approver’s bonus |
| IT | Who has permission to move a due date when no payment comes in? | “Only with a ticket,” yet there is no ticket log | Who entered and approved each change |
| IT | Can you pull the backup tape from twelve months ago exactly as it closed that day? | “I’ll generate it for you right now” | That the total balance matches what was reported back then |
| IT | What did you report to the credit bureau each month? | “That runs automatically” | Bureau submissions over 24 months against the delinquency history |
| Treasury | Which bank accounts receive collections? | First they say one, then four appear | The account list confirmed directly by the bank |
| Treasury | Does any lender or creditor have a lien or claim on these loans? | “It’s being released” | The written release letter |
| Seller’s accounting | How much have you reserved for these loans, and what is their carrying value? | A small reserve despite heavy defaults, or “the auditor handles that” | Balance sheet and audited financials. For a regulated lender, filings to Mexico’s banking regulator (CNBV) |
| Seller’s accounting | Have you charged off, sold, or bought back loans from this portfolio in the past twelve months? | “Just the usual” | Charge-off entries against loan IDs that disappeared from the tape |
| Future servicer | Who will collect starting the day after signing, with how many staff, and for how long? | “We’ll sort that out later” | Named staff, the servicing agreement, and the monthly fee |
| Future servicer | What changes for the borrower: payment account, reference, agency, or due date? | “Nothing, everything stays the same” | The deposit account and each employer’s payroll agreement |
| Future servicer | How and when will each borrower be notified of the new payment account, and who keeps the proof? | “We send them a text” | The notice template, date, and proof of delivery for each borrower |

Ask every team the same question: “How many due dates did you move last month?” Many won’t call it an extension. If you get three different numbers, ask for the system log.

Ask Accounting about reserves before they know your price, and don’t share it.

For each answer, record who gave it, the date, their exact words, and whether you have verified it.
