import argparse
import ast
import csv
import gzip
import io
import json
import re

from common import CORE_EDITION, JSON_DIR, RAW, fetch, write_json

CORE_URL = f"https://portal.core.edu.au/conf-ranks/?search=&by=all&source={CORE_EDITION}&sort=arank&page=1&do=Export"
CSR_URL = "https://raw.githubusercontent.com/emeryberger/CSrankings/gh-pages/util/csrankings.py"


def core(refresh):
    data = fetch(CORE_URL, f"core/{CORE_EDITION}.csv", refresh)
    out = []
    for r in csv.reader(io.StringIO(data.decode("utf-8", "replace"))):
        if len(r) >= 5 and r[3] == CORE_EDITION:
            out.append({"id": r[0], "title": r[1].strip(), "acronym": r[2].strip(), "rank": r[4].strip(),
                        "fields": [x.strip() for x in r[6:9] if x.strip()]})
    return out


def csrankings(refresh):
    src = fetch(CSR_URL, "csrankings/csrankings.py", refresh).decode()
    block = src[src.index("areadict"):]
    block = block[:block.index("\n}\n") + 2]
    out = {}
    for area, body in re.findall(r'Area\("([^"]+)"\):\s*(\[.*?\])(?=,\s*\n\s*(?:#|Area\(|\}))', block, re.S):
        for name in re.findall(r'Conference\("([^"]+)"\)', body):
            out.setdefault(name, area)
        m = re.search(r'Conference\(f"([^"{]+) \(\{i\}\)"\) for i in range\((\d+), (\d+)\)', body)
        if m:
            for i in range(int(m.group(2)), int(m.group(3))):
                out.setdefault(f"{m.group(1)} ({i})", area)
    return out


def sjr():
    files = sorted((RAW / "sjr").glob("*.csv"))
    if not files:
        print(f"  no SJR file: save Scimago's 'Download data' file in {RAW / 'sjr'}")
        return {}
    out = {}
    for path in files:
        text = path.read_bytes().decode("utf-8-sig", "replace")
        for r in csv.DictReader(io.StringIO(text), delimiter=";"):
            qs = re.findall(r"\((Q[1-4])\)", r.get("Categories") or "")
            q = min(qs) if qs else (r.get("SJR Best Quartile") or r.get("SJR Quartile") or "").strip()
            for issn in (r.get("Issn") or "").replace(" ", "").split(","):
                if len(issn) == 8:
                    out[issn.upper()] = {"title": r.get("Title", ""), "quartile": q, "sourceid": r.get("Sourceid", ""),
                                         "categories": r.get("Categories", ""), "file": path.name}
    return out


def main():
    ap = argparse.ArgumentParser(description="Download the CORE and CSRankings venue lists and read the Scimago SJR file.")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    c, k, s = core(a.refresh), csrankings(a.refresh), sjr()
    write_json(JSON_DIR / "ranks.json", {"core_edition": CORE_EDITION, "core": c, "csrankings": k,
                                         "sjr_journals": len(s)})
    (RAW / "sjr.json").write_text(json.dumps(s))
    print(f"CORE {CORE_EDITION}: {len(c)} conferences; CSRankings: {len(k)} venue names; SJR: {len(s)} ISSNs")


if __name__ == "__main__":
    main()
