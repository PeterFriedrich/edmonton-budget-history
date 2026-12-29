# DATA_ISSUES — defects in data we do not control, and what we've told the publisher

**What belongs here:** a defect in a source we consume — plus the evidence, what
it breaks on our side, and **whether anyone has been told**. One row per defect,
newest first.

**What does NOT belong here:**

| this file | where it goes instead |
|---|---|
| how a source is shaped, its columns, its quirks | `data/DATA.md` |
| our own build work and backlog | `TODO.md` |
| a locked decision + its reasoning | `docs/DECISIONS.md` |
| an audit we ran over our own pipeline | `docs/AUDIT_LEDGER.md` |

⚠️ **The point of the file is the last column.** Findings that never leave the
repo are the standing failure mode: a measured upstream defect can be archived
unsent as a sub-item of a closed parent and go invisible. Status must be one of
**NOT SENT · SENT (date) · ACKNOWLEDGED (date) · FIXED (date) · WONTFIX**, and
"the artifact exists" is **not** sent.

---

| Date found | Source / dataset | Defect | Evidence | What it breaks here | Status |
|------------|------------------|--------|----------|---------------------|--------|
| 2026-12-29 | Year-end operating reports (eSCRIBE 4191, 178634, 252517, 291514) | Misprinted cells. 2019 Police actual net position prints $(355,458)K, should be $(357,624)K; 2025 prints $(510,653)K, should be $(501,063)K; 2022 Development Services budget net position prints $(75,739)K, should be $(5,240)K; the 2024 Police reserve transfer has the wrong sign. | PDF pages 54, 61, 41 and 65: the rows above each cell and the report's own totals give the other figure | Corrected in `src/extract_year_end.py` (`TEXT_FIXES`). | NOT SENT |
| 2026-12-29 | 2022 year-end operating report (178634) | Fire Rescue's $1,000K COVID-19 adjustment is counted in Community Services' printed total, though Fire Rescue is listed under the Office of the City Manager. Each department's original budget is off by $1,000K; the adjusted budgets are right. | PDF pages 38 and 42 | Department and branch figures for the 2022 original budget differ by $1,000K (`KNOWN_GAPS`). | NOT SENT |
| 2026-12-29 | 2024 year-end operating report (252517) | The tax-supported budget shows a surplus of $16,122K instead of zero. Enterprise Commons' expense budget is $3,302K, against $19,412K in `da9s-v9j8`. | PDF pages 60 and 65 | The 2024 expense budget is probably $16.1M too low. Kept as printed. | NOT SENT |
| 2026-12-23 | 2023 Financial Annual Report | Page 28 says adopting PS 3280 "increased expenses by $18.5 million" for 2022. The report's own Note 1t and statements show a decrease: $3,444,526K to $3,425,981K. | PDF page 28 against pages 75 and 93 | Nothing; we use the statement. A reader checking the reason for the 2022 restatement gets the wrong direction. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | 2019 has no `Community Revitalization Levies` expense rows, though the revenue dataset has $34,105,184 for that department in 2019. In 2018 and 2020 its expenses equal its revenues to the dollar, so about $34M is probably missing. | Group by department, fund `Enterprise/CRL`, 2018–2020, in both datasets | The 2019 Enterprise/CRL and all-funds expense totals look understated. Tax Supported is not affected. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | 2025 books the whole Neighbourhood Renewal branch ($174,386,000) to `Alley Renewal`; 2023, 2024 and 2026 split the same total three ways. First found by `edmonton-tax-viz` (2026-09-08). | Rows with branch `Neighbourhood Renewal`, 2023–2026 | A program or category series shows neighbourhood renewal vanishing in 2025. The branch total is right. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | Two 2022 rows in Corporate Expenditures and Revenues have no branch, program or category (−$1,250,000 and −$5,322,944). | Rows with a blank `branch` | $6.6M of negative expense can't be assigned to a category. | NOT SENT |
