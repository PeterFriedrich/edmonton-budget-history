"""Extract tax-supported budget and actuals from the year-end operating reports.

Reads the "Tax-Supported Operations" table of each report, 2016-2025, and writes
data/extracted/year_end_operating.csv: one row per department, branch and line.
Nothing is written unless every row, block, department and total adds up.

    python src/extract_year_end.py [--text-dir DIR] [--out FILE]
"""

import argparse
import csv
import itertools
import logging
import re
from pathlib import Path

from extract_annual_actuals import ROOT, TEXT_DIR, ExtractionError, key, split_pages

OUT = ROOT / "data" / "extracted" / "year_end_operating.csv"

# {fiscal year: (eSCRIBE document id, first page, last page)}, as PDF page numbers.
REPORTS = {
    2016: (18788, 1, 6), 2017: (13992, 74, 80), 2018: (8992, 53, 57), 2019: (4191, 50, 54),
    2020: (84632, 33, 37), 2021: (136571, 33, 41), 2022: (178634, 38, 44),
    2023: (215334, 53, 59), 2024: (252517, 59, 65), 2025: (291514, 55, 61),
}
# These years print budget, COVID-19 adjustment and adjusted budget.
COVID_YEARS = {2020, 2021, 2022}
FIRST_YEAR_POLICE_BELOW_TOTAL = 2018

COLUMNS = ["fiscal_year", "level", "department", "branch", "line", "budget",
           "covid19_adjustment", "adjusted_budget", "actual", "basis", "document_id", "page"]
LINES = ["revenue", "recoveries", "expense", "net_transfer_to_reserve", "net_position"]

DEPARTMENTS = {key(d) for d in [
    "Citizen Services", "Community Services", "City Operations", "Communications and Engagement",
    "Employee Services", "Financial and Corporate Services", "Integrated Infrastructure Services",
    "Sustainable Development", "Urban Form and Corporate Strategic Development",
    "Regional and Economic Development", "Urban Planning and Economy",
    "Office of the City Manager", "Corporate Programs"]}
STANDALONE = {key(d) for d in [
    "Mayor and Councillors Offices", "Mayor and Councillor Offices", "Office of the City Auditor",
    "Boards and Authorities", "Police Services"]}
QUARTERS = "Quarters Community Revitalization Levy"
MANAGER_SUBTOTAL = "Office of the City Manager (excluding Fire Rescue Services)"
SUBTOTAL = "Sub-Total Department Programs"
TOTAL_BEFORE_POLICE = "Total Tax-Supported Operations (excluding Police Services)"
TOTAL = "Total Tax-Supported Operations"

