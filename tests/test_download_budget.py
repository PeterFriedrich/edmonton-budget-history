"""Tests for src/download_budget.py: a short or altered download never reaches disk."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import download_budget as db  # noqa: E402

HEADER = ",".join(db.COLUMNS)
ROWS = ["2025,Tax Supported,D,B,P,C,Expenses,100",
        "2025,Tax Supported,D,B,P,C,Expenses,-30",
        "2026,Tax Supported,D,B,P,C,Expenses,50"]
SERVER = [{"budget_year": "2025", "n": "2", "total": "70"},
          {"budget_year": "2026", "n": "1", "total": "50"}]


def _serve(monkeypatch, rows=ROWS, server=SERVER, header=HEADER):
    def fetch(path, **params):
        if path.startswith("/api/views/"):
            return json.dumps({"rowsUpdatedAt": 0, "description": "d"}).encode()
        if path.endswith(".json"):
            return json.dumps(server).encode()
        return ("\n".join([header, *rows]) + "\n").encode()
    monkeypatch.setattr(db, "fetch", fetch)


def test_matching_download_is_written_with_its_vintage(monkeypatch, tmp_path):
    _serve(monkeypatch)
    db.download(tmp_path)
    manifest = json.loads((tmp_path / "operating_budget_manifest.json").read_text())
    assert manifest["expenses"]["years"]["2025"] == {"rows": 2, "total": 70}
    assert manifest["expenses"]["publisher_rows_updated_at"].startswith("1970-01-01")
    assert (tmp_path / "operating_budget_revenues.csv").exists()


@pytest.mark.parametrize("case", [
    {"rows": ROWS[:2]},                                   # a whole year missing
    {"rows": ROWS[1:]},                                   # a row missing
    {"rows": [ROWS[0], ROWS[1], ROWS[2] + "0"]},          # right count, wrong dollars
    {"rows": [], "server": []},                           # empty on both sides
    {"header": HEADER.replace("category", "expense_type")},
])
def test_mismatch_fails_and_writes_nothing(monkeypatch, tmp_path, case):
    _serve(monkeypatch, **case)
    with pytest.raises(db.ReconciliationError):
        db.download(tmp_path)
    assert list(tmp_path.iterdir()) == []
