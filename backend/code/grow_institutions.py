import argparse
import collections
import csv
import json
import re

from common import CSV_DIR, WORK, norm, pids, read_csv, sparql
from fetch_kaken import JA, search, title_of

MIN_PAPERS = 5


def inst_key(label, insts):
    base = norm(re.sub(r"\s*\(.*\)$", "", label))
    for k, v in insts.items():
        if norm(v["name"]) == base or norm(re.sub(r"\s*\(.*\)$", "", v["name"])) == base:
            return k
    alias = {"university of tokyo": "utokyo", "tokyo institute of technology": "sciencetokyo", "national institute of informatics": "nii",
             "national institute of information and communications technology": "nict", "the university of osaka": "osaka",
             "university of electro communications": "uec", "university of aizu": "aizu", "keio university": "keio"}
    return alias.get(base)


def batched(xs, n):
    for i in range(0, len(xs), n):
        yield xs[i:i + n]


def main():
    ap = argparse.ArgumentParser(description="Find untracked researchers at tracked institutions with papers at counted venues; keep those KAKEN lists there.")
    ap.add_argument("--add", action="store_true", help="write the KAKEN-confirmed candidates into roster.csv and posts.csv")
    a = ap.parse_args()
    roster = read_csv("roster.csv")
    cur = {}
    for p in read_csv("posts.csv"):
        cur.setdefault(p["slug"], p)
    tracked_inst = {p["institution"] for s, p in cur.items() if p["eligible"] == "yes"}
    insts = {r["key"]: r for r in read_csv("institutions.csv")}
    have = {p for r in roster for p in pids(r["dblp_pids"]) + pids(r["shared_pids"])}
    member_pids = [pids(r["dblp_pids"])[0] for r in roster if r["approved"] == "yes" and pids(r["dblp_pids"])
                   and cur.get(r["slug"], {}).get("institution") in tracked_inst]
    iris = collections.Counter()
    for b in batched(member_pids, 40):
        vals = " ".join(f"<https://dblp.org/pid/{x}>" for x in b)
        for r in sparql("SELECT ?i (COUNT(*) AS ?n) WHERE { VALUES ?a { " + vals + " } ?s dblp:signatureCreator ?a ; dblp:signatureInstitution ?i . "
                        "?i dblp:hasLocation ?l . ?l dblp:countryName \"Japan\" } GROUP BY ?i", f"grow2/inst_{b[0].replace('/', '_')}.json"):
            iris[r["i"]] += int(r["n"])
    inst_iris = [i for i, n in iris.items() if n >= 3]
    print(f"{len(inst_iris)} Japanese dblp institutions from {len(member_pids)} tracked members")
    cands = collections.Counter()
    labels = {}
    for b in batched(inst_iris, 25):
        vals = " ".join(f"<{x}>" for x in b)
        for r in sparql("SELECT ?a ?name ?il (COUNT(DISTINCT ?p) AS ?n) WHERE { VALUES ?i { " + vals + " } ?p dblp:hasSignature ?s ; dblp:yearOfPublication ?y . "
                        "FILTER(STR(?y) >= \"2024\") ?s dblp:signatureInstitution ?i ; dblp:signatureCreator ?a . ?a dblp:primaryCreatorName ?name . ?i rdfs:label ?il } "
                        "GROUP BY ?a ?name ?il", f"grow2/people_{len(inst_iris)}_{inst_iris.index(b[0])}.json"):
            pid = r["a"].split("/pid/")[-1]
            if pid in have:
                continue
            cands[pid] += int(r["n"])
            labels[pid] = (re.sub(r"\s+\d{4}$", "", r["name"]), r["il"])
    print(f"{len(cands)} untracked authors at those institutions since 2024")
    NET_CSR = {"sigcomm", "nsdi", "mobicom", "mobisys", "sensys", "imc", "sigmetrics"}
    counted = {r["stream"] for r in read_csv("venues.csv") if r["counted"] == "yes" and (
        r["kind"] == "journal" or r["stream"] == "conf/icc" or any(f in ("4606", "4006") for f in r.get("core_field", "").split(";"))
        or set(r["csrankings"].split(";")) & NET_CSR)}
    scored = []
    for b in batched(sorted(cands), 40):
        vals = " ".join(f"<https://dblp.org/pid/{x}>" for x in b)
        rows = sparql("SELECT ?a ?st ?y (COUNT(DISTINCT ?p) AS ?n) WHERE { VALUES ?a { " + vals + " } ?p dblp:authoredBy ?a ; dblp:publishedInStream ?st ; "
                      "dblp:yearOfPublication ?y } GROUP BY ?a ?st ?y", f"grow2/streams_{b[0].replace('/', '_')}_{len(b)}.json")
        tot, recent, every = collections.Counter(), collections.Counter(), collections.Counter()
        for r in rows:
            st = r["st"].replace("https://dblp.org/streams/", "")
            if st != "journals/corr":
                every[r["a"].split("/pid/")[-1]] += int(r["n"])
            if st in counted:
                pid = r["a"].split("/pid/")[-1]
                tot[pid] += int(r["n"])
                if int(r["y"]) >= 2022:
                    recent[pid] += int(r["n"])
        for pid in b:
            if tot[pid] >= MIN_PAPERS and recent[pid] >= 1 and tot[pid] >= 0.25 * every[pid]:
                scored.append((tot[pid], recent[pid], pid))
    scored.sort(reverse=True)
    print(f"{len(scored)} with {MIN_PAPERS}+ counted-venue records and one since 2022")
    ok, review = [], []
    for tot, rec, pid in scored:
        name, il = labels[pid]
        want = sorted(norm(name).replace("-", " ").split())
        hits = [h for h in search(name) if sorted(norm(h["name"]).replace("-", " ").split()) == want]
        keyed = [(h, next((JA[ja] for ja in JA if ja in re.split(r" (?=[^ ,]+(?:大学|研究機構|研究所|国立研究開発法人)[^ ,]*,)", h["aff"])[0]), None)) for h in hits]
        home = inst_key(il, insts)
        keyed = [(h, k) for h, k in keyed if k and k == home]
        if len(keyed) == 1:
            h, k = keyed[0]
            en, job = title_of(h["aff"])
            ok.append({"pid": pid, "name": name, "inst": k, "title": f"{en} (KAKEN: {job})", "kaken": h["id"], "aff": h["aff"], "tot": tot, "recent": rec})
        else:
            review.append({"pid": pid, "name": name, "dblp_institution": il, "counted_records": tot, "since_2022": rec,
                           "kaken_matches": len(hits)})
    json.dump({"ok": ok, "review": review}, open(WORK / "grow_institutions.json", "w"), ensure_ascii=False, indent=1)
    print(f"KAKEN-confirmed: {len(ok)}; to review: {len(review)}")
    for x in ok:
        print(f"  {x['name']:26} {x['inst']:24} {x['title'][:40]:40} {x['tot']} records")
    if not a.add:
        return
    rows = read_csv("roster.csv")
    fields = list(rows[0].keys())
    slugs = {r["slug"] for r in rows}
    new_r, new_p = [], []
    for x in ok:
        s = re.sub(r"[^a-z0-9]+", "-", norm(x["name"])).strip("-")
        while s in slugs:
            s += "-2"
        slugs.add(s)
        new_r.append(dict({f: "" for f in fields}, approved="yes", slug=s, name=x["name"], dblp_pids=x["pid"],
                          to_confirm="added from the tracked-institution scan; dblp match by name, title from KAKEN",
                          notes=f"added 2026-12-01 by the tracked-institution scan: {x['tot']} counted-venue records, {x['recent']} since 2022; KAKEN researcher {x['kaken']}: {x['aff']}"))
        new_p.append({"slug": s, "institution": x["inst"], "from": "2024", "to": "", "role": x["title"], "eligible": "yes",
                      "source": f"KAKEN researcher {x['kaken']}: {x['aff']}"})
    with (CSV_DIR / "roster.csv").open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=fields).writerows(new_r)
    with (CSV_DIR / "posts.csv").open("a", newline="", encoding="utf-8") as f:
        csv.DictWriter(f, fieldnames=["slug", "institution", "from", "to", "role", "eligible", "source"]).writerows(new_p)
    print(f"added {len(new_r)}")


if __name__ == "__main__":
    main()
