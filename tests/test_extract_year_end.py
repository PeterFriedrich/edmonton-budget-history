"""Tests for src/extract_year_end.py and the CSV it writes.

The report text is private, so CI uses a made-up report and the committed CSV.
"""

import collections
import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import extract_year_end as ex  # noqa: E402

PAGE = """
Tax-Supported Operations - December 31, 2030 Preliminary Financial Results
(in $000's) Year-End
Budget Results Variance $ %
Citizen Services
Fire Rescue Services Revenue 10 12 2 20.0
Expense 100 1
,090 (990) (990.0)
Net Position (90) (1,078) (988) #####
R
evenue - - - -
Expense 50 40 10 20.0
Net Position (50) (40) 10 20.0
Citizen Services Revenue 10 12 2 20.0
Expense 150 1,130 (980) (653.3)
Net Position (140) (1,118) (978) (698.6)
Sub-Total Revenue 10 12 2 20.0
Department Programs Expense 150 1,130 (980) (653.3)
Net Position (140) (1,118) (978) (698.6)
Corporate Programs
Taxation Revenues Revenue 200 1,300 1,100 550.0
Expense - - - -
Net Position 200 1,300 1,100 550.0
Traffic Safety Revenue 30 40 10 33.3
Net transfer to/(from)
 TSAE Reserve
30 40 (10) (33.3)
Net Position - - - -
Corporate Programs Revenue 230 1,340 1,110 482.6
Expense 30 40 (10) (33.3)
Net Position 200 1,300 1,100 550.0
Total Revenue 240 1,352 1,112 463.3
Tax-Supported Operations Expense 180 1,170 (990) (550.0)
(excluding Police Services) Net Position 60 182 122 203.3
Police Services Revenue 5 5 - -
Expense 65 60 5 7.7
Net Income /(Deficit) (60) (55) 5 8.3
Net transfer to/(from)
 EPS Reserve - 5 (5) -
Net Position (60) (60) - -
Total Revenue 245 1,357 1,112 453.9
Tax-Supported Operations Expense 245 1,235 (990) (404.1)
Net Position - 122 122
Community Standards and
Neighbourhoods
1 of 1
"""
LABELS = ["Community Standards and Neighbourhoods"]


def _extract(tmp_path, page=PAGE, labels=LABELS):
    (tmp_path / "1.txt").write_text(f"=== page 1 ===\n{page}\n", encoding="utf-8")
    return ex.extract(tmp_path, {2030: (1, 1, 1)}, {2030: {1: labels}}, {})


def test_messy_page_is_read(tmp_path):
    got = {(r["level"], r["branch"], r["line"]): (r["budget"], r["actual"]) for r in _extract(tmp_path)}
    assert got["branch", "Fire Rescue Services", "expense"] == (100, 1090)
    assert got["branch", LABELS[0], "expense"] == (50, 40)
    assert got["branch", "Traffic Safety", "net_transfer_to_reserve"] == (30, 40)
    assert got["branch", "Police Services", "net_transfer_to_reserve"] == (0, 5)
    assert got["total", "", "net_position"] == (0, 122)


@pytest.mark.parametrize("old, new, message", [
    ("Expense 50 40 10", "Expense 50 41 10", "0 readings"),                       # wrong amount
    ("Expense 50 40 10", "Expense 51 41 10", "net position"),                     # block doesn't add up
    ("Expense 50 40 10 20.0\nNet Position (50) (40) 10", "Expense 51 41 10 20.0\nNet Position (51) (41) 10",
     "printed total minus its parts"),
    ("Taxation Revenues Revenue 200 1,300 1,100 550.0\nExpense - - - -\nNet Position 200 1,300 1,100 550.0\n",
     "", "printed total minus its parts"),                                       # lost branch
    ("Community Standards and\nNeighbourhoods\n", "", "is not on the page"),
    ("1 of 1", "Mystery Branch", "not accounted for"),
    ("1 of 1", "Mystery Branch 1,234 5,678", "unread figures"),
    ("Corporate Programs\nTaxation", "1,234 5,678\nCorporate Programs\nTaxation", "stray figures"),
    ("- 5 (5) -", "- 6 (6) -", "net position moves by"),
    ("(60) (55) 5 8.3", "(60) (54) 6 8.3", "net income"),
    ("December 31, 2030", "December 31, 2029", "not a December 31, 2030"),
    ("Budget Results", "Budget COVID-19 Results", "columns are not"),
])
def test_bad_page_is_refused(tmp_path, old, new, message):
    assert PAGE.count(old) == 1
    with pytest.raises(ex.ExtractionError, match=message):
        _extract(tmp_path, PAGE.replace(old, new))


