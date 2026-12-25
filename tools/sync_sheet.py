#!/usr/bin/env python3
"""Copy the published guitar list from Google Sheets into data/guitars.csv.

The address in data/sheet-url.txt is the website copy of the spreadsheet, which holds only public columns.
Anything that does not look right stops the update and leaves the saved list alone:
    python3 tools/sync_sheet.py [--allow-big-change] [address or file]
"""
import csv
import io
import sys
import time
import urllib.request
from pathlib import Path

from guitars import SHEET_COLUMNS

DATA = Path(__file__).resolve().parent.parent / "data"
PRIVATE = {"location", "strings changed", "price", "value", "serial", "serial number", "paid", "cost"}


def stop(reason):
    raise SystemExit(f"List not updated: {reason}")


def fetch(source):
    if not source.startswith("https://"):
        return Path(source).read_text(encoding="utf-8")
    for wait in (10, 30, None):
        try:
            with urllib.request.urlopen(source, timeout=60) as reply:
                return reply.read(5_000_000).decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            if wait is None:
                stop(f"could not read the published sheet ({type(error).__name__})")
            time.sleep(wait)


def parse(text):
    """Check the list and return its rows. Messages never quote the list, because the logs are public."""
    table = list(csv.reader(io.StringIO(text)))
    if not table:
        stop("the published sheet is empty")
    header = [name.strip() for name in table[0]]
    if PRIVATE & {name.lower() for name in header}:
        stop("the published sheet has a private column; publish the Website list tab, not the original spreadsheet")
    if missing := [name for name in SHEET_COLUMNS if name not in header]:
        stop(f"{len(missing)} expected columns are missing, starting with {missing[0]}")
    rows = [dict(zip(header, line)) for line in table[1:]]
    rows = [{name: " ".join(row.get(name, "").split()) for name in SHEET_COLUMNS} for row in rows]
    rows = [row for row in rows if row["Brand"] or row["Model"]]
    errors = ("#REF!", "#N/A", "#VALUE!", "#NAME?", "#ERROR!", "Loading...")
    if any(value.startswith(errors) for row in rows for value in row.values()):
        stop("a cell in the published sheet shows an error")
    if not rows:
        stop("the published sheet has no guitars")
    return rows


def main():
    arguments = [a for a in sys.argv[1:] if a != "--allow-big-change"]
    address = DATA / "sheet-url.txt"
    source = arguments[0] if arguments else address.read_text(encoding="utf-8").strip() if address.exists() else ""
    if not source:
        print("The spreadsheet is not connected yet: data/sheet-url.txt is missing or empty")
        return
    rows = parse(fetch(source))
    path = DATA / "guitars.csv"
    with open(path, newline="", encoding="utf-8") as file:
        before = len(list(csv.DictReader(file)))
    if len(rows) < before * .7 and "--allow-big-change" not in sys.argv:
        stop(f"it would drop from {before} to {len(rows)} guitars; run the workflow by hand with the big change box ticked if that is right")
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, SHEET_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Read {len(rows)} guitars (there were {before})")


main()
