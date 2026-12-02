import argparse
import hashlib
import json
import urllib.parse

from common import JSON_DIR, SITE_DATA, fetch
from fetch_impact import get


def ymd(parts):
    p = (parts or [[None]])[0]
    if not p or not p[0]:
        return ""
    return "-".join([f"{p[0]:04d}"] + [f"{x:02d}" for x in p[1:3]])


def event_start(doi):
    d = fetch(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}", f"crossref/{hashlib.md5(doi.encode()).hexdigest()[:16]}.json",
              headers={"User-Agent": "research-statistics-script"})
    try:
        m = json.loads(d or b"{}").get("message") or {}
    except ValueError:
        return ""
    return ymd(((m.get("event") or {}).get("start") or {}).get("date-parts"))


def main():
    ap = argparse.ArgumentParser(description="Date of every listed paper: a conference paper takes its conference's start date (Crossref event of one DOI per venue and year), otherwise the publication date from OpenAlex (-> dates.json). Run after make data, then make data again.")
    ap.parse_args()
    papers = json.loads((SITE_DATA / "papers.json").read_text()) + json.loads((SITE_DATA / "others.json").read_text())
    path = JSON_DIR / "dates.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    events, pub = old.get("events", {}), old.get("published", {})
    groups = {}
    for p in papers:
        if p.get("kind") != "journal" and p.get("doi"):
            groups.setdefault(f"{p.get('venue_slug') or p['venue']}|{p['year']}", []).append(p["doi"].lower())
    for g, dois in sorted(groups.items()):
        if g in events:
            continue
        for doi in sorted(set(dois))[:2]:
            e = event_start(doi)
            if e and abs(int(e[:4]) - int(g.split("|")[1])) <= 1:
                events[g] = e
                break
        else:
            events[g] = ""
    todo = sorted({p["doi"].lower() for p in papers if p.get("doi")} - set(pub))
    for k in range(0, len(todo), 50):
        part = todo[k:k + 50]
        d = get({"filter": "doi:" + "|".join(part), "per-page": 50, "select": "doi,publication_date"}, f"dates/{hashlib.md5('|'.join(part).encode()).hexdigest()[:16]}")
        for w in d.get("results") or []:
            pub[(w.get("doi") or "").lower().replace("https://doi.org/", "")] = w.get("publication_date") or ""
        for x in part:
            pub.setdefault(x, "")
        if k % 5000 == 0:
            print(f"{k} of {len(todo)} DOIs", flush=True)
            path.write_text(json.dumps({"events": events, "published": pub}))
    path.write_text(json.dumps({"events": events, "published": pub}))
    print(f"{sum(1 for v in events.values() if v)} of {len(events)} conference years with a start date; {sum(1 for v in pub.values() if v)} of {len(pub)} DOIs with a publication date")


if __name__ == "__main__":
    main()
