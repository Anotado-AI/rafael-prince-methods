# A cheaper school opens (fictional case)

**What the assistant was asked:** “Inglés Fácil charges $790 and is about to open across from four more of our schools. Do we match?”

**What it answered:**

Do not match, and do not launch the basic plan. If you hold your price steady, you lose $4.8 million a year across the five schools compared with today. With the $950 plan you lose $7.3 million, and if you match you lose $17.2 million, because Inglés Fácil would cut further.

Few students are actually leaving. Centro has lost 10% since February, roughly 70 students rather than 200, and only 8.6% among children. By contrast, when you offered the basic plan at Universidad in 2024, 6 in 10 children paying full price downgraded to it.

Where it does hurt is the conversation club: 31% of those students leave. Retain that group with better schedules or smaller classes before touching your price.

Inglés Fácil's true price is not $790. Including the $1,200 annual enrollment fee, students pay $890 a month.

Check each month how many students have left in total. If losses pass 115 students per school, run the numbers again, because the basic plan becomes the better option.

What I assumed: Inglés Fácil's rent and teacher costs, plus how many new students would choose you. None of those change the decision if I am off by 20%. I relied strictly on what is visible from the street and on its flyer. Never ask Inglés Fácil about its prices, because it is illegal.

**How it got there**

```bash
python3 decide.py measure students_by_school.csv --since 2026-02-01 --where "School=Centro"
python3 decide.py case.json
```
