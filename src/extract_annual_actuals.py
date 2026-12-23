"""Extract spending by function from the City's annual reports.

Reads two tables per report, the consolidated statement of operations (budget,
report year, prior year) and the five-year review by function, and writes
data/extracted/annual_report_expenses.csv. Nothing is written unless every
column adds up to its printed subtotals and total and the two tables agree.

    python src/extract_annual_actuals.py [--text-dir DIR] [--out FILE]
"""

import argparse
import csv
import itertools
import logging
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_DIR = Path.home() / "civic-docs-index" / "data" / "raw" / "private" / "text"
OUT = ROOT / "data" / "extracted" / "annual_report_expenses.csv"

# {report year: (statement page, five-year review page)}, as PDF page numbers.
# The 2007 report is left out: its spending by function includes capital.
PAGES = {
    2009: (39, 72), 2013: (47, 86), 2014: (47, 84), 2015: (57, 96), 2016: (59, 100),
    2017: (59, 102), 2018: (65, 108), 2019: (61, 106), 2020: (33, 63), 2021: (64, 128),
    2022: (58, 123), 2023: (75, 157), 2024: (64, 147), 2025: (64, 149),
}
# Reports before the 2008 restatement left amortization out of expenses.
FIRST_YEAR_WITH_AMORTIZATION = 2008
# The 2009 budget came before that change and holds only $57.0M of it (2009 report, PDF p. 27).
BUDGETS_WITHOUT_FULL_AMORTIZATION = {2009}

COLUMNS = ["fiscal_year", "measure", "table", "level", "group", "function",
           "amount_thousands", "report_year", "page", "latest", "includes_amortization"]


def key(label: str) -> str:
    """Letters only, so a label broken by extraction ("P olice") still matches."""
    return re.sub(r"[^a-z]", "", label.lower())


GROUPS = {key(g): g for g in [
    "Transportation services", "Protective services", "Community services",
    "Utility and enterprise services"]}
# Different wordings stay different labels; joining them across years is T-3.
FUNCTIONS = {key(f): f for f in [
    "Bus and light rail transit", "Roadway and parking",
    "Police", "Fire rescue", "Emergency response", "Bylaw enforcement",
    "Parks and recreation", "Planning", "Planning and corporate properties",
    "Community and family", "Edmonton Public Library Board", "Public library",
    "Convention and tourism", "Public housing",
    "Waste management", "Waste Management Utility", "Waste Services Utility",
    "Drainage Services", "Drainage Utility", "Land", "Land Enterprise",
    "Blatchford Renewable Energy Utility", "Renewable energy systems utility",
    "Fleet services", "Corporate administration", "General municipal",
    "Tax appeals and allowances", "Pension adjustments and other",
    "Ed Tel Endowment Fund"]}
REST = "Corporate administration, general municipal and other"
REVIEW_LABELS = {**GROUPS, key(REST): REST,
                 **{key(f): f for f in ["Fleet services", "Waste management"]}}

NUMBER = re.compile(r"(?<![\d,])\d{1,3}(?:,\d{3})*(?![\d,])")

log = logging.getLogger(__name__)


class ExtractionError(Exception):
    pass


def split_pages(text: str) -> dict:
    parts = re.split(r"^=== page (\d+) ===$", text, flags=re.M)
    return {int(n): body for n, body in zip(parts[1::2], parts[2::2])}


def clean_lines(page: str) -> list:
    """Drop note references and split a heading stuck to the end of a number row."""
    page = re.sub(r"\((?:Note|Schedule)\s*\w+\)|\$", " ", page)
    page = re.sub(r"(\d,\d{3})[^\S\n]*(?=[A-Za-z])", r"\1\n", page)
    return [line for line in (" ".join(raw.split()) for raw in page.splitlines()) if line]


def read_row(line: str) -> tuple:
    """(label, [amounts]); any other digits or symbols on the line are an error."""
    values = [int(n.replace(",", "")) for n in NUMBER.findall(line)]
    label = NUMBER.sub(" ", line).strip()
    if values and re.search(r"[\d()]", label):
        raise ExtractionError(f"unread characters in row: {line!r}")
    return label, values


def place(rows: list, target: list, where: str) -> list:
    """Assign each row's amounts to columns so that every column sums to target.

    A blank cell leaves no trace in the text, so a short row is tried in every
    position. Exactly one arrangement must add up.
    """
    width = len(target)
    options = []
    for label, values in rows:
        if not 1 <= len(values) <= width:
            raise ExtractionError(f"{where}: {label!r} has {len(values)} amounts for {width} columns")
        options.append([dict(zip(cols, values))
                        for cols in itertools.combinations(range(width), len(values))])
    fits = [combo for combo in itertools.product(*options)
            if all(sum(cells.get(c, 0) for cells in combo) == target[c] for c in range(width))]
    if len(fits) != 1:
        raise ExtractionError(f"{where}: {len(fits)} arrangements add up to {target}, need exactly 1")
    return [(label, cells) for (label, _), cells in zip(rows, fits[0])]


def full_row(values: list, width: int, where: str) -> list:
    if len(values) != width:
        raise ExtractionError(f"{where}: total row has {len(values)} amounts, need {width}")
    return values