# Labels extracted away from their figures, in the order of the unlabelled blocks
# on that page. Checked against the label positions in each PDF.
CRF, CRC = "Community and Recreation Facilities", "Community Recreation and Culture"
CSN, ISD = "Community Standards and Neighbourhoods", "Integrated Strategic Development"
BPCE = "Business Performance and Customer Experience"
AVENUE_41 = "41 Avenue/Queen Elizabeth Highway 2 Interchange"
CE, FCS = "Communications and Engagement", "Financial and Corporate Services"
IIS, UPE = "Integrated Infrastructure Services", "Urban Planning and Economy"
UFCSD = "Urban Form and Corporate Strategic Development"
EIR, IMC = "External and Intergovernmental Relations", "Integrated Marketing Communications"
RCA, REC = "Relationships and Customer Access", "Research, Engagement and Communications"
WSEH = "Workforce Safety and Employee Health"
TASS = "Talent Acquisition, Service and Solutions"
ODD, ERC = "Organizational Design and Development", "Employee Relations and Compensation"
PROCUREMENT, ENTERPRISE = "Corporate Procurement and Supply Services", "Enterprise Commons"
SIP = "Service Innovation and Performance"
BPS, BGNOS = "Business Planning and Support", "Building Great Neighbourhoods and Open Spaces"
BGN, IPD = "Building Great Neighbourhoods", "Infrastructure Planning and Design"
STRATEGY, BLATCHFORD = "Department Strategy", "Blatchford Redevelopment Office"
LRT = "LRT Expansion and Renewal"
EES, PES = "Economic and Environmental Sustainability", "Planning and Environment Services"
EIS, MAYOR = "Economic Investment Services", "Mayor and Councillor Offices"
TRAFFIC = "Traffic Safety and Automated Enforcement"
RENEWAL = "Neighbourhood Renewal Program - Dedicated Tax-Levy Contribution"
VALLEY = "Valley Line LRT - Dedicated Tax-Levy Contribution"
UNLABELLED = {
    2016: {2: [AVENUE_41, CE], 3: [PROCUREMENT],
           4: ["Real Estate, Housing & Economic Sustainability"], 6: [TRAFFIC, QUARTERS]},
    2019: {50: [CRF, CSN, ISD, BPCE, AVENUE_41], 51: [EIR, IMC, CE, WSEH, TASS, ODD, ERC],
           52: [PROCUREMENT, FCS, BGNOS, BPS, IPD, IIS],
           53: [EES, QUARTERS, UFCSD, "Mayor and Councillors Offices"], 54: [TRAFFIC, RENEWAL, VALLEY]},
    2020: {33: [CRF, CSN, ISD, BPCE, AVENUE_41], 34: [EIR, IMC, CE, WSEH, TASS, ODD, ERC, PROCUREMENT, FCS],
           35: [BGNOS, BPS, IPD, IIS, EES, UFCSD], 36: [MAYOR], 37: [TRAFFIC, RENEWAL, VALLEY]},
    2021: {33: [CRF, CSN, ISD], 35: [RCA, REC, CE, WSEH, TASS, ODD, ERC],
           36: [PROCUREMENT, ENTERPRISE, SIP, FCS], 37: [BGN, STRATEGY, IPD, BLATCHFORD, IIS],
           38: [PES, EIS, UPE], 39: [MAYOR], 40: [TRAFFIC, RENEWAL, VALLEY]},
    2022: {38: [CRC, CSN], 39: [RCA, REC, CE, WSEH, TASS,
                                "HR Strategic Services, Learning & Organization Development", ERC],
           40: [PROCUREMENT, ENTERPRISE, SIP, FCS], 41: [BGN, IPD, BLATCHFORD, IIS, PES, EIS, UPE],
           42: [MAYOR], 43: [TRAFFIC, RENEWAL, VALLEY]},
    2023: {53: [CRC, CSN], 54: [PROCUREMENT, ENTERPRISE, SIP, FCS],
           55: [BGN, IPD, BLATCHFORD, IIS, PES, EIS, UPE],
           56: ["Chief Communications Office", "Labour Relations and Total Compensation", WSEH, MANAGER_SUBTOTAL],
           57: [MAYOR], 58: [TRAFFIC, RENEWAL, VALLEY]},
    2024: {59: [CRC, CSN, "Community Services", "City Operations"], 60: [PROCUREMENT, SIP, FCS],
           61: [BGN, IPD, LRT, BLATCHFORD, IIS, PES, EIS, UPE],
           62: ["Chief Communications Office", "Labour Relations and Total Compensation", WSEH,
                MANAGER_SUBTOTAL, "Office of the City Manager"],
           63: [MAYOR, "Office of the City Auditor", "Boards and Authorities", SUBTOTAL],
           64: [TRAFFIC, RENEWAL, VALLEY, "Corporate Programs"], 65: ["Police Services"]},
    2025: {55: [CRC, "Community Services", "City Operations"], 56: [PROCUREMENT, SIP, FCS],
           57: [BGN, IPD, LRT, BLATCHFORD, IIS, PES, EIS, UPE],
           58: ["Office of the Chief Communications Officer", "Corporate HR Programs & Services", WSEH,
                "Office of the City Manager"],
           59: [MAYOR, "Office of the City Auditor", "Boards and Authorities", SUBTOTAL],
           60: [TRAFFIC, RENEWAL, VALLEY, "Corporate Programs"],
           61: [TOTAL_BEFORE_POLICE, TOTAL, "Police Services"]},
}

