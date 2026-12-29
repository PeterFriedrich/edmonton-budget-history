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

Source plan (2026-12-15). The approved operating budget is downloaded; spending by function is extracted from the annual reports, and budget against actual by department from the year-end reports.

### Approved operating budget (open data)
- **Publisher / URL:** City of Edmonton, data.edmonton.ca
- **Dataset id:** `da9s-v9j8` (expenses), `m84q-ghmu` (revenues)
- **Download:** `python src/download_budget.py` writes `data/raw/operating_budget_{expenses,revenues}.csv` and `operating_budget_manifest.json` (row count, dollar total and vintage per dataset). It refuses to write unless every budget year matches the server's rows and dollars. `data/raw/` is not committed.
- **Vintage held:** retrieved 2026-12-23 (UTC); publisher rows updated 2026-12-08; the description says "Budget is as of Nov 30, 2026".
- **Coverage:** budget years 2017–2026. Expenses 7,292 rows (702–755 a year), revenues 1,416 rows (134–158 a year).
- **Columns:** budget_year, fund_type, department, branch, program, category, account_type, budget (whole dollars)
- **Quirks:**
  - **The current year moves after approval.** `edmonton-tax-viz` recorded the FY2026 tax-supported expense total as $4,044,711,032 on 2026-09-05 and $4,045,178,891 on 2026-09-15; this pull has $4,047,091,409. FY2025 was $3,855,881,010 in all of them. So the current year includes in-year adjustments. **Earlier years look like the last adjusted budget:** for 2020–2022 the open data equals the year-end reports' COVID-19 adjusted column, not the original one. The other years' reports print one budget column, so they can't show the difference.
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

#### Extracted table: `data/extracted/annual_report_expenses.csv`
- **Build:** `python src/extract_annual_actuals.py` (needs the private text). It writes nothing unless every column adds up to its printed subtotals and total, and the two tables in each report agree. The CSV is committed; the report text is not.
- **Vintage:** the 2009 and 2013–2025 reports, extracted 2026-12-23 from `civic-docs-index-data` at commit 53de0a1.
- **Coverage:** actual spending by function for 2008–2009 and 2012–2025; broad groups only for 2005–2007 and 2010–2011. The statement's consolidated budget is included for 2009 and 2013–2025. It is not the same basis as the approved tax-supported budget above: from 2020 on, a note in each report reconciles the two, adding in-year adjustments, carry-forwards, amortization and transfers (PDF pages 52, 103, 97, 125, 114 and 114–115 for 2020–2025; not extracted).
- **Columns:** `fiscal_year`, `measure` (`budget`, `actual`), `table` (`statement` is audited except its budget column; `five_year_review` is marked unaudited), `level` (`function`, `group`, `total`), `group`, `function`, `amount_thousands`, `report_year`, `page` (PDF page), `latest`, `includes_amortization`.
- **How to use it:** pick one `table` and `latest = true`. In `statement`, sum the `function` rows; `group` and `total` are printed subtotals, so adding levels together double-counts. A function with a blank `group` is printed outside the four service groups. A blank cell in a report has no row here.
- **Restatements:** a year appears once per report that prints it. `latest` marks the newest report's whole column, never single rows, so totals stay whole.
- **Breaks in the series:**
  - **2005–2007 leave out amortization** ($277.3M in 2008) and are marked `includes_amortization = false`. Don't join them to later years.
  - **The 2009 budget holds only $57.0M of amortization**, against $294.2M in the 2009 actual, so it is marked `false` too. Comparing the two shows an overspend that is mostly this difference.
  - **Services that left the City's books:** the Gold Bar wastewater plant (Drainage Services) went to EPCOR on 2009-03-31, ambulance to Alberta Health Services on 2009-04-01, and the rest of the Drainage Utility to EPCOR on 2017-09-01. So 2009 and 2017 are part years for those lines, and 2018 on has no drainage. "Emergency response" (2008–2009) includes ambulance; "Fire rescue" (2012 on) doesn't, so T-3 must not treat it as a rename.
  - **Tax appeals and allowances left expenses in the 2016 report**, which nets them from tax revenue instead (its Note 17 shows the 2015 amount, $12.7M). The five-year review takes them out back to 2012; 2005–2011 were not restated for it. So the newest function detail for 2012, 2013 and 2014 is higher than the newest total by exactly that line: $8.1M, $10.9M and $7.6M.
  - **2009 was raised by $3.3M** in the 2013 report's review (community services −$2.4M, corporate and other +$5.7M). The reason is unknown, and the newer figure has no function detail.
  - **2022 was restated for asset retirement obligations (PS 3280)**: total −$18.5M (Note 1t of the 2023 report). The largest change by function is Community and family, −$20.9M. 2021 and earlier were not restated.
  - **2015 was also reshuffled in the 2016 report**: public housing +$7.2M, parks and recreation +$3.6M, planning +$0.9M, fire rescue −$1.6M. "Pension adjustments and other" was replaced by the Ed Tel Endowment Fund. In the 2015 report, $6.6M of 2014 spending had moved from public housing to planning.
  - **Fleet services left the utility group in 2015.** The review shows it separately from 2011. **Waste management** was outside the utility group until 2008.
