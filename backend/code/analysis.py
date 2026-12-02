import collections
import math
import re

import charts
from common import FIRST_YEAR, LAST_YEAR, norm, read_csv

CATS = [("hue2 cat", "A* conference", "astar"), ("hue1 cat", "Q1 journal", "journal"), ("hue3 cat", "A/B conference", "other")]
ORIGINS = ["Japan", "China", "Vietnam", "Other"]
VN = set("nguyen tran le pham hoang huynh phan vu vo dang bui do ngo duong truong dinh trinh dao doan luong quach".split())
KR = set("kim lee park choi jung jeong kang cho yoon yun jang lim han oh seo shin kwon hwang ahn song yoo hong jeon ko moon son bae baek heo nam pyo eum kwoen ryu chung".split())
CN = set(("wang li zhang liu chen yang zhao huang zhou wu xu sun hu zhu gao lin he guo ma luo liang song zheng xie han tang feng yu dong "
          "xiao cheng cao yuan deng fu shen zeng peng lu su jiang cai jia ding wei xue ye yan pan du dai xia zhong tian ren fan fang shi "
          "yao tan liao zou xiong jin hao kong bai cui kang mao qiu qin shao wan gu lai qian qi mu shan bao ji mei ying gui shao miao "
          "qiao wen zhan lou yin tao hou meng ning zhuang").split())
SYL = sorted({c + v for c in ["", "k", "s", "t", "n", "h", "m", "y", "r", "w", "g", "z", "d", "b", "p", "f", "j",
                                "ky", "sh", "ch", "ny", "hy", "my", "ry", "gy", "by", "py", "ts"] for v in "aiueo"} | {"n"}, key=len, reverse=True)


def kana(t):
    ok = [True] + [False] * len(t)
    for i in range(len(t)):
        if not ok[i]:
            continue
        if i + 1 < len(t) and t[i] == t[i + 1] and t[i] in "kstpmn":
            ok[i + 1] = True
        if t[i] == "h" and i > 0 and t[i - 1] == "o":
            ok[i + 1] = True
        if t[i] == "m" and i + 1 < len(t) and t[i + 1] in "bp":
            ok[i + 1] = True
        for syl in SYL:
            if t.startswith(syl, i):
                ok[i + len(syl)] = True
    return ok[len(t)]


def origin_of(name, overrides):
    o, src = _origin_of(name, overrides)
    return ("Other", src + "; Korea grouped with Other") if o == "Korea" else (o, src)


def _origin_of(name, overrides):
    o = overrides.get(norm(name))
    if o:
        return o, "origin.csv"
    toks = [t for t in re.split(r"[\s.]+", norm(name).replace("-", " ")) if len(t) > 1]
    if not toks:
        return "Other", "name (estimate)"
    first, last = toks[0], toks[-1]
    if "-" in name and (last in CN or first in CN or last in {"chiang", "liao", "hsien", "hung", "peng"}):
        return "China", "name (estimate: hyphenated given name, likely Taiwan, grouped with China as the maintainer decided)"
    if last in VN or first in VN:
        return "Vietnam", "name (estimate)"
    jp = 2 <= len(toks) <= 3 and all(kana(t) for t in toks)
    if last in CN and not (jp and len(last) > 4):
        return "China", "name (estimate)"
    if jp and last not in KR:
        return "Japan", "name (estimate)"
    if last in KR or (first in KR and not kana(last)):
        return "Korea", "name (estimate)"
    if first in CN and not kana(last):
        return "China", "name (estimate)"
    if jp:
        return "Japan", "name (estimate)"
    return "Other", "name (estimate)"


def percent(values, v):
    if v <= 0:
        return None
    rank = 1 + sum(1 for x in values if x > v)
    return max(1, math.ceil(100 * rank / len(values)))


def year_series(papers):
    first = max(FIRST_YEAR, min((p["year"] for p in papers), default=LAST_YEAR))
    years = list(range(first, LAST_YEAR + 1))
    series = []
    for cls, name, key in CATS:
        c = collections.Counter(p["year"] for p in papers if p["group"] == key)
        series.append((cls, name, [c[y] for y in years]))
    return years, series


