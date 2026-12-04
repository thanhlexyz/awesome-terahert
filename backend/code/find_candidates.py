import argparse
import collections
import datetime
import re
import sys

from common import (FORMAL_OF, name_pids, coauthor_names, shares_coauthor, norm_name, CANDIDATES, GROUPS_CSV, PEOPLE_JSON, ROSTER, TOPICS, TRACK_MIN, VENUE_NAME, all_papers, read_csv,
                    read_json, slugify, split_list, write_csv)

HEAD_MIN = 2
BIG = 10
RFIELDS = ["approved", "slug", "name", "dblp_pids", "aliases", "group", "role", "institution", "institution_short",
           "homepage", "to_confirm", "notes"]
GFIELDS = ["slug", "name", "tools", "url", "institution", "description", "topic", "topic_source", "legend", "notes"]
FIELDS = ["status", "pid", "name", "group", "attack_papers", "last_author", "first_author", "first_year", "last_year",
          "venues", "affiliation", "homepage", "titles"]


def attack_papers():
    t = {r["key"]: r for r in read_csv(TOPICS) if r["decision"] == "yes"}
    out = [p for p in all_papers() if p["key"] in t]
    for p in out:
        r = t[p["key"]]
        p["formal"] = r["topic"] == FORMAL_OF.get(r["area"]) or bool({"formal", FORMAL_OF.get(r["area"])} & set(split_list(r["tags"])))
    return out


def name_index():
    return {n: next(iter(v)) for n, v in name_pids().items() if len(v) == 1}


def author_stats(papers):
    stats = collections.defaultdict(lambda: {"papers": [], "last": 0, "first": 0, "name": ""})
    site = any(not a["pid"] for p in papers for a in p["authors"])
    ix = name_index() if site else {}
    co = coauthor_names() if site else {}
    for p in papers:
        n = len(p["authors"])
        for k, a in enumerate(p["authors"]):
            pid = a["pid"]
            if not pid and norm_name(a["name"]) in ix and shares_coauthor([ix[norm_name(a["name"])]], p, a, co):
                pid = ix[norm_name(a["name"])]
            if not pid:
                continue
            a["pid"] = pid
            s = stats[pid]
            s["name"] = s["name"] or a["name"]
            s["papers"].append(p)
            s["first"] += k == 0
            s["last"] += k == n - 1 and n > 1
    return stats


def summary(papers):
    years = [p["year"] for p in papers]
    venues = collections.Counter(VENUE_NAME[p["venue"]] for p in papers)
    return {"attack_papers": len(papers), "first_year": min(years), "last_year": max(years),
            "venues": "; ".join(f"{v} {n}" for v, n in venues.most_common()),
            "titles": " | ".join(p["title"] for p in sorted(papers, key=lambda p: -p["year"])[:3])}


def promote(stats, roster, groups):
    stamp = datetime.date.today().isoformat()
    pid_slug = {pid: r["slug"] for r in roster if r["approved"] == "yes" for pid in split_list(r["dblp_pids"])}
    slug_group = {r["slug"]: r["group"] for r in roster}
    decided = {pid for r in roster for pid in split_list(r["dblp_pids"])}
    known_groups = {g["slug"] for g in groups}
    added = []
    for pid, s in sorted(stats.items(), key=lambda x: (-x[1]["last"], -len(x[1]["papers"]), x[1]["name"])):
        if pid in decided or (len(s["papers"]) < TRACK_MIN and not any(p["formal"] for p in s["papers"])):
            continue
        shared = collections.Counter()
        for p in s["papers"]:
            for g in {slug_group[pid_slug[a["pid"]]] for a in p["authors"] if a.get("pid") in pid_slug}:
                shared[g] += 1
        slug = slugify(s["name"])
        if slug in {r["slug"] for r in roster}:
            slug = slugify(f"{slug}-{pid.split('/')[-1].replace('-', '')}")
        if shared:
            group, n = shared.most_common(1)[0]
            why = f"group by co-authorship ({n} shared attack papers)"
        else:
            group = slug
            why = "no co-author on the list: own group"
            if group not in known_groups:
                groups.append({"slug": group, "name": f"{s['name']} group", "tools": "", "url": "", "institution": "", "description": "",
                               "topic": "", "topic_source": "", "legend": "", "notes": f"added automatically {stamp}, to confirm"})
                known_groups.add(group)
        pid_slug[pid], slug_group[slug] = slug, group
        roster.append({"approved": "yes", "slug": slug, "name": s["name"], "dblp_pids": pid, "aliases": "",
                       "group": group, "role": "", "institution": "", "institution_short": "", "homepage": "",
                       "to_confirm": f"added automatically ({len(s['papers'])} attack papers); {why}; current post",
                       "notes": f"promoted from the candidates (2+ attack papers) at the maintainer's request, {stamp}"})
        added.append(f"{s['name']} -> {group}")
    return added