# (page, text as extracted, replacement): each must occur exactly once.
TEXT_FIXES = {
    # Labels cut off on the page.
    2020: [(35, "Neighbourhoods and Open", "Neighbourhoods and Open Spaces")],
    # The report's own misprints (docs/DATA_ISSUES.md). The rows around them settle each one.
    2019: [(54, "(357,624) (355,458)", "(357,624) (357,624)")],
    2022: [(41, "(75,739) - (5,240)", "(5,240) - (5,240)")],
    2024: [(64, "Program - Dedicated\n", "Program - Dedicated Tax-Levy Contribution\n"),
           (65, "- (1,026) (1,026)", "- 1,026 (1,026)"),
           (65, "(excluding Police Services\n", "\n")],
    2025: [(61, "(501,063) (510,653)", "(501,063) (501,063)")],
}
# {(year, department, line, column): printed total minus the sum of its branches}.
# In 2022 Fire Rescue's $1,000K COVID-19 adjustment sits in the printed total of its old
# department, Community Services, not in the Office of the City Manager's.
KNOWN_GAPS = {
    (2022, department, line, column): amount * side * (-1 if line == "net_position" else 1)
    for department, side in [("Community Services", 1), ("Office of the City Manager", -1)]
    for line in ("expense", "net_position")
    for column, amount in [("budget", -1000), ("covid19_adjustment", 1000)]}
# The one table that takes a transfer to a reserve off revenue instead of adding it to expense.
TRANSFER_OFF_REVENUE = {(2021, "Development Services")}

BOILERPLATE = re.compile(
    r"Supplemental Information|Attachment \d|Tax-Supported Operations - December|avourable budget variance"
    r"|\(in \$000's\)|^Budget\b|^COVID-19$|^Adjust(ments|ed)$|^Year-(End|to-Date)|^\d of \d$|^Page \d"
    r"|City Council|^\d{4}CR_|^CR_|^Operating Financial Update|^Note: Expenses are shown net"
    r"|^\*\*$", re.I)
ROW_NAMES = {"Revenue": "revenue", "Recoveries": "recoveries", "Expense": "expense",
             "Net Position": "net_position", "Net Income /(Deficit)": "net_income",
             "Tax-Levy Funding": "net_position"}
TOKEN = r"\(?\d[\d,]*(?:\.\d+)?\)?|-|#+"
ROW = re.compile(rf"^(.*?)\s*\b({'|'.join(map(re.escape, ROW_NAMES))})(?:\s+\*\*)?((?:\s+(?:{TOKEN}))+)$")
NUMBERS = re.compile(rf"^(?:{TOKEN})(?:\s+(?:{TOKEN}))*$")

log = logging.getLogger(__name__)


def clean_lines(page: str) -> list:
    """Undo line breaks and spaces that fall inside a word or number, then drop page furniture."""
    page = re.sub(r"[^\S\n]+", " ", page)
    page = re.sub(r"(?<!\d)\*\* In the 2012.*?(?:Attachments? [\d-]+\.|Levy Operations\"\.|\Z)", "\n", page, flags=re.S)
    for word in ["Citizen Services", "Revenue", "Expense", "Net Position"]:
        page = re.sub(r"\n?".join(map(re.escape, word)) + r"(?![a-z])", word, page)
    page = re.sub(r"\n(?=[,.]\d)|(?<=\()\s+(?=\d)|(?<= \d)\n(?=\d\d )", "", page)
    lines = (line.strip() for line in page.splitlines())
    return [line for line in lines if re.search(r"[^()⬤\s]", line) and not BOILERPLATE.search(line)]


def amount(token: str) -> int:
    value = 0 if token == "-" else int(token.strip("()").replace(",", ""))
    return -value if token.startswith("(") else value


