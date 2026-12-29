# The `case.json` file

`python3 decide.py new discount case.json` creates it empty. Leave what you don't know as `null`: the script asks for the essentials and says what it estimated.

## How to write a figure

```
"unit_cost": {"value": 40, "from": "finance_email.txt, first paragraph"}
"volume": {"value": "7294*15*13", "assumed": "Normal sales at 12 stores, times 180 stores and 13 weeks"}
```

- `from` is the document and line. `assumed` is how you estimated it. Use one of the two for every figure: they build the table on the back of the note, and only figures with `assumed` are treated as assumptions.
- `value` takes a number or a calculation in quotes: `"9*4000000"`, `"(116-109.90)/1.16/8"`, `"31%"`.
- Shares go from 0 to 1 or with a percent sign: `0.31` or `"31%"`.
- All volumes go in the same unit and for the same period.
- Costs and prices are per unit and before tax. The exception is the shelf price, which has its own `vat`.
- Numbers go inside `data`; by contrast, `groups`, `dates`, and `key_customer` go outside, at the same level as `data` (if placed inside, the script stops).

## For all three situations

| Figure | What it is |
|---|---|
| `company`, `product`, `unit`, `customer`, `competitor` | As you want them to read in the note. `unit` is singular: bag, box, member |
| `period`, `currency`, `date` | “quarter” or “year”; `MXN`, `USD`; the date on the note |
| `list_price` and `discounts` | List price and everything always taken off it, each with `name`, `amount` and `from`. What is left is the net price (often called the pocket price), what you actually collect. If that is all you have, use `net_price` |
| `unit_cost` | What it costs to make and deliver one more unit. No rent, salaries or depreciation. What you collect minus this cost is the contribution margin, what you make on each sale |
| `volume` | What you sell in the period, without promotions |
| `test` | `where`, `length`, `notice`, `decided_by`. The script calculates which result stops it; to use a different one, write it in `stop_if` |
| `conflicts` | List of `text` and `source`. The note fits three |
| `missing` | List of `item`, `who_has_it` and `why`. The note fits three |
| `title` | Only if the one the script writes does not work |

What does not fit in the note is printed at the end of the output. Move it to your reply if it matters.

## Discount

| Figure | What it is | If it is missing |
|---|---|---|
| `shelf_price`, `vat` | Today's price in the store, and 0.16 if it includes 16% VAT. Leave out US sales tax: it is not in the shelf price | You can see it in the store or online |
| `asked`, `promised_price` | What they ask for per unit and the price they promise | It is in their email |
| `how_they_want_it` | `invoice` if it applies to what they buy, `sale` if it applies to what they sell | If they don't say, it is almost always `invoice`. Ask |
| `offer` | Your offer per unit sold | Leave it `null`: the script proposes a round number halfway between the customer's reservation price and your limit |
| `offer_price` | The shelf price you ask for in return | The promised one |
| `sales_lift` and `lift_price` | How much sales rose from price alone, and at what price. `measure` gives you both | Use `elasticity` |
| `elasticity` | The percentage sales rise when the price drops 1%. Write it as a positive number | 2.6, the average of 1,851 published estimates across many products |
| `pass_through` | How much the shelf price drops for each $1 off invoice | 0.67, the median for US retailers. Better: take a past promotion and divide the price cut before tax by what you paid |
| `from_competitor` | Of every 10 extra units, how many come from the competitor (0.30 is three) | 0.30, a cautious judgment. You measure it with both brands' sales in the same stores |
| `from_own_sales` | How many come from your other products or customers | 0. Ask whether you have another size next to this one |
| `would_buy` | What they would buy in total with the discount, if it applies to purchases | Use it if they bought more than they sold in the last promotion |
| `promised_margin` | The margin the agreement guarantees them | Look for it: it can cost more than the offer |

The script assumes the competitor sells as much as you do at similar cost. If it is much larger or smaller, say so in your reply.

## Cost

