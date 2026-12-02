import argparse
import csv
import datetime
import gzip
import json
import os
import re
import sys
import socket
import time

from common import CSV_DIR, RAW, WORK, norm, pids, read_csv

OR_RAW = RAW / "openreview"
GROUP = re.compile(r"(ICLR\.cc|NeurIPS\.cc|ICML\.cc)/(\d{4})/([A-Za-z_]+)(/[A-Za-z_]+)?")
VENUE = {"ICLR.cc": "iclr", "NeurIPS.cc": "neurips", "ICML.cc": "icml"}
JP = re.compile(r"\.jp$|japan|tokyo|kyoto|osaka|tohoku|keio|waseda|nagoya|kyushu|hokkaido|nict|national institute of "
                r"informatics|aist|riken|tsukuba|chiba|electro-communications|aizu|shizuoka|niigata|kanazawa|hiroshima|okayama|"
                r"kobe|shibaura|ibaraki|shinshu|muroran|toyohashi|naist|jaist|ritsumeikan|hosei|chuo|kogakuin|tottori|mie", re.I)


def login():
    import openreview

    socket.setdefaulttimeout(30)
    user, pw = os.environ.get("OPENREVIEW_USERNAME"), os.environ.get("OPENREVIEW_PASSWORD")
    if not user or not pw:
        sys.exit("OPENREVIEW_USERNAME and OPENREVIEW_PASSWORD must be set (run under zsh -ic)")
    v2 = retry(openreview.api.OpenReviewClient, baseurl="https://api2.openreview.net", username=user, password=pw)
    try:
        v1 = retry(openreview.Client, baseurl="https://api.openreview.net", username=user, password=pw)
    except Exception as e:
        print(f"warning: API v1 login failed ({e}); submissions before 2024 may be missing", file=sys.stderr)
        v1 = None
    return v2, v1


def retry(call, *args, **kwargs):
    for _ in range(8):
        try:
            return call(*args, **kwargs)
        except Exception as e:
            if "RateLimit" not in str(e) and "429" not in str(e):
                raise
            m = re.search(r"try again in (\d+) seconds", str(e))
            wait = int(m.group(1)) + 2 if m else 60
            print(f"  rate limit, waiting {wait} s", file=sys.stderr, flush=True)
            time.sleep(wait)
    return call(*args, **kwargs)


def val(x):
    return x.get("value") if isinstance(x, dict) else x


def summary(p):
    c = p.content
    hist = [{"position": h.get("position") or "", "institution": (h.get("institution") or {}).get("name") or "",
             "domain": (h.get("institution") or {}).get("domain") or "", "start": h.get("start"), "end": h.get("end")}
            for h in c.get("history") or []]
    names = sorted({n["username"] for n in c.get("names", []) if n.get("username")} | {p.id})
    return {"id": p.id, "usernames": names, "history": hist, "dblp": c.get("dblp") or "", "homepage": c.get("homepage") or ""}


def choose(profiles, dblp_ids):
    by_dblp = [p for p in profiles if any(d and d in p["dblp"] for d in dblp_ids)]
    if by_dblp:
        return by_dblp, "dblp link on the profile"
    jp = [p for p in profiles if any(JP.search(h["institution"] + " " + h["domain"]) for h in p["history"])]
    if len(jp) == 1:
        return jp, "only profile of that name with a Japanese post"
    return [], f"{len(profiles)} profiles, {len(jp)} with a Japanese post: not decided"


def venue_of(rec):
    for s in [*rec["invitations"], rec["venueid"]]:
        m = GROUP.search(s or "")
        if m:
            part = m.group(3)
            track = "main" if part == "Conference" else "other"
            return VENUE[m.group(1)], int(m.group(2)), track
    return None


def status(rec):
    text = " ".join([rec["venue"], rec["venueid"], *rec["invitations"]])
    if re.search(r"desk[ _-]?reject", text, re.I):
        return "desk_rejected"
    if re.search(r"withdraw", text, re.I):
        return "withdrawn"
    if rec["venueid"].endswith("Rejected_Submission") or re.match(r"\s*Submitted to ", rec["venue"]):
        return "rejected"
    if re.search(r"\b(poster|spotlight|oral|talk|notable|accept)", rec["venue"], re.I):
        return "accepted"
    return "under_review" if re.search(r"/Submission$", rec["venueid"]) else "unknown"


def note_record(n):
    c = n.content
    authors = val(c.get("authors")) or []
    return {"id": n.id, "forum": n.forum, "invitations": getattr(n, "invitations", None) or [getattr(n, "invitation", "") or ""],
            "venue": str(val(c.get("venue")) or ""), "venueid": str(val(c.get("venueid")) or ""),
            "title": str(val(c.get("title")) or ""), "authors": [a.get("fullname") or a.get("username", "") if isinstance(a, dict) else str(a) for a in authors] if isinstance(authors, list) else [str(authors)],
            "authorids": val(c.get("authorids")) or []}


def exact(person, p):
    want = sorted(norm(person["name"]).replace("-", " ").split())
    return any(sorted(norm(re.sub(r"\d+$", "", u.lstrip("~")).replace("_", " ")).replace("-", " ").split()) == want for u in p["usernames"])