def parse_statement(page: str, year: int) -> list:
    """[(level, group, function, {column: amount})]; columns are budget, year, year - 1."""
    lines = clean_lines(page)
    starts = [i for i, line in enumerate(lines) if line == "Expenses"]
    if len(starts) != 1:
        raise ExtractionError(f"{year} statement: {len(starts)} 'Expenses' headings")
    header = " ".join(lines[:starts[0]]).replace("(Unaudited)", " ")
    if not re.search(rf"Budg ?et\s+{year}\s+{year - 1}\b", header):
        raise ExtractionError(f"{year} statement: columns are not Budget, {year}, {year - 1}")

    out, group, pending, alone, subtotals = [], None, [], [], []
    for line in lines[starts[0] + 1:]:
        label, values = read_row(line)
        where = f"{year} statement, {group or 'total'}"
        if not values:
            if group or key(label) not in GROUPS:
                raise ExtractionError(f"{where}: unexpected line {line!r}")
            group = GROUPS[key(label)]
        elif label:
            if key(label) not in FUNCTIONS:
                raise ExtractionError(f"{where}: unknown label {label!r}")
            (pending if group else alone).append((FUNCTIONS[key(label)], values))
        elif group:
            subtotal = full_row(values, 3, where)
            out += [("function", group, f, cells) for f, cells in place(pending, subtotal, where)]
            out.append(("group", group, "", dict(enumerate(subtotal))))
            subtotals.append(subtotal)
            group, pending = None, []
        else:
            total = full_row(values, 3, where)
            rest = [t - sum(s[c] for s in subtotals) for c, t in enumerate(total)]
            out += [("function", "", f, cells) for f, cells in place(alone, rest, where)]
            out.append(("total", "", "", dict(enumerate(total))))
            return out
    raise ExtractionError(f"{year} statement: no total row")


def parse_review(page: str, year: int) -> list:
    """The same shape as parse_statement; columns are year, year - 1, ... year - 4."""
    where = f"{year} five-year review"
    lines = clean_lines(page)
    title = "Operating Expenses by Function"
    starts = [i for i, line in enumerate(lines) if line.startswith(title)]
    if len(starts) != 1:
        raise ExtractionError(f"{where}: {len(starts)} tables found")
    lines = [lines[starts[0]][len(title):], *lines[starts[0] + 1:]]

    years, rows, prefix = [], [], ""
    for line in lines:
        if len(years) < 5:
            years += [int(y) for y in re.findall(r"\b\d{4}\b", line)]
            if re.sub(r"\b\d{4}\b|\(?Restated\)?|\s", "", line):
                raise ExtractionError(f"{where}: unexpected header {line!r}")
            continue
        if key(line) == "restated":
            continue
        label, values = read_row(line)
        label = f"{prefix} {label}".strip()
        if not values:
            prefix = label
        elif label:
            if key(label) not in REVIEW_LABELS:
                raise ExtractionError(f"{where}: unknown label {label!r}")
            rows.append((REVIEW_LABELS[key(label)], values))
            prefix = ""
        else:
            if years != list(range(year, year - 5, -1)):
                raise ExtractionError(f"{where}: columns are {years}")
            total = full_row(values, 5, where)
            return [("group", g, "", cells) for g, cells in place(rows, total, where)] + [
                ("total", "", "", dict(enumerate(total)))]
    raise ExtractionError(f"{where}: no total row")


def check_agreement(statement: list, review: list, year: int) -> None:
    """Both tables must give the same groups for the two years they share."""
    for review_col, statement_col in ((0, 1), (1, 2)):
        want = {group or "total": cells[review_col]
                for _, group, _, cells in review if review_col in cells}
        got = dict.fromkeys(want, 0)
        for level, group, function, cells in statement:
            amount = cells.get(statement_col, 0)
            if level == "total":
                got["total"] = amount
            elif level == "function":
                # The review gives some functions a row of their own (fleet, waste).
                row = function if function in want else group or REST
                got[row] = got.get(row, 0) + amount
        if got != want:
            raise ExtractionError(
                f"{year} report, FY{year - review_col}: statement {got}, five-year review {want}")


def extract(text_dir: Path, pages: dict = PAGES) -> list:
    records = []
    for year, page_numbers in pages.items():
        text = split_pages((text_dir / f"edmonton-annual-report-{year}.txt").read_text(encoding="utf-8"))
        statement = parse_statement(text[page_numbers[0]], year)
        review = parse_review(text[page_numbers[1]], year)
        check_agreement(statement, review, year)
        tables = [
            ("statement", page_numbers[0], statement,
             [(year, "budget"), (year, "actual"), (year - 1, "actual")]),
            ("five_year_review", page_numbers[1], review,
             [(year - n, "actual") for n in range(5)])]
        for table, page, rows, columns in tables:
            for level, group, function, cells in rows:
                for col, amount in cells.items():
                    fiscal_year, measure = columns[col]
                    records.append({
                        "fiscal_year": fiscal_year, "measure": measure, "table": table,
                        "level": level, "group": group, "function": function,
                        "amount_thousands": amount, "report_year": year, "page": page,
                        "includes_amortization": fiscal_year >= FIRST_YEAR_WITH_AMORTIZATION
                        and not (measure == "budget" and fiscal_year in BUDGETS_WITHOUT_FULL_AMORTIZATION)})
        log.info("%d report: both tables add up and agree", year)

    # Whole columns, not single rows: mixing reports would break the totals.
    newest = {}
    for r in records:
        column = (r["table"], r["fiscal_year"], r["measure"])
        newest[column] = max(newest.get(column, 0), r["report_year"])
    for r in records:
        r["latest"] = r["report_year"] == newest[r["table"], r["fiscal_year"], r["measure"]]
    return sorted(records, key=lambda r: (r["fiscal_year"], r["measure"], r["table"], r["report_year"]))


def write(records: list, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: str(v).lower() if isinstance(v, bool) else v for k, v in r.items()}
                         for r in records)
    log.info("wrote %d rows to %s", len(records), out)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--text-dir", type=Path, default=TEXT_DIR)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    write(extract(args.text_dir), args.out)
