import argparse
import collections
import gzip
import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from common import JSON_DIR, RAW, WORKSHOP, read_csv, sparql

API = "https://api.openalex.org/works"
YEARS = (2019, 2023)
SAMPLE = 400
FIELD_SAMPLE = 1000
SOURCES = {"conf/nips": "S4363606243", "conf/icml": "S4306419644", "conf/iclr": "S4306419637"}
OA_RAW = RAW / "openalex"


def get(params, name):
    path = OA_RAW / (name + ".json.gz")
    if path.exists():
        return json.loads(gzip.decompress(path.read_bytes()))
    path.parent.mkdir(parents=True, exist_ok=True)
    key = os.environ.get("OPENALEX_API_KEY")
    url = API + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": "research-statistics-script", **({"Authorization": f"Bearer {key}"} if key else {})}
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as r:
                data = r.read()
            path.write_bytes(gzip.compress(data))
            time.sleep(0.12)
            return json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                sys.exit(f"OpenAlex budget used up at {name}: set OPENALEX_API_KEY (free key) or rerun after midnight UTC; answers so far are cached")
            print(f"  retry {name}: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
        except Exception as e:
            print(f"  retry {name}: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    return {}


def works_of(stream):
    key = stream.replace("/", "_")
    fields = "id,citation_normalized_percentile,primary_topic"
    out = []
    if stream in SOURCES:
        for k in range(SAMPLE // 200):
            d = get({"filter": f"primary_location.source.id:{SOURCES[stream]},publication_year:{YEARS[0]}-{YEARS[1]}", "sample": SAMPLE,
                     "seed": 1, "per-page": 200, "page": k + 1, "select": fields}, f"venue/{key}_s{k}")
            out += d.get("results", [])
        return out
    rows = sparql("SELECT ?doi ?bt WHERE { ?p dblp:publishedInStream <https://dblp.org/streams/" + stream + "> ; dblp:yearOfPublication ?y ; "
                  "dblp:doi ?doi . OPTIONAL { ?p dblp:publishedIn ?bt } FILTER(STR(?y) >= \"" + str(YEARS[0]) + "\" && STR(?y) <= \"" + str(YEARS[1]) + "\") }",
                  f"openalex/dois/{key}.json")
    dois = sorted({r["doi"] for r in rows if not WORKSHOP.search(r.get("bt", ""))})
    random.Random(1).shuffle(dois)
    for k in range(0, min(SAMPLE, len(dois)), 50):
        d = get({"filter": "doi:" + "|".join(dois[k:k + 50]), "per-page": 50, "select": fields}, f"venue/{key}_d{k}")
        out += d.get("results", [])
    return out


def full_stats(stream):
    key = stream.replace("/", "_")
    subs, n, t1, t10 = collections.Counter(), 0, 0, 0
    if stream in SOURCES:
        base = f"primary_location.source.id:{SOURCES[stream]},publication_year:{YEARS[0]}-{YEARS[1]}"
        for g in get({"filter": base, "group_by": "citation_normalized_percentile.is_in_top_1_percent"}, f"full/{key}_t1").get("group_by", []):
            n += g["count"]
            t1 += g["count"] if g["key"] in ("true", True) else 0
        for g in get({"filter": base, "group_by": "citation_normalized_percentile.is_in_top_10_percent"}, f"full/{key}_t10").get("group_by", []):
            t10 += g["count"] if g["key"] in ("true", True) else 0
        names = {}
        for g in get({"filter": base, "group_by": "primary_topic.subfield.id"}, f"full/{key}_sf").get("group_by", []):
            subs[g["key"].split("/")[-1]] += g["count"]
            names[g["key"].split("/")[-1]] = g.get("key_display_name", "")
        return n, t1, t10, subs, names
    rows = sparql("SELECT ?doi ?bt WHERE { ?p dblp:publishedInStream <https://dblp.org/streams/" + stream + "> ; dblp:yearOfPublication ?y ; "
                  "dblp:doi ?doi . OPTIONAL { ?p dblp:publishedIn ?bt } FILTER(STR(?y) >= \"" + str(YEARS[0]) + "\" && STR(?y) <= \"" + str(YEARS[1]) + "\") }",
                  f"openalex/dois/{key}.json")
    dois = sorted({r["doi"] for r in rows if not WORKSHOP.search(r.get("bt", ""))})
    names = {}
    for k in range(0, len(dois), 100):
        d = get({"filter": "doi:" + "|".join(dois[k:k + 100]), "per-page": 100, "select": "id,citation_normalized_percentile,primary_topic"}, f"full/{key}_{k}")
        for w in d.get("results", []):
            c = w.get("citation_normalized_percentile") or {}
            n += 1
            t1 += bool(c.get("is_in_top_1_percent"))
            t10 += bool(c.get("is_in_top_10_percent"))
            sid, nm = subfield(w)
            if sid:
                subs[sid] += 1
                names[sid] = nm
    return n, t1, t10, subs, names


def citing(ids, name):
    by = collections.Counter()
    for k in range(0, len(ids), 50):
        d = get({"filter": "cites:" + "|".join(ids[k:k + 50]), "group_by": "primary_topic.subfield.id"}, f"{name}_c{k}")
        for g in d.get("group_by", []):
            by[g["key"].split("/")[-1]] += g["count"]
    return by


def subfield(w):
    s = ((w.get("primary_topic") or {}).get("subfield") or {})
    return (s.get("id") or "").split("/")[-1], s.get("display_name") or ""


def main():
    ap = argparse.ArgumentParser(description="Citation standing of each counted venue and cross-field influence of each field, from OpenAlex.")
    ap.add_argument("--full", action="store_true", help="every 2019-2023 paper of each venue instead of a 400-paper sample (no per-venue citing counts)")
    a = ap.parse_args()
    old = json.loads((JSON_DIR / "impact.json").read_text()) if (JSON_DIR / "impact.json").exists() else {"venues": {}, "fields": {}}
    venues, names = {}, {}
    for v in read_csv("venues.csv"):
        if v["counted"] != "yes":
            continue
        if a.full:
            n, t1, t10, subs, nm = full_stats(v["stream"])
            names.update(nm)
            if n < 30:
                print(f"{v['stream']}: only {n} works found, skipped", flush=True)
                continue
            home = subs.most_common(1)[0][0] if subs else ""
            prev = old["venues"].get(v["stream"], {})
            venues[v["stream"]] = {"n": n, "top1": round(t1 / n, 4), "top10": round(t10 / n, 4), "home": home,
                                   "home_share": round(subs[home] / max(1, sum(subs.values())), 3),
                                   "cites": prev.get("cites"), "cites_outside": prev.get("cites_outside"), "full": True}
            print(f"{v['stream']}: n {n}, top1 {venues[v['stream']]['top1']}, home {names.get(home, home)}", flush=True)
            continue
        ws = works_of(v["stream"])
        if len(ws) < 30:
            print(f"{v['stream']}: only {len(ws)} works found, skipped", flush=True)
            continue
        subs = collections.Counter()
        for w in ws:
            sid, nm = subfield(w)
            if sid:
                subs[sid] += 1
                names[sid] = nm
        home = subs.most_common(1)[0][0]
        pct = [w.get("citation_normalized_percentile") or {} for w in ws]
        by = citing([w["id"].split("/")[-1] for w in ws], f"venue/{v['stream'].replace('/', '_')}")
        total = sum(by.values())
        venues[v["stream"]] = {"n": len(ws), "top1": round(sum(bool(p.get("is_in_top_1_percent")) for p in pct) / len(ws), 4),
                               "top10": round(sum(bool(p.get("is_in_top_10_percent")) for p in pct) / len(ws), 4),
                               "home": home, "home_share": round(subs[home] / len(ws), 3),
                               "cites": round(total / len(ws), 2), "cites_outside": round((total - by[home]) / len(ws), 2)}
        print(f"{v['stream']}: n {len(ws)}, top1 {venues[v['stream']]['top1']}, home {names[home]}, outside {venues[v['stream']]['cites_outside']}", flush=True)
    fields = dict(old.get("fields", {})) if a.full else {}
    for sid in sorted({v["home"] for v in venues.values()} - set(fields)):
        ws = []
        for k in range(FIELD_SAMPLE // 200):
            d = get({"filter": f"primary_topic.subfield.id:{sid},publication_year:{YEARS[0]}-{YEARS[1]},type:article", "sample": FIELD_SAMPLE, "seed": 1,
                     "per-page": 200, "page": k + 1, "select": "id"}, f"field/{sid}_s{k}")
            ws += d.get("results", [])
        by = citing([w["id"].split("/")[-1] for w in ws], f"field/{sid}")
        total = sum(by.values())
        fields[sid] = {"name": names.get(sid, sid), "n": len(ws), "cites": round(total / max(1, len(ws)), 3),
                       "cites_outside": round((total - by[sid]) / max(1, len(ws)), 3)}
        print(f"field {names[sid]}: {fields[sid]}", flush=True)
    json.dump({"years": YEARS, "venues": venues, "fields": fields}, open(JSON_DIR / "impact.json", "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
