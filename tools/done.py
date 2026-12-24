"""python3 tools/done.py work/brief.md        closes the items that the brief names as #12; refuses if it hides a failed site"""
import re, sys
from pathlib import Path

from common import load, run, store, waiting


def done(path):
    text, box = Path(path).read_text("utf-8"), load()
    failed = box["runs"][-1]["failed"] if box["runs"] else {}
    hidden = [name for name in failed if not re.search(rf"\b{name}\b", text)]
    if hidden:
        sys.exit(f"REFUSED: the brief does not say that these sources failed: {', '.join(hidden)}")
    named = {int(n) for n in re.findall(r"#(\d+)\b", text)}
    for _, x in waiting(box):
        if x["n"] in named:
            x["done"] = Path(path).name
    store(box)
    left = [f"#{x['n']}" for _, x in waiting(box)]
    if left:
        sys.exit(f"NOT IN THE BRIEF, still waiting: {' '.join(left)}")
    print("Every item is in the brief.")


if __name__ == "__main__":
    run(done, __doc__)
