import argparse
import csv
import json
import re

from common import CSV_DIR, fetch, pids, read_csv, sparql

SKIP_HOST = re.compile(r"scholar\.google|ieeexplore|dl\.acm|orcid\.org|dblp|linkedin|twitter|x\.com|facebook|researchgate|scopus|webofscience|publons|"
                       r"semanticscholar|wikidata|wikipedia|zbmath|mathgenealogy|github\.com/?$|loop\.frontiersin|ssrn|isni|viaf|kaken|nrid|jglobal", re.I)


def dblp_links(people):
    out = {}
    pid_of = {p: r["slug"] for r in people for p in pids(r["dblp_pids"])}
    keys = sorted(pid_of)
    for k in range(0, len(keys), 40):
        vals = " ".join(f"<https://dblp.org/pid/{p}>" for p in keys[k:k + 40])
        rows = sparql("SELECT ?s ?p ?o WHERE { VALUES ?s { " + vals + " } ?s ?p ?o . FILTER(?p IN (dblp:homepage, dblp:webpage, dblp:orcid)) }",
                      f"dblp/pages_{k}.json", max_age=30)
        for r in rows:
            out.setdefault(pid_of[r["s"].split("/pid/")[-1]], []).append((r["p"].split("#")[-1], r["o"]))
    return out


def orcid_urls(orcid):
    d = fetch(f"https://pub.orcid.org/v3.0/{orcid}/researcher-urls", f"orcid/urls_{orcid}.json", headers={"Accept": "application/json"}, max_age=30)
    d = json.loads(d) if d else {}
    return [(u.get("url-name") or "", (u.get("url") or {}).get("value", "")) for u in d.get("researcher-url") or []]


def researchmap_urls(link):
    d = fetch(f"https://api.researchmap.jp/{link}", f"researchmap/profile_{link}.json", max_age=30)
    d = json.loads(d) if d else {}
    urls = [(x.get("label") or "", x.get("@id") or "") for x in d.get("see_also") or []]
    ids = (d.get("identifiers") or {}).get("orc_id") or []
    return urls, ids[0] if ids else ""


def main():
    ap = argparse.ArgumentParser(description="Collect each researcher's own pages (dblp person record, ORCID researcher URLs, researchmap profile) into pages.csv, and fill missing ORCIDs in roster.csv from dblp and researchmap.")
    ap.parse_args()
    roster = read_csv("roster.csv")
    people = [r for r in roster if r["approved"] == "yes" and r.get("honorary") != "yes"]
    rmap = {r["slug"]: r["permalink"] for r in read_csv("researchmap.csv") if r["permalink"]}
    dl = dblp_links(people)
    rows, filled = [], 0
    for r in people:
        s = r["slug"]
        found = []
        orcids = {o.split("/")[-1] for p, o in dl.get(s, []) if p == "orcid"}
        for p, o in dl.get(s, []):
            if p in ("homepage", "webpage"):
                found.append((o, f"dblp {p}"))
        if s in rmap:
            urls, oid = researchmap_urls(rmap[s])
            found += [(u, f"researchmap {lab}".strip()) for lab, u in urls]
            if oid:
                orcids.add(oid)
        if not r["orcid"] and len(orcids) == 1:
            r["orcid"] = orcids.pop()
            r["notes"] += f"; ORCID {r['orcid']} from the dblp person record or researchmap profile (2026-12-02)"
            filled += 1
        if r["orcid"]:
            found += [(u, f"ORCID {name}".strip()) for name, u in orcid_urls(r["orcid"])]
        if r["homepage"]:
            found.append((r["homepage"], "roster"))
        seen = set()
        for u, via in found:
            u = u.strip()
            if not u.startswith("http") or SKIP_HOST.search(u) or u.rstrip("/") in seen:
                continue
            seen.add(u.rstrip("/"))
            rows.append({"slug": s, "url": u, "found_via": via})
    with (CSV_DIR / "pages.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "url", "found_via"])
        w.writeheader()
        w.writerows(rows)
    with (CSV_DIR / "roster.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(roster[0].keys()), lineterminator="\r\n")
        w.writeheader()
        w.writerows(roster)
    print(f"{len(rows)} pages for {len({x['slug'] for x in rows})} of {len(people)} researchers; {filled} ORCIDs filled")


if __name__ == "__main__":
    main()
