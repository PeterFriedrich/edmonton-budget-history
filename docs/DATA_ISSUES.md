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
| 2026-12-23 | 2023 Financial Annual Report | Page 28 says adopting PS 3280 "increased expenses by $18.5 million" for 2022. The report's own Note 1t and statements show a decrease: $3,444,526K to $3,425,981K. | PDF page 28 against pages 75 and 93 | Nothing; we use the statement. A reader checking the reason for the 2022 restatement gets the wrong direction. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | 2019 has no `Community Revitalization Levies` expense rows, though the revenue dataset has $34,105,184 for that department in 2019. In 2018 and 2020 its expenses equal its revenues to the dollar, so about $34M is probably missing. | Group by department, fund `Enterprise/CRL`, 2018–2020, in both datasets | The 2019 Enterprise/CRL and all-funds expense totals look understated. Tax Supported is not affected. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | 2025 books the whole Neighbourhood Renewal branch ($174,386,000) to `Alley Renewal`; 2023, 2024 and 2026 split the same total three ways. First found by `edmonton-tax-viz` (2026-09-08). | Rows with branch `Neighbourhood Renewal`, 2023–2026 | A program or category series shows neighbourhood renewal vanishing in 2025. The branch total is right. | NOT SENT |
| 2026-12-23 | `da9s-v9j8` | Two 2022 rows in Corporate Expenditures and Revenues have no branch, program or category (−$1,250,000 and −$5,322,944). | Rows with a blank `branch` | $6.6M of negative expense can't be assigned to a category. | NOT SENT |
