# How to review what the AI delivered

## 1. The decisions nobody approved
Ask the coding tool for a list of every decision it made on its own, then verify it directly in the code: in a 2026 study, 44% of those decisions were missing from the AI’s report. Check five areas closely:

- **Defaults:** timeouts, retry counts, ceilings, time zones, and rounding rules.
- **Swallowed errors:** `catch` or `except` blocks (error handlers in code) that keep running silently, or a blank value converted into 0, false, or “approved”.
- **Order of steps:** what gets written to the database before calling an external provider and what gets written afterward. Trace what remains if the app crashes mid-step.
- **Invented data:** stub replies, test accounts, or hardcoded strings left behind in the release candidate.
- **Actual permissions:** inspect what each technical key can truly execute in the environment, not just what documentation claims it should do.

Report every finding with four facts: file and line number, what the AI decided, what breaks in the business if it is wrong, and who is the lead to decide.

## 2. What a person must read
A human reviewer must inspect every change that touches money, permissions, personal data, or deletions. Hand them only those diffs with two lines of context; nobody gives a full codebase a careful line-by-line read.

## 3. Hands-on tests before launch
Run these tests in a separate test copy, and get permission before switching off a service or restoring a database:

- Disconnect each outside system, one by one, and log how the product behaves.
- Submit the same transaction twice at the exact same moment from two sessions to confirm the unique order ID blocks duplicates.
- Sign in as one customer and edit the ID in the URL to confirm you cannot pull up another customer’s records.
- Push past the daily cap to verify the system enforces the stop.
- Switch the product off and roll back to the previous release to time the recovery.
- Restore yesterday’s backup into a clean copy and reconcile the balances against the original.

## 4. Test bugs
Plant at least ten test bugs in a test copy, spread across three categories: flaws that have already cost money, external connections that do not answer, and misread business rules. Keep the count and locations secret from every reviewer.

Count how many are caught by an AI model from a different company (not the family that wrote the code, since models from the same vendor tend to share the same mistakes), how many are caught by the automated tests, and how many a human reviewer catches. Enter those counts in `revision` so the script can estimate how many real bugs could still remain. With fewer than ten test bugs, the script does not approve a launch.

When the exercise is over, verify that every planted test bug has been removed from the code.

## 5. Replaying a real day
The real-day replay file needs two decision columns: `bank_decision` (or `current`) and `app_decision` (or `new`). Five optional columns make the analysis far sharper: `hour`, `amount`, `app_amount` (what the new system paid, when it can differ), `no_answer` (which connection failed to respond), and `outcome` (whether the case later turned out to be fraud). Note that the `sombra` command accepts these English column names as input and prints its JSON summary with Spanish field names.

- **Preserve real delays and outages.** If the file keeps only final resolved replies, the failure you are hunting will never show up.
- **Inspect `malas`.** This counts transactions the new system let through without a required answer or against the current decision. The goal is to explain every difference with the business, not force 100% agreement, because the new system is sometimes right.
- **Read `tope95` carefully.** It marks the upper bound on the true error rate at 95% confidence: zero failures across 2,000 cases proves only that the real error rate sits below 0.15%.
- **Check `monto_de_mas`.** This counts cases where the new system paid more than the current process; overpayments are errors too. This count and `monto_de_menos` include only differences above 1%.
- **Check `monto_menor`.** This counts transactions approved on both sides whose amounts differ by 1% or less, even by one cent; `dinero_menor` adds them up and `montos_menores` lists the first ten. They appear in the memo but do not block approval: have the business explain each one, or fix the calculation.
- **Check how amounts were read.** `lecturas` flags files that use a decimal comma (`512,30` is read as 512.30) and files whose periods could be thousands separators (`68.000` is read as 68); confirm it with whoever sent the file. If a cell cannot be read as a number, the script stops and names it.
- **Check `sin_monto`.** This counts unexplained transactions with no amount or a zero. They enter `dinero` at the case’s average amount, shown in `promedio`; if you do not pass the case, they add nothing.
- **Gather enough volume.** When a single day has fewer than 300 applications, combine several days into one file.
- **Replay a hard day too.** A quiet Tuesday is not enough: replay the worst spike or outage day operations remembers.
