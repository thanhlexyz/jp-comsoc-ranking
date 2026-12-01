import collections
import datetime
import gzip
import json
import re
import shutil

import analysis
import graph
import schedule
import weights

from common import (accepted_papers, openreview_papers, openreview_records, norm, CONTENT, CORE_EDITION, FIRST_YEAR, JSON_DIR, LAST_YEAR, SHORT_TITLE, SITE_DATA, WORK, WORKSHOP,
                    institutions, min_pages, page_count, pids, posts, read_csv, roster, slugify, write_json)

RECENT_FROM = LAST_YEAR
FIVE_FROM = LAST_YEAR - 4
TEN_FROM = LAST_YEAR - 9
WORKSHOP_TOC = re.compile(r"\d{4}(w|ap|c|posters?|demos?)(-\d+)?$|workshops?", re.I)
RANK_ORDER = {"A*": 0, "A": 1, "B": 2}
GROUPS = ("journal", "astar", "other")
JA_TITLES = {"Researchers": "研究者", "Institutions": "機関", "Labs": "研究室", "Venues": "発表先"}


def load_papers():
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        ps = [json.loads(l) for l in f]
    seen = {(p["year"], norm(p["title"])) for p in ps}
    extra = []
    for p in accepted_papers() + openreview_papers(roster()):
        k = (p["year"], norm(p["title"]))
        if k not in seen:
            seen.add(k)
            extra.append(p)
    return ps + extra


def venue_table():
    return {r["stream"]: r for r in read_csv("venues.csv")}


def is_workshop(p):
    toc = p["toc"].split("/")[-1]
    key = p["streams"][0].split("/")[-1] if p["streams"] else ""
    return bool(WORKSHOP.search(p["venue"]) or WORKSHOP_TOC.search(toc) or re.fullmatch(re.escape(key) + r"w\d{4}", toc))


def classify(p, venues, csr_names):
    if not p["streams"] or p["streams"] == ["journals/corr"]:
        return None, "preprint (CoRR)"
    s = p["streams"][0]
    v = venues.get(s)
    if not v:
        return None, "venue not in venues.csv"
    if v["counted"] != "yes":
        return None, "venue not ranked: " + (v["kind"] if v["kind"] != "journal" else "journal not SJR Q1")
    if v["kind"] == "conference":
        own = "workshop" in v["title"].lower() and v["core_rank"]
        if is_workshop(p) and not own:
            return None, "workshop, companion, adjunct, poster or demo volume"
        if SHORT_TITLE.search(p["title"]):
            return None, "demo or poster paper"
        n = page_count(p["pages"])
        if n is not None and n < min_pages(s, p["year"]):
            return None, f"short paper (under {min_pages(s, p['year'])} pages: not main track)"
        if not v["core_rank"] and v["csrankings"] and p["venue"] not in csr_names:
            return None, "CSRankings venue, but not its main proceedings"
    return v, ""


def rank_of(role):
    r = (role or "").lower()
    if not r or r.startswith("unknown") or r in ("faculty",):
        return "Postdoc"
    if "emerit" in r:
        return "Emeritus Professor"
    if "associate professor" in r:
        return "Associate Professor"
    if "assistant professor" in r or "lecturer" in r:
        return "Assistant Professor"
    if "professor" in r:
        return "Professor"
    return "Postdoc"


def infer_labs(people, lab_of, papers, own, current, inst):
    at = {r["slug"] for r in people if (current(r["slug"]) or {}).get("institution") == inst}
    pid_slug = {p: s for s in at for p in own[s][0]}
    together = collections.defaultdict(collections.Counter)
    for p in papers:
        slugs = {pid_slug[a["pid"]] for a in p["authors"] if a["pid"] in pid_slug}
        for s in slugs:
            if not lab_of[s]:
                for o in slugs - {s}:
                    if lab_of[o]:
                        together[s][lab_of[o]] += 1
    done = {}
    for s, c in together.items():
        best = c.most_common(2)
        if best[0][1] >= 3 and (len(best) == 1 or best[0][1] > best[1][1]):
            lab_of[s] = best[0][0]
            done[s] = f"{best[0][1]} shared dblp records"
    return done