def promote_members(stats, roster):
    import json
    import re
    from build_site_data import institution_name
    from common import FRONTEND
    shown = json.loads((FRONTEND / "data" / "all" / "researchers.json").read_text())
    key = lambda s: re.sub(r"[^a-z]", "", institution_name(s).lower())  # noqa: E731
    group_insts = collections.defaultdict(set)
    for r in shown:
        for name in (r.get("institution_name"), r.get("institution_local_name")):
            if name:
                group_insts[r["group"]].add(key(name))
    stamp = datetime.date.today().isoformat()
    pid_slug = {pid: r["slug"] for r in roster if r["approved"] == "yes" for pid in split_list(r["dblp_pids"])}
    slug_group = {r["slug"]: r["group"] for r in roster}
    decided = {pid for r in roster for pid in split_list(r["dblp_pids"])}
    slugs = {r["slug"] for r in roster}
    added = []
    for pid, s in sorted(stats.items(), key=lambda x: x[1]["name"]):
        if pid in decided or len(s["papers"]) != 1:
            continue
        p = s["papers"][0]
        groups = {slug_group[pid_slug[a["pid"]]] for a in p["authors"] if a.get("pid") in pid_slug}
        if len(groups) != 1:
            continue
        group = next(iter(groups))
        me = next(a for a in p["authors"] if a.get("pid") == pid)
        hit = next((i for i in me.get("inst", []) if key(i) in group_insts[group]), None)
        if not hit:
            continue
        slug = slugify(s["name"])
        if slug in slugs:
            slug = slugify(f"{slug}-{pid}")
        slugs.add(slug)
        roster.append({"approved": "yes", "slug": slug, "name": s["name"], "dblp_pids": pid, "aliases": "",
                       "group": group, "role": "", "institution": "", "institution_short": "", "homepage": "",
                       "to_confirm": f"added automatically (1 attack paper); group by co-authorship and institution "
                                     f"({hit}, as a group member); current post",
                       "notes": f"promoted at the maintainer's request (1-paper member of a tracked group), {stamp}"})
        added.append(f"{s['name']} -> {group} ({hit})")
    return added


def regroup(stats, roster, groups):
    pid_slug = {pid: r["slug"] for r in roster if r["approved"] == "yes" for pid in split_list(r["dblp_pids"])}
    auto = {r["slug"] for r in roster if "added automatically" in r["to_confirm"]}
    nohead = {r["slug"] for r in roster if "not a group head" in r["notes"]}
    merged = {g["slug"]: m.group(1) for g in groups if (m := re.search(r"merged into ([a-z0-9-]+)", g["notes"]))}
    small = lambda p: len(p["authors"]) < BIG
    last = collections.Counter(pid_slug.get(p["authors"][-1]["pid"]) for s in stats.values() for p in s["papers"]
                               if len(p["authors"]) > 1 and small(p))
    heads = {x for x, n in last.items() if x and n >= HEAD_MIN and x not in nohead}
    led = collections.defaultdict(collections.Counter)
    co = collections.defaultdict(collections.Counter)
    for p in {id(p): p for s in stats.values() for p in s["papers"]}.values():
        if not small(p):
            continue
        sl = [pid_slug.get(a["pid"]) for a in p["authors"]]
        last = sl[-1] if len(sl) > 1 else None
        for x in filter(None, sl):
            if last in heads and last != x:
                led[x][last] += 1
            for y in filter(None, sl):
                if y != x and y in heads:
                    co[x][y] += 1
    nm = {r["slug"]: r["name"] for r in roster}
    own = {r["slug"]: len(stats[split_list(r["dblp_pids"])[0]]["papers"]) for r in roster if split_list(r["dblp_pids"])[0] in stats}
    lead_of = {}
    for h in heads:
        boss = led[h].most_common(1)
        if boss and boss[0][1] * 2 > own.get(h, 0) and boss[0][0] != h:
            lead_of[h] = boss[0][0]
    def top(h):
        seen = set()
        while (h in lead_of or h in merged) and h not in seen:
            seen.add(h)
            h = merged.get(h) or lead_of[h]
        return h
    known = {g["slug"] for g in groups}
    stamp = datetime.date.today().isoformat()
    for r in roster:
        if r["slug"] not in auto:
            continue
        x = r["slug"]
        if x in heads:
            g = top(x)
        elif led[x]:
            g = top(max(led[x], key=lambda h: (led[x][h], co[x][h], own.get(h, 0))))
        elif co[x]:
            g = top(max(co[x], key=lambda h: (co[x][h], own.get(h, 0))))
        else:
            g = top(x)
        r["group"] = g
        if g not in known:
            groups.append({"slug": g, "name": f"{nm[g]} group", "tools": "", "url": "", "institution": "", "description": "",
                           "topic": "", "topic_source": "", "legend": "", "notes": f"added automatically {stamp}, to confirm"})
            known.add(g)
    used = {r["group"] for r in roster}
    groups[:] = [g for g in groups if g["slug"] in used or g["slug"] in merged]


