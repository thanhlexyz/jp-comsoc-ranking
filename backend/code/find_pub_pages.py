import argparse
import csv
import hashlib
import html
import re
import urllib.parse
import urllib.robotparser

from common import CSV_DIR, fetch, norm, read_csv
from fetch_homepages import QUOTED, entries, text_of

LINK = re.compile(r"<a\s[^>]*href=[\"']([^\"'#]+)[\"'][^>]*>(.*?)</a>", re.I | re.S)
PUB = re.compile(r"publication|papers|業績|論文|achievement|bibliograph", re.I)
NOT_OWN = re.compile(r"researchmap\.jp|researcherid|db\.tohoku|kdb\.iimc|research\.nii\.ac\.jp|\.pdf$", re.I)
robots = {}


def allowed(url):
    host = urllib.parse.urlsplit(url)
    root = f"{host.scheme}://{host.netloc}"
    if root not in robots:
        rp = urllib.robotparser.RobotFileParser()
        body = fetch(root + "/robots.txt", f"pages/robots_{hashlib.md5(root.encode()).hexdigest()[:10]}.txt", max_age=30, headers={"User-Agent": "Mozilla/5.0"})
        rp.parse((body or b"").decode("utf-8", "replace").splitlines())
        robots[root] = rp
    return robots[root].can_fetch("*", url)


def get(url):
    if not allowed(url):
        return ""
    b = fetch(url, f"pages/{hashlib.md5(url.encode()).hexdigest()[:16]}.html", max_age=30, headers={"User-Agent": "Mozilla/5.0"})
    return (b or b"").decode("utf-8", "replace")


def score(page, surname):
    return sum(1 for e in entries(text_of(page)) if QUOTED.search(e) and surname in norm(e).split())


def main():
    ap = argparse.ArgumentParser(description="From each page in pages.csv, find the person's publication list (the page or a same-site link named publications/業績/論文), score it by entries with a quoted title and the person's surname, and add pages with 5+ such entries to homepage_lists.csv.")
    ap.add_argument("--min", type=int, default=5)
    a = ap.parse_args()
    roster = {r["slug"]: r for r in read_csv("roster.csv")}
    lists = read_csv("homepage_lists.csv")
    have = {r["slug"] for r in lists}
    best, report = {}, []
    for p in read_csv("pages.csv"):
        slug, url = p["slug"], p["url"]
        if slug in have or NOT_OWN.search(url):
            continue
        surname = norm(roster[slug]["name"]).split()[-1]
        page = get(url)
        if not page:
            continue
        cands = [(url, page)]
        host = urllib.parse.urlsplit(url).netloc
        seen = {url}
        for href, label in LINK.findall(page):
            link = urllib.parse.urljoin(url, html.unescape(href))
            if urllib.parse.urlsplit(link).netloc == host and link not in seen and PUB.search(f"{href} {re.sub(r'<[^>]+>', '', label)}") and not NOT_OWN.search(link):
                seen.add(link)
                cands.append((link, None))
            if len(cands) > 4:
                break
        for link, body in cands:
            n = score(body if body is not None else get(link), surname)
            if n > best.get(slug, ("", 0, ""))[1]:
                best[slug] = (link, n, p["found_via"])
    rows = list(lists)
    for slug, (link, n, via) in sorted(best.items()):
        report.append(f"{slug}: {n} entries at {link} ({via})")
        if n >= a.min:
            rows.append({"slug": slug, "url": link, "render": "", "found_via": via})
    with (CSV_DIR / "homepage_lists.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["slug", "url", "render", "found_via"], lineterminator="\r\n")
        w.writeheader()
        w.writerows({"found_via": "the maintainer", **r} if not r.get("found_via") else r for r in rows)
    print("\n".join(report))
    print(f"{sum(1 for r in rows if r['slug'] not in have)} publication pages added")


if __name__ == "__main__":
    main()
