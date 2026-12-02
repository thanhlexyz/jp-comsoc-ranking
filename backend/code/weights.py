import collections
import json
import math
import statistics

from common import JSON_DIR, NETWORK_FIELDS, read_csv

TARGET = 0.20
NET_AREAS = {"sigcomm", "nsdi", "mobicom", "mobisys", "sensys", "imc", "sigmetrics"}
FLAGSHIP = {"journals/jsac", "journals/twc", "journals/tcom", "journals/ton", "journals/tmc"}


def pooled_rates():
    by = collections.defaultdict(list)
    for r in read_csv("venue_rates.csv"):
        if str(r.get("preferred")).lower() == "false" or not r["submitted"] or not r["accepted"]:
            continue
        by[r["stream"]].append(r)
    out = {}
    for s, rows in by.items():
        recent = [r for r in rows if int(r["year"]) >= 2015]
        use = recent if len(recent) >= 2 else rows
        sub = sum(int(float(r["submitted"])) for r in use)
        acc = sum(int(float(r["accepted"])) for r in use)
        if sub:
            out[s] = (acc / sub, len(use), min(int(r["year"]) for r in use), max(int(r["year"]) for r in use))
    return out


def weight_of(rate):
    return round(min(1.0, TARGET / rate), 3)


def venue_weights(venues):
    pooled = pooled_rates()
    rank = lambda v: v["core_rank"] if v["core_rank"] in ("A*", "A", "B") else ("A*" if v["csrankings"] else "")
    net = lambda v: any(f in NETWORK_FIELDS for f in v.get("core_field", "").split(";")) or bool(set(v["csrankings"].split(";")) & NET_AREAS)
    peers = collections.defaultdict(list)
    for s, (rate, *_ ) in pooled.items():
        if s in venues and venues[s]["kind"] == "conference" and rank(venues[s]):
            peers[(rank(venues[s]), net(venues[s]))].append(rate)
    mean = {t: sum(x) / len(x) for t, x in peers.items()}
    for n in (True, False):
        if ("A", n) not in mean and ("A*", n) in mean and ("B", n) in mean:
            mean[("A", n)] = (mean[("A*", n)] + mean[("B", n)]) / 2
    b_weight = weight_of(mean[("B", True)]) if ("B", True) in mean else 0.6
    out = {}
    for s, v in venues.items():
        if v["counted"] != "yes":
            continue
        t = (rank(v), net(v))
        t = t if t in mean else (rank(v), not net(v))
        area = "networking" if t[1] else "non-networking"
        if v["kind"] == "journal":
            out[s] = {"weight": 1.0 if s in FLAGSHIP else b_weight, "rate": None,
                      "basis": "flagship journal" if s in FLAGSHIP else "Q1 journal (weight of a typical B conference)"}
        elif s in pooled:
            rate, n, a, b = pooled[s]
            out[s] = {"weight": weight_of(rate), "rate": round(rate, 3), "basis": f"own rate, {n} year{'s' if n != 1 else ''} {a}-{b}"}
        elif t in mean:
            basis = f"midpoint of the {area} A* and B peer means (no sourced A rate)" if t not in peers else f"mean of sourced {area} {t[0]} peers"
            out[s] = {"weight": weight_of(mean[t]), "rate": round(mean[t], 3), "basis": basis}
        else:
            out[s] = {"weight": b_weight, "rate": None, "basis": "no rate: weight of a typical B conference"}
    out = impact_weights(venues, out, rank)
    return out, {f"{t[0]} {'networking' if t[1] else 'other'}": round(m, 3) for t, m in mean.items()}


def impact_weights(venues, old, rank):
    path = JSON_DIR / "impact.json"
    if not path.exists():
        return old
    d = json.loads(path.read_text())
    fields = d.get("fields", {})
    typical = statistics.median([f["cites_outside"] for f in fields.values()]) if fields else 1.0
    raw = {}
    for s, v in d["venues"].items():
        if s in venues and v["n"] >= 30:
            f = fields.get(v.get("home", ""), {})
            raw[s] = (v["top1"] * f.get("cites_outside", typical), f.get("name", v.get("home_name", "")), f.get("cites_outside", typical))
    if not raw:
        return old
    top = max(x for x, _, _ in raw.values())
    out = {}
    for s, (x, field, infl) in raw.items():
        v = d["venues"][s]
        out[s] = {"weight": round(math.sqrt(x / top), 3), "rate": old.get(s, {}).get("rate"),
                  "basis": f"citation impact: {100 * v['top1']:.1f}% of papers in their field's top 1%; field {field} draws {infl:.1f} citations per paper from other fields (OpenAlex, 2019-2023)"}
    peers = collections.defaultdict(list)
    for s, w in out.items():
        peers[(venues[s]["kind"], rank(venues[s]))].append(w["weight"])
    for s, w in old.items():
        if s in out:
            continue
        group = peers.get((venues[s]["kind"], rank(venues[s]))) or peers.get((venues[s]["kind"], "B")) or [0.3]
        out[s] = {"weight": round(statistics.median(group), 3), "rate": w.get("rate"),
                  "basis": f"citation impact not measured: median of measured {venues[s]['kind']}s of rank {rank(venues[s]) or 'Q1'}"}
    return out
