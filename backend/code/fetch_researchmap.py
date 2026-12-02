import argparse
import csv
import gzip
import html
import json
import re

from common import CSV_DIR, RAW, WORK, fetch, norm, read_csv
from fetch_homepages import SKIP, stream_of, work_by_doi, work_by_title
from fetch_kaken import JA

TYPES = {"scientific_journal", "international_conference_proceedings"}


def kaken_hits(name):
    path = RAW / "kaken" / f"{norm(name).replace(' ', '_')}.html.gz"
    if not path.exists():
        return []
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", gzip.decompress(path.read_bytes()).decode("utf-8", "replace"), flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    return [{"name": m.group(1).strip(), "id": m.group(2), "aff": m.group(3).strip()} for m in
            re.finditer(r"\d+\. ([A-Z][A-Za-z' .-]+?) \S+ \S* ?\((\d{8})\) Affiliation \(Current\) (.+?) (?:Review Section|Affiliation \(based|Keywords|# of)", t)]


def permalink(person, inst):
    want = sorted(norm(person["name"]).replace("-", " ").split())
    hits = [h for h in kaken_hits(person["name"]) if sorted(norm(h["name"]).replace("-", " ").split()) == want]
    hits = [h for h in hits if any(ja in h["aff"] and JA[ja] == inst for ja in JA)]
    if len(hits) != 1:
        return None, f"{len(hits)} KAKEN records"
    p = fetch(f"https://nrid.nii.ac.jp/en/nrid/10000{hits[0]['id']}/", f"kaken/nrid/{hits[0]['id']}.html", max_age=30)
    links = sorted(set(re.findall(r'href="https://researchmap\.jp/([A-Za-z0-9_.-]+)/\?lang', (p or b"").decode("utf-8", "replace"))))
    return (links[0], f"KAKEN {hits[0]['id']}") if len(links) == 1 else (None, "no researchmap link on KAKEN")


def items_of(link):
    out, start = [], 1
    while True:
        d = fetch(f"https://api.researchmap.jp/{link}/published_papers?limit=100&start={start}", f"researchmap/{link}_{start}.json", max_age=30)
        d = json.loads(d) if d else {}
        out += d.get("items") or []
        if not (d.get("_links") or {}).get("next"):
            return out
        start += 100


def main():
    ap = argparse.ArgumentParser(description="Add peer-reviewed papers listed on each researcher's researchmap page (found through the researchmap link of their KAKEN record) that no other source has (-> researchmap_papers.csv).")
    ap.parse_args()
    venues = {r["stream"]: r for r in read_csv("venues.csv")}
    posts = {}
    for p in read_csv("posts.csv"):
        posts.setdefault(p["slug"], p["institution"])
    known_doi, known_title = set(), set()
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d.get("doi"):
                known_doi.add(d["doi"].lower().replace("https://doi.org/", ""))
            known_title.add(norm(d["title"].rstrip(".")))
    for r in read_csv("homepage_papers.csv") + read_csv("orcid_papers.csv"):
        known_title.add(norm(r["title"].rstrip(".")))
        if r["doi"]:
            known_doi.add(r["doi"].lower())
    links = {r["slug"]: r for r in read_csv("researchmap.csv")}
    rows, report = [], []
    try:
        collect(read_csv("roster.csv"), links, posts, venues, known_doi, known_title, rows, report)
    except SystemExit as e:
        print(e, flush=True)
    write(links, rows)


def collect(roster, links, posts, venues, known_doi, known_title, rows, report):
    for person in roster:
        if person["approved"] != "yes" or person.get("honorary") == "yes":
            continue
        slug = person["slug"]
        if slug in links:
            link = links[slug]["permalink"]
        else:
            link, why = permalink(person, posts.get(slug, ""))
            links[slug] = {"slug": slug, "permalink": link or "", "source": why}
        if not link:
            continue
        parts = norm(person["name"]).split()
        surname, given = parts[-1], parts[0]
        me = lambda n: surname in norm(n).split() and given in norm(n).split()
        items = items_of(link)
        added = 0
        for it in items:
            title = ((it.get("paper_title") or {}).get("en") or "").strip()
            pub = ((it.get("publication_name") or {}).get("en") or (it.get("publication_name") or {}).get("ja") or "")
            doi = ((it.get("identifiers") or {}).get("doi") or [""])[0].lower()
            if not title or re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", title) or it.get("published_paper_type") not in TYPES or it.get("referee") is False or SKIP.search(f"{pub} {title}"):
                continue
            if person["dblp_pids"] and ((doi and doi in known_doi) or norm(title.rstrip(".")) in known_title):
                continue
            w = work_by_doi(doi) if doi else work_by_title(title)
            if not w:
                continue
            src = ((w.get("primary_location") or {}).get("source") or {})
            if w.get("type") not in ("article", "conference-paper") or src.get("type") in (None, "repository", "ebook platform") or re.search(r"repository|arxiv|ssrn|preprint|research square", src.get("display_name") or "", re.I):
                continue
            names = [a["author"]["display_name"] for a in w.get("authorships") or []]
            wdoi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            wt = (w.get("title") or "").strip()
            if sum(1 for n in names if me(n)) != 1 or not w.get("publication_year") or person["dblp_pids"] and ((wdoi and wdoi in known_doi) or norm(wt.rstrip(".")) in known_title):
                continue
            s, v = stream_of(w, "", venues)
            b = w.get("biblio") or {}
            rows.append({"slug": slug, "stream": s, "venue": v["acronym"].upper() if v and v["kind"] == "conference" else src.get("display_name") or "",
                         "year": w["publication_year"], "title": wt, "authors": "; ".join(person["name"] if me(n) else n for n in names),
                         "pages": f"{b['first_page']}-{b['last_page']}" if b.get("first_page") and b.get("last_page") else "", "doi": wdoi,
                         "kind": "Article" if src.get("type") == "journal" else "Inproceedings", "source_url": f"https://researchmap.jp/{link}", "orcids": "; ".join(((a.get("author") or {}).get("orcid") or "").replace("https://orcid.org/", "") for a in w.get("authorships") or []), "oa_source": ((w.get("primary_location") or {}).get("source") or {}).get("id", "").split("/")[-1]})
            known_title.add(norm(wt.rstrip(".")))
            if wdoi:
                known_doi.add(wdoi)
            added += 1
        report.append(f"{slug} ({link}): {len(items)} researchmap papers, {added} added")
        print(report[-1], flush=True)


def write(links, rows):
    with (CSV_DIR / "researchmap.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "permalink", "source"])
        w.writeheader()
        w.writerows(sorted(links.values(), key=lambda r: r["slug"]))
    with (CSV_DIR / "researchmap_papers.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "stream", "venue", "year", "title", "authors", "pages", "doi", "kind", "source_url", "orcids", "oa_source"])
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(1 for r in links.values() if r['permalink'])} researchmap pages, {len(rows)} papers added")


if __name__ == "__main__":
    main()
