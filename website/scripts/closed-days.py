"""Closed days for the thank-you page, taken from the portal's calendar (core/company_closures.py).

python website/scripts/closed-days.py --write <portal repo>   write the list into closed-days.js
python website/scripts/closed-days.py --check <portal repo>   fail if the page and the portal differ
python website/scripts/closed-days.py --check                 fail if the list was edited by hand (CI)
"""
import hashlib
import importlib.util
import re
import sys
from pathlib import Path

PAGE_SCRIPT = Path(__file__).resolve().parent.parent / "thank-you-confirmation" / "closed-days.js"
LINE = re.compile(r"var CLOSED = '([^']*)'; /\* closed-days sha256: ?([0-9a-f]*) ?\*/")


def portal_days(repo):
    path = Path(repo) / "core" / "company_closures.py"
    spec = importlib.util.spec_from_file_location("company_closures", path)
    calendar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calendar)
    days = (d for year in range(calendar.MIN_YEAR, calendar.MAX_YEAR + 1) for d in calendar.closures(year))
    return " ".join(sorted(d.isoformat() for d in days))


def main(mode, repo=None):
    source = PAGE_SCRIPT.read_bytes().decode("utf-8")
    found = LINE.search(source)
    if not found:
        sys.exit("closed-days.js: the CLOSED line is missing")
    if mode == "--write":
        days = portal_days(repo)
        line = f"var CLOSED = '{days}'; /* closed-days sha256: {hashlib.sha256(days.encode()).hexdigest()} */"
        PAGE_SCRIPT.write_bytes((source[: found.start()] + line + source[found.end():]).encode("utf-8"))
        return print(f"written: {len(days.split())} days")
    days, digest = found.groups()
    if not days or hashlib.sha256(days.encode()).hexdigest() != digest:
        sys.exit("closed-days.js: the list was edited by hand; run closed-days.py --write <portal repo>")
    if repo and days != portal_days(repo):
        sys.exit("closed-days.js differs from the portal's calendar; run closed-days.py --write <portal repo>")
    print(f"ok: {len(days.split())} closed days, sha256 {digest}" + (", same as the portal" if repo else ""))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in ("--write", "--check") or (sys.argv[1] == "--write" and len(sys.argv) != 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
