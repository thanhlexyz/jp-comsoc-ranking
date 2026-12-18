import argparse
import csv
import gzip
import hashlib
import html
import json
import re
import subprocess
import time

from common import CSV_DIR, RAW, WORK, fetch, norm, read_csv
from fetch_impact import get

DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>,;]+[^\s\"<>,;.)]")
QUOTED = re.compile(r"[\"“”‘’'`]{1,2}([^\"“”]{20,260}?)[,.]?[\"“”’']{1,2}")
SKIP = re.compile(r"workshop|\bWK\b|poster|demo|phd forum|doctoral|invited talk|keynote|tutorial|under review|in review|under submission|in submission|to be submitted|"
                  r"submitted|under preparation|in preparation|manuscript|preprint|arxiv|panel|seminar|lecture(?!\s+notes)|patent|特許|チュートリアル|\bWO[- ]?\d|"
                  r"technical report|tech\. ?rep|技術研究報告|研究報告|講演論文集|大会|annual meeting|全国大会|ieice technical|ieice (?:society|general) conference|society conference|general conference", re.I)


def rendered(url, name):
    path = RAW / (name + ".gz")
    if path.exists() and time.time() - path.stat().st_mtime < 7 * 86400:
        return gzip.decompress(path.read_bytes())
    out = subprocess.run(["chromium", "--headless", "--disable-gpu", "--virtual-time-budget=20000", "--dump-dom", url],
                         capture_output=True, timeout=180).stdout
    if out:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(out))
    return out or None