def direct(v2, name):
    out = []
    parts = name.split()
    for toks in {tuple(parts), tuple(parts[::-1]), tuple(t.rstrip(".") for t in parts)}:
        for k in range(1, 40):
            try:
                out.append(summary(retry(v2.get_profile, f"~{'_'.join(toks)}{k}")))
            except Exception as e:
                if "Not Found" not in str(e):
                    print(f"  warning: {'_'.join(toks)}{k}: {e}", file=sys.stderr)
                break
    return out


def submissions(v2, v1, usernames):
    recs, seen = [], set()
    for u in usernames:
        batches = [retry(v2.get_all_notes, content={"authorids": u})]
        if v1 is not None:
            try:
                batches.append(retry(v1.get_all_notes, content={"authorids": u}))
            except Exception as e:
                print(f"  warning: v1 notes {u}: {e}", file=sys.stderr)
        for b in batches:
            for n in b:
                if n.id == n.forum and n.id not in seen:
                    seen.add(n.id)
                    recs.append(note_record(n))
    return recs


def dblp_titles():
    out = {}
    with gzip.open(WORK / "papers.jsonl.gz", "rt", encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            for a in d["authors"]:
                out.setdefault(a["pid"], set()).add(norm(d["title"]))
    return out


def fetch(v2, v1, person, titles):
    ids = pids(person.get("openreview_ids", ""))
    how = "roster openreview_ids"
    profiles = []
    if ids:
        for i in ids:
            try:
                profiles.append(summary(retry(v2.get_profile, i)))
            except Exception as e:
                print(f"  warning: profile {i}: {e}", file=sys.stderr)
    else:
        found = direct(v2, person["name"])
        for name in {person["name"], " ".join(person["name"].split()[::-1])}:
            try:
                found += [summary(p) for p in retry(v2.search_profiles, fullname=name)]
            except Exception as e:
                print(f"  warning: search {name}: {e}", file=sys.stderr)
        uniq = {p["id"]: p for p in found if exact(person, p)}
        profiles, how = choose(list(uniq.values()), pids(person["dblp_pids"]))
        mine = set().union(*[titles.get(x, set()) for x in pids(person["dblp_pids"])]) if pids(person["dblp_pids"]) else set()
        if not profiles and uniq and len(uniq) <= 25 and mine:
            shared = [p for p in uniq.values() if any(norm(r["title"]) in mine for r in submissions(v2, v1, p["usernames"]))]
            if shared:
                profiles, how = shared, "a submission on the profile is one of their dblp papers"
    usernames = sorted({u for p in profiles for u in p["usernames"]})
    notes = []
    for rec in submissions(v2, v1, usernames):
        v = venue_of(rec)
        if not v:
            continue
        rec["conf"], rec["year"], rec["track"] = v
        rec["status"] = status(rec)
        notes.append(rec)
    return {"slug": person["slug"], "name": person["name"], "how": how, "profiles": profiles, "usernames": usernames,
            "fetched": datetime.date.today().isoformat(), "candidates": len(profiles) if ids else len(uniq), "notes": notes}


def save_ids(slug, ids):
    rows = read_csv("roster.csv")
    fields = list(rows[0].keys())
    if "openreview_ids" not in fields:
        fields.insert(fields.index("orcid"), "openreview_ids")
    for r in rows:
        if r["slug"] == slug:
            r["openreview_ids"] = ids
    with (CSV_DIR / "roster.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="Find each listed researcher's OpenReview profile and read their ICLR, NeurIPS and ICML submissions.")
    ap.add_argument("--refresh", action="store_true", help="read people already cached again")
    ap.add_argument("--only", nargs="*", help="slugs")
    a = ap.parse_args()
    OR_RAW.mkdir(parents=True, exist_ok=True)
    v2, v1 = login()
    titles = dblp_titles()
    rows = read_csv("roster.csv")
    for r in rows:
        r.setdefault("openreview_ids", "")
        if r["approved"] != "yes" or r["openreview_ids"] == "-" or (a.only and r["slug"] not in a.only):
            continue
        path = OR_RAW / f"{r['slug']}.json"
        old = json.loads(path.read_text()) if path.exists() else {}
        if not a.refresh and (old.get("profiles") or "candidates" in old):
            continue
        try:
            got = fetch(v2, v1, r, titles)
        except Exception as e:
            print(f"{r['name']}: failed ({e})", file=sys.stderr)
            continue
        path.write_text(json.dumps(got, ensure_ascii=False, indent=1))
        if got["profiles"] and not r["openreview_ids"]:
            r["openreview_ids"] = ";".join(p["id"] for p in got["profiles"])
            save_ids(r["slug"], r["openreview_ids"])
        iclr = [n for n in got["notes"] if n["conf"] == "iclr" and n["track"] == "main"]
        print(f"{r['name']}: {got['how']}; {len(got['notes'])} submissions, ICLR {len(iclr)} "
              f"({sum(1 for n in iclr if n['status'] == 'accepted')} accepted)", flush=True)


if __name__ == "__main__":
    main()
