import argparse
import collections
import json
import urllib.request

from common import pids, read_csv, sparql


def orcid(oid):
    out = []
    for sec in ("employments", "educations"):
        try:
            req = urllib.request.Request(f"https://pub.orcid.org/v3.0/{oid}/{sec}", headers={"Accept": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
        except Exception as e:
            out.append(f"    {sec}: error {e}")
            continue
        for g in d.get("affiliation-group", []):
            for s in g["summaries"]:
                e = next(iter(s.values()))
                y = lambda x: ((x or {}).get("year") or {}).get("value")
                out.append(f"    {sec[:-1]} {y(e.get('start-date'))}-{y(e.get('end-date'))} {e['organization']['name']} | {e.get('role-title')}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Find dblp candidates for a name: years, affiliations per year, ORCID posts, roster co-authors.")
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    roster = {p: r["slug"] for r in read_csv("roster.csv") if r["approved"] == "yes" for p in pids(r["dblp_pids"])}
    for n in a.names:
        rows = sparql('SELECT ?a ?name (COUNT(DISTINCT ?p) AS ?n) (MIN(?y) AS ?y0) (MAX(?y) AS ?y1) WHERE { ?a a dblp:Person ; '
                      f'dblp:creatorName ?name . FILTER(REGEX(?name, "^{n}( [0-9]{{4}})?$", "i")) ?p dblp:authoredBy ?a ; '
                      'dblp:yearOfPublication ?y . } GROUP BY ?a ?name', f"find/{n}.json")
        print(f"== {n}: {len(rows)} dblp persons")
        for r in sorted(rows, key=lambda r: -int(r["n"])):
            pid = r["a"].split("/pid/")[-1]
            aff = sparql(f'SELECT ?y ?inst WHERE {{ ?p dblp:hasSignature ?s ; dblp:yearOfPublication ?y . ?s dblp:signatureCreator '
                         f'<https://dblp.org/pid/{pid}> ; dblp:signatureInstitution ?i . ?i rdfs:label ?inst }}', f"find/aff/{pid.replace('/', '_')}.json")
            by = collections.defaultdict(collections.Counter)
            for x in aff:
                by[x["y"]][x["inst"][:40]] += 1
            co = sparql(f'SELECT ?c (COUNT(DISTINCT ?p) AS ?k) WHERE {{ ?p dblp:authoredBy <https://dblp.org/pid/{pid}> ; dblp:authoredBy ?c }} GROUP BY ?c',
                        f"find/co/{pid.replace('/', '_')}.json")
            co = {roster[x["c"].split("/pid/")[-1]]: x["k"] for x in co if x["c"].split("/pid/")[-1] in roster}
            o = [x["o"] for x in sparql(f'SELECT ?o WHERE {{ <https://dblp.org/pid/{pid}> dblp:orcid ?o }}', f"find/orcid/{pid.replace('/', '_')}.json")]
            print(f"  {pid} {r['name']} papers {r['n']} {r['y0']}-{r['y1']} orcid {o} roster co-authors {co}")
            for y in sorted(by)[-12:]:
                print(f"    {y} " + "; ".join(f"{k} ({v})" for k, v in by[y].most_common(3)))
            for x in set(o):
                print("\n".join(orcid(x.split("/")[-1])))


if __name__ == "__main__":
    main()