def iclr_of(rec):
    if not rec:
        return {}
    hidden = {r["forum"] for r in read_csv("hidden_submissions.csv")}
    notes = [n for n in rec.get("notes", []) if n["conf"] == "iclr" and n["track"] == "main"
             and n["status"] in ("accepted", "rejected") and n["forum"] not in hidden]
    if not notes:
        return {"profile": rec.get("usernames", [""])[0] if rec.get("usernames") else ""}
    return {"profile": rec["usernames"][0], "submitted": len(notes), "accepted": sum(1 for n in notes if n["status"] == "accepted"),
            "not_accepted": sorted(({"year": n["year"], "title": n["title"], "status": n["status"].replace("_", " "),
                                     "url": f"https://openreview.net/forum?id={n['forum']}"} for n in notes if n["status"] != "accepted"),
                                   key=lambda x: (-x["year"], x["title"]))}


def group_of(v):
    if v["kind"] == "journal":
        return "journal"
    return "astar" if v["core_rank"] == "A*" or (v["csrankings"] and not v["core_rank"]) else "other"


def tag(v):
    if v["kind"] == "journal":
        return "Q1" if v["sjr_quartile"] == "Q1" else "CSRankings"
    if v["core_rank"] in RANK_ORDER:
        return v["core_rank"]
    return "CSRankings"


def venue_name(v):
    m = re.search(r"\(([^()]+)\)\s*$", v["title"])
    if v["kind"] == "conference":
        return v["core_acronym"] or (m.group(1) if m else v["acronym"].upper())
    return v["title"]


def period(year):
    return {"recent": year >= RECENT_FROM, "five": year >= FIVE_FROM, "ten": year >= TEN_FROM}


