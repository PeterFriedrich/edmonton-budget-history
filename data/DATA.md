# Data Sources

Reference for raw input files. Update this file when you discover column name
quirks, encoding issues, or anything unexpected. Do not rely on memory — write it
down here. A defect in the *publisher's* data goes in `docs/DATA_ISSUES.md`,
with a status saying whether they have been told.

**Download completeness:** an API that pages or caps (`$limit` on Socrata, for
instance) truncates *silently* — it returns exactly that many rows with no
error. Every downloader verifies its row count against the live server count
and fails hard on a mismatch.

**Vintage:** record, per source, the dataset id, the retrieval timestamp and
the publisher's own last-updated stamp. A guard must measure the DATA (row
counts, max date in the file), never a metadata string that can go stale
while the guard stays green.

## Sources

Source plan (2026-12-15). The approved operating budget is downloaded; the rest is read from documents.

### Approved operating budget (open data)
- **Publisher / URL:** City of Edmonton, data.edmonton.ca
- **Dataset id:** `da9s-v9j8` (expenses), `m84q-ghmu` (revenues)
- **Download:** `python src/download_budget.py` writes `data/raw/operating_budget_{expenses,revenues}.csv` and `operating_budget_manifest.json` (row count, dollar total and vintage per dataset). It refuses to write unless every budget year matches the server's rows and dollars. `data/raw/` is not committed.
- **Vintage held:** retrieved 2026-12-23 (UTC); publisher rows updated 2026-12-08; the description says "Budget is as of Nov 30, 2026".
- **Coverage:** budget years 2017–2026. Expenses 7,292 rows (702–755 a year), revenues 1,416 rows (134–158 a year).
- **Columns:** budget_year, fund_type, department, branch, program, category, account_type, budget (whole dollars)
- **Quirks:**
  - **The current year moves after approval.** `edmonton-tax-viz` recorded the FY2026 tax-supported expense total as $4,044,711,032 on 2026-09-05 and $4,045,178,891 on 2026-09-15; this pull has $4,047,091,409. FY2025 was $3,855,881,010 in all of them. So the current year includes in-year adjustments. Whether earlier years are the budget as first adopted or as last adjusted is **unknown**; the year-end reports should settle it.
  - **Names are not restated across years.** Each year keeps the structure of its own time. Only 7 of 20 departments, 19 of 124 branches and 7 of 590 programs appear in all ten years (after treating "&" and "and" as equal). The largest breaks are 2017→2018 (21 of 151 programs carry over) and 2025→2026 (61 of 155; 37 of 55 branches). A series grouped by raw name shows renames as cuts.
  - **"&" became "and" in 2022** in department names and many others, so exact matching breaks there even where nothing changed.
  - **`category` is the type of expense** (Personnel, External Services), not a service. For corporate branches it repeats the program name.
  - **Amounts are net of internal recoveries**, which are negative rows (81–99 negative expense rows a year). Sums don't double-count, but a branch total isn't its gross spending.
  - **Tax-supported expenses and revenues balance** to within $24,000 every year. Utilities and Enterprise/CRL don't have to.
  - **Repeated keys are real rows**, nearly all Police: 339 expense rows and 67 revenue rows share every label with another row. Sum them; never de-duplicate.
  - **All-funds totals aren't comparable from 2017 to 2018**: 2017 includes $250M of Drainage Utility expenses, and 2018 onward has none. Use the Tax Supported fund for a long series.
  - Publisher defects are in `docs/DATA_ISSUES.md`.
  - The old `/api/views/<id>/rows.csv` export is retired; use `/resource/<id>.csv`.
- Capital budget open data covers only 2015 (`pdmi-3qjb`, `r993-376i`; unverified).

### Actual spending: audited annual reports
- Consolidated financial statements give expenses by function; each report's multi-year review reaches years before 2017.
- Text comes from `civic-docs-index` (private repo `civic-docs-index-data` at commit dbfc36f, `text/edmonton-annual-report-<year>.txt`; on this box `~/civic-docs-index/data/raw/private/text/`).
- **Held (2026-12-15):** 2007, 2009, 2013–2025. **Not found:** 2008, 2010–2012 (not in the Wayback index of edmonton.ca's public files; no further search yet). Prior-year comparatives and multi-year reviews in neighbouring reports may fill some of these gaps.
- **Quirks:** 2007 has a "Consolidated Statement of Financial Activities", not a "Statement of Operations" (the older reporting format), so check comparability before joining it to later years. 2013's file is named "2014-COE-Annual-Report-2013…", but its cover says 2013. From 2019 the report is titled "Financial Annual Report". The City Auditor's separate "Annual Report" (2015–2019) is a different document and was not ingested.

### Budget vs actual by department: year-end operating reports (eSCRIBE)
- One per year, 2016–2025. **The tables are in the attachments, not the cover reports:** 18788 (2016), 13992 (2017), 8992 (2018), 4191 (2019), 84632 (2020), 136571 (2021), 178634 (2022), 215334 (2023), 252517 (2024), 291514 (2025). The owner downloads them by hand and civic-docs-index ingests them (`text/<id>.txt`); eSCRIBE returns 403 to this box.
- **Held (2026-12-23):** 18788 and 13992, both with budget and actual by department and branch in $000s; cover reports 18785, 13991, 8991, 4190, 84631.
- **2017 matches the open data where the scope is the same.** Citizen Services and City Operations have the same revenue and expense budgets in 13992 and `da9s-v9j8`/`m84q-ghmu`, to the nearest $1,000. Citywide, the open data's tax-supported revenue budget is $37.1M higher ($2,666.7M against $2,629.6M). The gap is $34.0M in Boards & Commissions, $2.85M in Capital Project Financing and $0.2M in Urban Form; the reason is not yet known. The report calls its column the "approved budget" and doesn't say whether it includes in-year adjustments.
- **Quirks:** results are preliminary and unaudited, and not on the annual report's public sector accounting basis. Expenses are net of internal recoveries (stated in 18788). In 18788 some row labels are extracted away from their figures (reported by civic-docs-index for page 2), so check department sums against the printed totals.
- Later batches: Capital Financial Updates (Dec 31 2019–2025) and Spring/Fall Supplemental Operating/Capital Budget Adjustments.
