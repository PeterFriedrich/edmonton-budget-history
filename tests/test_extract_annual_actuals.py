"""Tests for src/extract_annual_actuals.py and the CSV it writes.

The report text is private, so CI uses made-up pages and the committed CSV.
"""

import collections
import csv
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import extract_annual_actuals as ex  # noqa: E402

STATEMENT = """
     Budget  2030  2029
     (Unaudited)    (Restated)
Revenues
Fees  $ 9,000 $ 9,000 $ 9,000
     9,000  9,000  9,000Expenses\t(Note 17)
Protective services:
 P olice   1,000  1,100  1,200
 Fire rescue (Note 3)  500  600  700
     1,500  1,700  1,900  Utility and enterprise services:
 Land  300  400  450
 Drainage Utility   200  210
     500  610  450
General municipal  90  80  70
Fleet services  10  20
     2,100  2,410  2,420
Excess of Revenues over Expenses  6,900  6,590  6,580
"""
REVIEW = """
Operating\tExpenses\tby\tFunction (Note 1) 2030
 2029
 Restated 2028 2027 2026
Protective services $ 1,700 $ 1,900 $ 10 $ 10 $ 10
Utility and enterprise services  610  450  20  20  20
Corporate administration,
 general municipal and other  80  70  30  30  30
Fleet services  20
 $ 2,410 $ 2,420 $ 60 $ 60 $ 60
"""


def _extract(tmp_path, statement=STATEMENT, review=REVIEW):
    (tmp_path / "edmonton-annual-report-2030.txt").write_text(
        f"=== page 1 ===\n{statement}\n=== page 2 ===\n{review}\n", encoding="utf-8")
    return ex.extract(tmp_path, {2030: (1, 2)})


def _amounts(records, function):
    return {(r["fiscal_year"], r["measure"]): r["amount_thousands"]
            for r in records if r["function"] == function}


def test_messy_page_is_read(tmp_path):
    records = _extract(tmp_path)
    assert _amounts(records, "Police") == {
        (2030, "budget"): 1000, (2030, "actual"): 1100, (2029, "actual"): 1200}
    # Short rows: the blank is the prior year in both, and only the sums show it.
    assert _amounts(records, "Drainage Utility") == {(2030, "budget"): 200, (2030, "actual"): 210}
    assert _amounts(records, "Fleet services") == {(2030, "budget"): 10, (2030, "actual"): 20}
    assert {r["group"] for r in records if r["function"] == "Fleet services"} == {""}


@pytest.mark.parametrize("table, old, new, message", [
    ("statement", "500  600  700", "500  600  701", "0 arrangements"),       # wrong amount
    ("statement", " Fire rescue (Note 3)  500  600  700\n", "", "0 arrangements"),   # lost row
    ("statement", "P olice", "Constables", "unknown label"),
    ("statement", "Utility and enterprise services:", "Other things:", "unexpected line"),
    ("statement", "Budget  2030  2029", "Budget  2029  2028", "columns are not"),
    ("statement", "     2,100  2,410  2,420\n", "", "unknown label"),  # lost total
    ("statement", "2,100  2,410  2,420", "2,410  2,420", "total row has 2"),
    ("statement", "500  600  700", "500  600  7OO", "unknown label"),
    ("review", "2028 2027 2026", "2028 2027 2025", "columns are"),
    ("review", "Fleet services  20", "Fleet services  21", "0 arrangements"),
    # Each table adds up on its own, but they disagree with each other.
    ("review", "$ 1,700 $ 1,900 $ 10 $ 10 $ 10\nUtility and enterprise services  610",
     "$ 1,701 $ 1,900 $ 10 $ 10 $ 10\nUtility and enterprise services  609", "five-year review"),
])
def test_bad_page_is_refused(tmp_path, table, old, new, message):
    pages = {"statement": STATEMENT, "review": REVIEW}
    assert old in pages[table]
    pages[table] = pages[table].replace(old, new)
    with pytest.raises(ex.ExtractionError, match=message):
        _extract(tmp_path, **pages)


