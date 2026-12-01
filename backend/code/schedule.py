import datetime
import json
import zoneinfo

from common import LAST_YEAR, fetch, norm

SITES = {"conf/nips": ("https://neurips.cc", "neurips"), "conf/icml": ("https://icml.cc", "icml"), "conf/iclr": ("https://iclr.cc", "iclr")}
CITY = {"Sydney": "Australia/Sydney", "Atlanta": "America/New_York", "Paris": "Europe/Paris", "San Diego": "America/Los_Angeles",
        "Mexico City": "America/Mexico_City", "Vancouver": "America/Vancouver", "Seoul": "Asia/Seoul", "Vienna": "Europe/Vienna",
        "Singapore": "Asia/Singapore", "Rio de Janeiro": "America/Sao_Paulo", "Seattle": "America/Los_Angeles"}
FLAG = {"Sydney": "🇦🇺", "Atlanta": "🇺🇸", "Paris": "🇫🇷", "San Diego": "🇺🇸", "Mexico City": "🇲🇽", "Vancouver": "🇨🇦", "Seoul": "🇰🇷",
        "Vienna": "🇦🇹", "Singapore": "🇸🇬", "Rio de Janeiro": "🇧🇷", "Seattle": "🇺🇸"}
HOST = {("conf/icml", 2026): "Seoul", ("conf/iclr", 2026): "Rio de Janeiro"}


def events(stream, year):
    site, key = SITES[stream]
    data = fetch(f"{site}/static/virtual/data/{key}-{year}-orals-posters.json", f"virtual/{key}-{year}.json", max_age=7)
    if not data or not data.lstrip().startswith(b"{"):
        return []
    return json.loads(data).get("results", [])


def sessions(paper_rows, people):
    out = {}
    for stream in SITES:
        mine = {(p["year"], norm(p["title"])): p for p in paper_rows if p["year"] == LAST_YEAR and p["venue_slug"] == stream.replace("/", "-")}
        if not mine:
            continue
        rows = []
        for r in events(stream, LAST_YEAR):
            p = mine.get((LAST_YEAR, norm(r.get("name") or "")))
            if not p or not r.get("starttime"):
                continue
            sess = r.get("session") or ""
            city = next((c for c in CITY if sess.startswith(c)), HOST.get((stream, LAST_YEAR), ""))
            tz = zoneinfo.ZoneInfo(CITY.get(city, "UTC"))
            start = datetime.datetime.fromisoformat(r["starttime"]).astimezone(tz)
            end = datetime.datetime.fromisoformat(r["endtime"]).astimezone(tz) if r.get("endtime") else None
            rows.append({"start": start.isoformat(), "day": start.strftime("%a %d %b"), "time": start.strftime("%H:%M") + (end.strftime("–%H:%M") if end else ""),
                         "zone": start.strftime("%Z"), "city": city, "flag": FLAG.get(city, ""), "session": sess, "room": r.get("room_name") or "",
                         "poster": r.get("poster_position") or "", "kind": r.get("event_type") or "", "title": p["title"], "key": p["key"],
                         "people": [{"slug": s, "name": people[s]["name"], "name_ja": people[s].get("name_ja", "")} for s in p["listed"] if s in people]})
        rows.sort(key=lambda x: x["start"])
        if rows:
            out[stream.replace("/", "-")] = {"year": LAST_YEAR, "rows": rows}
    return out
