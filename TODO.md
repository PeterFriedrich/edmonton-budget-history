# TODO

The source of truth for what's left. Read first every session; update in place.

**Format contract** (`tools/todo_archive.py` depends on it): top-level items are
`- [ ]` / `- [x]` lines directly under `## Open work`; `###` sub-headings may
group them; closed items are moved to `docs/TODO_archive.md` by the tool, which
leaves a one-line stub under `## Done`. An open item can be stale — reproduce the
symptom and re-measure the stated cause before acting on it.

**Item IDs** (`tools/todo_ids.py`, checked by `tests/test_todo_ids.py`): each
item line starts `- [ ] **T-12. Title.**`. An ID is never reused or renumbered,
and the `## Done` stub keeps it. `python tools/todo_ids.py --next` gives the next
free one; `--assign` numbers items that have none (the check is off until a repo's
first ID). Sub-steps are cited as
"T-12 step 3". `Owner runs:` lines take no ID.

**By-hand actions** only the owner can do (a command a session's permissions
block, a settings change) go under `### Waiting on the owner`, the last group in
`## Open work`, one line each, so they can be collated across repos with
`grep -n '^- \[ \] \*\*Owner runs:'` (anchored, so this example doesn't match):
``- [ ] **Owner runs:** `<command or action>` — why · confirm: `<check>` · urgency · since YYYY-MM-DD``
The SessionStart hook lists the open ones; run each `confirm:` check and tick
the lines that pass.

## Open work

- [ ] **T-2. Ingest actuals.** Read the annual reports and year-end operating reports as civic-docs-index delivers them (requested 2026-12-15). Done when each year has total and per-category actual spending, or a recorded reason why it doesn't. **Step 1 done:** spending by function from the annual reports (`data/extracted/annual_report_expenses.csv`). **Step 2 open:** budget vs actual by department and branch, 2016–2025, from the year-end attachments (plan approved 2026-12-23, `session-summary/2026-12-23-s2.md` §6).
- [ ] **T-3. Category crosswalk across years.** Department, branch and program names change over time and the open data doesn't restate them (`data/DATA.md`); the largest breaks are 2017→2018 and 2025→2026. Map them to stable categories and record each unmapped or ambiguous line, with no silent drops.
- [ ] **T-4. Per-year uncertainty note.** For each year, record which sources exist, whether budget and actual reconcile, and what is missing or estimated.
- [ ] **T-6. Published output table for edmonton-tax-viz.** Publish one tidy table (roughly budget by year and category) with a fixed schema and a recorded data vintage. Consumers read it at a tag or commit with a checksum, never from master, so a change here can't turn tax-viz's CI red. Why: tax-viz already references all four Socrata IDs this project uses, so it can reuse the derived table instead of deriving it again. Fix the shape once T-1 to T-3 show what the data supports, then follow the template's publish-and-pin convention when it lands. Done when a tagged release carries the table, its schema doc, a checksum and a schema test.
- [ ] **T-5. Second document batch.** Capital Financial Updates and Spring/Fall supplemental adjustments, after T-2 shows what the first batch lacks. The annual reports already give each year's total supplemental adjustment and carry-forward for 2020–2025 (pages in `data/DATA.md`), so start there.

### Waiting on the owner

## Done

Closed items moved out of `## Open work` live in **`docs/TODO_archive.md`** — one line each below, reasoning there.

- [x] **T-1. Pull the approved operating budget.** — CLOSED 2026-12-23 · `docs/TODO_archive.md`
