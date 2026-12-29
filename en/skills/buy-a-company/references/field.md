# What to request, what to ask, and what the answer reveals

## Order

Start with the documents every time. Interview warehouse and treasury staff next, followed by the controller and the head of sales, and save the owner for last. Interview customers shortly before signing, with the seller's permission, and let the buyer choose which ones. A customer whose renewal is a closing condition comes first. If the seller offers only three names, ask about the customers left off the list.

Almost nobody inside the company knows it is for sale. Before each interview, agree with the seller on how to explain the visit without lying. Always ask for a recent fact rather than an opinion: ask "Who was the last customer to leave?" instead of "Have customers been leaving?"

## Questions

Never adjust the price on a single verbal answer: verify it with a document first. The last column shows where each finding goes in `case.json`. If no offer has been made yet, items marked `price` go directly into `ebitda` instead.

| Who | Question | What it reveals | What confirms it | What it changes |
|---|---|---|---|---|
| Controller | Which adjustment in the last close did you not like making? | Silence, or "the CEO asked for it" | Manual journal entries in the last five days of each month | `price` if it happens every year |
| Controller | Which of the one-time expenses are already in next year's budget? | Any item that shows up there | Budget by account | `price` |
| Controller | Of what you spent on equipment over five years, how much was to sell more and how much was just to hold current sales? | Calling all of it expansion, or spending that drops every year | Fixed asset additions and disposals, with invoices | The annual investment in `--alone` |
| Controller | How many times did you restate monthly accounts, and why? | Saying "none" when the system log shows otherwise | Change log and entries posted after each close | Review the entire period |
| Treasury | Who did you pay late last month? | Delaying payments to make cash look higher | Payables aging by supplier | Working capital |
| Treasury | Which payments do you make only because the owner asks? | Personal expenses, loans, or payments to family companies | Bank statements, shareholder loans, and related-party receivables | Expenses come out of EBITDA, and loans are repaid or deducted at closing |
| Treasury | Who guarantees the bank loans? | The owner, on every credit line | Loan agreements | Does not change the maximum price, but the owner's guarantees must be released at closing, and any new credit costs belong in acquisition financing |
| Head of sales | Which customers are buying less than a year ago, and when did each one start? | Saying "they are all fine" | Monthly orders by customer | `price`, using that customer's contribution margin |
| Head of sales | If the owner leaves on Monday, which customers do you call that day? | Which customers buy from the owner rather than the company | Who approved the latest discounts | `escrow`, or `condition` if it is the main customer |
| Head of sales | What terms do you have with customers that are not in the contract? | Rebates, returns, or frozen prices | Credit notes issued after year-end | `price` |
| Warehouse manager | What goods have been invoiced but are still sitting here? | Sales recorded without delivery | Invoice matched against signed proof of delivery | Comes out of EBITDA |
| Warehouse manager | Which product has not moved since you got here? | Obsolete inventory carried at full book value | Last movement by item | Subtracted from working capital (`shortfall`), or goes to `price` if it happens every year |
| Plant manager | What year is each machine from, and how long does a new one last? | Machines past their useful life with no replacement budget | Equipment nameplates and a quote for a new machine | Annual investment in `--alone`, and overdue replacements go to `debt` |
| Plant manager | Which machine worries you, and which repair did you request and not get? | Deferred maintenance | Downtime log and supplier quote | Added to `debt` |
| Warehouse manager | In the last fire, theft, or flood, what was lost and what has been replaced? | Unrepaired damage, or incidents that have happened before | Insurance policy, claim settlement, and payments | `nothing` if paid, anything still unpaid goes to `debt`, and `price` if it has happened before |
| Customers | If the owner changes, what do you need to renew your contract? | They have not decided, or are already talking to another supplier | Renewed contract, or a written waiver of the right to terminate | `condition` if it is a key customer |
| Customers | Who do you call when something goes wrong? | The owner's name | Who manages the account | `escrow`, or `condition` if it is a key customer |
| Customers | Who else quoted you this year, and why? | A shift the company does not know about | Order volume over the last six months | `escrow` |
| Customers who left | When did you decide to leave, and who did you tell? | The seller already knew and kept quiet | Emails and date of the last order | `price`, and recheck everything else the seller claimed |
| Owner | Who owns the building, and what rent would you charge an outside tenant? | Family rent set below or above market | Lease and rent appraisal | `price`, for the difference |
| Owner | What will you do next year? | Plans in the same industry, or unexplained urgency | What the owner agrees to sign | `escrow` and a non-compete |
| Lead for an improvement | Will you sign your budget with the savings already built in? | Accepting the target verbally, but not in the budget | Signed budget | Lower what that reason adds |