| Figure | What it is | If it is missing |
|---|---|---|
| `what_went_up` | “the more expensive paper”, “the higher fuel price” | |
| `cost_increase` | How much the cost of one unit went up. Only the part that comes from the material, not the material's percentage applied to the whole cost | Kilos per unit, times what a kilo went up on your invoices |
| `price_increase` | How much you want to add | Try several with `--table price_increase=…` |
| `groups` | `name`, `volume` and `would_leave`: the share of that group that would leave if you raise prices and the competitor does not | Measure the last increase with `measure --since`. If there was none, ask each account manager which customers already have another approved supplier, and count those |
| `dates` | Two dates for the increase. For each one: `sells`, what the competitor sells a year; `can_take`, what it can still take on a year; `wait_months`, the months you pay the new cost without charging for it | Number of lines or machines times what each one makes. Ask your customers how long it takes to deliver: if it went from two weeks to six, it is full |
| `key_customer` | `name`, `volume` and `switching_costs`: what leaving would cost it (molds, trials, stoppages), each with `name` and `amount` | Ask for a quote on what it would have to buy |
| `competitor_margin` | What it makes per unit | Yours is used, with the new cost already in |

Customers who leave are gone for a year, because that is how contracts are signed. If yours buy order by order, say so. Each date is measured over the twelve months after the increase, and the script also compares them over the same months: between two similar ones the earlier wins, because waiting costs money. If customers leave, the increase is collected only from the ones who stay.

The key customer's reservation price is a gap: the most you can charge above the competitor before switching pays off for the customer. If you and the competitor charge the same today and the competitor does not raise prices, it is also your largest possible increase. If the competitor already charges less than you, subtract that gap. If the competitor raises prices too, the customer will accept a larger increase, but don't count on it.

## Rival

| Figure | What it is | If it is missing |
|---|---|---|
| `place`, `places`, `facing` | “club”, “branch”; how many you have and how many face the competitor | |
| `competitor_price` | What its customers really pay. Spread enrollment or installation fees over the months | Its flyer, its website, its fine print |
| `competitor_low_price` | How low it would go if you respond | What it charged at another opening. If there is none, three quarters of its price |
| `plan_price`, `plan_name` | Price and name of your basic version | A little above the competitor |
| `competitor_fixed_cost` | Its rent and salaries per location per month | Listings for similar spaces, and the staff you can see |
| `competitor_unit_cost` | What it costs it to serve one more customer | Yours is used |
| `groups` | `name`, `customers` per location, `leave` if you do nothing, `take_plan`: those who would move to the basic version | Measure the location where it already opened against the rest, with `--since` and `--where` |
| `new_customers`, `new_customers_if_lower` | Customers it attracts per location not counting yours, at its price and if it goes lower | How full it looks, minus the ones you lost |
| `new_if_you_match`, `match_gap` | How many of them would choose you at the same price, and the gap at which nobody would | Judgment. The script uses a share of `new_customers` and says so |
| `new_if_plan`, `plan_gap` | The same, with the basic version | Same |
| `taken_from_competitor` | What share of your new customers you take from the competitor | Judgment |
| `other_price` | Another price you want to compare | |

`take_plan` decides more than any other figure. If the basic version includes what your best customers value, they will move to it: leave something important out, or don't sell it.

## Other

You write the figures, the options and what each side makes. Formulas use the figures by name. `they_gain` is what the other side makes compared with today, and `you_gain` is what you make compared with today. For each option the script picks the other side's best response, the one with the highest `they_gain`. If only one response is possible, write one. Also write `title`, the decision in one sentence; `offer_text`, the offer with the other side's reservation price (its limit: the least it will accept if you pay it, or the most it will pay if you charge it) and your limit; and in `explain`, if you need them, steps with `name` and `text` to tell in the note. Give a figure with an odd name its own `name` so it reads well.

**A bid.** The other side does not respond to you, because the envelopes are opened on the same day. What changes is how often you win at each price, and you get that from past awards, which are public for government bids. The option that leaves the most is rarely the one that wins most often.

