"""python3 tools/find.py <number> [YYYY-MM-DD]        finds an act on ARLIS, such as ՀՕ-165-Ն 2016-10-04"""
import json
import urllib.parse as up

from common import run
from sources import SOURCES, listing


def find(number, day=None):
    query = {"number": number}
    if day:
        query["enactment_date"] = json.dumps({"start": day, "end": day})
    url = f"https://www.arlis.am/hy/search/page/1?{up.quote(json.dumps(query, ensure_ascii=False))}&order_by=title%20ASC"
    found = listing("arlis", url, SOURCES["arlis"][2])
    for link, text in found:
        print(f"{text}\n    {link}")
    print(f"{len(found)} on the first page. Act numbers repeat every year: check the date of adoption.")


if __name__ == "__main__":
    run(find, __doc__)
