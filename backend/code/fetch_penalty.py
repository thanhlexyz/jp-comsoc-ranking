import argparse
import collections
import gzip
import json
import random

from common import JSON_DIR, WORK, WORKSHOP, read_csv, sparql
from fetch_impact import YEARS, get

SAMPLE = 400
MIN_WORKS = 100
BASE = 0.10
COVER = 0.90


def share(src, years):
    base = f"primary_location.source.id:{src}" + (f",publication_year:{years[0]}-{years[1]}" if years else "")
    g = {str(x["key"]).lower(): x["count"] for x in get({"filter": base, "group_by": "citation_normalized_percentile.is_in_top_10_percent"},
                                                        f"penalty/src_{src}_{'all' if not years else years[0]}").get("group_by", [])}
    n = sum(g.values())
    return n, (g.get("true", 0) / n if n else None)


def sources():
    counted = {r["stream"] for r in read_csv("venues.csv") if r["counted"] == "yes"}
    old = json.loads((JSON_DIR / "penalty.json").read_text())
    per = collections.Counter(r["oa_source"] for f in ("homepage_papers.csv", "orcid_papers.csv", "researchmap_papers.csv")
                              for r in read_csv(f) if r.get("oa_source") and r["stream"] not in counted and r["stream"] not in old["venues"])
    out = old.get("sources", {})
    for src, k in per.most_common():
        if src in out:
            continue
        n, t = share(src, YEARS)
        if n < MIN_WORKS:
            n, t = share(src, None)
        out[src] = {"n": n, "top10": round(t, 4) if t is not None else None, "records": k}
        print(f"{src}: n {n}, top10 {out[src]['top10']}, imported papers {k}", flush=True)
    old["sources"] = out
    json.dump(old, open(JSON_DIR / "penalty.json", "w"), indent=1)


def main():
    ap = argparse.ArgumentParser(description="Penalty of each uncounted venue from OpenAlex: max(0, 1 - top-10% share / 0.10), for the venues holding 90% of the roster's uncounted papers; --sources measures the OpenAlex venues of imported (homepage, ORCID, researchmap) papers instead.")
    ap.add_argument("--sources", action="store_true")
    if ap.parse_args().sources:
        return sources()
    counted = {r["stream"] for r in read_csv("venues.csv") if r["counted"] == "yes"}
    per = collections.Counter()
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            s = (d["streams"] or [""])[0]
            if s and s != "journals/corr" and s not in counted:
                per[s] += 1
    total, run, todo = sum(per.values()), 0, []
    for s, n in per.most_common():
        if run >= COVER * total:
            break
        todo.append(s)
        run += n
    print(f"{len(todo)} of {len(per)} uncounted venues hold {run} of {total} uncounted records", flush=True)
    out = {}
    for s in todo:
        key = s.replace("/", "_")
        rows = sparql("SELECT ?doi ?bt WHERE { ?p dblp:publishedInStream <https://dblp.org/streams/" + s + "> ; dblp:yearOfPublication ?y ; "
                      "dblp:doi ?doi . OPTIONAL { ?p dblp:publishedIn ?bt } FILTER(STR(?y) >= \"" + str(YEARS[0]) + "\" && STR(?y) <= \"" + str(YEARS[1]) + "\") }",
                      f"openalex/dois/{key}.json")
        dois = sorted({r["doi"] for r in rows if not WORKSHOP.search(r.get("bt", ""))})
        random.Random(1).shuffle(dois)
        n = t10 = 0
        for k in range(0, min(SAMPLE, len(dois)), 100):
            d = get({"filter": "doi:" + "|".join(dois[k:k + 100]), "per-page": 100, "select": "id,citation_normalized_percentile"}, f"penalty/{key}_{k}")
            for w in d.get("results", []):
                n += 1
                t10 += bool((w.get("citation_normalized_percentile") or {}).get("is_in_top_10_percent"))
        share = t10 / n if n else None
        pen = round(max(0.0, 1 - share / BASE), 3) if n >= MIN_WORKS else 0.0
        out[s] = {"n": n, "top10": round(share, 4) if share is not None else None, "penalty": pen, "records": per[s]}
        print(f"{s}: n {n}, top10 {out[s]['top10']}, penalty {pen}", flush=True)
    json.dump({"years": YEARS, "base": BASE, "min_works": MIN_WORKS, "covered": run, "uncounted": total, "venues": out,
               "sources": json.loads((JSON_DIR / "penalty.json").read_text()).get("sources", {}) if (JSON_DIR / "penalty.json").exists() else {}},
              open(JSON_DIR / "penalty.json", "w"), indent=1)


if __name__ == "__main__":
    main()