def test_overlapping_reports_keep_both_and_mark_the_newer(tmp_path):
    def shift(text, by):
        return re.sub(r"\b20[23]\d\b", lambda m: str(int(m[0]) + by), text)
    for by in (-20, -21):
        (tmp_path / f"edmonton-annual-report-{2030 + by}.txt").write_text(
            f"=== page 1 ===\n{shift(STATEMENT, by)}\n=== page 2 ===\n{shift(REVIEW, by)}\n")
    records = ex.extract(tmp_path, {2010: (1, 2), 2009: (1, 2)})
    police = {(r["fiscal_year"], r["report_year"]): (r["amount_thousands"], r["latest"])
              for r in records if r["function"] == "Police" and r["measure"] == "actual"}
    assert police == {(2010, 2010): (1100, True), (2009, 2010): (1200, True),
                      (2009, 2009): (1100, False), (2008, 2009): (1200, True)}
    assert {(r["fiscal_year"], r["measure"]) for r in records if not r["includes_amortization"]} == {
        (2005, "actual"), (2006, "actual"), (2007, "actual"), (2009, "budget")}


def test_blank_cell_with_two_possible_columns_is_refused():
    with pytest.raises(ex.ExtractionError, match="2 arrangements"):
        ex.place([("a", [5]), ("b", [5])], [5, 5], "t")


# --- the committed CSV ---

@pytest.fixture(scope="module")
def rows():
    with ex.OUT.open(encoding="utf-8", newline="") as f:
        out = list(csv.DictReader(f))
    for r in out:
        r["amount"] = int(r["amount_thousands"])
        r["fiscal_year"], r["report_year"] = int(r["fiscal_year"]), int(r["report_year"])
    return out


def test_every_column_adds_up(rows):
    sums = collections.defaultdict(collections.Counter)
    for r in rows:
        column = sums[r["report_year"], r["table"], r["fiscal_year"], r["measure"]]
        column[r["level"]] += r["amount"]
        if r["level"] != "total" and r["group"] and r["table"] == "statement":
            column[r["group"]] += r["amount"] if r["level"] == "group" else -r["amount"]
    assert len(sums) == len(ex.PAGES) * 8
    for (report, table, *_), s in sums.items():
        assert s["total"] > 1_000_000
        assert s["function" if table == "statement" else "group"] == s["total"], (report, table)
        assert not any(s[g] for g in ex.GROUPS.values() if table == "statement"), report


def test_every_year_has_actuals(rows):
    latest = [r for r in rows if r["latest"] == "true" and r["measure"] == "actual"]
    totals = [r for r in latest if r["level"] == "total"]
    assert sorted(r["fiscal_year"] for r in totals if r["table"] == "five_year_review") == list(range(2005, 2026))
    assert sorted(r["fiscal_year"] for r in totals if r["table"] == "statement") == [2008, 2009, *range(2012, 2026)]
    assert {(r["fiscal_year"], r["measure"]) for r in rows if r["includes_amortization"] == "false"} == {
        (2005, "actual"), (2006, "actual"), (2007, "actual"), (2009, "budget")}


def test_latest_is_the_newest_report_for_the_whole_column(rows):
    columns = collections.defaultdict(lambda: collections.defaultdict(set))
    for r in rows:
        columns[r["table"], r["fiscal_year"], r["measure"]][r["report_year"]].add(r["latest"])
    for column, reports in columns.items():
        assert reports == {y: {"true" if y == max(reports) else "false"} for y in reports}, column


def test_known_gap_between_detail_and_newest_total(rows):
    """Function detail for these years predates a restatement; data/DATA.md explains each.

    2012-2014 is exactly the tax appeals line, which the 2016 report moved out of expenses.
    """
    latest = {(r["table"], r["fiscal_year"]): r["amount"] for r in rows
              if r["latest"] == "true" and r["level"] == "total" and r["measure"] == "actual"}
    gaps = {y: amount - latest["five_year_review", y]
            for (table, y), amount in latest.items() if table == "statement"}
    assert {y: g for y, g in gaps.items() if g} == {2009: -3302, 2012: 8058, 2013: 10851, 2014: 7599}
    appeals = {r["fiscal_year"]: r["amount"] for r in rows
               if r["function"] == "Tax appeals and allowances" and r["latest"] == "true"
               and r["measure"] == "actual"}
    assert all(appeals[y] == gaps[y] for y in (2012, 2013, 2014))


@pytest.mark.skipif(not ex.TEXT_DIR.exists(), reason="report text is private")
def test_committed_csv_matches_a_fresh_extraction(tmp_path):
    ex.write(ex.extract(ex.TEXT_DIR), tmp_path / "fresh.csv")
    assert (tmp_path / "fresh.csv").read_bytes() == ex.OUT.read_bytes()
