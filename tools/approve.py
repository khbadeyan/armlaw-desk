"""python3 tools/approve.py work/<file>.md "<lawyer>"        the same check as check.py, then a line in work/approved.md"""
import hashlib, sys
from pathlib import Path

from check import law_date, report
from common import ROOT, TODAY, WORK, run

HEAD = ("# Approved documents\n\nWritten by approve.py and read by still.py. The last line of a file counts. A file that changes needs a new approval.\n\n"
        "| File | Content | Lawyer | Approved | Law as of |\n|---|---|---|---|---|\n")


def fingerprint(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def approve(path, lawyer):
    path, lawyer = Path(path).resolve(), " ".join(lawyer.replace("|", " ").split())
    if WORK not in path.parents:
        raise ValueError("only a document in work/ can be approved")
    if not lawyer:
        raise ValueError("name the lawyer who approves")
    if not report(path):
        sys.exit("NOT APPROVED: the check failed.")
    approved = WORK / "approved.md"
    before = approved.read_text("utf-8") if approved.exists() else HEAD
    approved.write_text(f"{before}| {path.relative_to(ROOT).as_posix()} | {fingerprint(path)} | {lawyer} | {TODAY} | {law_date(path.read_text('utf-8'))} |\n", "utf-8")
    print(f"Approved by {lawyer}: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    run(approve, __doc__)