## Documents that change the price most

- **Monthly trial balances for three years,** including any restated periods.
- **Tax invoice log,** where the country maintains one. In Mexico, download the metadata for invoices issued and received using the option "Todos" so canceled invoices appear. Pull it at the start of due diligence and again right before closing, because any difference between the two downloads is a finding. Remove canceled sales that have no replacement invoice, and subtract credit notes: deduct them in full for discounts or rebates, and deduct only the margin if goods came back and can still be resold. If you cannot tell which applies, deduct them in full and note it. The portal keeps five fiscal years plus the current one.
- **Invoices from each "one-time" vendor,** searched by tax ID over the last five years.
- **Next year's budget,** broken down by account.
- **Sales and margin by customer,** covering three years month by month.
- **Contracts with the twenty largest customers and suppliers,** checking change-of-control, assignment, exclusivity, and termination clauses.
- **Receivables, inventory, and payables for 24 months,** along with supplier payments over the last 90 days.
- **Loan, lease, and factoring agreements,** including all guarantees.
- **Payroll records,** payroll taxes, bonuses, mandatory profit sharing where required (PTU in Mexico), and employment lawsuits.
- **Related-party contracts** and their transfer pricing studies.
- **Fixed asset register,** showing five years of additions, disposals, and invoices, with expansions marked. As a benchmark from one industry, nine non-growing packaging manufacturers invested 3.2% to 8.1% of sales a year, with a median of 4.9%.
- **List of machines and vehicles,** including purchase year, operating hours, and replacement cost.
- **Maintenance log,** covering rejected repair requests and equipment requests that were never approved.

Keep a dated list of everything requested that has not arrived. Missing documents also belong in the board memo.

## Words that call for a second look

One-time, nonrecurring, extraordinary, transition, integration, special project, normalized, pro forma, run-rate, low capex, growth capex, and "per management."

- **"Run-rate"** multiplies today's pace by twelve, rather than showing money the company has actually earned.
- **"Low capex"** usually describes only the last year. Ask for five years of spending and the age of the machines.
- Sum one-time items **by year,** not by category. If a different one of similar size appears every year, the cost is recurring.

## Debt-like items

Overdue taxes, sale-triggered bonuses, accrued severance, deferred maintenance, machines already past replacement, factoring with recourse, overdue rent, customer deposits for undelivered goods, and declared but unpaid dividends. Add these to `debt` even if the expense already ran through EBITDA, because the cash is still owed. Put each item in one place only, and never count it again in working capital.

## Contract points for the lawyer

- **Representations and warranties insurance** does not cover problems the buyer already knew at signing. Handle known issues through the price or a specific indemnity.
- **Recurring damages.** If the contract does not state that indemnification covers ongoing annual losses and how to calculate them, the seller will pay for only one year.
- **Earnouts.** Nearly half never pay out. Never count one at 100%.

## If the company is in Mexico

- **Antitrust.** There are three thresholds, and price is only one (Federal Economic Competition Law, article 86). Using the 2026 UMA index of MXN 117.31, clearance is required for a deal above MXN 1,877 million, for acquiring 30% or more of a company with sales or assets in Mexico above MXN 1,877 million, or for acquiring assets or share capital in Mexico above MXN 868 million when the parties have sales or assets above MXN 4,692 million. The UMA updates every February, so update these figures. Closing without clearance leaves the deal legally void and triggers a fine.
- **Foreign buyers.** Since November 20, 2026, a foreign buyer that will hold, directly or indirectly, more than 49% of a Mexican company’s share capital needs prior national security clearance from the National Foreign Investment Commission when two conditions are met: the company operates in a sensitive sector (energy, transportation, health, communications, mining, data, digital systems, aerospace, or defense infrastructure; critical technologies and dual-use products, civilian and military; basic inputs and food; personal data and other sensitive information; or similar sectors the Commission adds) and its total assets exceed the threshold the Commission must publish by May 18, 2027. Below that threshold, filing is voluntary (Foreign Investment Law, article 30 Bis).
- **Stock or assets.** In a stock purchase, historical taxes stay inside the company. If the buyer acquires the assets of an operating business, the buyer is also liable for those taxes up to the value of the business (Federal Tax Code, article 26, section IV). If the buyer acquires only stand-alone assets, ask counsel whether that liability applies. In an asset deal, most items trigger VAT and goodwill is not deductible.
- **Individual sellers.** A buyer resident in Mexico withholds 20% of the stock purchase price unless the seller notifies the tax authority and a registered accountant certifies that less tax is due. Because that certification arrives after closing, request the notice and calculation beforehand and hold back the funds until receiving the copy. This does not change the maximum price, only what the seller collects at closing.
