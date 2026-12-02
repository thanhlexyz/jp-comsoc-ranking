import argparse
import csv
import gzip
import hashlib
import json
import re

from common import CSV_DIR, WORK, norm, read_csv
from fetch_homepages import SKIP, stream_of
from fetch_impact import get

TYPES = {"article", "book-chapter", "letter", "review"}


def main():
    ap = argparse.ArgumentParser(description="Add papers OpenAlex lists under each listed researcher's ORCID that dblp lacks (-> orcid_papers.csv).")
    ap.parse_args()
    venues = {r["stream"]: r for r in read_csv("venues.csv")}
    known_doi, known_title = set(), set()
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d.get("doi"):
                known_doi.add(d["doi"].lower().replace("https://doi.org/", ""))
            known_title.add(norm(d["title"].rstrip(".")))
    for r in read_csv("homepage_papers.csv"):
        known_title.add(norm(r["title"].rstrip(".")))
        if r["doi"]:
            known_doi.add(r["doi"].lower())
    rows, total = [], 0
    for person in read_csv("roster.csv"):
        if person["approved"] != "yes" or not person["orcid"]:
            continue
        parts = norm(person["name"]).split()
        surname, given = parts[-1], parts[0]
        me = lambda n: surname in norm(n).split() and given in norm(n).split()
        works, cursor = [], "*"
        while cursor:
            d = get({"filter": f"author.orcid:https://orcid.org/{person['orcid']}", "per-page": 200, "cursor": cursor,
                     "select": "id,doi,title,publication_year,authorships,primary_location,biblio,type"},
                    f"orcid/{person['orcid']}_{hashlib.md5(cursor.encode()).hexdigest()[:12]}")
            works += d.get("results") or []
            cursor = (d.get("meta") or {}).get("next_cursor") if d.get("results") else None
        added = 0
        for w in works:
            title = (w.get("title") or "").strip()
            src = ((w.get("primary_location") or {}).get("source") or {})
            if not title or w.get("type") not in TYPES or not w.get("publication_year"):
                continue
            if src.get("type") in (None, "repository", "ebook platform") or re.search(r"repository|arxiv|ssrn|preprint|research square", src.get("display_name") or "", re.I):
                continue
            if SKIP.search(f"{src.get('display_name') or ''} {title}"):
                continue
            names = [a["author"]["display_name"] for a in w.get("authorships") or []]
            if sum(1 for n in names if me(n)) != 1:
                continue
            doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            if (doi and doi in known_doi) or norm(title.rstrip(".")) in known_title:
                continue
            s, v = stream_of(w, "", venues)
            b = w.get("biblio") or {}
            rows.append({"slug": person["slug"], "stream": s,
                         "venue": v["acronym"].upper() if v and v["kind"] == "conference" else src.get("display_name") or "",
                         "year": w["publication_year"], "title": title, "authors": "; ".join(person["name"] if me(n) else n for n in names),
                         "pages": f"{b['first_page']}-{b['last_page']}" if b.get("first_page") and b.get("last_page") else "", "doi": doi,
                         "kind": "Article" if src.get("type") == "journal" else "Inproceedings", "source_url": f"https://orcid.org/{person['orcid']}"})
            known_title.add(norm(title.rstrip(".")))
            if doi:
                known_doi.add(doi)
            added += 1
        total += added
        print(f"{person['slug']}: {len(works)} OpenAlex works, {added} added", flush=True)
    with (CSV_DIR / "orcid_papers.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "stream", "venue", "year", "title", "authors", "pages", "doi", "kind", "source_url"])
        w.writeheader()
        w.writerows(rows)
    print(f"{total} papers added in total")


if __name__ == "__main__":
    main()
