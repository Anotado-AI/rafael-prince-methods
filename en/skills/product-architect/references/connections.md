# Connections: what each one confirms and what it does not

Current as of December 2026. Verify regulations and pricing directly with each source before putting them into a contract.

## The general rule
Every external connection returns one of three outcomes: yes, no, or **no reply**. Protect every call with four safeguards:
- **Timeout:** the maximum seconds the app waits before treating a call as failed.
- **Retries with exponential backoff:** retrying with longer pauses each time so you do not hammer a struggling system.
- **Circuit breaker:** an automatic cutoff that pauses calls to a repeatedly failing service so it does not stall the whole app.
- **Queue:** a waiting line that holds pending requests until the external system recovers.

Whenever a connection moves money, attach a **unique order ID** (an idempotency key that stays identical across every retry). When a reply goes missing, query the status of that unique order ID instead of sending a fresh order.

## Identity in Mexico
This table covers Mexico’s identity and credit services. Outside Mexico, keep the same four columns and swap in your local registries.

| Connection | What it confirms | What it does not confirm | What to do if it does not answer |
|---|---|---|---|
| INE (Mexico’s National Electoral Institute), under an institutional agreement | That voter ID data match its registry, along with fingerprint or face match | That a live person is in front of the camera | Wait, or switch to another route with a liveness check. If the INE service itself is down, Mexico’s banking regulator (CNBV) lets banks verify identity via a recorded conversation of at least 30 seconds, using different questions each time, capped at 60,000 UDIs (inflation-indexed units) |
| RENAPO (Mexico’s population registry) | That the CURP (national ID number) exists and matches the person’s details | That the person typing it is the rightful holder | Save the application and wait |
| Liveness check (Incode, Amazon Rekognition, and similar tools) | That a real person is live in front of the camera, not a photo or replay video | Who that person is | Fail over to a second provider or wait |
| Antifraud | Risk signals from the device, account, and network | Legal identity | Wait or route to manual review |
| IMSS (Mexico’s Social Security institute) | The customer requests their own employment history and base salary record and shares it in the app | There is no API for a bank to pull someone’s salary directly, and registered base salary may differ from actual take-home pay | Verify income through payroll deposits |
| Credit bureau, with the customer’s authorization | How the person has repaid past credit | The applicant’s identity | Wait. If a bank lends without proof of the check, the CNBV can require reserves of up to 100% of the loan. The bank can release them three months after adding the missing documents to the loan file (article 39 of the CNBV’s banking rules). Article 41 exempts, among others, loans of up to 1,000 UDIs and loans to the bank’s own employees repaid through payroll |
| Watchlist | Whether the name appears on sanctions or anti-money-laundering lists | That the person is who they claim to be | Hold the flow and move no money |

Two Amazon service limits to keep in mind: Amazon Fraud Detector (AWS’s fraud tool) no longer accepts new customers, and Amazon Textract (AWS’s document reader) officially documents ID reading only for United States documents.

## Other outside systems
For any system not listed above, such as a vehicle registry, a pricing system, or another department’s internal database, fill in the same four columns. Three questions expose the risks quickly:
- Is the data live, or served from a delayed copy?
- Who picks up the phone when it goes down?
- What exact response does it return when a record is not found?

An AI model that reads photos or documents is an external connection too: it can time out, fail to reply, or return a wrong answer with full confidence. Have it return both the extracted value and the region of the image it read from, and cross-check anything that moves money against an independent source.

## Payments
- **SPEI (Mexico’s instant bank transfer rail):** a regular company connects as a client of a direct participant, either its bank or a licensed participant such as STP. A screenshot never proves payment; only the confirmed credit to the account does.
- **Destination account:** verify that the account holder matches the intended recipient, and verify again whenever anyone edits the account details.
- **Payment cards:** the app never stores raw card numbers; the payment processor captures the card directly and returns a safe reference token.
- **Webhooks (automated callbacks):** notifications a provider pushes to your system when an event occurs, such as a cleared charge. They can arrive late, duplicated, or out of order, so verify the digital signature every time and process each event only once.

## Hosting and data
- For a fast pilot launch, a platform like Vercel hosts the web application while the relational database (the structured tables holding core transactions) runs with a separate provider such as Neon or Supabase.
- When data is stored or processed across borders, check with legal which authorization applies. A bank in Mexico must clear this with the CNBV before signing a vendor contract.
- A backup counts only once the team has actually restored it successfully. Store backups where production keys have no permission to delete them.

## MCP and AI models
- **MCP (Model Context Protocol)** is a standard way for an AI assistant to query or act on outside systems. It neither replaces APIs (direct software-to-software connections) nor provides security automatically: authorization is optional in the spec, so enforce it yourself.
- Start with read-only permissions. Anything that moves money or deletes data requires human approval.
- Untrusted text from outside, such as customer emails or uploaded files, can hide prompt-injection instructions aimed at hijacking the assistant. Keep the model that reads external text completely separate from permissions to act.
- Pick the lowest-cost model that passes your acceptance tests: a lightweight classifier to pick from fixed options when routing messages, a small model to read documents or parse searches, and a mid-sized model to draft clear explanations.
