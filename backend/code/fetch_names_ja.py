import argparse
import csv
import html
import re
import urllib.parse

from common import CSV_DIR, fetch, norm, read_csv

ROW = re.compile(r"\d+\. ((?:[A-Za-z'.\-]+ )+)((?:[^\sA-Za-z()]+ ?)+)\((\d{8})\) Affiliation \(Current\) (.+?) (?:Review Section|Affiliation \(based|Keywords|# of)")


def kaken(name):
    url = "https://nrid.nii.ac.jp/en/search/?" + urllib.parse.urlencode({"kw": name})
    page = fetch(url, f"kaken/{norm(name).replace(' ', '_')}.html")
    if not page:
        return []
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page.decode("utf-8", "replace"), flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    return [{"roman": m.group(1).strip(), "ja": m.group(2).strip(), "id": m.group(3), "aff": m.group(4)} for m in ROW.finditer(t)]


def roman(n):
    t = norm(n).replace("-", " ")
    for a, b in (("ou", "o"), ("uu", "u"), ("oo", "o"), ("oh", "o")):
        t = t.replace(a, b)
    return sorted(t.split())


def main():
    ap = argparse.ArgumentParser(description="Japanese names of listed researchers from KAKEN (name and current institution must match).")
    ap.add_argument("--nict-roster", help="the nict-rankings roster.csv with a name_ja column")
    a = ap.parse_args()
    insts = read_csv("institutions.csv")
    ja_of = {r["key"]: re.sub(r"（.*?）", "", r["name_ja"]) for r in insts if r.get("name_ja")}
    cur = {}
    for p in read_csv("posts.csv"):
        cur.setdefault(p["slug"], p)
    have = {r["slug"]: r for r in read_csv("names_ja.csv")}
    extra = {}
    if a.nict_roster:
        with open(a.nict_roster, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("name_ja") and re.search(r"[぀-ヿ一-鿿]", r["name_ja"]):
                    extra[r["slug"]] = r["name_ja"]
    out = dict(have)
    found = 0
    for r in read_csv("roster.csv"):
        s = r["slug"]
        if r["approved"] != "yes" or s in out:
            continue
        inst = cur.get(s, {}).get("institution", "")
        want = roman(r["name"])
        hits = [h for h in kaken(r["name"]) if roman(h["roman"]) == want
                and ja_of.get(inst) and ja_of[inst] in h["aff"].split(",")[0]]
        if len(hits) == 1 and re.search(r"[぀-ヿ一-鿿]", hits[0]["ja"]):
            out[s] = {"slug": s, "name_ja": hits[0]["ja"], "source": f"KAKEN researcher {hits[0]['id']}"}
            found += 1
        elif s in extra:
            out[s] = {"slug": s, "name_ja": extra[s], "source": "nict-rankings roster (name_ja)"}
            found += 1
    with (CSV_DIR / "names_ja.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "name_ja", "source"])
        w.writeheader()
        w.writerows(sorted(out.values(), key=lambda x: x["slug"]))
    print(f"{found} new Japanese names, {len(out)} in total")


if __name__ == "__main__":
    main()