def test_label_count_must_match(tmp_path):
    with pytest.raises(ex.ExtractionError, match="1 unlabelled blocks, 0 labels"):
        _extract(tmp_path, labels=[])


@pytest.mark.parametrize("tokens, amounts", [
    ("63 63 37 (26) (41.3)", (63, 0, 63, 37)),       # blank adjustment
    ("- - 2 2 -", (0, 0, 0, 2)),
    ("- - - 174 174", (0, 0, 0, 174)),               # blank percentage
    ("- 3,207 (3,207) -", (0, 0, 0, 3207)),          # two blanks
    ("50 (10) 40 45 5 12.5", (50, -10, 40, 45)),
])
def test_blank_cells_in_covid_tables(tokens, amounts):
    assert ex.read_amounts(tokens.split(), True, 0, "t") == amounts


def test_covid_row_that_does_not_add_up_is_refused():
    with pytest.raises(ex.ExtractionError, match="0 readings"):
        ex.read_amounts("50 (10) 41 45 4 9.8".split(), True, 1, "t")


# --- the committed CSV ---

@pytest.fixture(scope="module")
def rows():
    with ex.OUT.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _columns(year):
    return ("budget", "covid19_adjustment", "adjusted_budget", "actual") if year in ex.COVID_YEARS else (
        "budget", "actual")


def test_net_position_adds_up_at_every_level(rows):
    levels = collections.Counter()
    blocks = collections.defaultdict(collections.Counter)
    for r in rows:
        year = int(r["fiscal_year"])
        for column in _columns(year):
            value = int(r[column])
            if r["line"] == "net_position":
                levels[year, column, r["level"]] += value
            side = 1 if r["line"] in ("revenue", "recoveries") else -1
            blocks[year, column, r["level"], r["department"], r["branch"]][r["line"] == "net_position"] += (
                value if r["line"] == "net_position" else side * value)
    assert all(b[True] == b[False] for b in blocks.values())
    for year in ex.REPORTS:
        for column in _columns(year):
            total = levels[year, column, "total"]
            assert levels[year, column, "branch"] == levels[year, column, "department"] == total, (year, column)


def test_every_year_has_one_total_of_plausible_size(rows):
    totals = {int(r["fiscal_year"]): r for r in rows if r["level"] == "total" and r["line"] == "expense"}
    assert sorted(totals) == list(range(2016, 2026)) == sorted(ex.REPORTS)
    assert all(2_000_000 < int(r["actual"]) < 5_000_000 for r in totals.values())
    keys = [(r["fiscal_year"], r["level"], r["department"], r["branch"], r["line"]) for r in rows]
    assert len(keys) == len(set(keys))


def test_derived_figures_are_only_the_quarters_levy(rows):
    assert {(r["fiscal_year"], r["branch"]) for r in rows if r["basis"] == "derived"} == {
        (y, ex.QUARTERS) for y in ("2016", "2018", "2019")} | {("2016", "")}


@pytest.mark.parametrize("year, branch, line, amount", [
    # Labels printed apart from their figures; amounts from the open data's budget
    # for that branch, so a swapped pair fails here.
    (2019, "Business Planning and Support", "expense", 7143),
    (2019, "Building Great Neighbourhoods and Open Spaces", "expense", 2643),
    (2020, "Business Planning and Support", "expense", 8084),
    (2020, "Building Great Neighbourhoods and Open Spaces", "expense", 2467),
    (2021, "Department Strategy", "expense", 5826),
    (2021, "Building Great Neighbourhoods", "expense", 2447),
    (2022, "Enterprise Commons", "expense", 14525),
    (2022, "Blatchford Redevelopment Office", "expense", 173),
])
def test_labels_match_open_data_budgets(rows, year, branch, line, amount):
    found = [r for r in rows if r["fiscal_year"] == str(year) and r["branch"] == branch and r["line"] == line]
    assert [int(r["adjusted_budget"] or r["budget"]) for r in found] == [amount]


@pytest.mark.skipif(not ex.TEXT_DIR.exists(), reason="report text is private")
def test_committed_csv_matches_a_fresh_extraction(tmp_path):
    ex.write(ex.extract(ex.TEXT_DIR), tmp_path / "fresh.csv")
    assert (tmp_path / "fresh.csv").read_bytes() == ex.OUT.read_bytes()
