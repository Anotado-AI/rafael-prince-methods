# Super Nogal asks for $12 per bottle (fictional case)

**What the assistant was asked:** “Super Nogal wants $12 per bottle off invoice and we have to answer by Friday the 18th. Do we give it?”

**What it answered:**

Do not give the $12 off invoice. Offer $8 for each bottle sold at $99 or less, paid by credit memo after you see the sales report. That earns you $3.4 million more a quarter than today, even if the other brand matches you. With $12 off invoice you lose $7.9 million compared with today, because Super Nogal is better off leaving the shelf price near $107 and pocketing the difference. If you say no, the other brand can take the promotion and cost you $8.3 million.

Your limit is $9.69 per bottle sold at $99: above that, you earn less than today. Super Nogal's reservation price is its walk-away limit: below $6.44 it prefers no deal. Both assume the other brand matches you. If you want to open lower, $7 still works for Super Nogal. Test it in 40 stores and stop if volume rises less than 31%, because below that you lose money.

Three claims in the email do not hold up. In September, stores without an endcap rose 63% (versus 84% with one), and stripping out about 7% in early buying leaves 57% from price alone, not 80%. That promotion also paid per bottle sold, not off invoice, and a normal quarter is 1.4 million bottles, not 1.6.

I used a $40 unit cost rather than Finance's $52, because $12 is rent, salaries, and depreciation. My weakest assumption is that the shelf price drops $0.66 for every $1 off invoice, since it comes from a single promotion. Below $0.42, Super Nogal would no longer accept $8 and you would have to offer more.

The email also mentions what the other brand plans for March. I left that out: discussing prices with a competitor is illegal, even through a customer. Have a lawyer review it.

The agreement renews automatically unless you give written notice before December 31. The other brand's sales in those stores are missing; ask Super Nogal for them.

**How it got there**

```bash
python3 decide.py measure sales_by_store.csv --pass-through "(116-109.9)/1.16/8"
python3 decide.py case.json
```
