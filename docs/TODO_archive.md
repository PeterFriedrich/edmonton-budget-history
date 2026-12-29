# TODO — archive of CLOSED items

Closed work moved out of `TODO.md` so the file that is read at the start of **every** session carries only live work. **Nothing here is a to-do.**

`TODO.md`'s `## Done` section keeps a one-line entry for each of these, so the *never redo a closed item without asking* rule still works by grepping there; this file holds the reasoning behind each one.

Items are verbatim as they were closed, newest-moved first in the order they appeared in `TODO.md`. Line numbers and "next up" markers inside them are historical — do not act on them.

---

- [x] **T-2. Ingest actuals.** Read the annual reports and year-end operating reports as civic-docs-index delivers them (requested 2026-12-15). Done when each year has total and per-category actual spending, or a recorded reason why it doesn't. **Step 1 done:** spending by function from the annual reports (`data/extracted/annual_report_expenses.csv`). **Step 2 open:** budget vs actual by department and branch, 2016–2025, from the year-end attachments (plan approved 2026-12-23, `session-summary/2026-12-23-s2.md` §6). CLOSED 2026-12-29: actuals by function for 2005–2025 (`data/extracted/annual_report_expenses.csv`; broad groups only for 2005–2007 and 2010–2011) and budget against actual by branch for 2016–2025 (`data/extracted/year_end_operating.csv`).

- [x] **T-1. Pull the approved operating budget.** Download `da9s-v9j8` and `m84q-ghmu` with row counts checked against the server, and record vintage in `data/DATA.md`. Done when every year's rows reconcile to the live count. **Closed 2026-12-23:** `src/download_budget.py` checks rows and dollars for all ten years against the server; findings are in `data/DATA.md`.
