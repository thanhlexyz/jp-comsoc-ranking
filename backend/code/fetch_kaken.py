import argparse
import csv
import gzip
import html
import re

from common import CSV_DIR, RAW, norm, read_csv

JA = {"東北大学": "tohoku", "東京大学": "utokyo", "情報通信研究機構": "nict", "国立情報学研究所": "nii", "電気通信大学": "uec",
      "慶應義塾大学": "keio", "大阪大学": "osaka", "京都大学": "kyoto", "東京理科大学": "tus", "東京科学大学": "sciencetokyo",
      "東京工業大学": "sciencetokyo", "千葉大学": "chiba", "名古屋大学": "nagoya", "信州大学": "shinshu", "会津大学": "aizu",
      "芝浦工業大学": "shibaura", "茨城大学": "ibaraki", "早稲田大学": "waseda", "産業技術総合研究所": "aist",
      "室蘭工業大学": "muroran-institute-of-technology", "金沢大学": "kanazawa-university", "東京都立大学": "tokyo-metropolitan-university",
      "九州工業大学": "kyushu-institute-of-technology", "北海道大学": "hokkaido-university", "広島大学": "hiroshima-university",
      "岡山大学": "okayama-university", "静岡大学": "shizuoka", "豊橋技術科学大学": "tut", "新潟大学": "niigata", "鳥取大学": "tottori",
      "三重大学": "mie", "法政大学": "hosei-university", "工学院大学": "kogakuin-university", "中央大学": "chuo-university",
      "東京農工大学": "tokyo-university-of-agriculture-and-technology", "名古屋工業大学": "nitech", "大阪公立大学": "omu",
      "お茶の水女子大学": "ochanomizu-university", "南山大学": "nanzan-university", "千葉工業大学": "chiba-institute-of-technology",
      "東北工業大学": "tohoku-institute-of-technology", "愛知工科大学": "aichi-university-of-technology",
      "東京情報大学": "tokyo-university-of-information-sciences", "立命館大学": "ritsumeikan-university",
      "広島市立大学": "hiroshima-city-university", "東京都市大学": "tokyo-city-university", "北九州市立大学": "university-of-kitakyushu",
      "福島大学": "fukushima-university", "京都工芸繊維大学": "kyoto-institute-of-technology", "筑波大学": "tsukuba"}
TITLE = [("名誉教授", "Emeritus Professor"), ("准教授", "Associate Professor"), ("助教", "Assistant Professor"),
         ("講師", "Assistant Professor"), ("教授", "Professor")]


def search(name):
    path = RAW / "kaken" / f"{norm(name).replace(' ', '_')}.html.gz"
    if not path.exists():
        return []
    page = gzip.decompress(path.read_bytes())
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page.decode("utf-8", "replace"), flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    out = []
    for m in re.finditer(r"\d+\. ([A-Z][A-Za-z' .-]+?) \S+ \S* ?\((\d{8})\) Affiliation \(Current\) (.+?) (?:Review Section|Affiliation \(based|Keywords|# of)", t):
        out.append({"name": m.group(1).strip(), "id": m.group(2), "aff": m.group(3).strip()})
    return out


def title_of(aff):
    parts = [x.strip() for x in aff.split(",")]
    job = parts[2].split(" ")[0] if len(parts) >= 3 else (parts[-1] if parts else "")
    return next((en for ja, en in TITLE if ja in job), "Researcher"), job


def main():
    ap = argparse.ArgumentParser(description="Fill unknown current roles from saved KAKEN researcher search pages (current affiliation and title); the search itself is disallowed by robots.txt and is not fetched.")
    ap.parse_args()
    roster = {r["slug"]: r for r in read_csv("roster.csv") if r["approved"] == "yes"}
    posts = read_csv("posts.csv")
    first = {}
    for p in posts:
        first.setdefault(p["slug"], p)
    done = 0
    for slug, p in first.items():
        role = p["role"].lower()
        if slug not in roster or not (role.startswith("unknown") or "(kaken:" in role or role in ("", "faculty", "researcher")):
            continue
        name = roster[slug]["name"]
        want = sorted(norm(name).replace("-", " ").split())
        hits = [h for h in search(name) if sorted(norm(h["name"]).replace("-", " ").split()) == want]
        hits = [h for h in hits if any(ja in h["aff"] and JA[ja] == p["institution"] for ja in JA)]
        if len(hits) != 1:
            print(f"  {name}: {len(hits)} matching KAKEN records, skipped")
            continue
        en, job = title_of(hits[0]["aff"])
        p["role"] = f"{en} (KAKEN: {job})"
        if "KAKEN researcher" not in p["source"]:
            p["source"] += f"; KAKEN researcher {hits[0]['id']}: {hits[0]['aff']}"
        done += 1
        print(f"{name}: {en} ({hits[0]['aff']})")
    with (CSV_DIR / "posts.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(posts[0].keys()))
        w.writeheader()
        w.writerows(posts)
    print(f"{done} roles filled from KAKEN")


if __name__ == "__main__":
    main()
