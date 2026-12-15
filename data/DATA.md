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

Source plan (2026-12-15). Nothing downloaded yet; fill in vintage fields on first pull.

### Approved operating budget (open data)
- **Publisher / URL:** City of Edmonton, data.edmonton.ca
- **Dataset id:** `da9s-v9j8` (expenses), `m84q-ghmu` (revenues)
- **Coverage:** budget years 2017–2026; expenses have 702–755 rows per year (checked 2026-12-15 via `$group=budget_year`).
- **Columns:** budget_year, fund_type, department, branch, program, category, account_type, budget
- **Quirks:** approved budget only, reportedly a single snapshot (unverified), so no in-year change and no actuals. Department names follow the current structure; check whether the 2020 reorganization was restated across years.
- Capital budget open data covers only 2015 (`pdmi-3qjb`, `r993-376i`; unverified).

### Actual spending: audited annual reports
- Consolidated financial statements give expenses by function; each report's multi-year review reaches years before 2017.
- Text comes from `civic-docs-index` (private repo `civic-docs-index-data` at commit dbfc36f, `text/edmonton-annual-report-<year>.txt`; on this box `~/civic-docs-index/data/raw/private/text/`).
- **Held (2026-12-15):** 2007, 2009, 2013–2025. **Not found:** 2008, 2010–2012 (not in the Wayback index of edmonton.ca's public files; no further search yet). Prior-year comparatives and multi-year reviews in neighbouring reports may fill some of these gaps.
- **Quirks:** 2007 has a "Consolidated Statement of Financial Activities", not a "Statement of Operations" (the older reporting format), so check comparability before joining it to later years. 2013's file is named "2014-COE-Annual-Report-2013…", but its cover says 2013. From 2019 the report is titled "Financial Annual Report". The City Auditor's separate "Annual Report" (2015–2019) is a different document and was not ingested.

### Budget vs actual by department: year-end operating reports (eSCRIBE)
- One per year, 2016–2025: DocumentIds 18785, 13991, 8991, 4190, 84631, 136570 (+136571), 178633, 215333, 252516, 291513. Requested from civic-docs-index 2026-12-15; the owner downloads them by hand (this box gets 403 from eSCRIBE).
- Later batches: Capital Financial Updates (Dec 31 2019–2025) and Spring/Fall Supplemental Operating/Capital Budget Adjustments.
