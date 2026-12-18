import csv
import datetime
import gzip
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_DIR = ROOT / "backend" / "data" / "csv"
JSON_DIR = ROOT / "backend" / "data" / "json"
RAW = ROOT / "backend" / "data" / "raw"
WORK = ROOT / "backend" / "work"
SITE_DATA = ROOT / "frontend" / "data"
CONTENT = ROOT / "frontend" / "content"

FIRST_YEAR = 1970
TODAY = datetime.date.today()
LAST_YEAR = TODAY.year
CORE_EDITION = "ICORE2026"
CORE_OK = ("A*", "A", "B")
NETWORK_FIELDS = ("4606", "4006")
USER_AGENT = "jp-comsoc-ranking/0.1 (research statistics script)"
DBLP_SPARQL = "https://sparql.dblp.org/sparql"
PREFIX = "PREFIX dblp: <https://dblp.org/rdf/schema#> PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#> "
WORKSHOP = re.compile(r"workshop|wksp|\bws\b|companion|poster|demo|doctoral|adjunct|extended abstract", re.I)
SHORT_TITLE = re.compile(r"^(demo|demonstration|poster|poster abstract|work-in-progress|wip)\b", re.I)
MIN_PAGES = 4
VENUE_MIN_PAGES = {"conf/infocom": [(2019, 10), (0, 9)], "conf/icra": [(0, 6)], "conf/iros": [(0, 6)], "conf/ccnc": [(0, 2)]}


def page_count(pages):
    m = re.fullmatch(r"(?:[a-z]*\d*:)?(\d+)\s*-\s*(?:[a-z]*\d*:)?(\d+)", (pages or "").strip(), re.I)
    return int(m.group(2)) - int(m.group(1)) + 1 if m else None


def min_pages(stream, year):
    for since, n in VENUE_MIN_PAGES.get(stream, []):
        if year >= since:
            return n
    return MIN_PAGES


