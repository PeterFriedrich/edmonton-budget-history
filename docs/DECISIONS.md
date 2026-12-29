# Decisions Index

Append-only. **One ROW per locked decision** — when, what, why (including what
was rejected), and a pointer to where the argument lives in full. When a decision
locks, add a row; when one is superseded, strike it (`~~...~~`) or mark it
`SUPERSEDED <date>` in place and add the successor — don't delete history.

**What a row owes you:**

1. ⚠️ **EVERY ROW CARRIES A POINTER TO A DOC** — not only to code. Code moves;
   the argument has to live somewhere prose can hold it.
   `scripts/check_doc_citations.py` checks that every pointer resolves.
2. **The row is a self-contained summary** and may paraphrase the argument.
3. **The pointer is the authority.** When a row and its target disagree, the
   target wins and the row gets fixed.
4. **A row names the test that protects it**, or carries `[unverifiable]`.
   `scripts/check_decisions_log.py` enforces this on the merge gate (and that a
   superseded row is marked where it stands).

| When | Decision | Full reasoning |
|------|----------|----------------|
| 2026-12-15 | Scope: as many years as sources allow, each with an uncertainty note. First output is the big picture plus how each spending category changed over time. Sources are the open-data approved budget, audited annual reports and year-end operating reports; supplemental adjustments come later. [unverifiable] | `data/DATA.md` (Sources) |
| 2026-12-15 | Publish one versioned tidy table (budget by year and category, fixed schema, recorded vintage) for edmonton-tax-viz. Consumers pin a tag or commit with a checksum and never read master. Owner decision with `server`; this is the first cross-project output. A schema test will follow with T-6. [unverifiable] | `TODO.md` (T-6) |
| 2026-12-23 | Spending by function keeps every report's version of a year, and `latest` marks the newest report's whole column. Rejected: taking the newest value row by row, which mixes reports and breaks the totals. Tests: `tests/test_extract_annual_actuals.py::test_latest_is_the_newest_report_for_the_whole_column`, `tests/test_extract_annual_actuals.py::test_every_column_adds_up`. | `data/DATA.md` (Extracted table) |
| 2026-12-29 | The year-end table keeps the reports' printed figures, and corrects a cell only when the rows around it prove a misprint. The original, COVID-19 adjustment and adjusted budgets stay in separate columns, and figures worked out from totals are marked `derived`. Tests: `tests/test_extract_year_end.py::test_net_position_adds_up_at_every_level`, `tests/test_extract_year_end.py::test_derived_figures_are_only_the_quarters_levy`. | `data/DATA.md` (year-end table) |
