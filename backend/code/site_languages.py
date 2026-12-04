import argparse
import re

from common import AREAS, FRONTEND, HIDDEN, VARIANTS

AREA = {a["key"]: a for a in AREAS}


def join(xs, plain=False):
    if len(xs) == 1:
        return xs[0]
    last = " and " if plain or not any(" and " in x for x in xs) else ", and "
    return ", ".join(xs[:-1]) + last + xs[-1]


def block(n, key, areas):
    a = [AREA[k] for k in areas]
    what = join([x["what"] for x in a])
    since = min(x["first_year"] for x in a)
    short = f"{a[0]['name']}" if len(a) == 1 else "THz"
    return (f"[languages.{key}]\n  weight = {n}\n  locale = 'en-us'\n  [languages.{key}.params]\n"
            f"    short = '{short}'\n    title = '{join([x['name'] for x in a], True)}'\n    what = '{what}'\n"
            f"    description = 'Tracking papers, researchers and groups on {what} at top IEEE journals and conferences since {since}.'\n")


def mount(key):
    return (f"[[module.mounts]]\n  source = 'generated/{key}'\n  target = 'content'\n"
            f"  [module.mounts.sites.matrix]\n    languages = ['{key}']\n")


def hide(head):
    head = re.sub(r"\n  hidden = \[[^\n]*\]", "", head)
    head = re.sub(r"\[\[cascade\]\]\n(?:  .*\n)*\n?", "", head)
    head = head.replace("[params]\n", "[params]\n  hidden = [" + ", ".join(f"'{x}'" for x in HIDDEN) + "]\n", 1)
    if not HIDDEN:
        return head
    paths = ",".join(f"/{x},/{x}/**" for x in HIDDEN)
    return head + ("[[cascade]]\n  [cascade.build]\n    list = 'never'\n    render = 'never'\n"
                   f"  [cascade.target]\n    path = '{{{paths}}}'\n\n")


def main():
    argparse.ArgumentParser(description="Write the Hugo language and content-mount blocks of every area variant into frontend/hugo.toml.").parse_args()
    path = FRONTEND / "hugo.toml"
    s = path.read_text()
    head = hide(s[:s.index("[languages.")])
    content = re.search(r"\[\[module\.mounts\]\]\n  source = 'content'\n.*?languages = \['\*\*'\]\n", s, re.S).group(0)
    tail = s[s.index("[[module.mounts]]\n  source = 'layouts'"):]
    langs = "\n".join(block(n, k, v) for n, (k, v) in enumerate(VARIANTS.items(), 1))
    path.write_text(head + langs + "\n" + content + "\n".join(mount(k) for k in VARIANTS) + tail)
    print(f"{len(VARIANTS)} variants written to {path}")


if __name__ == "__main__":
    main()
