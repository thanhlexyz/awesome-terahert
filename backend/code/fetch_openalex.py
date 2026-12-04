import argparse
import collections
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from common import (FIRST_YEAR, JSON_DIR, LAST_YEAR, PAPERS, PEOPLE_JSON, RAW, VENUE_OA, VENUES, WORK, not_a_paper,
                    norm_title, page_count, write_json, write_jsonl_gz)

OA = "https://api.openalex.org/works"
SELECT = "id,doi,title,publication_year,publication_date,cited_by_count,biblio,type,primary_location,authorships,abstract_inverted_index"
SAWADA = "A5052554000"


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def uninvert(inv):
    if not inv:
        return ""
    pos = {}
    for w, idxs in inv.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def fetch_page(params, cache_name, refresh=False):
    path = RAW / "openalex" / cache_name
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    q = dict(params)
    if os.environ.get("OPENALEX_API_KEY"):
        q["api_key"] = os.environ["OPENALEX_API_KEY"]
    url = f"{OA}?{urllib.parse.urlencode(q)}"
    req = urllib.request.Request(url, headers={"User-Agent": "awesome-terahert/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as r:
                raw = r.read()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            return json.loads(raw)
        except Exception as e:
            if attempt == 3:
                print(f"error fetching {cache_name}: {e}", file=sys.stderr)
                return {"results": [], "meta": {}}
            time.sleep(1.5 * (attempt + 1))


def pull(tag, flt, refresh=False):
    out, cur, n = [], "*", 1
    while cur:
        body = fetch_page({"filter": flt, "per-page": 200, "cursor": cur, "select": SELECT}, f"{tag}-{n}.json", refresh)
        res = body.get("results") or []
        out.extend(res)
        nxt = (body.get("meta") or {}).get("next_cursor")
        if not res or not nxt or nxt == cur:
            break
        cur = nxt
        n += 1
    print(f"  {tag}: {len(out)} works ({n} pages)", file=sys.stderr)
    return out


def main():
    ap = argparse.ArgumentParser(description="Fetch THz, indoor propagation, and ISAC papers from OpenAlex.")
    ap.add_argument("--refresh", action="store_true")
    args = ap.parse_args()

    all_src = "|".join(v["oa_id"] for v in VENUES)
    yr = f"{FIRST_YEAR}-{LAST_YEAR}"

    q_main = (f"primary_location.source.id:{all_src},publication_year:{yr},"
              'title.search:terahertz OR THz OR "sub-THz" OR "300 GHz" OR "300-GHz" OR "D-band" OR "140 GHz" OR "200 GHz" OR "220 GHz" OR "240 GHz"')
    q_indloc = (f"primary_location.source.id:{all_src},publication_year:{yr},"
                'title.search:(indoor AND (localization OR positioning OR tracking OR fingerprinting OR SLAM))')
    q_thzloc = (f"primary_location.source.id:{all_src},publication_year:{yr},"
                'title.search:(localization OR positioning OR tracking OR SLAM),'
                'abstract.search:(terahertz OR THz OR "300 GHz" OR "sub-THz" OR "D-band")')
    q_aiml = (f"primary_location.source.id:{all_src},publication_year:{yr},"
              'title.search:("deep learning" OR "machine learning" OR "neural network" OR "reinforcement learning" OR transformer OR LLM OR "federated learning"),'
              'abstract.search:(terahertz OR THz OR "300 GHz" OR "sub-THz")')
    q_seed = f"authorships.author.id:{SAWADA},publication_year:{yr}"

    raw_works = []
    for tag, flt in (("main", q_main), ("indloc", q_indloc), ("thzloc", q_thzloc), ("aiml", q_aiml), ("seed", q_seed)):
        raw_works.extend(pull(tag, flt, args.refresh))

    papers, seen_id, seen_vt = [], set(), set()
    abstracts, cites = {}, {}
    people_inst = collections.defaultdict(list)
    people_name = {}
    cov = collections.defaultdict(lambda: collections.defaultdict(int))

    for w in raw_works:
        wid = (w.get("id") or "").rsplit("/", 1)[-1]
        if not wid or wid in seen_id:
            continue
        src = ((w.get("primary_location") or {}).get("source") or {}).get("id") or ""
        sid = src.rsplit("/", 1)[-1]
        venue = VENUE_OA.get(sid)
        if not venue:
            continue
        year = w.get("publication_year")
        if not year or year < FIRST_YEAR or year > LAST_YEAR:
            continue
        title = clean(w.get("title"))
        if not title or not_a_paper(venue, title):
            continue
        vt = (venue, norm_title(title))
        if vt in seen_vt:
            continue
        authors = []
        for au in w.get("authorships") or []:
            aobj = au.get("author") or {}
            name = clean(aobj.get("display_name"))
            if not name:
                continue
            pid = (aobj.get("id") or "").rsplit("/", 1)[-1]
            insts = [clean(i.get("display_name")) for i in (au.get("institutions") or []) if i.get("display_name")]
            ccs = [i.get("country_code") for i in (au.get("institutions") or []) if i.get("country_code")]
            authors.append({"name": name, "dblp_name": "", "pid": pid, "inst": insts})
            if pid:
                people_name.setdefault(pid, name)
                if insts:
                    people_inst[pid].append((year, insts[0], ccs[0] if ccs else ""))
        if not authors:
            continue
        seen_id.add(wid)
        seen_vt.add(vt)
        key = f"openalex/{wid}"
        b = w.get("biblio") or {}
        pages = f"{b.get('first_page') or ''}-{b.get('last_page') or ''}".strip("-")
        doi = (w.get("doi") or "").split("doi.org/")[-1].lower()
        papers.append({
            "key": key, "venue": venue, "year": year, "title": title, "doi": doi,
            "pages": pages, "page_count": page_count(pages),
            "url": w.get("doi") or w.get("id") or "", "source": "openalex.org",
            "date": w.get("publication_date") or "", "authors": authors,
        })
        cov[venue][str(year)] += 1
        ab = uninvert(w.get("abstract_inverted_index"))
        if ab:
            abstracts[key] = ab
        cites[key] = {"citations": int(w.get("cited_by_count") or 0), "arxiv": ""}

    papers.sort(key=lambda p: (-p["year"], p["venue"], p["key"]))
    coverage = {v: {y: {"papers": n, "short": 0, "tocs": ["openalex.org"]} for y, n in sorted(ys.items())}
                for v, ys in sorted(cov.items())}
    people = {}
    for pid, name in people_name.items():
        insts = sorted(people_inst.get(pid, []), key=lambda x: -x[0])
        aff = insts[0][1] if insts else ""
        cc = insts[0][2] if insts else ""
        people[pid] = {"name": name, "affiliation": aff, "country": cc, "homepage": "", "orcid": ""}

    write_jsonl_gz(PAPERS, papers)
    write_json(WORK / "coverage.json", coverage)
    write_json(WORK / "abstracts.json", abstracts)
    write_json(JSON_DIR / "citations.json", cites)
    write_json(PEOPLE_JSON, people)
    write_json(JSON_DIR / "site_affiliations.json", {})
    write_json(JSON_DIR / "presentations.json", {})
    print(f"wrote {len(papers)} papers, {len(abstracts)} abstracts, {len(people)} people", file=sys.stderr)


if __name__ == "__main__":
    main()