```json
{
 "situation": "other", "company": "Uniformes Tres Ríos", "product": "school uniforms", "unit": "uniform", "period": "year", "currency": "MXN",
 "data": {
  "cost": {"value": 310, "from": "cost sheet, row 8"},
  "uniforms": {"value": 40000, "from": "bid terms, annex 1"},
  "win_at_389": {"value": 0.60, "name": "how often you win at $389", "assumed": "In 6 of the last 10 awards the winner bid more than $389"},
  "win_at_419": {"value": 0.35, "name": "how often you win at $419", "assumed": "In 3 or 4 of the last 10 awards the winner bid more than $419"},
  "preparing": {"value": 150000, "from": "what the samples and the bond cost last year"}
 },
 "options": [
  {"you": "Bid $389", "answers": [{"they": "You win 6 times in 10", "you_gain": "win_at_389*(389-cost)*uniforms-preparing"}]},
  {"you": "Bid $419", "answers": [{"they": "You win 35 times in 100", "you_gain": "win_at_419*(419-cost)*uniforms-preparing"}]},
  {"you": "Stay out", "answers": [{"they": "Someone else gets it", "you_gain": 0}]}
 ],
 "title": "Bid $389 per uniform",
 "offer_text": "Bid $389. Below $317 you do not recover what it costs to take part.",
 "test": {"text": "This bid is the test. When the award is published, note who won and at what price, and correct how often you win at each price."}
}
```

**A distributor.** It resells like a chain, but it rarely shares its sales. If the discount applies to what it buys, it does better by filling its warehouse. Estimate its sales from what it bought and what it has left.

```json
{
 "situation": "other", "company": "Herrajes Olmo", "product": "door locks", "unit": "lock", "customer": "the distributor", "period": "quarter", "currency": "MXN",
 "data": {
  "margin": {"value": "180-105", "from": "price list, row 4, minus the cost sheet"},
  "normal": {"value": 60000, "from": "invoices for the last four quarters"},
  "asked": {"value": 18, "from": "the distributor's email"},
  "stored": {"value": 15000, "assumed": "What it overbought during the last discount and stopped buying afterwards"},
  "extra": {"value": 14000, "assumed": "How much hardware store sales rose when the discount reached them"},
  "bonus": {"value": 18, "assumed": "The same money, but against its invoice to the hardware store"},
  "its_margin": {"value": 22, "assumed": "The difference between what it pays and what it charges, from its catalog"}
 },
 "options": [
  {"you": "Give $18 on what it buys", "answers": [
   {"they": "The distributor stores product and keeps its price", "they_gain": "asked*(normal+stored)", "you_gain": "-asked*(normal+stored)"},
   {"they": "The distributor passes the discount on to hardware stores", "they_gain": "its_margin*extra", "you_gain": "margin*extra-asked*(normal+extra)"}]},
  {"you": "Pay $18 for each extra lock it sells", "answers": [
   {"they": "The distributor does nothing", "they_gain": 0, "you_gain": 0},
   {"they": "The distributor sells more", "they_gain": "(its_margin+bonus)*extra", "you_gain": "(margin-bonus)*extra"}]},
  {"you": "Say no", "answers": [{"they": "The distributor buys what it always does", "they_gain": 0, "you_gain": 0}]}
 ],
 "title": "Pay $18 for each extra lock the distributor sells",
 "offer_text": "Pay $18 for each lock above 60,000 in the quarter, against a copy of its invoice to the hardware store. Above $75 you lose on every one.",
 "test": {"where": "one distributor", "length": "one quarter", "stop_if": "it sells fewer than 5,000 extra locks", "decided_by": "the Head of Sales"}
}
```

**An online price.** Each side sees the other's price within minutes. If you drop and they follow, you both sell almost the same for less. An offer that cannot be compared line by line works better.

