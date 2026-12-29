# Preparing and testing the advisor

The advisor lives in a company folder. Copy `templates/advisor_folder/` there and fill it in with the person, in this order. Work with what you have: two years of minutes is already useful.

## 1. Company records, with the official figure
Read the whole folder and look for figures that appear with more than one value: cash, sales, profit, debt, inventory. Write each version in `1_official_figures.csv`, with its paper and why they differ. **You don't choose:** Finance says which one is official, how it is calculated and which report it comes from. Until then the row stays “to be defined”.

## 2. Decision history
Pull the major financial decisions from the minutes, largest first, and fill in `2_decision_history.csv`: what was promised and what happened. The promise and the result are almost never in the same minutes. If it cost more, separate what went wrong from what the board chose to expand. Ask Finance by name for whatever is missing: “final cost of the León warehouse”.

## 3. What is not in writing
It is a single page, `3_what_is_not_in_writing.txt`. It is filled in by whoever sits down alone with each owner and each director; you prepare the questions using cases from the history:

1. What would you not accept, even if it makes money?
2. What verbal agreement should the advisor respect, even if it is not in the minutes?
3. In this past decision, what mattered that never made it into the minutes?
4. What is the most you are willing to lose on a single decision?
5. Do you authorize the advisor to use this? With your name or without it?

Only what gets a yes to question five goes in. Delete everything else from the notes.

## 4. The test with five decisions
Pick five closed decisions whose outcome is known, including at least one that went well. Do not use a famous public case: the AI already knows how it ended.

1. For each one, build a folder with only the papers that existed that day. Take out later minutes and, from the history, that decision's row and everything that happened afterwards. Check that no file name gives away the ending.
2. In a new conversation, the advisor writes its page from that trimmed folder. Nobody tells it how things turned out.
3. In another new conversation, without this guide or the folder, the same AI gets only that day's proposal and the question: “Would you approve it? Tell me why.”
4. Compare both answers with what happened and fill in `5_five_decision_test.csv`: who saw the risk that did occur, and who stopped something that went well.

If it missed a risk, a paper was usually missing. Add it to the folder and repeat that test in a new conversation.

## 5. The Monday check
If your AI supports scheduled tasks, set up a weekly task with these full instructions, since every run starts from scratch; if it does not, send this same message yourself every Monday: “Every Monday, follow the ‘Every Monday’ section of the ai-board-advisor guide with the folder [name]. If there is nothing, answer only: Nothing new.” The folder needs to sit somewhere the scheduled task can access on its own. Run it once manually before relying on it.

## Once a month
Finance or the secretary confirms the official figures and updates the page of what is not in writing. Put the date of that review at the top of each file.