def read_amounts(tokens: list, covid: bool, sign: int, where: str) -> tuple:
    """(budget, adjustment, adjusted budget, actual) or (budget, actual).

    A blank cell leaves no trace, so each reading of a short row is tried and only
    one may satisfy budget + adjustment = adjusted and the printed variance.
    """
    if "." in tokens[-1] or "#" in tokens[-1]:
        candidates = [tokens[:-1]]
    else:
        candidates = [tokens[:-1], tokens]
    readings = set()
    for cells in candidates:
        try:
            values = [amount(c) for c in cells]
        except ValueError:
            continue
        if not covid:
            shaped = [values] if len(values) == 3 else []
        else:
            shaped = {5: [values], 4: [[values[0], 0, *values[1:]]], 3: [[0, 0, *values]]}.get(len(values), [])
        for *amounts, variance in shaped:
            if covid and amounts[0] + amounts[1] != amounts[2]:
                continue
            difference = amounts[-1] - amounts[-2]
            if variance == sign * difference or (sign == 0 and abs(variance) == abs(difference)):
                readings.add(tuple(amounts))
    if len(readings) != 1:
        raise ExtractionError(f"{where}: {len(readings)} readings of {' '.join(tokens)!r}, need exactly 1")
    return readings.pop()


def parse_page(page: str, covid: bool, where: str) -> tuple:
    """([block], [loose text]); a block is {"label", "rows": {line: amounts}, "to_from"}."""
    width = 6 if covid else 4
    blocks, loose, block, tokens = [], [], None, None
    transfer = False
    for line in clean_lines(page):
        row = ROW.match(line)
        if line.startswith("Net transfer"):
            if block is None:
                raise ExtractionError(f"{where}: transfer outside a block")
            transfer, block["printed_as"] = True, ""
        if transfer:
            found = re.match(rf"^(.*?)((?:\s*(?<!\S)(?:{TOKEN}))*)$", line)
            block["printed_as"] += " " + found[1]
            if found[2].strip():
                transfer, tokens = False, found[2].split()
                block["raw"]["transfer"] = tokens
        elif row:
            label, name, tokens = row[1].strip(), ROW_NAMES[row[2]], row[3].split()
            if block is None or name == "revenue" or (
                    name in block["raw"] and "transfer" not in block["raw"]) or "done" in block:
                block = {"label": "", "raw": {}}
                blocks.append(block)
            if name == "net_position" and "transfer" in block["raw"]:
                block["done"] = True
            block["label"] = f"{block['label']} {label}".strip()
            block["raw"][name] = tokens
            if row[2] == "Tax-Levy Funding":
                block["done"] = True
        elif NUMBERS.match(line):
            if tokens is not None and len(tokens) < width:
                tokens += line.split()
            elif not re.fullmatch(r"\(?[\d,]+\.\d\)?", line):
                raise ExtractionError(f"{where}: stray figures {line!r}")
        else:
            if re.search(r"\d{2,},?\d{3}", line):
                raise ExtractionError(f"{where}: unread figures in {line!r}")
            loose.append(line)

    # A total row whose net position is printed apart from it.
    short = [b for b in blocks if "net_position" not in b["raw"]]
    apart = [b for b in blocks if set(b["raw"]) == {"net_position"} and not b["label"]]
    if short:
        if len(short) != 1 or len(apart) != 1:
            raise ExtractionError(f"{where}: {len(short)} blocks without a net position")
        short[0]["raw"]["net_position"] = apart[0]["raw"]["net_position"]
        blocks.remove(apart[0])
    for b in blocks:
        read_block(b, covid, f"{where}, {b['label'] or 'unlabelled block'}")
    return blocks, loose


def read_block(block: dict, covid: bool, where: str) -> None:
    """Turn the printed tokens into amounts and check revenue - expense = net position."""
    signs = {"expense": -1, "transfer": 0}
    rows = {name: read_amounts(tokens, covid, signs.get(name, 1), f"{where}, {name}")
            for name, tokens in block["raw"].items()}
    income = rows.pop("net_income", None)
    transfer = rows.pop("transfer", None)
    block["rows"] = rows
    if set(rows) == {"net_position"}:
        return
    if not {"revenue", "net_position"} <= set(rows) or not ("expense" in rows or transfer):
        raise ExtractionError(f"{where}: rows {sorted(rows)}")
    zero = (0,) * len(rows["revenue"])
    before = tuple(r + c - e for r, c, e in zip(
        rows["revenue"], rows.get("recoveries", zero), rows.get("expense", zero)))
    if income and income != before:
        raise ExtractionError(f"{where}: net income {income}, computed {before}")
    after = rows["net_position"]
    if transfer:
        # Printed as "to/(from)" or "(to)/from", and not always with the sign that says.
        to_reserve = tuple(b - a for b, a in zip(before, after))
        if tuple(map(abs, to_reserve)) != tuple(map(abs, transfer)):
            raise ExtractionError(f"{where}: transfer {transfer} but net position moves by {to_reserve}")
        rows["net_transfer_to_reserve"] = to_reserve
        block["from_is_revenue"] = "(to)" in block["printed_as"]
    elif before != after:
        raise ExtractionError(f"{where}: net position {after}, computed {before}")