def enrich(researchers, inst_rows, lab_rows, paper_rows, lab_names):
    lab_ja_names = {l["key"]: l.get("name_ja", "") for l in lab_rows}
    shown = [r for r in researchers if r.get("shown", r["papers"]) and not r.get("honorary")]
    overrides = {norm(r["name"]): r["origin"] for r in read_csv("origin.csv")}
    country = {norm(r["name"]): (r.get("country") or "", r["source"]) for r in read_csv("origin.csv")}
    for r in researchers:
        r["origin"], r["origin_source"] = origin_of(r["name"], overrides)
        c, src = country.get(norm(r["name"]), ("", ""))
        c = c or {"Japan": "JP", "China": "CN", "Vietnam": "VN"}.get(r["origin"]) or ("KR" if "Korea" in r["origin_source"] else "")
        c = "TW" if "likely Taiwan" in r["origin_source"] and not country.get(norm(r["name"]), ("", ""))[0] else c
        r["country"] = c
        r["origin_flag"] = "".join(chr(0x1F1E6 + ord(x) - 65) for x in c) if c else "\U0001F310"
        r["origin_country_source"] = src or r["origin_source"]
    pct = {}
    for k, period in ((0, "recent"), (3, "total")):
        for cat in ("all", "journal", "astar", "other"):
            vals = {r["slug"]: (sum(v[k] for v in r["mix_score"].values()) if cat == "all" else r["mix_score"][cat][k]) for r in shown}
            pool = list(vals.values())
            for s, v in vals.items():
                pct.setdefault(s, {}).setdefault(period, {})[cat] = percent(pool, v)
    for r in researchers:
        r["pct"] = pct.get(r["slug"], {})
        r["pct_n"] = len(shown)

    by_inst = collections.defaultdict(list)
    for r in shown:
        by_inst[r["institution"]].append(r)
    count = sorted(by_inst, key=lambda k: -len(by_inst[k]))
    hue = {k: i + 1 for i, k in enumerate(count[:8])}
    years = list(range(FIRST_YEAR, LAST_YEAR + 1))
    yl, ys = year_series(paper_rows)
    top = inst_rows[:15]
    overall = {
        "years": charts.stacked_columns("Counted papers per year, by venue category", yl, ys, plot_h=240),
        "institutions": charts.hstack("Score of the 15 leading institutions, by venue category",
                                      [(i["short"] or i["name"], f"/institutions/{i['key']}/", [i["mix_score"][c][3] for _, _, c in CATS]) for i in top],
                                      [(cls, n) for cls, n, _ in CATS], unit="score"),
        "pie": pie_of("Score by institution", [(i["key"], i["short"] or i["name"], i["score"], f"/institutions/{i['key']}/") for i in inst_rows],
                      {k: f"hue{v}" for k, v in hue.items()}, "score"),
        "origins": [],
    }
    for o in ORIGINS:
        rs = [r for r in shown if r["origin"] == o]
        overall["origins"].append({"origin": o, "researchers": len(rs), "score": round(sum(r["score"] for r in rs), 2), "reward": round(sum(r["wscore"] for r in rs), 2),
                                   "papers": sum(1 for p in paper_rows if set(p["listed"]) & {r["slug"] for r in rs}),
                                   "professors": sum(1 for r in rs if r["rank"] in ("Professor", "Emeritus Professor")),
                                   "associate": sum(1 for r in rs if r["rank"] == "Associate Professor"),
                                   "assistant": sum(1 for r in rs if r["rank"] == "Assistant Professor"),
                                   "researcher": sum(1 for r in rs if r["rank"] == "Researcher"),
                                   "unknown": sum(1 for r in rs if not r["rank"])})
    cc = collections.Counter(r["country"] for r in shown)
    for r in researchers:
        r["country_group"] = (r["country"] or "XX") if cc[r["country"]] > 1 else "OT"
    gc = collections.Counter(r["country_group"] for r in shown)
    flag = {r["country_group"]: r["origin_flag"] for r in shown}
    overall["countries"] = [{"code": c, "flag": "\U0001F310" if c == "OT" else flag[c], "n": n, "pct": round(100 * n / gc.most_common(1)[0][1], 1)}
                            for c, n in sorted(gc.items(), key=lambda x: (x[0] in ("OT", "XX"), -x[1], x[0]))]
    overall["country_rows"] = []
    for c in [x["code"] for x in overall["countries"]]:
        rs = [r for r in shown if r["country_group"] == c]
        overall["country_rows"].append({"code": c, "flag": next(x["flag"] for x in overall["countries"] if x["code"] == c), "researchers": len(rs),
                                        "reward": round(sum(r["wscore"] for r in rs), 2),
                                        "papers": sum(1 for p in paper_rows if set(p["listed"]) & {r["slug"] for r in rs}),
                                        "professors": sum(1 for r in rs if r["rank"] in ("Professor", "Emeritus Professor")),
                                        "associate": sum(1 for r in rs if r["rank"] == "Associate Professor"),
                                        "assistant": sum(1 for r in rs if r["rank"] == "Assistant Professor"),
                                        "researcher": sum(1 for r in rs if r["rank"] == "Researcher"),
                                        "unknown": sum(1 for r in rs if not r["rank"])})
    overall["origin_pie"] = pie_of("Score by country of origin (estimate)",
                                   [(o["origin"].lower(), o["origin"], o["score"], f"#{o['origin'].lower()}") for o in overall["origins"]],
                                   {o.lower(): f"hue{i + 1}" for i, o in enumerate(ORIGINS)}, "score")

    for i in inst_rows:
        members = by_inst.get(i["key"], [])
        groups = collections.defaultdict(list)
        for r in members:
            groups[r["lab"]].append(r)
        i["lab_table"] = sorted(({"key": k, "name": lab_names.get(k, "No lab recorded"), "name_ja": lab_ja_names.get(k, ""), "members": len(v),
                                  "score": round(sum(r["score"] for r in v), 2),
                                  "papers": len({p["key"] for p in paper_rows if set(p["listed"]) & {r["slug"] for r in v}})}
                                 for k, v in groups.items()), key=lambda x: (x["key"] == "", -x["score"]))
        i["charts"] = {}
        if len(members) < 2 or i["papers"] < 10:
            continue
        slugs = {r["slug"] for r in members}
        ps = [p for p in paper_rows if set(p["listed"]) & slugs]
        yl, ys = year_series(ps)
        i["charts"]["years"] = charts.stacked_columns(f"{i['name']}: counted papers of current members per year", yl, ys)
        if len(groups) > 1:
            i["charts"]["labs"] = pie_of(f"{i['name']}: score by lab", [(g["key"] or "none", g["name"].replace("Laboratory", "Lab"), g["score"], f"/labs/{g['key']}/" if g["key"] else "#people")
                                                                      for g in i["lab_table"]], {g["key"] or "none": f"hue{n % 8 + 1}" if g["key"] else "hue0" for n, g in enumerate(i["lab_table"])}, "score")
        partners = collections.Counter()
        names = {x["key"]: x["short"] or x["name"] for x in inst_rows}
        for p in ps:
            for o in set(p["insts"]) - {i["key"]}:
                partners[o] += 1
        rows = [(names.get(k, k), f"/institutions/{k}/", [n]) for k, n in sorted(partners.items(), key=lambda x: (-x[1], x[0]))[:10]]
        if rows:
            i["charts"]["partners"] = charts.hstack(f"{i['name']}: papers shared with other institutions' researchers", rows,
                                                    [("hue7 cat", "Shared counted papers")])

    by_slug = {r["slug"]: r for r in shown}
    for l in lab_rows:
        l["charts"] = {}
        ms = [by_slug[s] for s in l["members"] if s in by_slug]
        if len(ms) < 2 or l["papers"] < 10:
            continue
        slugs = {r["slug"] for r in ms}
        yl, ys = year_series([p for p in paper_rows if set(p["listed"]) & slugs])
        l["charts"]["years"] = charts.stacked_columns(f"{l['name']}: counted papers per year", yl, ys)
        l["charts"]["members"] = pie_of(f"{l['name']}: score by member", [(r["slug"], r["name"], r["score"], f"/researchers/{r['slug']}/") for r in ms],
                                        {r["slug"]: f"hue{n % 8 + 1}" for n, r in enumerate(sorted(ms, key=lambda r: -r["score"]))}, "score")
    return overall


def pie_of(label, rows, cls, unit):
    rows = sorted([r for r in rows if r[2] > 0], key=lambda r: -r[2])
    if len(rows) > 8:
        rest = round(sum(r[2] for r in rows[8:]), 2)
        rows = rows[:8] + [("rest", "Other", rest, "#")]
        cls = dict(cls, rest="hue0")
    rows = [(k, n, round(v, 2), h) for k, n, v, h in rows]
    return charts.pie(label, rows, unit=unit, cls=cls)
