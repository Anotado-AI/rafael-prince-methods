# Resin costs went up (fictional case)

**What the assistant was asked:** “Resin went up 18%. How much do I raise prices, and when?”

**What it answered:**

Raise your price $160 per pallet on February 1, not 18%. Resin accounts for $600 of the $1,560 a pallet costs, so your unit cost rose $110. A $160 increase adds $13.7 million over the twelve months after it takes effect compared with holding steady: $9.4 million covers the resin and $4.3 million is net gain.

Do not wait until June. Although the other plant has two idle lines in February, it gains more by raising prices alongside you ($7.7 million) than by taking your customers ($5.4 million). Waiting costs you $3.1 million: over the same 16 months, raising prices in February adds $18.3 million versus $13.7 million in June. Even if I am wrong and the other plant holds steady, you still gain $6.4 million compared with not raising prices.

Refrescos La Sierra's reservation price is its limit: it will pay up to $176 per pallet above what the other plant charges. Beyond that gap, paying for molds and trials is cheaper than staying with you. It says it will walk “if you go up a single peso,” yet switching costs $2.5 million while staying with your increase costs $2.3 million. That margin is tight, so call them before sending the letter.

Sales says nobody left after the 2025 increase, yet you lost 14% of your volume. Cloros del Norte is buying less than half what it used to; check whether price was the reason.

The contract requires 45 days' notice, so the letter must go out before December 18. Never discuss the increase with the other plant, because it is illegal.

What I assumed: how many lines the other plant is running (based on a customer's account) and what it costs to halt La Sierra's line.

**How it got there**

```bash
python3 decide.py measure sales_by_customer.csv --since 2025-09-01
python3 decide.py case.json
```