def apply_labels(blocks: list, loose: list, declared: list, where: str) -> None:
    """Name the unlabelled blocks and account for every piece of loose text on the page."""
    unlabelled = [b for b in blocks if not b["label"]]
    if len(unlabelled) != len(declared):
        raise ExtractionError(f"{where}: {len(unlabelled)} unlabelled blocks, {len(declared)} labels declared")
    text = key(" ".join(loose))
    for label in sorted(declared, key=len, reverse=True):
        if key(label) not in text:
            raise ExtractionError(f"{where}: label {label!r} is not on the page")
        text = text.replace(key(label), " ", 1)
    for block, label in zip(unlabelled, declared):
        block["label"] = label
    for heading in sorted(DEPARTMENTS, key=len, reverse=True):
        text = text.replace(heading, " ", 1)
    if text.strip():
        raise ExtractionError(f"{where}: text not accounted for: {text.split()}")


def contribution(block: dict, year: int) -> dict:
    """What a block adds to the revenue, expense and net position of the total above it.

    Totals net recoveries against expense. A transfer counts as expense, except that
    rows headed "(to)/from" count money from a reserve as revenue.
    """
    rows = block["rows"]
    zero = (0,) * len(rows["net_position"])
    out = {"revenue": list(rows.get("revenue", zero)), "net_position": list(rows["net_position"]),
           "expense": [e - r for e, r in zip(rows.get("expense", zero), rows.get("recoveries", zero))]}
    for i, to_reserve in enumerate(rows.get("net_transfer_to_reserve", zero)):
        if (year, block["label"]) in TRANSFER_OFF_REVENUE or block.get("from_is_revenue") and (
                to_reserve < 0 or block["label"] == "Police Services"):
            out["revenue"][i] -= to_reserve
        else:
            out["expense"][i] += to_reserve
    return out


def add_up(total: dict, parts: list, year: int, fill: dict = None) -> None:
    """Check a printed total against its parts; fill is a part whose revenue and expense aren't printed."""
    sums = {name: [sum(c) for c in zip(*(contribution(p, year)[name] for p in parts))]
            for name in ("revenue", "expense", "net_position")}
    gaps = {name: [t - s for t, s in zip(total["rows"][name], sums[name])] for name in sums}
    if fill:
        missing = [r - e for r, e in zip(gaps["revenue"], gaps["expense"])]
        if any(gaps["net_position"]) or missing != list(fill["rows"]["net_position"]):
            raise ExtractionError(f"{year} {fill['label']}: remainder {gaps} doesn't match its net position")
        fill["rows"] = {"revenue": tuple(gaps["revenue"]), "expense": tuple(gaps["expense"]), **fill["rows"]}
        fill["basis"] = "derived"
        return
    names = COLUMNS[5:9] if year in COVID_YEARS else ["budget", "actual"]
    found = {(year, total["label"], line, names[i]): gap
             for line, row in gaps.items() for i, gap in enumerate(row) if gap}
    expected = {k: v for k, v in KNOWN_GAPS.items() if k[:2] == (year, total["label"])}
    if found != expected:
        raise ExtractionError(f"{year} {total['label']}: printed total minus its parts is {found}, expected {expected}")


def needs_fill(parts: list) -> dict:
    return next((p for p in parts if set(p["rows"]) == {"net_position"}), None)


