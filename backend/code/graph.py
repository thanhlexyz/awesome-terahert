import collections
import itertools
import math

import networkx as nx

from common import split_list

WIDTH = 2400
ASPECT = 3.0
PAD = 30
LABEL_W = 7.2


def edges_of(papers, group_of):
    weight = collections.Counter()
    gpapers = collections.Counter()
    for p in papers:
        gs = sorted({group_of[s] for s in p["slugs"] if s in group_of})
        for g in gs:
            gpapers[g] += 1
        for a, b in itertools.combinations(gs, 2):
            weight[(a, b)] += 1
    return weight, gpapers


def radius_of(deg):
    return round(6.5 + 3.6 * math.sqrt(deg), 1)


def boxes(pos, size):
    return {k: (x - size[k][0], y - size[k][2], x + size[k][1], y + size[k][2]) for k, (x, y) in pos.items()}


def separate(pos, size, rounds=400, gap=6):
    pos = {k: list(v) for k, v in pos.items()}
    w = max((l + r for l, r, _ in size.values()), default=0) + gap
    for _ in range(rounds):
        moved = False
        b = boxes(pos, size)
        keys = sorted(pos, key=lambda k: (b[k][0], k))
        for i, a in enumerate(keys):
            for c in keys[i + 1:]:
                ax0, ay0, ax1, ay1 = b[a]
                cx0, cy0, cx1, cy1 = b[c]
                if cx0 > ax1 + w:
                    break
                ox = min(ax1, cx1) - max(ax0, cx0) + gap
                oy = min(ay1, cy1) - max(ay0, cy0) + gap
                if ox <= 0 or oy <= 0:
                    continue
                moved = True
                if oy < ox:
                    d = oy / 2 * (1 if pos[a][1] >= pos[c][1] else -1)
                    pos[a][1] += d
                    pos[c][1] -= d
                else:
                    d = ox / 2 * (1 if pos[a][0] >= pos[c][0] else -1)
                    pos[a][0] += d
                    pos[c][0] -= d
                b[a] = (pos[a][0] - size[a][0], pos[a][1] - size[a][2], pos[a][0] + size[a][1], pos[a][1] + size[a][2])
                b[c] = (pos[c][0] - size[c][0], pos[c][1] - size[c][2], pos[c][0] + size[c][1], pos[c][1] + size[c][2])
        if not moved:
            break
    return {k: tuple(v) for k, v in pos.items()}


def ordered(g, comp):
    h = nx.Graph()
    h.add_nodes_from(sorted(comp))
    h.add_edges_from(sorted((min(a, b), max(a, b), d) for a, b, d in g.subgraph(comp).edges(data=True)))
    return h


def component_layout(g, size, seed, aspect=1.35):
    n = g.number_of_nodes()
    if n == 1:
        return {next(iter(g.nodes)): (0.0, 0.0)}
    for a, b, d in g.edges(data=True):
        d["dist"] = 1.25 / math.sqrt(d["weight"])
    pos = nx.kamada_kawai_layout(g, weight="dist")
    span = 115 * math.sqrt(n)
    xs = [x for x, _ in pos.values()]
    ys = [y for _, y in pos.values()]
    if (max(ys) - min(ys)) > (max(xs) - min(xs)):
        pos = {k: (y, x) for k, (x, y) in pos.items()}
        xs, ys = ys, xs
    sx = span * math.sqrt(1.35 * aspect) / ((max(xs) - min(xs)) or 1)
    sy = span * math.sqrt(1.35 / aspect) / ((max(ys) - min(ys)) or 1)
    pos = {k: ((x - min(xs)) * sx, (y - min(ys)) * sy) for k, (x, y) in pos.items()}
    pos = separate(pos, size)
    x0 = min(x - size[k][0] for k, (x, _) in pos.items())
    y0 = min(y for _, y in pos.values())
    return {k: (x - x0, y - y0) for k, (x, y) in pos.items()}


