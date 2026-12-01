import argparse
import gzip
import json
import re

from common import FIRST_YEAR, WORK, dblp_name, pids, read_csv, sparql


def person_papers(pid, refresh=False):
    q = ("SELECT ?p ?type ?title ?y ?venue ?stream ?toc ?doi ?pages ?n ?ord ?spid ?sname WHERE { "
         f"?p dblp:authoredBy <https://dblp.org/pid/{pid}> ; a ?type ; dblp:title ?title ; dblp:yearOfPublication ?y ; "
         "dblp:hasSignature ?s . VALUES ?type { dblp:Inproceedings dblp:Article } "
         f"FILTER(STR(?y) >= \"{FIRST_YEAR}\") "
         "?s dblp:signatureOrdinal ?ord ; dblp:signatureDblpName ?sname . OPTIONAL { ?s dblp:signatureCreator ?spid } "
         "OPTIONAL { ?p dblp:publishedIn ?venue } OPTIONAL { ?p dblp:publishedInStream ?stream } "
         "OPTIONAL { ?p dblp:listedOnTocPage ?toc } OPTIONAL { ?p dblp:doi ?doi } "
         "OPTIONAL { ?p dblp:pagination ?pages } OPTIONAL { ?p dblp:numberOfCreators ?n } }")
    return sparql(q, f"dblp/person{FIRST_YEAR}/{pid.replace('/', '_')}.json", refresh, max_age=7)


def parse(rows):
    out = {}
    for r in rows:
        key = r["p"].replace("https://dblp.org/rec/", "")
        p = out.setdefault(key, {"key": key, "type": r["type"].split("#")[-1], "title": re.sub(r"(?<!\.)\.$", "", r["title"]),
                                 "year": int(r["y"]), "venue": r.get("venue", ""), "streams": set(),
                                 "toc": r.get("toc", "").replace("https://dblp.org/db/", ""),
                                 "doi": r.get("doi", "").split("doi.org/")[-1].lower(), "pages": r.get("pages", ""),
                                 "n": int(r.get("n") or 0), "authors": {}})
        if r.get("stream"):
            p["streams"].add(r["stream"].replace("https://dblp.org/streams/", ""))
        p["authors"][int(r["ord"])] = {"name": dblp_name(r["sname"]),
                                       "pid": r.get("spid", "").replace("https://dblp.org/pid/", "")}
    for p in out.values():
        p["streams"] = sorted(p["streams"])
        p["authors"] = [a for _, a in sorted(p["authors"].items())]
        p["n"] = p["n"] or len(p["authors"])
    return out


def main():
    ap = argparse.ArgumentParser(description="Download every 2010+ article and conference paper of the roster's dblp ids.")
    ap.add_argument("--refresh", action="store_true", help="download every person again")
    a = ap.parse_args()
    papers = {}
    for r in read_csv("roster.csv"):
        if r["approved"] != "yes":
            continue
        for pid in pids(r["dblp_pids"]) + pids(r["shared_pids"]):
            got = parse(person_papers(pid, a.refresh))
            print(f"{r['name']} {pid}: {len(got)} records")
            papers.update(got)
    WORK.mkdir(parents=True, exist_ok=True)
    with gzip.open(WORK / "papers.jsonl.gz", "wt", encoding="utf-8") as f:
        for p in sorted(papers.values(), key=lambda p: p["key"]):
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"{len(papers)} records in {WORK / 'papers.jsonl.gz'}")


if __name__ == "__main__":
    main()
