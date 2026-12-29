# Questions for the owners

Choose eight to twelve questions, starting with the ones that move the value most. Anchor each one in this company’s own figures (in Mexican pesos): “You raised prices 10% in March and one in four customers left. Who do they buy from now?” forces a real answer, whereas “Tell us about your competition” invites a speech.

The question sheet goes to the owners. Never put your maximum price, your suspicions, or what you would save by combining both companies in `question` or `document`. Those belong in `reassuring` and `warning`, which appear only in the valuation note.

| Topic | Question | Reassuring | Warning sign |
|---|---|---|---|
| Sales | How much of your growth came from price, how much from existing customers, and how much from new ones? | Three figures backed by a file | Existing customers are buying less |
| Sales | Which customers left in the last three years, and who do they buy from now? | A list with amounts and reasons | “Nobody important” |
| Largest customer | What contract is in place, when does it expire, and what discounts has the customer asked for? | A current contract with an end date | It is all verbal |
| Owner | Who else deals with the largest customers? | Several people under contract | Only the person selling |
| Advantage | Who left the last time you raised prices faster than inflation? | A date, a percentage, and names | “The market cannot take another increase” |
| Advantage | Who owns the brand, permits, and contracts? | The company, with expiration dates | A relative, or they end on a sale |
| Costs | What did you pay for your main input each year, and how quickly did you pass it through to prices? | Ten years of invoices | They are selling in their best year |
| Profit | Which of this year’s income and expense items will not repeat? | A list backed by invoices | Only items that raise profit |
| Equipment | What equipment needs replacing in the next three years, and what will it cost? | A list with ages and quotes | “Nothing,” while spending less than before |
| Inventory | Which inventory has not moved in over a year? | A list with its value | “Everything sells” |
| Improvements | Why have you not made this improvement yourselves? | A constraint that leaves with them | “We have not had time” |
| Plan | What did the last three budgets project, and what actually happened? | Misses in both directions | Results always fall short |
| Price | What does the price include: debt, cash, brand, and premises? | A written list | “We will settle that at closing” |
| Staff | How much is owed for seniority, severance, and lawsuits? | A calculation by a third party | Nobody has calculated it |

If the person is selling, these are the questions buyers will ask: write them the same way, and use `reassuring` and `warning` to help them prepare.

## What goes in the rest of note.json
- `business`: the three sentences from step 1, anchored by the most telling figure.
- `plan`: up to six claims that do not hold, each with its field path in the case (`negocio.crece_cantidad_pct`, `efectivo.ebitda`, `efectivo.invierte_al_ano`, `mejoras.1.deja_al_ano`), what the plan claimed in the same unit, and which document contradicts it. If there is no plan, use `[]`.
- `conditions`: up to three. When buying or bringing in a partner, state what must be signed or verified before paying. When selling, give three data-backed reasons to ask for more and, in `risks`, two factors that would lower the offer.
