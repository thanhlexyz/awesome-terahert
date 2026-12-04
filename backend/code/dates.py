import os
import datetime
import gzip
import html
import json
import re

from common import CSV_DIR, JSON_DIR, RAW, norm_title, read_csv, read_json, write_json

PRESENTATIONS = JSON_DIR / "presentations.json"

ACCEPTANCE = CSV_DIR / "acceptance.csv"
ACCEPTED = CSV_DIR / "accepted.csv"


def ident(venue, year, title):
    return f"{venue}/{year}/{norm_title(title)}"


def day(text):
    return datetime.date.fromisoformat(text) if text else None


def notifications():
    out = {}
    for r in read_csv(ACCEPTANCE) if ACCEPTANCE.exists() else []:
        if r["notified"]:
            out.setdefault((r["venue"], int(r["year"])), []).append((day(r["notified"]), r["cycle"], r["source_url"]))
    return {k: sorted(v) for k, v in out.items()}


def seen_dates():
    return {ident(r["venue"], int(r["year"]), r["title"]): day(r["fetched"])
            for r in (read_csv(ACCEPTED) if ACCEPTED.exists() else []) if r.get("fetched")}


def resolve(venue, year, row, cycles, seen=None, today=None, issue=""):
    if row and row.get("accepted"):
        return {"date": day(row["accepted"]), "approx": False, "cycle": "", "source": row.get("accepted_source", "")}
    if not cycles:
        return None
    named = [c for c in cycles if issue and c[1] and c[1].lower() == issue.lower()]
    if named:
        d, cycle, src = named[0]
        return {"date": d, "approx": False, "cycle": cycle, "source": src}
    if len(cycles) == 1:
        d, cycle, src = cycles[0]
        return {"date": d, "approx": False, "cycle": cycle, "source": src}
    limit = seen or today or datetime.date.today()
    past = [c for c in cycles if c[0] <= limit] or cycles[:1]
    d, cycle, src = past[-1]
    return {"date": d, "approx": True, "cycle": cycle, "source": src}


def accepted(papers, today=None):
    cyc, seen = notifications(), seen_dates()
    out = {}
    for p in papers:
        k = ident(p["venue"], p["year"], p["title"])
        w = resolve(p["venue"], p["year"], None, cyc.get((p["venue"], p["year"])), seen.get(k), today, p.get("issue", ""))
        out[p["key"]] = w["date"].isoformat() if w else ""
    return out


def sched(v, y):
    f = RAW / "virtual" / f"{v}-{y}.json.gz"
    return json.loads(gzip.open(f).read()).get("results", []) if f.exists() else []


def kind(t):
    t = t.lower()
    if "oral" in t or "talk" in t or "top-5%" in t or "long presentation" in t:
        return "oral"
    if "spotlight" in t or "top-25%" in t:
        return "spotlight"
    if "highlight" in t:
        return "highlight"
    return ""


RK = {"": 0, "highlight": 1, "spotlight": 1, "oral": 2}


def presentations(papers):
    """ident -> oral / spotlight / highlight, from the conference schedules in raw/ (not in git). Every type found is
    kept in data/json/presentations.json, so a clone without raw/ builds the same pages."""
    out = {}
    for v, y in {(p["venue"], p["year"]) for p in papers}:
        for r in sched(v, y):
            if not r.get("name"):
                continue
            x = "" if (v, y) == ("icml", 2021) and kind(r.get("decision") or "") == "spotlight" else kind(r.get("decision") or "")
            e = f"{r.get('event_type') or ''} {r.get('eventtype') or ''}".lower()
            if "oral" in e:
                x = "oral"
            elif v == "eccv" and r.get("eventtype") == "Spotlight" and not x:
                x = "spotlight"
            k = ident(v, y, r["name"])
            if RK[x] > RK[out.get(k, "")]:
                out[k] = x
    for y in sorted({p["year"] for p in papers if p["venue"] == "cvpr"}):
        for k, x in cvpr_pres(y).items():
            if RK[x] > RK[out.get(k, "")]:
                out[k] = x
    kept = read_json(PRESENTATIONS, {})
    for k, x in kept.items():
        if RK[x] > RK[out.get(k, "")]:
            out[k] = x
    found = {k: x for k, x in sorted(out.items()) if x}
    if found != kept:
        tmp = PRESENTATIONS.with_suffix(f".{os.getpid()}.tmp")
        write_json(tmp, found)
        os.replace(tmp, PRESENTATIONS)
    return out


def cvpr_pres(y):
    rd = lambda k: gzip.open(f).read().decode("utf-8", "replace") if (f := RAW / f"cvpr/{k}-{y}.html.gz").exists() else ""
    t = lambda s: html.unescape(re.sub(r"<[^>]+>|\s+", " ", s)).strip()
    out = {}
    for r in rd("accepted").split("<tr>"):
        m = re.search(r"<strong>(.*?)</strong>", r, re.S)
        if m and 'title="Highlight"' in r:
            out[ident("cvpr", y, t(m.group(1)))] = "highlight"
    for k, x in (("highlights", "highlight"), ("orals", "oral")):
        for m in re.finditer(rf'href="/virtual/{y}/(?:poster|oral)/\d+">([^<]+)<', rd(k)):
            out[ident("cvpr", y, t(m.group(1)))] = x
    return out