def read_csv(name):
    path = CSV_DIR / name
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(name, rows, fields):
    path = CSV_DIR / name
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def fetch(url, name, refresh=False, headers=None, max_age=None):
    path = RAW / (name + ".gz")
    old = path.exists() and max_age is not None and time.time() - path.stat().st_mtime > max_age * 86400
    if path.exists() and not refresh and not old:
        return gzip.decompress(path.read_bytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"  downloading {name}", file=sys.stderr)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                data = r.read()
            err = None
            break
        except urllib.error.HTTPError as e:
            err = e
            if e.code in (403, 404, 410):
                break
            time.sleep(5 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
            time.sleep(5 * (attempt + 1))
    if err:
        print(f"  warning: could not download {name}: {err}", file=sys.stderr)
        return gzip.decompress(path.read_bytes()) if path.exists() else None
    path.write_bytes(gzip.compress(data))
    time.sleep(1)
    return data


def sparql(query, name, refresh=False, max_age=None):
    data = fetch(f"{DBLP_SPARQL}?{urllib.parse.urlencode({'query': PREFIX + query})}", name, refresh,
                 {"Accept": "application/sparql-results+json"}, max_age)
    if not data:
        return []
    return [{k: v["value"] for k, v in row.items()} for row in json.loads(data)["results"]["bindings"]]


def dblp_name(name):
    return re.sub(r"\s+\d{4}$", "", name)


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def slugify(s):
    return norm(s).replace(" ", "-")


def pids(cell):
    return [p.strip() for p in (cell or "").split(";") if p.strip()]


def roster():
    return [r for r in read_csv("roster.csv") if r["approved"] == "yes"]


def institutions():
    return {r["key"]: r for r in read_csv("institutions.csv")}


def posts():
    out = {}
    for r in read_csv("posts.csv"):
        out.setdefault(r["slug"], []).append(r)
    return out



def accepted_papers():
    by_name = {}
    for r in roster():
        ps = pids(r["dblp_pids"])
        if ps:
            by_name[norm(r["name"])] = ps[0]
    out = []
    for r in read_csv("accepted.csv"):
        names = [a.strip() for a in r["authors"].split(";") if a.strip()]
        out.append({"key": f"accepted/{r['stream']}/{r['year']}/{slugify(r['title'])}", "type": "Article" if r["stream"].startswith("journals/") else "Inproceedings",
                    "title": r["title"], "year": int(r["year"]), "venue": r["venue"], "streams": [r["stream"]],
                    "toc": "", "doi": r["source_url"].split("doi.org/")[1].lower() if "doi.org/" in r["source_url"] else "", "pages": r["pages"], "n": len(names), "source": r["source_url"],
                    "authors": [{"name": a, "pid": by_name.get(norm(a), "")} for a in names]})
    people = roster()
    owner = {r["slug"]: (pids(r["dblp_pids"]) or ["slug:" + r["slug"]])[0] for r in people}
    by_orcid = {r["orcid"]: owner[r["slug"]] for r in people if r["orcid"]}
    name_of = {r["slug"]: norm(r["name"]) for r in people}
    merged = {}
    for r in read_csv("homepage_papers.csv") + read_csv("orcid_papers.csv") + read_csv("researchmap_papers.csv"):
        if not r["year"]:
            continue
        names = [a.strip() for a in r["authors"].split(";") if a.strip()]
        ids = [x.strip() for x in (r.get("orcids") or "").split(";")]
        k = re.sub(r"[^a-z0-9]", "", norm(r["title"]))
        if k in merged:
            hit = [a for a in merged[k]["authors"] if norm(a["name"]) == name_of[r["slug"]] and not a["pid"]]
            if hit:
                hit[0]["pid"] = owner[r["slug"]]
            continue
        merged[k] = {"key": f"{'orcid' if 'orcid.org' in r['source_url'] else 'researchmap' if 'researchmap.jp' in r['source_url'] else 'homepage'}/{r['slug']}/{r['year']}/{slugify(r['title'])}", "type": r["kind"],
                     "title": r["title"], "year": int(r["year"]), "venue": r["venue"], "streams": [r["stream"]],
                     "toc": "", "doi": r["doi"], "pages": r["pages"], "n": len(names), "source": r["source_url"], "oa_source": r.get("oa_source") or "",
                     "authors": [{"name": a, "pid": owner[r["slug"]] if norm(a) == name_of[r["slug"]] else by_orcid.get(ids[i] if i < len(ids) else "", "")}
                                 for i, a in enumerate(names)]}
    out += merged.values()
    return out


def openreview_records():
    out = {}
    d = RAW / "openreview"
    if not d.exists():
        return out
    for f in sorted(d.glob("*.json")):
        out[f.stem] = json.loads(f.read_text())
    return out


def openreview_papers(people):
    streams = {"iclr": "conf/iclr", "neurips": "conf/nips", "icml": "conf/icml"}
    names = {"iclr": "ICLR", "neurips": "NeurIPS", "icml": "ICML"}
    first_pid = {r["slug"]: (pids(r["dblp_pids"]) or [""])[0] for r in people}
    hidden = {r["forum"] for r in read_csv("hidden_submissions.csv")}
    out = {}
    for slug, rec in openreview_records().items():
        users = set(rec.get("usernames", []))
        for n in rec.get("notes", []):
            if n["track"] != "main" or n["status"] != "accepted" or not n["title"] or n["forum"] in hidden:
                continue
            k = (n["year"], norm(n["title"]))
            p = out.get(k)
            if not p:
                p = out[k] = {"key": f"openreview/{n['forum']}", "type": "Inproceedings", "title": n["title"], "year": n["year"],
                              "venue": names[n["conf"]], "streams": [streams[n["conf"]]], "toc": "", "doi": "", "pages": "",
                              "n": len(n["authors"]), "source": f"https://openreview.net/forum?id={n['forum']}",
                              "authors": [{"name": a, "pid": ""} for a in n["authors"]]}
            for i, aid in enumerate(n.get("authorids") or []):
                if aid in users and i < len(p["authors"]):
                    p["authors"][i]["pid"] = first_pid.get(slug, "")
    return list(out.values())