```json
{
 "situation": "other", "company": "Mochilas Zorzal", "product": "travel backpack", "unit": "backpack", "competitor": "the other store", "period": "month", "currency": "MXN",
 "data": {
  "price": {"value": 1290, "from": "online sales report"},
  "cost": {"value": 760, "from": "supplier invoice, plus commission and shipping"},
  "sales": {"value": 900, "from": "online sales report, six-month average"},
  "cut": {"value": 100, "assumed": "What it takes to be $1 below the other store"},
  "won": {"value": 380, "assumed": "How much your sales rose in the weeks when you were the cheapest"},
  "both_lower": {"value": 45, "assumed": "How much your sales grow if you both drop"},
  "gift": {"value": 60, "from": "quote for the toiletry bag"},
  "with_gift": {"value": 210, "assumed": "Half of what the price cut achieved, because the gift does not show up in search"},
  "its_margin": {"value": 430, "assumed": "Its price today minus a cost equal to yours"}
 },
 "options": [
  {"you": "Drop $100", "answers": [
   {"they": "The other store matches the same day", "they_gain": "-cut*sales", "you_gain": "(price-cut-cost)*(sales+both_lower)-(price-cost)*sales"},
   {"they": "The other store stays put", "they_gain": "-its_margin*won", "you_gain": "(price-cut-cost)*(sales+won)-(price-cost)*sales"}]},
  {"you": "Give away a toiletry bag", "answers": [
   {"they": "The other store stays put", "they_gain": "-its_margin*with_gift*0.3", "you_gain": "(price-cost-gift)*(sales+with_gift)-(price-cost)*sales"},
   {"they": "The other store drops $100", "they_gain": "-cut*sales", "you_gain": "-(price-cost)*won*0.5"}]},
  {"you": "Do nothing", "answers": [{"they": "The other store stays put", "they_gain": 0, "you_gain": 0}]}
 ],
 "title": "Give away a toiletry bag and leave your price alone",
 "offer_text": "Give away a $60 toiletry bag for four weeks. Do not lower the price that shows up in search.",
 "test": {"where": "the blue backpack", "length": "four weeks", "stop_if": "sales rise less than 13%", "decided_by": "the online store manager"}
}
```

**A customer that uses what it buys and asks for a discount.** No shelf price comes down, so the discount brings you no sales. Compare giving it, saying no, and paying the customer to buy from you what it buys from someone else today.

```json
{
 "situation": "other", "company": "Resinas Mezquite", "product": "resin", "unit": "ton", "customer": "the customer", "competitor": "the importer", "period": "year", "currency": "MXN",
 "data": {
  "price": {"value": 32000, "from": "November invoice"},
  "cost": {"value": 25500, "from": "cost sheet, without overhead"},
  "tons": {"value": 1200, "from": "sales for the last twelve months"},
  "discount": {"value": "32000*8%", "from": "the customer's email"},
  "import_price": {"value": 30500, "from": "quote the customer showed us"},
  "switching": {"value": 2600000, "assumed": "Trials at its plant and two weeks of extra inventory"},
  "bought_elsewhere": {"value": 300, "assumed": "What its plant uses, minus what it buys from you"},
  "bonus": {"value": 1600, "assumed": "A quarter of what you make per ton"}
 },
 "options": [
  {"you": "Give the 8%", "answers": [{"they": "The customer stays and buys no more", "they_gain": "discount*tons", "you_gain": "-discount*tons"}]},
  {"you": "Say no", "answers": [
   {"they": "The customer stays", "they_gain": 0, "you_gain": 0},
   {"they": "The customer moves to the importer", "they_gain": "(price-import_price)*tons-switching", "you_gain": "-(price-cost)*tons"}]},
  {"you": "Pay $1,600 for each additional ton", "answers": [
   {"they": "The customer buys the same", "they_gain": 0, "you_gain": 0},
   {"they": "The customer buys from you what it buys elsewhere today", "they_gain": "bonus*bought_elsewhere", "you_gain": "(price-cost-bonus)*bought_elsewhere"}]}
 ],
 "title": "Don't give the 8%: pay $1,600 for each additional ton",
 "offer_text": "Pay $1,600 for each ton above 1,200 a year, at year end and against your invoices. Above $6,500 you lose on every one.",
 "test": {"where": "this customer", "length": "two quarters", "stop_if": "it does not buy even 60 additional tons", "decided_by": "the Head of Sales"}
}
```