def text_of(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    t = re.sub(r"<br\s*/?>|</li>|</p>|</div>|</tr>|</h\d>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return [re.sub(r"\s+", " ", x).strip() for x in t.split("\n")]


def structured(page):
    out = []
    for kind, title, authors, venue in re.findall(r'<span class="badge[^"]*">([^<]*)</span><span class="title">(.*?)</span>.*?<span class="pub-authors">(.*?)</span></span>\s*—\s*(.*?)<span class="acts">', page, re.S):
        if html.unescape(kind).strip() in ("Journal", "Int'l conference"):
            plain = lambda x: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip(" ,")
            out.append(f'{plain(authors)}, "{plain(title)}", {plain(venue)}.')
    return out


def entries(lines):
    out, cur = [], ""
    for line in lines:
        if not line:
            if cur:
                out.append(cur)
            cur = ""
            continue
        cur = f"{cur} {line}".strip()
        if DOI.search(line) or re.search(r"\b(19|20)\d\d\b[^\w]*$", line) or line.endswith((".", "]", ")")):
            out.append(cur)
            cur = ""
    if cur:
        out.append(cur)
    return [e for e in out if len(e) > 40]


def work_by_doi(doi):
    d = get({"filter": f"doi:https://doi.org/{doi.lower()}", "per-page": 1, "select": "id,doi,title,publication_year,authorships,primary_location,biblio,type"},
            f"homepage/doi_{re.sub(r'[^a-z0-9]+', '_', doi.lower())[:120]}")
    r = d.get("results") or []
    return r[0] if r else None


def work_by_title(title):
    d = get({"filter": f"title.search:{title.replace(',', ' ').replace(':', ' ')}", "per-page": 5,
             "select": "id,doi,title,publication_year,authorships,primary_location,biblio,type"},
            f"homepage/title_{re.sub(r'[^a-z0-9]+', '_', norm(title))[:120]}")
    for r in d.get("results") or []:
        if norm(r.get("title") or "") == norm(title.rstrip(".")):
            return r
    return None


def stream_of(work, entry, venues):
    src = ((work.get("primary_location") or {}).get("source") or {})
    issns = set(src.get("issn") or [])
    for s, v in venues.items():
        if v["issn"] and set(v["issn"].split(";")) & issns:
            return s, v
    name = src.get("display_name") or ""
    best = None
    for s, v in venues.items():
        if v["kind"] != "conference":
            continue
        for acr in {v["acronym"].upper(), v["core_acronym"].replace("IEEE ", "").replace("ACM ", "")}:
            if acr and len(acr) >= 3 and acr.upper() == acr and re.search(r"(?<![A-Za-z])" + re.escape(acr) + r"(?![A-Za-z])", name):
                if best is None or len(acr) > best[0]:
                    best = (len(acr), s, v)
    if best:
        return best[1], best[2]
    key = norm(re.sub(r"\(.*?\)", "", name))
    for s, v in venues.items():
        if key and norm(re.sub(r"\(.*?\)", "", v["title"])) == key:
            return s, v
    return "homepage/" + re.sub(r"[^a-z0-9]+", "-", norm(src.get("display_name") or "unknown"))[:60], None


def from_page(e, q, person, me, venues, url):
    names = [re.sub(r"^\W*(\[[^\]]*\]|\d+\.)?\s*", "", n).strip(" .*").removeprefix("and ").strip() for n in re.split(r",\s*|\s+and\s+|\s*&\s*", e[:q.start()])]
    names = [n for n in names if 1 < len(n.split()) <= 5 and not re.search(r"\d", n)]
    years = re.findall(r"\b(?:19|20)\d\d\b", e[q.end():])
    parts = norm(person["name"]).split()
    me = (lambda f: lambda n: f(n) or (parts[-1] in norm(n).split() and norm(n).split()[0] == parts[0][0]))(me)
    if sum(1 for n in names if me(n)) != 1 or not years or len(names) < 2 or re.search(r"et al", e[:q.start()], re.I):
        return None
    after = re.sub(r"\((?:accepted|to appear|in press)\)", "", e[q.end():], flags=re.I).strip(" ,\"”’'")
    m = re.search(r"\(([A-Z][A-Za-z-]{2,15})(?:[ '’]*\d{2,4})?\)", after)
    acr = m.group(1) if m else ""
    venue = acr or after.split(",")[0].strip()
    hit = [(s, v) for s, v in venues.items() if acr and v["kind"] == "conference" and acr.upper() in (v["acronym"].upper(), v["core_acronym"].replace("IEEE ", "").replace("ACM ", "").upper())]
    seg = norm(re.sub(r"\(.*?\)|\b(?:19|20)\d\d\b|^(?:in |proc(?:eedings)?\.? (?:of )?(?:the )?)", "", after.split(",")[0], flags=re.I))
    hit = hit or [(s, v) for s, v in venues.items() if seg and norm(re.sub(r"\(.*?\)", "", v["title"])) == seg]
    stream = hit[0][0] if len(hit) == 1 else "homepage/" + re.sub(r"[^a-z0-9]+", "-", norm(venue))[:60]
    journal = re.search(r"journal|transactions|letters|magazine|access\b", after.split(",")[0], re.I)
    return {"slug": person["slug"], "stream": stream, "venue": acr or venue, "year": years[0], "title": q.group(1).strip(" ,."),
            "authors": "; ".join(person["name"] if me(n) else n for n in names), "pages": "", "doi": "",
            "kind": "Article" if journal else "Inproceedings", "source_url": url, "orcids": "", "oa_source": ""}


def main():
    ap = argparse.ArgumentParser(description="Add papers listed on researchers' own publication pages that dblp lacks (homepage_lists.csv -> homepage_papers.csv), with authors from OpenAlex.")
    ap.add_argument("--only", nargs="*", help="slugs to read again; other people's rows are kept")
    a = ap.parse_args()
    venues = {r["stream"]: r for r in read_csv("venues.csv")}
    roster = {r["slug"]: r for r in read_csv("roster.csv")}
    known_doi, known_title = set(), set()
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            if d.get("doi"):
                known_doi.add(d["doi"].lower().replace("https://doi.org/", ""))
            known_title.add(norm(d["title"].rstrip(".")))
    rows, report, first, mine = [], [], {}, set()
    if a.only:
        rows = [r for r in read_csv("homepage_papers.csv") if r["slug"] not in a.only]
    for h in read_csv("homepage_lists.csv"):
        slug, url = h["slug"], h["url"]
        if a.only and slug not in a.only:
            continue
        person = roster[slug]
        parts = norm(person["name"]).split()
        surname, given = parts[-1], parts[0]
        me = lambda n: surname in norm(n).split() and given in norm(n).split()
        name = f"homepages/{slug}.html" if url == first.setdefault(slug, url) else f"homepages/{slug}_{hashlib.md5(url.encode()).hexdigest()[:8]}.html"
        page = rendered(url, name) if h.get("render") == "yes" else fetch(url, name, max_age=7, headers={"User-Agent": "Mozilla/5.0"})
        if not page:
            print(f"{slug}: page not read")
            continue
        added = seen = skipped = unmatched = paged = 0
        body = page.decode("utf-8", "replace")
        for e in structured(body) or entries(text_of(body)):
            if SKIP.search(e):
                skipped += 1
                continue
            m = DOI.search(e)
            w = work_by_doi(m.group(0)) if m else None
            if w is None:
                q = QUOTED.search(e)
                w = work_by_title(q.group(1)) if q else None
            if w is None:
                row = from_page(e, q, person, me, venues, url) if q else None
                if row and norm(row["title"].rstrip(".")) not in known_title and (slug, norm(row["title"].rstrip("."))) not in mine:
                    rows.append(row)
                    mine.add((slug, norm(row["title"].rstrip("."))))
                    added += 1
                    paged += 1
                else:
                    unmatched += 1
                continue
            src = ((w.get("primary_location") or {}).get("source") or {})
            if SKIP.search(src.get("display_name") or ""):
                skipped += 1
                continue
            if w.get("type") not in ("article", "conference-paper") or src.get("type") == "repository" or re.search(r"repository|arxiv|repositor|irdb|ssrn|preprint", src.get("display_name") or "", re.I):
                skipped += 1
                continue
            names = [a["author"]["display_name"] for a in w.get("authorships") or []]
            if sum(1 for n in names if me(n)) != 1 or not w.get("publication_year"):
                unmatched += 1
                continue
            doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            if (doi and doi in known_doi) or norm((w.get("title") or "").rstrip(".")) in known_title:
                seen += 1
                continue
            if (slug, norm((w.get("title") or "").rstrip("."))) in mine:
                continue
            s, v = stream_of(w, e, venues)
            b = w.get("biblio") or {}
            pages = f"{b['first_page']}-{b['last_page']}" if b.get("first_page") and b.get("last_page") else ""
            authors = [person["name"] if me(n) else n for n in names]
            rows.append({"slug": slug, "stream": s, "venue": (v or {}).get("acronym", "").upper() if v and v["kind"] == "conference" else ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or "",
                         "year": w.get("publication_year") or "", "title": w.get("title") or "", "authors": "; ".join(authors), "pages": pages,
                         "doi": doi, "kind": "Article" if (v or {}).get("kind") == "journal" or w.get("type") == "article" and not v else "Inproceedings",
                         "source_url": url, "orcids": "; ".join(((a.get("author") or {}).get("orcid") or "").replace("https://orcid.org/", "") for a in w.get("authorships") or []), "oa_source": ((w.get("primary_location") or {}).get("source") or {}).get("id", "").split("/")[-1]})
            mine.add((slug, norm((w.get("title") or "").rstrip("."))))
            added += 1
        report.append(f"{slug}: {added} added ({paged} from the page text alone), {seen} already in dblp, {skipped} skipped (workshop, poster, talk, unpublished), {unmatched} not found in OpenAlex")
    with (CSV_DIR / "homepage_papers.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "stream", "venue", "year", "title", "authors", "pages", "doi", "kind", "source_url", "orcids", "oa_source"])
        w.writeheader()
        w.writerows(rows)
    print("\n".join(report))


if __name__ == "__main__":
    main()
