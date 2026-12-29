# What each document gives you and how it can mislead

## Price list and invoices

- **The list price is not what you collect.** Take off everything you always give: volume, early payment, freight, permanent display. Promotions with a date do not come off here.
- **Check the list against three recent invoices.** If they disagree, go with the invoice.
- **Check the units.** A price per box, sales per piece and a cost per kilo cannot be subtracted from one another.

## Cost sheet

Ask for “what it costs to make and deliver one more unit”. What usually arrives is the full cost.

| Goes in | Stays out |
|---|---|
| Material, packaging, power for the machine, freight, commissions, whatever each customer receives | Rent, fixed salaries, depreciation, offices |

If the cost arrives as one figure and nobody can split it, take out what the company would still pay if it sold half as much. Record it as an assumption.

**When a material goes up,** the cost rises only by that material's part. If resin went up 18% and it is $600 of a $1,560 cost, the cost rose $110. Prove it with supplier invoices from before and after, not with a news story.

## The customer's email or request

Separate what it **asks for** (amount, on which units, price, dates, deadline) from what it **claims**. Check every sentence that supports the amount against another document:

- **“It's the same promotion as last time.”** Look in the agreement: did it pay on purchases or on units sold? It changes everything.
- **“Sales rose 80% because of the price.”** That mixes the price, the display and what shoppers bought ahead. `measure` separates the three.
- **“You put in $12 and we put in $5.”** Where the shelf price includes VAT, take the tax out of the cut before you accept that math.
- **“If you raise prices, we leave.”** Calculate what leaving costs them: molds, trials, permits, inventory, days without production.
- **“The other brand already said yes.”** You cannot check it and you should not use it. If it includes prices or plans the competitor has not published, keep them out of the case, do not repeat them, and suggest that a lawyer take a look.

## Agreement or contract

Look for six things and copy the exact words:

1. **What it pays on.** “On purchases” pays for what the customer buys; “on units sold” pays for what goes through the register.
2. **What stops the payment if the price does not move.** “Will endeavor to reflect” stops nothing.
3. **Whether it promises a margin.** Look for margin, make whole, true-up or adjust. It can cost more than the whole offer.
4. **How the price can change.** How many days' notice, in writing or not, and whether there is a cap or a formula.
5. **Who owns molds, equipment or designs.** It is part of what switching costs them.
6. **When it expires and whether it renews on its own.** Calculate the date and put it in your reply.

## Credit memos and invoices from the customer

- **Look for the same promotion charged twice,** under two codes or in two documents.
- **Tie every charge to a signed agreement.** Dispute the ones without one separately, with document number and amount.
- **Endcaps, displays, flyers and demos** often arrive as an invoice from the customer and are paid from the marketing budget. Ask for them: they are not in the credit memos.

## Sales

| To find out | You need | Command |
|---|---|---|
| What a promotion achieved | Store, week, units and price charged. Better with display and stock on hand | `measure sales.csv` |
| Who left after a price increase | Customer, month, and units, starting two years before the price increase (eighteen months is enough). If the script warns it has nothing to compare against, do not use that figure. Better with industry or size | `measure sales.csv --since date` |
| How much a competitor took from you | Location, month and customers, including the locations where it did not open | `measure sales.csv --since date --where "Location=Centro"` |

- **A store with no stock looks like a store where the price did not work.** If there is no stock column, ask for it before you conclude.
- **The season gets mistaken for the price.** That is why the script compares with places that did not change, or with the same months a year earlier. If it has nothing to compare against, it says so: treat that figure with care.
- **What the customer buys is not what it sells.** If it bought far more, it filled its warehouse with your discount.
- **A large customer that leaves over quality or credit did not leave over price.** The script flags those that fell by more than half. Ask why before you count them.
- **A few stores or a single event are not enough to be sure.** Treat the result as an assumption even though it came from a file.

## Quotes

- You can use a competitor's quote that your customer shows you if the customer received it and shares it on its own to negotiate. Do not ask the competitor for it or exchange prices with it, not even through the customer. Check whether it includes freight, payment terms, minimum quantity and expiry date: it is rarely comparable line by line.
- A quote for molds, equipment or trials tells you what it costs your customer to switch.

## What you can see of the competitor

Street prices, fine print, opening announcements, number of lines or classrooms, job postings, permits and rental listings. Your own customers can tell you how long it takes to deliver. Add enrollment, installation and freight to its price: the flyer shows only the cheap part.

## Short requests that get an answer

- To Finance: “Cost to make and deliver one more unit, without rent or salaries.”
- To Purchasing: “Three invoices for the material: one from before it went up and two from after.”
- To the customer: “Sales by store and week for the product, from this date to that date, with units, price charged and whether it had an endcap.”
- To each account manager: “Of your ten largest customers, which ones already buy from someone else too?”
- To the field team: “A photo of our price and the competitor's in ten places, on the same day.”
