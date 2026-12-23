"""Download the approved operating budget (expenses and revenues) from data.edmonton.ca.

Writes data/raw/operating_budget_{expenses,revenues}.csv plus a manifest with the
vintage and per-year reconciliation. Nothing is written unless both files match
the server's row count and dollar total for every budget year.

    python src/download_budget.py [--out data/raw]
"""

import argparse
import csv
import datetime
import hashlib
import io
import json
import logging
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "https://data.edmonton.ca"
DATASETS = {"expenses": "da9s-v9j8", "revenues": "m84q-ghmu"}
COLUMNS = ["budget_year", "fund_type", "department", "branch", "program",
           "category", "account_type", "budget"]
# Socrata returns exactly $limit rows, with no error, when there are more.
LIMIT = 50_000

log = logging.getLogger(__name__)


class ReconciliationError(Exception):
    pass


def fetch(path: str, **params) -> bytes:
    url = f"{HOST}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def server_years(dataset_id: str) -> dict:
    """{year: {"rows": n, "total": dollars}} as counted by the server."""
    rows = json.loads(fetch(f"/resource/{dataset_id}.json", **{
        "$select": "budget_year,count(*) as n,sum(budget) as total",
        "$group": "budget_year"}))
    return {r["budget_year"]: {"rows": int(r["n"]), "total": int(r["total"])} for r in rows}


def file_years(raw: bytes) -> dict:
    """The same shape as server_years, computed from the downloaded CSV."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if reader.fieldnames != COLUMNS:
        raise ReconciliationError(f"columns changed: {reader.fieldnames}")
    years = {}
    for row in reader:
        year = years.setdefault(row["budget_year"], {"rows": 0, "total": 0})
        year["rows"] += 1
        year["total"] += int(row["budget"])
    return years


def reconcile(name: str, got: dict, expected: dict) -> None:
    if not expected:
        raise ReconciliationError(f"{name}: server reported no budget years")
    bad = [f"{y}: file {got.get(y)}, server {expected.get(y)}"
           for y in sorted(got.keys() | expected.keys()) if got.get(y) != expected.get(y)]
    if bad:
        raise ReconciliationError(f"{name} does not match the server: " + "; ".join(bad))


def download(out: Path) -> dict:
    files, manifest = {}, {}
    for name, dataset_id in DATASETS.items():
        raw = fetch(f"/resource/{dataset_id}.csv", **{"$limit": LIMIT, "$order": ":id"})
        years = file_years(raw)
        reconcile(name, years, server_years(dataset_id))
        meta = json.loads(fetch(f"/api/views/{dataset_id}.json"))
        stamp = datetime.datetime.fromtimestamp(meta["rowsUpdatedAt"], datetime.timezone.utc)
        files[f"operating_budget_{name}.csv"] = raw
        manifest[name] = {
            "dataset_id": dataset_id,
            "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "publisher_rows_updated_at": stamp.isoformat(),
            "publisher_description": meta.get("description"),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "years": dict(sorted(years.items())),
        }
        log.info("%s: %d rows, %d years, match the server", name,
                 sum(y["rows"] for y in years.values()), len(years))
    out.mkdir(parents=True, exist_ok=True)
    for filename, raw in files.items():
        (out / filename).write_bytes(raw)
    (out / "operating_budget_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "raw")
    download(parser.parse_args().out)
