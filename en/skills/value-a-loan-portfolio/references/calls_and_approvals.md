# How to review the calls and the loan approvals

## Calls to defaulted borrowers

The call log shows who can still be collected from and who nobody has tried to reach.

**What to ask for.** The log for every past-due loan, with date, number dialed, whether anyone answered, what they said and who called. Include defaulted loans already closed, whether settled or charged off. Count only calls made while the loan was past due and before it closed: a later call doesn’t explain how it ended. For each loan, total the calls made and calls answered, and add them to a copy of the loan list as `calls` and `answered`. Compare the date of the first call in the log with when closed loans ended. If many closed before that first call, their settlement rate can’t predict what today’s defaults will return: say so in the memo and ask for the full log.

**How to review it.** The engine splits the loans the seller reports in default into three groups, in `vencidos_por_llamadas`. In the example there are 236. `arreglo` is the share of closed loans in that group that settled at a discount, and `por_peso` is what was recovered per peso owed across all closed loans in the group, charged-off ones included, before the collector’s fee. It already averages in loans that didn’t settle, so don’t multiply the two figures together. Both come out empty with fewer than twenty closed loans.

| Group | Who they are | In the example | What the buyer does |
|---|---|---|---|
| `contesta` (they answer) | Picked up at least once | 92 loans. Of those already closed, 62% settled and $25 of every $100 was recovered | Offers them a settlement in writing in the first month after the purchase |
| `sin_buscar` (hardly called) | Fewer than ten calls and no answer | 31 loans, with 2 calls on average. Of those already closed, 43% settled and $19 of every $100 was recovered | Tries to reach them first, with another number, at work and at home. First asks why they were barely called |
| `no_contesta` (no answer) | Ten calls or more and no answer | 113 loans, with 68 calls on average. Of those already closed, 14% settled and $6 of every $100 was recovered | Checks that the number belongs to the borrower. If it does, asks to take them out of the sale or pays less than borrowers like these return |

In the example, the 113 who never answer owe $2.4 million. At the asking price you would pay $2.2 million for them, and borrowers like these return $0.1 million.

The maximum price already includes what defaulted loans return on average, so don’t deduct it twice. If you remove them from the sale, subtract what they are worth from the maximum price and ask the seller to take what it charges for them off the price. Don’t delete them from the tables, or the engine will understate how many borrowers default.

**Twenty calls with the seller.** Pick twenty defaulted loans at random and keep the seed. `--sortea` draws from all loans, so use code here. Ask for the recordings of those twenty. Before closing, the debt and borrowers’ data still belong to the seller: someone from its Collections team calls from its line, with the person you are helping listening in, during hours allowed by CONDUSEF, Mexico’s financial consumer agency. Nobody discusses the debt with anyone but the borrower.

Keep a neutral tone and check five things: whether the borrower recognizes the loan, whether they already made any payments and to whom, whether anyone called them before, whether a due date was ever pushed back, and how much they could pay today to catch up or settle. Compare each answer with the log. If the borrower says nobody ever called and the log shows forty calls, the log is no good. If the number belongs to someone else, they called the wrong number and the borrower may still pay.

## How the loans were approved

The approval process explains why some loans fail more than others. An exception is a loan approved outside the credit policy: income not verified, a payment larger than they could afford, or a bad credit history. A sales agent brings in borrowers for a commission.

**What to ask for.**

- Today’s credit manual and the one from two years ago.
- The list of exceptions, with the date, the reason and who approved each one.
- The channel each loan came through and, if it was a sales agent, which one.
- The schedule used to pay the agent and the person who approves.

Ask for the channel and the exceptions on closed loans too. If the list only has open loans, the engine can’t see the ones already charged off, and the exceptions look better than they are.

**How to review it.**

1. Compare the two manuals rule by rule: minimum income, payment to income, time on the job and credit bureau. Write down what was loosened and from which month, and look for that month in `cosechas`.
2. Read `como_se_aprobaron`. `politica` is the loans that met the rules and `excepcion` the ones that didn’t. `tipos` splits exceptions by reason and `canales` by how the loan came in. `cae` is the share that in its first year reached 90 days past due, was charged off or got an extension: not all of those loans are lost. It is measured on loans at least a year old. `por_peso` is what each peso they owe is worth.
3. Draw twenty loans with no exception and check their files to see if they met the manual in force on that date. If any didn’t, there are unrecorded exceptions.
4. Find out who approved each exception. If it is someone who earns a bonus for each loan made, nobody was watching the risk.

| In the example | Loans | 90 days past due or extended in their first year | Every $100 is worth |
|---|---|---|---|
| Met the rules | 3,234 | 13% | $89 |
| Exceptions | 766 | 24% | $74 |

Exceptions were 29% of the loans brought in by sales agents, 17% of those made online and 9% of those from branches.

**What to do with the results.**

- **Lower the price.** Add up what the two groups are worth: `saldo` times `por_peso` for each, from the run at the buyer’s minimum return. That sum doesn’t deduct purchase costs or the loan file discount, so compare it with a maximum price that doesn’t either. If the sum is below the maximum price, use the sum. In the example it comes to $86.4 million, almost the same as the $86.3 million maximum price: the exceptions are already in the figure and serve as leverage when you negotiate.
- **Leave out a channel or the exceptions.** This makes sense when every $100 in that group is worth well below the asking price. Remove those loan IDs from a copy of all three tables, closed loans included, and run the engine. In the example, 3,234 loans remain and are worth $72.0 million.
- **Have the seller buy them back.** This helps when signatures are missing or you found unrecorded exceptions: the seller buys back loans that reach 90 days past due within an agreed period. Check it against `contract.md`, because a bank needs permission to buy loans back.
