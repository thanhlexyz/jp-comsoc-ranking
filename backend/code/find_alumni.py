import argparse
import csv
import html
import re
import urllib.parse

from common import CSV_DIR, norm, read_csv
from find_pub_pages import LINK, get

ALUM = re.compile(r"alumni|alumnae|alumnus|former\s+(?:members?|staff|researchers?)|past\s+members?|graduates|\bOB\b|\bOG\b|卒業生|修了生|元メンバー|過去のメンバー|旧メンバー|OB・OG|OBOG", re.I)
HEAD = re.compile(r"<(h[1-6]|dt|strong|b|th|summary)\b[^>]*>(.*?)</\1>", re.I | re.S)


def plain(s):
    s = re.sub(r"<script.*?</script>|<style.*?</style>", " ", s, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))


def sections(page, whole):
    if whole:
        return [plain(page)]
    out = []
    heads = list(HEAD.finditer(page))
    for k, m in enumerate(heads):
        if ALUM.search(plain(m.group(2))):
            end = next((h.start() for h in heads[k + 1:] if h.group(1).lower() == m.group(1).lower() and not ALUM.search(plain(h.group(2)))), len(page))
            out.append(plain(page[m.end():end]))
    return out


def main():
    ap = argparse.ArgumentParser(description="Read each lab's website (labs.csv url, plus same-site pages linked as alumni/OB/卒業生/members) and list tracked researchers named in an alumni section (-> alumni.csv rows marked found_via = lab website).")
    ap.add_argument("--add", action="store_true", help="write the found rows into alumni.csv")
    a = ap.parse_args()
    roster = [r for r in read_csv("roster.csv") if r["approved"] == "yes" and r.get("honorary") != "yes"]
    ja = {r["slug"]: r["name_ja"].replace(" ", "").replace("　", "") for r in read_csv("names_ja.csv") if r.get("name_ja")}
    old = read_csv("alumni.csv")
    have = {(r["lab"], r["slug"]) for r in old}
    found = []
    for lab in read_csv("labs.csv"):
        if not lab["url"]:
            continue
        members = {r["slug"] for r in roster if r["lab"] == lab["key"]}
        page = get(lab["url"])
        if not page:
            print(f"{lab['key']}: no page")
            continue
        cands = [(lab["url"], page, False)]
        host = urllib.parse.urlsplit(lab["url"]).netloc
        seen = {lab["url"]}
        for href, label in LINK.findall(page):
            link = urllib.parse.urljoin(lab["url"], html.unescape(href)).split("#")[0]
            text = f"{href} {plain(label)}"
            if urllib.parse.urlsplit(link).netloc == host and link not in seen and re.search(r"member|people|alumni|メンバー|構成員|卒業|OB", text, re.I):
                seen.add(link)
                cands.append((link, None, bool(ALUM.search(text))))
            if len(cands) > 8:
                break
        hits = {}
        for link, body, whole in cands:
            body = body if body is not None else get(link)
            for sec in sections(body or "", whole):
                low, flat = " " + norm(sec) + " ", sec.replace(" ", "")
                for r in roster:
                    if r["slug"] in members:
                        continue
                    n = norm(r["name"]).split()
                    if f" {' '.join(n)} " in low or f" {' '.join(n[::-1])} " in low or (ja.get(r["slug"]) and len(ja[r["slug"]]) >= 3 and ja[r["slug"]] in flat):
                        hits.setdefault(r["slug"], link)
        for s, link in sorted(hits.items()):
            found.append({"lab": lab["key"], "name": next(r["name"] for r in roster if r["slug"] == s), "now": "", "slug": s,
                          "source": f"{link} (alumni section, found by find_alumni.py, 2026-12-02)"})
        print(f"{lab['key']}: {len(cands)} pages, alumni found: {', '.join(sorted(hits)) or '-'}", flush=True)
    new = [f for f in found if (f["lab"], f["slug"]) not in have]
    print(f"{len(found)} alumni found, {len(new)} new")
    if a.add and new:
        with (CSV_DIR / "alumni.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["lab", "name", "now", "slug", "source"])
            w.writeheader()
            w.writerows(old + new)


if __name__ == "__main__":
    main()