- **Labels** have extraction damage repaired and capitals evened out; different wordings are kept apart ("Drainage Services" and "Drainage Utility"). Joining them is T-3.

### Budget vs actual by department: year-end operating reports (eSCRIBE)
- One per year, 2016–2025. **The tables are in the attachments, not the cover reports:** 18788 (2016), 13992 (2017), 8992 (2018), 4191 (2019), 84632 (2020), 136571 (2021), 178634 (2022), 215334 (2023), 252517 (2024), 291514 (2025). The owner downloads them by hand and civic-docs-index ingests them (`text/<id>.txt`); eSCRIBE returns 403 to this box.
- **Held (2026-12-23):** all ten attachments, and cover reports 18785, 13991, 8991, 4190, 84631.
- **Quirks:** results are preliminary and unaudited, and not on the annual report's public sector accounting basis. Expenses are net of internal recoveries (stated in 18788). Many row labels are extracted away from their figures in every report but 2017 and 2018.

#### Extracted table: `data/extracted/year_end_operating.csv`
- **Build:** `python src/extract_year_end.py` (needs the private text). It writes nothing unless every row matches its printed variance and every branch, department and total adds up, apart from the 2022 exception below. The CSV is committed; the report text is not.
- **Vintage:** the ten attachments above, extracted 2026-12-29 from `civic-docs-index-data` at commit d099b90. Coverage: tax-supported operations, 2016–2025, in $000s.
- **Columns:** `fiscal_year`, `level` (`branch`, `department`, `total`), `department`, `branch`, `line`, `budget`, `covid19_adjustment` and `adjusted_budget` (2020–2022 only, blank in other years), `actual`, `basis` (`printed`, `derived`), `document_id`, `page` (PDF page).
- **How to use it:** pick one `level`; each covers the whole budget. Offices without branches (Police, Boards and Authorities) appear at both levels. For 2020–2022 compare `actual` with `adjusted_budget`.
- **Lines:** `net_position` = `revenue` + `recoveries` − `expense` − `net_transfer_to_reserve`, at every level. Only `net_position` adds up directly from branch to department. **Exception:** in 2022, Community Services and the Office of the City Manager each differ from their branches by $1,000K in `budget` and `covid19_adjustment`, in opposite directions, because of a report error (`docs/DATA_ISSUES.md`); `adjusted_budget` and `actual` add up. Printed totals take `recoveries` (Fleet and Facility Services, 2016–2017) off expense and count reserve transfers as expense or revenue, depending on the year.
- **Labels** printed apart from their figures were placed by their position in the PDF, except 2022, where positions couldn't be read. Branch budgets then matched the open data for 2017–2025. Labels are as printed; joining them across years is T-3.
- **Derived rows:** the Quarters levy has no printed revenue or expense in 2016, 2018 and 2019, so they are what's left of the total, and must agree with its printed net position. The 2018 and 2019 budgets match the open data; the 2018 actual is less certain (`docs/ASSUMPTIONS.md` A-1).
- **Breaks in the series:**
  - **Boards and Authorities** has $88.2M and $86.4M of budgeted revenue in 2023 and 2025, but $9.8M in 2024 and $3.3M–$16.4M before. Expense moves with it, so compare the net position. The reason wasn't looked up.
  - **2024 has a budgeted surplus of $16.1M**, though the budget should balance. The open data has $16.1M more expense in Enterprise Commons ($19.4M against $3.3M), which accounts for it.
  - **Fire Rescue Services** is in Citizen Services to 2021, the Office of the City Manager in 2022–2024 and Community Services in 2025.
- **Budget against the open data, 2017–2025.** Compared by branch, with renamed branches joined by hand and boards added together, 726 of 795 expense and revenue figures agree within $3K. These don't (open data minus report, in $M, expense / revenue where they differ; the reasons are unknown unless given):

  | Branch | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
  |---|---|---|---|---|---|---|---|---|---|
  | Boards and Authorities | 34.9 | 39.9 | 50.5 | 53.4 | 54.7 | 55.7 | 8.1 | 88.7 | 8.8 |
  | Capital Project Financing | 2.9 | 2.9 | 4.4 | 4.7 | 3.6 | 5.1 / 3.9 | 0 | 10.7 | 10.7 |
  | Police Services | −0.9 | −0.9 | −1.3 | −1.3 | 0 | −1.3 | 0 | −1.1 | −1.1 |
  | Development Services | 0.2 | 0 | 0 | 0 | 0.3 | 0 | 1.0 | 2.4 | 11.2 |
  | Corporate Expenses | 0 | 0 | 0 | 0 | 0 | 5.3 / 0 | 0 | 0 | 0 |
  | No branch given | 0 | 0 | 0 | 0 | 0 | −6.6 / 0 | 0 | 0 | 0 |
  | Enterprise Commons | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 16.1 / 0 | 0 |

  Nearly all of them are the same on both sides, so the net position hardly moves. Development Services leaves out transfers from reserve, which the open data counts as revenue ($1.6M in 2017, $15.0M in 2020). Six expense figures that differ by $3K–$8K are left out of the table.
- Later batches: Capital Financial Updates (Dec 31 2019–2025) and Spring/Fall Supplemental Operating/Capital Budget Adjustments.