def main():
    ap = argparse.ArgumentParser(description="Rank the authors of attack papers who are not on the site: undecided authors and roster people below the threshold.")
    ap.add_argument("--min-papers", type=int, default=2, help="least attack papers for an undecided author to be listed")
    ap.add_argument("--promote", action="store_true", help=f"add every undecided author with {TRACK_MIN}+ attack papers to roster.csv")
    ap.add_argument("--promote-members", action="store_true",
                    help="add 1-paper authors who co-wrote with exactly one tracked group, at a member's institution")
    ap.add_argument("--regroup", action="store_true", help="put every automatically added person in the group of the head (last author on 2+ papers) who leads most of their papers")
    args = ap.parse_args()
    papers = attack_papers()
    stats = author_stats(papers)
    roster = read_csv(ROSTER)
    if args.promote:
        groups = read_csv(GROUPS_CSV)
        added = promote(stats, roster, groups)
        write_csv(ROSTER, RFIELDS, roster)
        write_csv(GROUPS_CSV, GFIELDS, groups)
        print(f"{len(added)} authors promoted to roster.csv:\n  " + "\n  ".join(added), file=sys.stderr)
    if args.regroup:
        groups = read_csv(GROUPS_CSV)
        regroup(stats, roster, groups)
        write_csv(ROSTER, RFIELDS, roster)
        write_csv(GROUPS_CSV, GFIELDS, groups)
    if args.promote_members:
        added = promote_members(stats, roster)
        write_csv(ROSTER, RFIELDS, roster)
        print(f"{len(added)} group members with 1 attack paper added to roster.csv:\n  " + "\n  ".join(added), file=sys.stderr)
    people = read_json(PEOPLE_JSON, {})
    decided = {pid for r in roster for pid in split_list(r["dblp_pids"])}
    rows = []
    for r in roster:
        if r["approved"] != "yes":
            continue
        mine = {p["key"]: p for pid in split_list(r["dblp_pids"]) for p in stats.get(pid, {"papers": []})["papers"]}
        if not mine or len(mine) >= TRACK_MIN:
            continue
        pid = split_list(r["dblp_pids"])[0]
        s = stats[pid]
        info = people.get(pid, {})
        rows.append({"status": f"on the roster, below {TRACK_MIN} papers", "pid": pid, "name": r["name"], "group": r["group"],
                     "last_author": s["last"], "first_author": s["first"], **summary(list(mine.values())),
                     "affiliation": r["institution"] or info.get("primary") or "", "homepage": r["homepage"] or info.get("homepage", "")})
    for pid, s in stats.items():
        if pid in decided or len(s["papers"]) < args.min_papers:
            continue
        info = people.get(pid, {})
        rows.append({"status": "undecided", "pid": pid, "name": s["name"], "group": "", "last_author": s["last"],
                     "first_author": s["first"], **summary(s["papers"]),
                     "affiliation": info.get("primary") or "; ".join(info.get("affiliations", [])),
                     "homepage": info.get("homepage", "")})
    rows.sort(key=lambda r: (r["status"] != "undecided", -r["attack_papers"], -r["last_author"], r["name"]))
    write_csv(CANDIDATES, FIELDS, rows)
    print(f"{sum(r['status'] == 'undecided' for r in rows)} undecided candidates with {args.min_papers}+ attack papers, "
          f"{sum(r['status'] != 'undecided' for r in rows)} roster people below {TRACK_MIN}", file=sys.stderr)


if __name__ == "__main__":
    main()
