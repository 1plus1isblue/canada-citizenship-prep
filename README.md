# Canadian Citizenship Test Prep

A practice-test app with 549 questions written from *Discover Canada* (2021 edition), the official study guide.
It has timed mock tests in the real format (20 questions, 15 to pass), practice by topic, and cram-style
spaced repetition. It works offline once installed with Share → Add to Home Screen.

- `source/questions.txt` – master question list (edit this)
- `tools/build.py` – builds `questions.json` and `questions.csv` from the master list
- `tools/build_pwa.py` – builds the offline app in `docs/` from `index.html`
- `index.html` – the page (also published as a claude.ai artifact with account sync)

Answers follow the guide even where facts have since changed (for example the Sovereign, the number of ridings, the G8).
