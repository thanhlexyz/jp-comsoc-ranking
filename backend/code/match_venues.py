import argparse
import collections
import gzip
import json
import re

from common import accepted_papers, CORE_OK, NETWORK_FIELDS, WORKSHOP, JSON_DIR, RAW, WORK, norm, read_csv, sparql, write_csv

FIELDS = ["stream", "kind", "title", "acronym", "issn", "core_rank", "core_acronym", "core_field", "csrankings", "sjr_quartile",
          "sjr_title", "counted", "checked", "papers", "note"]


def load_papers():
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        ps = [json.loads(l) for l in f]
    seen = {(p["year"], norm(p["title"])) for p in ps}
    from common import openreview_papers, roster
    return ps + [p for p in accepted_papers() + openreview_papers(roster()) if (p["year"], norm(p["title"])) not in seen]


def stream_info(streams, refresh=False):
    out = {}
    s = sorted(streams)
    for i in range(0, len(s), 60):
        vals = " ".join(f"<https://dblp.org/streams/{x}>" for x in s[i:i + 60])
        q = ("SELECT ?s ?label ?issn ?iso WHERE { VALUES ?s { " + vals + " } ?s rdfs:label ?label . "
             "OPTIONAL { ?s dblp:issn ?issn } OPTIONAL { ?s dblp:iso4 ?iso } }")
        for r in sparql(q, f"dblp/streams/{i // 60}-{len(s)}.json", refresh):
            k = r["s"].replace("https://dblp.org/streams/", "")
            d = out.setdefault(k, {"label": r["label"], "issn": set(), "iso": r.get("iso", "")})
            if r.get("issn", "").startswith("urn:issn:"):
                d["issn"].add(r["issn"][9:].replace("-", "").upper())
    return out


STOP = {"ieee", "acm", "ifip", "international", "conference", "on", "of", "and", "the", "for", "in", "annual", "symposium", "a"}


def core_acr(a):
    return norm(re.sub(r"^(IEEE|ACM|IFIP)[\s-]+", "", a)).replace(" ", "")


def acronyms(stream, label):
    out = {stream.split("/")[-1]}
    out.update(re.findall(r"\(([^()]+)\)\s*$", label))
    return {norm(a).replace(" ", "") for a in out}


def propose(stream, info, core, csr, sjr, venues_seen):
    kind = "journal" if stream.startswith("journals/") else "conference" if stream.startswith("conf/") else "other"
    row = {"stream": stream, "kind": kind, "title": info.get("label", ""), "acronym": stream.split("/")[-1],
           "issn": ";".join(sorted(info.get("issn", ()))), "core_rank": "", "core_acronym": "", "csrankings": "",
           "sjr_quartile": "", "sjr_title": "", "checked": "", "note": ""}
    if kind == "conference":
        acr = acronyms(stream, info.get("label", ""))
        hits = [c for c in core if core_acr(c["acronym"]) in acr]
        words = set(norm(info.get("label", "")).split()) - STOP
        def sim(c):
            w = set(norm(c["title"]).split()) - STOP
            return len(words & w) / max(1, len(words | w))
        hits = sorted((c for c in hits if sim(c) >= 0.1), key=sim, reverse=True)
        if hits:
            row["core_rank"], row["core_acronym"] = hits[0]["rank"], hits[0]["acronym"]
            row["core_field"] = ";".join(hits[0].get("fields", []))
            if len(hits) > 1:
                row["note"] = "other CORE rows: " + "; ".join(f"{c['acronym']} {c['rank']}" for c in hits[1:])
    areas = {csr[v] for v in venues_seen if v in csr}
    if areas:
        row["csrankings"] = ";".join(sorted(areas))
    for issn in info.get("issn", ()):
        if issn in sjr:
            row["sjr_quartile"], row["sjr_title"] = sjr[issn]["quartile"], sjr[issn]["title"]
            break
    return row


def counted(row):
    if WORKSHOP.search(row["title"]) and not row["core_rank"]:
        return "no"
    if row["kind"] == "journal":
        return "yes" if row["sjr_quartile"] == "Q1" or row["csrankings"] else "no"
    if row["kind"] == "conference":
        net = any(f in NETWORK_FIELDS for f in (row.get("core_field") or "").split(";"))
        return "yes" if (row["core_rank"] in CORE_OK and net) or row["csrankings"] else "no"
    return "no"


def main():
    ap = argparse.ArgumentParser(description="Propose the rank of every dblp stream the roster published in (venues.csv).")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    papers = load_papers()
    ranks = json.loads((JSON_DIR / "ranks.json").read_text())
    sjr = json.loads((RAW / "sjr.json").read_text()) if (RAW / "sjr.json").exists() else {}
    by_stream, seen = collections.Counter(), collections.defaultdict(set)
    for p in papers:
        if p["streams"] == ["journals/corr"] or not p["streams"]:
            continue
        s = p["streams"][0]
        by_stream[s] += 1
        seen[s].add(p["venue"])
    info = stream_info(by_stream, a.refresh)
    old = {r["stream"]: r for r in read_csv("venues.csv")}
    rows = []
    for s in sorted(by_stream):
        new = propose(s, info.get(s, {}), ranks["core"], ranks["csrankings"], sjr, seen[s])
        r = old[s] if old.get(s, {}).get("checked") == "yes" else new
        if r is new and s in old:
            r["note"] = old[s]["note"] or r["note"]
        r["papers"] = by_stream[s]
        if r.get("checked") != "yes":
            r["counted"] = counted(r)
        rows.append(r)
    rows.sort(key=lambda r: (r["kind"], -int(r["papers"]), r["stream"]))
    write_csv("venues.csv", rows, FIELDS)
    c = collections.Counter((r["kind"], r["counted"]) for r in rows)
    print(f"{len(rows)} streams: {dict(c)}")
    miss = [r for r in rows if r["kind"] == "journal" and not r["sjr_quartile"]]
    print(f"journals not in the SJR files: {len(miss)} ({sum(int(r['papers']) for r in miss)} records)")


if __name__ == "__main__":
    main()