def geometry(shape, x, y, r):
    if shape == "square":
        h = 0.89 * r
        return {"rx": round(x - h, 1), "ry": round(y - h, 1), "side": round(2 * h, 1)}
    if shape == "diamond":
        d = 1.25 * r
        pts = [(x, y - d), (x + d, y), (x, y + d), (x - d, y)]
    elif shape == "triangle":
        c = 1.56 * r
        pts = [(x, y - c), (x + c * 0.866, y + c / 2), (x - c * 0.866, y + c / 2)]
    else:
        return {}
    return {"points": " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}


def layout(researchers, groups, papers):
    group_of = {r["slug"]: r["group"] for r in researchers}
    by_slug = {gr["slug"]: gr for gr in groups}
    weight, gpapers = edges_of(papers, group_of)
    weight = {(a, b): w for (a, b), w in weight.items() if a in by_slug and b in by_slug}
    g = nx.Graph()
    for (a, b), w in sorted(weight.items()):
        g.add_edge(a, b, weight=w)
    degree = dict(g.degree())
    comps = sorted(nx.connected_components(g), key=lambda c: (-len(c), min(c)))
    size = {s: (radius_of(degree.get(s, 1)) + 2,
                radius_of(degree.get(s, 1)) + 8 + LABEL_W * len(gr["name"]),
                max(11, radius_of(degree.get(s, 1)) + 3))
            for s, gr in by_slug.items()}
    blocks = []
    for k, comp in enumerate(comps):
        pos = component_layout(ordered(g, comp), size, seed=k + 1, aspect=ASPECT if len(comp) >= 20 else 1.35)
        blocks.append((comp, pos))
    gap = 110
    dims = []
    for comp, pos in blocks:
        dims.append((max(x + size[s][1] for s, (x, _) in pos.items()) + 12, max(y for _, y in pos.values()) + 24))
    full = max([WIDTH] + [w + 2 * PAD for w, _ in dims])
    placed, x0, y0, row = {}, PAD, PAD, 0
    for (comp, pos), (w, h) in zip(blocks, dims):
        if x0 > PAD and x0 + w > full - PAD:
            x0, y0, row = PAD, y0 + row + gap, 0
        for s, (x, y) in pos.items():
            placed[s] = (x0 + x, y0 + y + 12)
        x0 += w + gap
        row = max(row, h)
    height = y0 + row + PAD
    width = max([WIDTH] + [x + LABEL_W * len(by_slug[s]["name"]) + 30 for s, (x, _) in placed.items()])
    nodes = []
    for s, (x, y) in placed.items():
        gr = by_slug[s]
        pc = gpapers[s] or gr["papers"]
        radius = radius_of(degree[s])
        nodes.append({"id": s, "name": gr["name"], "x": round(x, 1), "y": round(y, 1), "r": radius,
                      "lx": round(x + radius + 4, 1), "ly": round(y + 4, 1), "color": gr["color"], "hue": gr["hue"],
                      "shape": gr["shape"], "filled": gr["filled"], **geometry(gr["shape"], x, y, radius),
                      "papers": pc, "degree": degree[s], "group": gr["name"], "group_slug": s,
                      "url": f"groups/{s}/"})
    edges = []
    for (a, b), w in weight.items():
        (x1, y1), (x2, y2) = placed[a], placed[b]
        edges.append({"a": a, "b": b, "a_name": by_slug[a]["name"], "b_name": by_slug[b]["name"], "weight": w,
                      "x1": round(x1, 1), "y1": round(y1, 1), "x2": round(x2, 1), "y2": round(y2, 1),
                      "wx": round((x1 + x2) / 2, 1), "wy": round((y1 + y2) / 2, 1),
                      "width": round(1.2 + 1.3 * math.sqrt(w), 1)})
    drawn = {n["color"] for n in nodes}
    legend = [{"color": gr["color"], "hue": gr["hue"], "shape": gr["shape"], "filled": gr["filled"], "label": gr["name"],
               "slug": gr["slug"], "logo": gr["logo"], "country": gr["country"], "country_name": gr["country_name"]}
              for gr in sorted((x for x in groups if x["legend_order"] is not None), key=lambda x: x["legend_order"])
              if gr["color"] in drawn]
    if "other" in drawn:
        legend.append({"color": "other", "hue": 0, "shape": "circle", "filled": False, "label": "", "slug": ""})
    on_graph = {n["group_slug"] for n in nodes}
    info = {gr["slug"]: {"name": gr["name"], "description": gr["description"], "tools": gr["tools"],
                         "researchers": len(gr["members"]), "papers": gr["papers"], "logo": gr["logo"],
                         "country": gr["country"], "country_name": gr["country_name"],
                         "hue": gr["hue"], "shape": gr["shape"], "filled": gr["filled"]}
            for gr in groups if gr["slug"] in on_graph}
    return {"width": round(width), "height": round(height), "nodes": nodes, "edges": edges, "legend": legend,
            "groups": info}


def coauthors(researchers, people, papers):
    ids = {r["slug"] for r in researchers}
    pids = {r["slug"]: split_list(r["dblp_pids"]) for r in people}
    keys = collections.defaultdict(list)
    own = collections.defaultdict(list)
    for p in papers:
        for s in p["slugs"]:
            if s in ids:
                own[s].append(p["key"])
        for a, b in itertools.combinations(sorted(s for s in p["slugs"] if s in ids), 2):
            keys[(a, b)].append(p["key"])
    g = nx.Graph()
    g.add_nodes_from(sorted(ids))
    g.add_edges_from(sorted(keys))
    comps = sorted((sorted(c) for c in nx.connected_components(g)), key=lambda c: (-len(c), c))
    return {"components": [{"size": len(c), "members": c, "papers": sorted({k for m in c for k in own[m]})} for c in comps],
            "people": {r["slug"]: {"name": r["name"], "group": r["group"], "pids": pids.get(r["slug"], []), "papers": sorted(own[r["slug"]])}
                       for r in sorted(researchers, key=lambda r: r["slug"])},
            "edges": [{"a": a, "b": b, "papers": v} for (a, b), v in sorted(keys.items())]}