def main():
    people = roster()
    insts = institutions()
    all_posts = posts()
    venues = venue_table()
    decisions = {(r["slug"], r["key"]): r for r in read_csv("paper_decisions.csv")}
    papers = load_papers()
    venue_w, peer_means = weights.venue_weights(venue_table())
    csr_names = set(json.loads((JSON_DIR / "ranks.json").read_text())["csrankings"])
    report = collections.defaultdict(list)
    pending = []
    own = {}
    for r in people:
        own[r["slug"]] = (set(pids(r["dblp_pids"])), set(pids(r["shared_pids"])))

    def current(slug):
        ps = [p for p in all_posts.get(slug, []) if p["eligible"] == "yes" and insts.get(p["institution"], {}).get("eligible") == "yes"]
        ps.sort(key=lambda p: (p["to"] == "", int(p["to"] or 9999), int(p["from"])), reverse=True)
        return ps[0] if ps else None

    counted = {}
    credit = collections.defaultdict(list)
    skipped = collections.Counter()
    for p in papers:
        v, why = classify(p, venues, csr_names)
        for r in people:
            mine, shared = own[r["slug"]]
            pos = [i for i, a in enumerate(p["authors"]) if a["pid"] in mine]
            if not pos:
                spos = [i for i, a in enumerate(p["authors"]) if a["pid"] in shared]
                if not spos:
                    continue
                d = decisions.get((r["slug"], p["key"]), {}).get("decision", "")
                if d != "yes":
                    if not d and v:
                        pending.append(f"{r['slug']},{p['key']},,{p['year']} {p['venue']}: {p['title']}")
                    continue
                pos = spos
            if not v:
                skipped[why] += 1
                continue
            counted[p["key"]] = (p, v)
            here = current(r["slug"])
            credit[p["key"]].append({"slug": r["slug"], "inst": here["institution"] if here else "", "pos": pos[0]})

    by_slug = {r["slug"]: r for r in people}
    lab_keys = {r["key"] for r in read_csv("labs.csv")}
    lab_of = {r["slug"]: r.get("lab") if r.get("lab") in lab_keys else "" for r in people}
    lab_inferred = infer_labs(people, lab_of, papers, own, current, "nict")
    paper_rows = []
    for key, (p, v) in counted.items():
        n = max(p["n"], len(p["authors"]))
        listed = {c["pos"]: c for c in credit[key]}
        authors = []
        for i, a in enumerate(p["authors"]):
            c = listed.get(i)
            authors.append({"name": by_slug[c["slug"]]["name"] if c else a["name"], "slug": c["slug"] if c else ""})
        paper_rows.append({"key": key, "title": p["title"], "year": p["year"], "kind": v["kind"],
                           "venue": venue_name(v), "venue_slug": slugify(v["stream"]), "rank": tag(v),
                           "group": group_of(v), "w": venue_w.get(v["stream"], {"weight": 1.0})["weight"], "doi": p["doi"], "url": p.get("source", ""), "authors": authors, "n": n, "credit": round(1 / n, 4),
                           "listed": [c["slug"] for c in credit[key]],
                           "insts": sorted({c["inst"] for c in credit[key]})})
    paper_rows.sort(key=lambda x: (-x["year"], x["venue"], x["title"]))

    def blank():
        return {"papers": 0, "score": 0.0, "journal": 0, "conference": 0,
                "recent_papers": 0, "recent_score": 0.0, "five_papers": 0, "five_score": 0.0,
                "mix_score": {g: [0.0, 0.0, 0.0, 0.0] for g in GROUPS}, "mix_papers": {g: [0, 0, 0, 0] for g in GROUPS},
                "mix_wscore": {g: [0.0, 0.0, 0.0, 0.0] for g in GROUPS}, "wscore": 0.0}

    def add(t, pr, share):
        t["papers"] += 1
        t["score"] += share
        t["wscore"] += share * pr["w"]
        t[pr["kind"]] += 1
        per = period(pr["year"])
        for i, on in enumerate((per["recent"], per["five"], per["ten"], True)):
            if on:
                t["mix_score"][pr["group"]][i] += share
                t["mix_wscore"][pr["group"]][i] += share * pr["w"]
                t["mix_papers"][pr["group"]][i] += 1
        if per["recent"]:
            t["recent_papers"] += 1
            t["recent_score"] += share
        if per["five"]:
            t["five_papers"] += 1
            t["five_score"] += share

    def rounded(t):
        for k in ("score", "recent_score", "five_score"):
            t[k] = round(t[k], 4)
        t["mix_score"] = {g: [round(x, 4) for x in v] for g, v in t["mix_score"].items()}
        t["mix_wscore"] = {g: [round(x, 4) for x in v] for g, v in t["mix_wscore"].items()}
        t["wscore"] = round(t["wscore"], 4)
        t["mix_json"] = json.dumps({"s": t["mix_score"], "w": t["mix_wscore"], "p": t["mix_papers"]}, separators=(",", ":"))
        return t

    stats = {r["slug"]: blank() for r in people}
    years = {r["slug"]: collections.Counter() for r in people}
    coauthors = {r["slug"]: collections.Counter() for r in people}
    inst_stats = collections.defaultdict(blank)
    inst_people = collections.defaultdict(set)
    venue_stats = collections.defaultdict(blank)
    venue_people = collections.defaultdict(collections.Counter)
    for pr in paper_rows:
        for s in pr["listed"]:
            add(stats[s], pr, pr["credit"])
            years[s][pr["year"]] += 1
            for o in pr["listed"]:
                if o != s:
                    coauthors[s][o] += 1
        by_inst = collections.Counter(c["inst"] for c in credit[pr["key"]] if c["inst"])
        for i, k in by_inst.items():
            add(inst_stats[i], pr, pr["credit"] * k)
        add(venue_stats[pr["venue_slug"]], pr, pr["credit"] * len(pr["listed"]))
        for s in pr["listed"]:
            venue_people[pr["venue_slug"]][s] += 1
        for c in credit[pr["key"]]:
            if c["inst"]:
                inst_people[c["inst"]].add(c["slug"])

    orx = openreview_records()
    names_ja = {r["slug"]: r["name_ja"] for r in read_csv("names_ja.csv")}
    researchers = []
    for r in people:
        s = r["slug"]
        cur = current(s)
        researchers.append({
            "slug": s, "name": r["name"], "name_ja": names_ja.get(s, ""), "lab": lab_of[s], "lab_inferred": lab_inferred.get(s, ""),
            "institution": cur["institution"] if cur else "",
            "institution_name": insts[cur["institution"]]["name"] if cur else "",
            "institution_short": insts[cur["institution"]]["short"] if cur else "",
            "institution_name_ja": insts[cur["institution"]].get("name_ja", "") if cur else "",
            "institution_short_ja": insts[cur["institution"]].get("short_ja", "") if cur else "",
            "role": cur["role"] if cur else "",
            "rank": rank_of(cur["role"] if cur else ""),
            "iclr": iclr_of(orx.get(s)),
            "posts": [{"institution": insts[p["institution"]]["name"], "institution_ja": insts[p["institution"]].get("name_ja", ""), "key": p["institution"], "from": p["from"],
                       "to": p["to"], "role": p["role"], "counted": p["eligible"] == "yes"
                       and insts[p["institution"]]["eligible"] == "yes", "source": p["source"]}
                      for p in sorted(all_posts.get(s, []), key=lambda p: -int(p["from"]))],
            "dblp": [f"https://dblp.org/pid/{x}.html" for x in pids(r["dblp_pids"])],
            "orcid": r["orcid"], "homepage": r["homepage"], "to_confirm": r["to_confirm"],
            "openreview": (pids(r.get("openreview_ids", "")) or [""])[0],
            "years": {str(y): years[s][y] for y in sorted(years[s])},
            "coauthors": [{"slug": o, "name": by_slug[o]["name"], "papers": n} for o, n in coauthors[s].most_common()],
            **rounded(stats[s])})
    researchers.sort(key=lambda x: (-x["score"], -x["papers"], x["name"]))
    hidden = [x["name"] for x in researchers if not x["papers"]]

    lab_def = {r["key"]: r for r in read_csv("labs.csv")}
    lab_stats = collections.defaultdict(blank)
    lab_people = collections.defaultdict(set)
    for s_, k in lab_of.items():
        if k:
            lab_people[k].add(s_)
    for pr in paper_rows:
        for k, n_ in collections.Counter(lab_of[x] for x in pr["listed"] if lab_of[x]).items():
            add(lab_stats[k], pr, pr["credit"] * n_)
    lab_rows = []
    for k, t in lab_stats.items():
        d = lab_def.get(k, {})
        lead = d.get("leader") or (k if k in by_slug else "")
        cur_ = current(lead) if lead else None
        inst_ = d.get("institution") or (cur_["institution"] if cur_ else "")
        name = d.get("name") or (by_slug[lead]["name"] + " Lab" if lead else k)
        name_ja = d.get("name_ja") or (names_ja[lead].split()[0] + "研究室" if lead and names_ja.get(lead) else "")
        lab_rows.append({"key": k, "slug": k, "name": name, "name_ja": name_ja, "institution": inst_,
                         "institution_short": insts.get(inst_, {}).get("short", ""),
                         "institution_short_ja": insts.get(inst_, {}).get("short_ja", ""),
                         "institution_name_ja": insts.get(inst_, {}).get("name_ja", ""),
                         "institution_name": insts.get(inst_, {}).get("name", ""), "url": d.get("url", ""),
                         "leader": lead, "members": sorted(lab_people[k]), **rounded(t)})
    lab_rows.sort(key=lambda x: (-x["score"], -x["papers"], x["name"]))

    inst_rows = []
    for k, t in inst_stats.items():
        i = insts[k]
        inst_rows.append({"key": k, "slug": k, "name": i["name"], "short": i["short"], "kind": i["kind"],
                          "name_ja": i.get("name_ja", ""), "short_ja": i.get("short_ja", ""),
                          "url": i["url"], "members": sorted(inst_people[k]), **rounded(t)})
    inst_rows.sort(key=lambda x: (-x["score"], -x["papers"], x["name"]))

    venue_rows = []
    for st, v in venues.items():
        k = slugify(st)
        if k not in venue_stats:
            continue
        venue_rows.append({"slug": k, "stream": st, "name": venue_name(v), "title": v["title"], "kind": v["kind"],
                           "rank": tag(v), "group": "journal" if v["kind"] == "journal" else "astar" if v["core_rank"] == "A*" or (v["csrankings"] and not v["core_rank"]) else "other",
                           "core_rank": v["core_rank"], "csrankings": v["csrankings"],
                           "sjr_quartile": v["sjr_quartile"], "weight": venue_w.get(st, {}).get("weight"),
                           "weight_rate": venue_w.get(st, {}).get("rate"), "weight_basis": venue_w.get(st, {}).get("basis", ""),
                           "people": [{"slug": s, "name": by_slug[s]["name"], "papers": n}
                                      for s, n in venue_people[k].most_common()],
                           **rounded(venue_stats[k])})
    venue_rows.sort(key=lambda x: (-x["papers"], x["name"]))
    sched = schedule.sessions(paper_rows, {r["slug"]: r for r in researchers})
    by_key = {r["key"]: r for v in sched.values() for r in v["rows"]}
    for pr in paper_rows:
        r = by_key.get(pr["key"])
        if r:
            pr["session"] = {k: r[k] for k in ("flag", "city", "session", "room", "poster", "day", "time", "zone")}

    ranked_out = sorted(((int(v["papers"]), v["stream"], v["title"]) for v in venues.values()
                         if v["counted"] != "yes"), reverse=True)
    meta = {"first_year": FIRST_YEAR, "last_year": LAST_YEAR, "recent_from": RECENT_FROM, "five_from": FIVE_FROM, "ten_from": TEN_FROM,
            "core_edition": CORE_EDITION, "weight_target": weights.TARGET, "peer_rates": peer_means, "generated_date": datetime.date.today().isoformat(),
            "papers": len(paper_rows), "researchers": len([x for x in researchers if x["papers"]]),
            "journals": sum(1 for x in paper_rows if x["kind"] == "journal"),
            "conferences": sum(1 for x in paper_rows if x["kind"] == "conference")}

    overall = analysis.enrich(researchers, inst_rows, lab_rows, paper_rows, {l["key"]: l["name"] for l in lab_rows})
    [f.unlink() for f in SITE_DATA.glob("*.json") if f.name not in ("researchers.json", "institutions.json", "labs.json", "venues.json", "graph.json", "papers.json", "meta.json", "analysis.json")]
    write_json(SITE_DATA / "analysis.json", overall)
    write_json(SITE_DATA / "researchers.json", researchers)
    write_json(SITE_DATA / "institutions.json", inst_rows)
    write_json(SITE_DATA / "labs.json", lab_rows)
    write_json(SITE_DATA / "venues.json", venue_rows)
    write_json(SITE_DATA / "papers.json", paper_rows)
    write_json(SITE_DATA / "meta.json", meta)
    shown = [x for x in researchers if x["papers"]]
    top = [i for i in inst_rows if any(x["institution"] == i["key"] for x in shown)]
    top.sort(key=lambda i: -sum(1 for x in shown if x["institution"] == i["key"]))
    hue = {i["key"]: k + 1 for k, i in enumerate(top[:8])}
    groups = [{"slug": i["key"], "name": i["name"], "hue": hue.get(i["key"], 0), "shape": "circle",
               "filled": i["key"] in hue, "researchers": len(i["members"]), "papers": i["papers"]} for i in top]
    for x in shown:
        x["group"] = x["institution"]
        x["group_name"] = x["institution_name"]
        x["hue"] = hue.get(x["institution"], 0)
        x["color"] = f"hue{x['hue']}" if x["hue"] else "other"
    links = [{"slugs": p["listed"]} for p in paper_rows]
    links5 = [{"slugs": p["listed"]} for p in paper_rows if p["year"] >= FIVE_FROM]
    fv = [dict(x, papers=x["five_papers"]) for x in shown]
    write_json(SITE_DATA / "graph.json", {"all": graph.layout(shown, groups, links), "five": graph.layout(fv, groups, links5)})

    def stubs(section, rows, title):
        d = CONTENT / section
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
        (d / "_index.md").write_text(f"---\ntitle: \"{title}\"\n---\n")
        (d / "_index.ja.md").write_text(f"---\ntitle: \"{JA_TITLES[title]}\"\n---\n")
        for x in rows:
            name = x["name"].replace('"', '\\"')
            ja = (x.get("name_ja") or x["name"]).replace('"', '\\"')
            for suffix, title in (("", name), (".ja", ja)):
                (d / f"{x['slug']}{suffix}.md").write_text(f"---\ntitle: \"{title}\"\nkey: \"{x['slug']}\"\n---\n")

    stubs("researchers", [x for x in researchers if x["papers"]], "Researchers")
    stubs("institutions", inst_rows, "Institutions")
    stubs("labs", lab_rows, "Labs")
    stubs("venues", venue_rows, "Venues")

    lines = [f"built {meta['generated_date']}: {meta['papers']} papers ({meta['journals']} journal, "
             f"{meta['conferences']} conference), {meta['researchers']} researchers"]
    lines.append("\nrecords not counted, by reason:")
    lines += [f"  {n:5d}  {k}" for k, n in skipped.most_common()]
    lines.append("\nresearchers hidden (no counted paper): " + (", ".join(hidden) or "none"))
    lines.append("\nshared-pid papers waiting for a decision (paste into paper_decisions.csv with yes/no):")
    lines += ["  " + x for x in sorted(set(pending))] or ["  none"]
    lines.append("\nvenues not counted, most records first (CORE below B or unranked, journal not SJR Q1 or not in"
                 " the SJR files, workshops):")
    lines += [f"  {n:4d}  {s}  {t}" for n, s, t in ranked_out[:60]]
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "build_report.txt").write_text("\n".join(lines) + "\n")
    print(lines[0])
    print(f"report: {WORK / 'build_report.txt'}")


if __name__ == "__main__":
    main()