def assemble(blocks: list, year: int) -> list:
    """[(level, department, branch, block)], with every total checked against its parts."""
    out, pending, departments, programs, police = [], [], [], None, None
    subtotal = before_police = total = None
    for block in blocks:
        name = key(block["label"])
        if name in DEPARTMENTS or name in STANDALONE or (
                block["label"] == QUARTERS and programs):
            standalone = not pending
            if standalone and name in DEPARTMENTS and not (name == key(IIS) and year in (2017, 2018)):
                raise ExtractionError(f"{year} {block['label']}: a department total without branches")
            if pending and name not in DEPARTMENTS:
                raise ExtractionError(f"{year}: branches {[p['label'] for p in pending]} have no department total")
            if not standalone:
                add_up(block, pending, year, needs_fill(pending))
            out += [("branch", block["label"], p["label"], p) for p in pending]
            if standalone:
                out.append(("branch", block["label"], block["label"], block))
            out.append(("department", block["label"], "", block))
            pending = []
            if name == "corporateprograms":
                programs = block
            elif name == "policeservices" and year >= FIRST_YEAR_POLICE_BELOW_TOTAL:
                police = block
            else:
                departments.append(block)
        elif block["label"] == MANAGER_SUBTOTAL:
            add_up(block, pending, year)
        elif name == key(SUBTOTAL):
            subtotal = block
            add_up(block, departments, year)
        elif name in (key(TOTAL), key(TOTAL_BEFORE_POLICE)):
            if before_police is None and year >= FIRST_YEAR_POLICE_BELOW_TOTAL:
                before_police = block
            elif total is None:
                total = block
            else:
                raise ExtractionError(f"{year}: more totals than expected")
        else:
            pending.append(block)
    if pending or not (subtotal and programs and total):
        raise ExtractionError(f"{year}: table is incomplete; left over {[p['label'] for p in pending]}")
    if before_police:
        if not police:
            raise ExtractionError(f"{year}: no Police Services row")
        add_up(before_police, [subtotal, programs], year)
        add_up(total, [before_police, police], year)
    else:
        parts = [subtotal, programs, *departments[departments.index(next(
            d for d in departments if d["label"] == QUARTERS)):]] if any(
            d["label"] == QUARTERS for d in departments) else [subtotal, programs]
        add_up(total, parts, year, needs_fill(parts))
    out.append(("total", "", "", total))
    return out


def extract(text_dir: Path, reports: dict = REPORTS, unlabelled: dict = UNLABELLED, fixes: dict = TEXT_FIXES) -> list:
    records = []
    for year, (document, first, last) in reports.items():
        pages = split_pages((text_dir / f"{document}.txt").read_text(encoding="utf-8"))
        covid = year in COVID_YEARS
        blocks = []
        for number in range(first, last + 1):
            where = f"{year} p. {number}"
            page = re.sub(r"[^\S\n]+", " ", pages[number])
            if f"December 31, {year}" not in page:
                raise ExtractionError(f"{where}: not a December 31, {year} table")
            if covid != ("COVID-19" in page):
                raise ExtractionError(f"{where}: columns are not the expected ones")
            for fix_page, old, new in fixes.get(year, []):
                if fix_page == number:
                    if page.count(old) != 1:
                        raise ExtractionError(f"{where}: {old!r} occurs {page.count(old)} times")
                    page = page.replace(old, new)
            found, loose = parse_page(page, covid, where)
            apply_labels(found, loose, unlabelled.get(year, {}).get(number, []), where)
            for block in found:
                block["page"] = number
            blocks += found
        for level, department, branch, block in assemble(blocks, year):
            for line in LINES:
                if line in block["rows"]:
                    amounts = block["rows"][line]
                    budget, adjustment, adjusted, actual = amounts if covid else (amounts[0], "", "", amounts[1])
                    records.append({
                        "fiscal_year": year, "level": level, "department": department, "branch": branch,
                        "line": line, "budget": budget, "covid19_adjustment": adjustment,
                        "adjusted_budget": adjusted, "actual": actual,
                        "basis": "printed" if line == "net_position" else block.get("basis", "printed"),
                        "document_id": document, "page": block["page"]})
        log.info("%d: %d blocks, all totals add up", year, len(blocks))
    return records


def write(records: list, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    log.info("wrote %d rows to %s", len(records), out)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--text-dir", type=Path, default=TEXT_DIR)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    write(extract(args.text_dir), args.out)
