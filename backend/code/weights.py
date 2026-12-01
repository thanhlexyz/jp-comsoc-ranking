import collections

from common import read_csv

TARGET = 0.20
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
    tier = lambda v: v["core_rank"] if v["core_rank"] in ("A*", "A", "B") else ("A*" if v["csrankings"] else "")
    peers = collections.defaultdict(list)
    for s, (rate, *_ ) in pooled.items():
        if s in venues and venues[s]["kind"] == "conference" and tier(venues[s]):
            peers[tier(venues[s])].append(rate)
    mean = {t: sum(x) / len(x) for t, x in peers.items()}
    if "A" not in mean and "A*" in mean and "B" in mean:
        mean["A"] = (mean["A*"] + mean["B"]) / 2
    b_weight = weight_of(mean["B"]) if "B" in mean else 0.6
    out = {}
    for s, v in venues.items():
        if v["counted"] != "yes":
            continue
        if v["kind"] == "journal":
            out[s] = {"weight": 1.0 if s in FLAGSHIP else b_weight, "rate": None,
                      "basis": "flagship journal" if s in FLAGSHIP else "Q1 journal (weight of a typical B conference)"}
        elif s in pooled:
            rate, n, a, b = pooled[s]
            out[s] = {"weight": weight_of(rate), "rate": round(rate, 3), "basis": f"own rate, {n} year{'s' if n != 1 else ''} {a}-{b}"}
        elif tier(v) in mean:
            basis = "midpoint of the A* and B peer means (no sourced A rate)" if tier(v) == "A" and "A" not in peers else f"mean of sourced {tier(v)} peers"
            out[s] = {"weight": weight_of(mean[tier(v)]), "rate": round(mean[tier(v)], 3), "basis": basis}
        else:
            out[s] = {"weight": b_weight, "rate": None, "basis": "no rate: weight of a typical B conference"}
    return out, {t: round(m, 3) for t, m in mean.items()}
