# The questions AI does not ask on its own

Start with money and external connections. Vague answers like “whatever is normal” cannot drive code or set a daily cap: push for a concrete example, a specific amount, or a named lead.

## The business
1. When the customer reads the final message on screen, what do they think has already happened? Is that actually true at that moment?
2. How much does a good transaction earn, and how much does a bad one lose? If nobody knows, who can calculate it? Ask what gets deducted before payout, such as a deductible, fee, or tax.
3. What does an experienced employee handle today that never made it into a manual? Ask for the three trickiest cases they remember.
4. Which mistakes have already cost the company money? Turn each one into an acceptance test: a concrete input and exact expected result the system must pass before launch.
5. Which regulation applies, and what evidence must hold up in an audit later? Ask for the exact article, not a summary from memory.

## The data
6. When two systems disagree on the same transaction, which one holds the original record that wins?
7. What data gets stored, for how long, and which departments have permission to see it?
8. How do you unwind a transaction, including one canceled the next day? What should the system do if the same receipt, photo, or unique order ID arrives twice?

## Connections
9. For each external system: is there a signed agreement and a test environment, who is the lead for the agreement, and when does it expire?
10. What does the app do if that system does not answer, answers late, or sends the same reply twice?
11. Could a customer or fraudster deliberately trigger that failure to slip past the check?

## Operations
12. If something breaks on a Saturday night, how long does the on-call team take to notice?
13. Who on the on-call team can shut the product down without asking permission? When did they last run a shutdown drill?
14. What is the maximum loss the committee accepts before stopping? Clarify whether that limit is per incident, per month, or per year: without this number, you cannot calculate a daily cap.

## AI inside the product
15. Which tasks belong to an AI model, and which decisions stay in fixed rules in code? Money, permissions, and denials always stay in auditable rules.
16. Which 100 resolved cases will measure whether the model is accurate enough?
17. What does the product do if the model does not answer or its provider updates the version?

## Signs that nobody designed it
- Every question the AI raised got a quick yes.
- Nobody can name what was left out of the first version.
- The acceptance tests carry a date later than the code.
- Someone answers “it never goes down” when asked about an outside provider.
