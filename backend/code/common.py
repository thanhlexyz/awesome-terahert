import itertools
import csv
import datetime
import gzip
import html
import json
import re
import unicodedata
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
CSV_DIR = BACKEND / "data" / "csv"
JSON_DIR = BACKEND / "data" / "json"
FRONTEND = BACKEND.parent / "frontend"
RAW = BACKEND / "data" / "raw"
WORK = BACKEND / "work"
PAPERS = WORK / "papers.jsonl.gz"
VIRTUAL = WORK / "virtual.jsonl.gz"
VIRTUAL_COVERAGE = WORK / "coverage_virtual.json"
VIRTUAL_SITES = {}
RESEARCHR = WORK / "researchr.jsonl.gz"
RESEARCHR_COVERAGE = WORK / "coverage_researchr.json"
ROBOTICS = WORK / "robotics.jsonl.gz"
ROBOTICS_COVERAGE = WORK / "coverage_robotics.json"
RESEARCHR_TRACKS = {}

ROSTER = CSV_DIR / "roster.csv"
TOPICS = CSV_DIR / "topics.csv"
GROUPS_CSV = CSV_DIR / "groups.csv"
TRACKED_CSV = CSV_DIR / "tracked.csv"
CANDIDATES = CSV_DIR / "candidates.csv"
ACCEPTED = CSV_DIR / "accepted.csv"
PEOPLE_JSON = JSON_DIR / "people.json"

FIRST_YEAR = 2019
LAST_YEAR = datetime.date.today().year
YEARS = list(range(FIRST_YEAR, LAST_YEAR + 1))
MIN_PAGES = 1
TRACK_MIN = 2
LABEL_MIN = 4

VENUES = [
    {"key": "ttst", "name": "T-TST", "full_name": "IEEE Transactions on Terahertz Science and Technology",
     "oa_id": "S202289667", "kind": "journal"},
    {"key": "jsac", "name": "JSAC", "full_name": "IEEE Journal on Selected Areas in Communications",
     "oa_id": "S90422530", "kind": "journal"},
    {"key": "twc", "name": "TWC", "full_name": "IEEE Transactions on Wireless Communications",
     "oa_id": "S63459445", "kind": "journal"},
    {"key": "tcom", "name": "TCOM", "full_name": "IEEE Transactions on Communications",
     "oa_id": "S196647941", "kind": "journal"},
    {"key": "tap", "name": "TAP", "full_name": "IEEE Transactions on Antennas and Propagation",
     "oa_id": "S85738991", "kind": "journal"},
    {"key": "tmtt", "name": "TMTT", "full_name": "IEEE Transactions on Microwave Theory and Techniques",
     "oa_id": "S198879913", "kind": "journal"},
    {"key": "commag", "name": "ComMag", "full_name": "IEEE Communications Magazine",
     "oa_id": "S158797327", "kind": "journal"},
    {"key": "icc", "name": "ICC", "full_name": "IEEE International Conference on Communications",
     "oa_id": "S4306419201", "kind": "conf"},
    {"key": "globecom", "name": "GLOBECOM", "full_name": "IEEE Global Communications Conference",
     "oa_id": "S4210205019", "kind": "conf"},
    {"key": "eucap", "name": "EuCAP", "full_name": "European Conference on Antennas and Propagation",
     "oa_id": "S4306418306", "kind": "conf"},
    {"key": "vtc", "name": "VTC", "full_name": "IEEE Vehicular Technology Conference",
     "oa_id": "S4210185404", "kind": "conf"},
    {"key": "pimrc", "name": "PIMRC", "full_name": "IEEE International Symposium on Personal, Indoor and Mobile Radio Communications",
     "oa_id": "S4363605306", "kind": "conf"},
    {"key": "wpmc", "name": "WPMC", "full_name": "International Symposium on Wireless Personal Multimedia Communications",
     "oa_id": "S4363607502", "kind": "conf"},
    {"key": "irmmw", "name": "IRMMW-THz", "full_name": "International Conference on Infrared, Millimeter, and Terahertz Waves",
     "oa_id": "S4363607742", "kind": "conf"},
]
VENUE_KEYS = [v["key"] for v in VENUES]
VENUE_NAME = {v["key"]: v["name"] for v in VENUES}
VENUE_OA = {v["oa_id"]: v["key"] for v in VENUES}

VENUE_MONTH = {
    "ttst": 7, "jsac": 6, "twc": 6, "tcom": 6, "tap": 6, "tmtt": 6, "commag": 6,
    "icc": 6, "globecom": 12, "eucap": 4, "vtc": 9, "pimrc": 9, "wpmc": 11, "irmmw": 9,
}
MONTH_EXCEPTIONS = {}


def conference_month(venue, year):
    return f"{year}-{MONTH_EXCEPTIONS.get((venue, year), VENUE_MONTH.get(venue, 6)):02d}"


def held(venue, year):
    return True


FIELDS = [
    {"key": "commj", "name": "Comms J.", "full_name": "Communications journals",
     "venues": ["jsac", "twc", "tcom", "commag"]},
    {"key": "rfj", "name": "THz & RF J.", "full_name": "THz, antennas and microwave journals",
     "venues": ["ttst", "tap", "tmtt"]},
    {"key": "commc", "name": "Comms Conf.", "full_name": "Communications conferences",
     "venues": ["icc", "globecom", "vtc", "pimrc", "wpmc"]},
    {"key": "rfc", "name": "Ant. & THz Conf.", "full_name": "Antennas and THz conferences",
     "venues": ["eucap", "irmmw"]},
]
for _f in FIELDS:
    _f["names"] = [VENUE_NAME[k] for k in _f["venues"]]
FIELD_OF = {v: f["key"] for f in FIELDS for v in f["venues"]}
SCORED_FIELDS = [f["key"] for f in FIELDS]

TOPIC_LIST = [
    {"key": "thz-theory", "area": "thz", "line": (1, "solid"), "name": "Information theory & channel capacity",
     "description": "Fundamental capacity bounds, outage and ergodic performance analysis, and information-theoretic limits of terahertz and sub-THz wireless links."},
    {"key": "thz-phy", "area": "thz", "line": (2, "solid"), "name": "Modulation, waveforms & coding",
     "description": "OFDM, DFT-s-OFDM, OTFS, single-carrier waveforms, LDPC, Turbo and Polar coding, and phase-noise or RF-impairment compensation for 300 GHz and sub-THz communications."},
    {"key": "thz-mimo", "area": "thz", "line": (3, "solid"), "name": "Beamforming, UM-MIMO & RIS",
     "description": "Ultra-massive MIMO, hybrid precoding, near-field and beam-squint compensation, and reconfigurable intelligent surfaces for THz links."},
    {"key": "thz-testbed", "area": "thz", "line": (1, "dashed"), "name": "Experimental testbeds & transceivers",
     "description": "Over-the-air 300 GHz and sub-THz communication demonstrations, photonics-aided and CMOS/III-V RFIC transceivers, and hardware testbeds."},
    {"key": "thz-mac", "area": "thz", "line": (2, "dashed"), "name": "MAC, networks & resource allocation",
     "description": "Beam alignment and tracking, directional MAC protocols, scheduling, interference management, and 6G THz backhaul or access networks."},
    {"key": "thz-other", "area": "thz", "line": (3, "dashed"), "name": "Other THz communications",
     "description": "Molecular absorption, atmospheric and weather attenuation, space/UAV THz links, and broader THz communication system studies."},
    {"key": "in-model", "area": "indoor", "line": (1, "solid"), "name": "Statistical & analytical channel models",
     "description": "Stochastic, Saleh-Valenzuela, cluster, multipath and power-delay-profile models for indoor terahertz and sub-THz channels."},
    {"key": "in-meas", "area": "indoor", "line": (2, "solid"), "name": "Indoor channel measurements & characterization",
     "description": "Empirical 300 GHz, 140 GHz and D-band propagation measurements in corridors, offices, conference rooms, labs and data centers."},
    {"key": "in-raytrace", "area": "indoor", "line": (3, "solid"), "name": "Ray tracing & wireless emulators",
     "description": "Deterministic ray-tracing channel modeling, site-specific calibration in industrial and smart-factory environments, and wireless channel emulators."},
    {"key": "in-material", "area": "indoor", "line": (1, "dashed"), "name": "Material, reflection & blockage modeling",
     "description": "Building-material reflection and penetration loss, rough-surface scattering, diffuse multipath, and human-body blockage at sub-THz and THz frequencies."},
    {"key": "in-other", "area": "indoor", "line": (2, "dashed"), "name": "Other indoor THz propagation",
     "description": "Indoor antenna-channel interaction, coverage planning, and indoor THz propagation studies outside the main categories."},
    {"key": "isac-theory", "area": "isac", "line": (1, "solid"), "name": "ISAC fundamental limits & theory",
     "description": "Cramér-Rao bounds, capacity-distortion tradeoffs, and theoretical foundations of terahertz integrated sensing and communications."},
    {"key": "isac-waveform", "area": "isac", "line": (2, "solid"), "name": "Joint waveform & signal processing",
     "description": "OFDM, OTFS, chirp and dual-function waveforms, pilot design, and joint target and channel estimation for THz ISAC."},
    {"key": "isac-beam", "area": "isac", "line": (3, "solid"), "name": "ISAC beamforming, MIMO & RIS",
     "description": "Near-field and far-field joint beamforming, holographic MIMO, beam-squint-aware sensing, and RIS-assisted THz ISAC."},
    {"key": "isac-loc", "area": "isac", "line": (1, "dashed"), "name": "Localization, imaging & mapping",
     "description": "Centimeter- and millimeter-level 3D localization, SLAM, indoor environment mapping, and joint THz radar-imaging with communications."},
    {"key": "isac-other", "area": "isac", "line": (2, "dashed"), "name": "Other THz ISAC & sensing",
     "description": "Experimental THz ISAC testbeds, vehicular and UAV THz ISAC, security, and architectural studies."},
]

AREAS = [
    {"key": "thz", "name": "THz Comms", "full_name": "Terahertz communications & systems", "first_year": 2019, "formal": "thz-theory",
     "what": "terahertz communications and systems",
     "description": "Terahertz and sub-THz (100–300+ GHz) wireless communications: OFDM/waveforms, channel coding, UM-MIMO, RIS, experimental testbeds, and 6G THz networking."},
    {"key": "indoor", "name": "Indoor", "full_name": "Indoor THz propagation & channel modeling", "first_year": 2019, "formal": "in-model",
     "what": "indoor terahertz propagation and channel modeling",
     "description": "Indoor sub-THz and 300 GHz channel measurements, power delay profiles, corridor and industrial ray tracing, material scattering, blockage, and wireless emulators."},
    {"key": "isac", "name": "ISAC", "full_name": "Terahertz integrated sensing & communications", "first_year": 2019, "formal": "isac-theory",
     "what": "terahertz integrated sensing and communications (ISAC)",
     "description": "Joint communication and sensing (ISAC/JCAS) in terahertz and sub-THz bands: waveforms, near-field beamforming, RIS, localization, imaging, and mapping."},
]
HIDDEN = []
AREA_KEYS = [a["key"] for a in AREAS]
AREA_NAME = {a["key"]: a["name"] for a in AREAS}
FIRST_YEAR_OF = {a["key"]: a["first_year"] for a in AREAS}
FORMAL_OF = {a["key"]: a["formal"] for a in AREAS}
VARIANTS = {("all" if len(c) == len(AREA_KEYS) else "-".join(c)): list(c)
            for n in range(len(AREA_KEYS), 0, -1) for c in itertools.combinations(AREA_KEYS, n)}
TOPIC_KEYS = [t["key"] for t in TOPIC_LIST]
TOPIC_NAME = {t["key"]: t["name"] for t in TOPIC_LIST}
TOPIC_AREA = {t["key"]: t["area"] for t in TOPIC_LIST}
FIRST_YEAR = min(FIRST_YEAR_OF.values())


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def norm_name(s):
    s = strip_accents(html.unescape(s or ""))
    return " ".join(re.sub(r"[^A-Za-z0-9]+", " ", s).lower().split())


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", strip_accents(s).lower()).strip("-")


def dblp_name(name):
    return re.sub(r"\s+\d{4}$", "", name or "")


TITLE_STOPWORDS = {"a", "an", "the", "on", "of", "in", "for", "and", "to", "with", "at", "by", "from", "is", "are"}


def family_name(name):
    tokens = [t for t in norm_name(dblp_name(name)).split() if not t.isdigit()]
    return tokens[-1] if tokens else "anon"


def scholar_id(first_author, year, title):
    words = [w for w in re.findall(r"[a-z0-9]+", strip_accents(html.unescape(title or "")).lower())]
    word = next((w for w in words if w not in TITLE_STOPWORDS), words[0] if words else "untitled")
    return f"{family_name(first_author)}{year}{word}"


def assign_ids(papers):
    seen = {}
    for p in sorted(papers, key=lambda p: (p["year"], p["key"])):
        base = scholar_id(p["authors"][0]["name"] if p["authors"] else "", p["year"], p["title"])
        n = seen.get(base, 0)
        seen[base] = n + 1
        p["id"] = base if n == 0 else f"{base}{chr(ord('a') + n)}"
    return papers


SMALL_WORDS = {"a", "an", "the", "and", "or", "but", "nor", "for", "of", "on", "in", "to", "via", "vs", "vs.", "with",
               "at", "by", "from", "into", "as", "per", "over", "under", "without", "through"}
ACRONYMS = {"thz", "ghz", "mhz", "isac", "jcas", "ofdm", "otfs", "ldpc", "mimo", "um-mimo", "ris", "irs", "6g", "5g",
            "rf", "rfic", "cmos", "pdp", "los", "nlos", "snr", "ber", "csi", "doa", "aoa", "aod", "slam", "uav", "d2d",
            "mac", "phy", "mmwave", "sub-thz", "d-band", "utc-pd", "qcl", "crb", "2d", "3d", "ai", "ml", "dl", "drl"}
ACRONYM_FORM = {"thz": "THz", "ghz": "GHz", "mhz": "MHz", "mmwave": "mmWave", "sub-thz": "sub-THz", "d-band": "D-band"}


def display_title(title):
    letters = [c for c in title if c.isalpha()]
    if len(letters) < 8 or sum(c.isupper() for c in letters) < 0.8 * len(letters):
        return title
    out, start = [], True
    for token in re.split(r"(\s+)", title):
        if not token or token.isspace():
            out.append(token)
            continue
        parts = []
        for k, part in enumerate(token.split("-")):
            core = re.sub(r"[^A-Za-z0-9.]", "", part).lower()
            if core in ACRONYMS:
                word = part.replace(core.upper(), ACRONYM_FORM.get(core, core.upper())) if part.upper() == part else part
            elif any(c.isdigit() for c in part):
                word = part
            elif core in SMALL_WORDS and not start and k == 0:
                word = part.lower()
            else:
                low = part.lower()
                word = re.sub(r"[a-z]", lambda m: m.group(0).upper(), low, count=1)
            parts.append(word)
        out.append("-".join(parts))
        start = token.endswith(":") or token.endswith("?") or token.endswith(".")
    return "".join(out)


NOT_A_PAPER = re.compile(r"\([^()]*\b(?:keynote|invited|tutorial|impact paper)\b[^()]*\)|^message from the\b|\bforeword$"
                         r"|^(?:corrigendum|erratum|editorial|guest editorial|table of contents|author index|front cover)\b", re.I)
POSITION = re.compile(r"\s*position\s*:", re.I)
OFF_TRACKS = {"datasets_benchmarks", "position", "blog", "journal"}


def not_a_paper(venue, title):
    return bool(NOT_A_PAPER.search(title or ""))


def norm_title(title):
    return re.sub(r"[^a-z0-9]+", "", html.unescape(title or "").lower())


def virtual_track(title, sourceurl, event_type, file_has_source):
    return "main"


def page_count(pagination):
    p = (pagination or "").strip()
    m = re.fullmatch(r"(?:\d+:)?(\d+)\s*-\s*(?:\d+:)?(\d+)", p)
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    return b - a + 1 if b >= a else None


def split_list(value):
    return [x.strip() for x in (value or "").split(";") if x.strip()]


def read_jsonl_gz(path):
    if not Path(path).exists():
        return
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def accepted_rows():
    out = []
    for r in read_csv(ACCEPTED) if Path(ACCEPTED).exists() else []:
        key = f"accepted/{r['venue']}{r['year']}/{norm_title(r['title'])[:60]}"
        out.append({"key": key, "venue": r["venue"], "year": int(r["year"]), "title": r["title"], "doi": "", "pages": "",
                    "page_count": None, "url": r["source_url"], "source": "author page", "unofficial": True,
                    "authors": [{"name": n, "dblp_name": "", "pid": "", "inst": []} for n in split_list(r["authors"])]})
    return out


def all_papers():
    papers = [p for p in read_jsonl_gz(PAPERS) if p["venue"] in VENUE_NAME]
    seen = {(p["venue"], norm_title(p["title"])) for p in papers}
    for p in accepted_rows():
        if (p["venue"], norm_title(p["title"])) not in seen:
            seen.add((p["venue"], norm_title(p["title"])))
            papers.append(p)
    return papers


def name_pids(papers=None):
    ix = {}
    for p in papers if papers is not None else all_papers():
        for a in p["authors"]:
            if a.get("pid"):
                ix.setdefault(norm_name(dblp_name(a["name"])), set()).add(a["pid"])
    return ix


def coauthor_names(papers=None):
    co = {}
    for p in papers if papers is not None else all_papers():
        ns = [norm_name(dblp_name(a["name"])) for a in p["authors"]]
        for a, n in zip(p["authors"], ns):
            if a.get("pid"):
                co.setdefault(a["pid"], set()).update(m for m in ns if m != n)
    return co


def shares_coauthor(pids, p, a, co):
    me = norm_name(dblp_name(a["name"]))
    others = {norm_name(dblp_name(b["name"])) for b in p["authors"]} - {me}
    return any(co.get(x, set()) & others for x in pids)


def write_jsonl_gz(path, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def read_json(path, default=None):
    if not Path(path).exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_csv(path, fields, rows):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_csv(path):
    if not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


COUNTRY_NAME = {"GR": "Greece", "CO": "Colombia", "US": "United States", "CN": "China", "GB": "United Kingdom", "DE": "Germany", "CH": "Switzerland",
                "FR": "France", "AU": "Australia", "SG": "Singapore", "AT": "Austria", "JP": "Japan", "IL": "Israel",
                "CA": "Canada", "RU": "Russia", "ES": "Spain", "KR": "South Korea", "IN": "India", "HK": "Hong Kong",
                "DK": "Denmark", "HU": "Hungary", "TW": "Taiwan", "RS": "Serbia", "RW": "Rwanda", "VN": "Vietnam", "PT": "Portugal",
                "FI": "Finland", "MO": "Macao", "NL": "Netherlands", "BE": "Belgium", "SE": "Sweden", "IT": "Italy",
                "NO": "Norway", "IE": "Ireland", "PL": "Poland", "CZ": "Czechia", "SA": "Saudi Arabia",
                "AE": "United Arab Emirates", "BR": "Brazil", "NZ": "New Zealand", "LU": "Luxembourg", "CY": "Cyprus",
                "IR": "Iran", "TR": "Turkey", "MX": "Mexico", "CL": "Chile", "QA": "Qatar", "MY": "Malaysia",
                "PK": "Pakistan", "EG": "Egypt", "ZA": "South Africa", "RO": "Romania", "SK": "Slovakia", "SI": "Slovenia",
                "HR": "Croatia", "BG": "Bulgaria", "UA": "Ukraine", "ID": "Indonesia", "TH": "Thailand"}
_COUNTRY_WORDS = {**{v.lower(): k for k, v in COUNTRY_NAME.items()}, "usa": "US", "u.s.a.": "US", "uk": "GB",
                  "england": "GB", "scotland": "GB", "korea": "KR", "republic of korea": "KR", "prc": "CN",
                  "finnland": "FI", "the netherlands": "NL", "macau": "MO"}
_COUNTRY_HINTS = [
    ("CH", r"\beth\b|zurich|zürich|epfl|lausanne|\bidsia\b|swiss federal"),
    ("GB", r"\blse\b|london school|strathclyde|royal holloway|university of kent|oxford|cambridge|imperial college|\bucl\b|university college london|edinburgh|liverpool|manchester|"
           r"surrey|birmingham|southampton|warwick|king's college|queen mary|bristol|glasgow|sheffield|leeds|nottingham|lancaster|york"),
    ("IL", r"technion|hebrew university|tel aviv|weizmann|bar-ilan|ben-gurion"),
    ("DE", r"\btum\b|technical university of munich|technische universität|tübingen|tuebingen|cispa|saarland|braunschweig|ilmenau|wuppertal|duisburg|essen|bochum|"
           r"saarbrücken|konstanz|kassel|cologne|köln|rwth|aachen|freiburg|max planck|darmstadt|heidelberg|bosch|fraunhofer|erlangen|"
           r"bielefeld|stuttgart|karlsruhe|berlin|dresden|oldenburg|ludwig-maximilians|hannover|hamburg|bremen|kiel|ulm"),
    ("GR", r"athens|\bntua\b|greece|thessaloniki|patras|crete"),
    ("CO", r"colombia|universidad nacional| unal "),
    ("AT", r"austrian institute of technology|\bista\b|ist austria|klosterneuburg|tu wien|vienna|graz|linz"),
    ("FR", r"paul sabatier|aniti|\birit\b|paris|espci|inria|sorbonne|toulouse|grenoble|\bens\b|cnrs|saclay|lille|lyon|thales|rennes|nice|nantes|limoges|bordeaux|telecom"),
    ("NL", r"delft|amsterdam|eindhoven|utrecht|radboud|twente|leiden"),
    ("BE", r"leuven|ghent|louvain|brussel|bruxelles|antwerp"),
    ("SA", r"kaust|king abdullah|saudi|kfupm|king fahd"),
    ("RU", r"moscow|skolkovo|skoltech|saint petersburg|innopolis"),
    ("SE", r"\bkth\b|lund|uppsala|chalmers|linköping|ericsson"),
    ("DK", r"aalborg|copenhagen|\bdtu\b|aarhus"),
    ("FI", r"oulu|aalto|tampere|helsinki|nokia|vtt"),
    ("VN", r"vietnam|hanoi|ho chi minh|vinai|vinuni"),
    ("HU", r"szeged|budapest"),
    ("CZ", r"masaryk|prague|brno|czech technical"),
    ("CY", r"limassol|cyprus"),
    ("CN", r"national university of defense technology|\bnudt\b|southwest university|nanchang|chinese academy|peking|tsinghua|nanjing|east china normal|\becnu\b|zhejiang|shanghai|fudan|wuhan|"
           r"beijing|harbin|sun yat-sen|huazhong|xi'an|xidian|nankai|tianjin|sichuan|shenzhen|hunan|southeast university|uestc|electronic science and technology|"
           r"university of science and technology of china|\bustc\b|alibaba|baidu|tencent|huawei|beihang|jilin|dalian|xiamen|chongqing|hangzhou|southern university of science|bupt|posts and telecommunications"),
    ("HK", r"hong kong|\bhku\b|\bhkust\b|\bcuhk\b|\bcityu\b|\bpolyu\b"),
    ("TW", r"taiwan|national tsing hua|academia sinica|chiao tung|yang ming|cheng kung"),
    ("SG", r"singapore|\bnus\b|nanyang|\bntu\b|\bsmu\b|\bsutd\b|a\*star"),
    ("AU", r"melbourne|sydney|monash|\banu\b|australian national|queensland|adelaide|unsw|csiro|data61|deakin|western australia|macquarie"),
    ("CA", r"toronto|waterloo|simon fraser|british columbia|\bubc\b|mcgill|montr[eé]al|alberta|ottawa|carleton|calgary|concordia|polytechnique"),
    ("KR", r"kaist|seoul|korea|yonsei|postech|sungkyunkwan|etri|samsung|hanyang|gist|dgist|unist"),
    ("JP", r"tokyo|kyoto|nict|national institute of information and communications|osaka|kyushu|riken|tohoku|nagoya|japan|ntt|kddi|fujitsu|nec|mitsubishi|waseda|keio|niigata|chiba|hiroshima|hokkaido|tsukuba|electro-communications"),
    ("IN", r"\biit\b|indian institute|bangalore|bengaluru|iisc|delhi|mumbai|madras|kharagpur|kanpur|roorkee|hyderabad"),
    ("IT", r"verona|genoa|genova|padua|padova|venice|venezia|milano|milan|politecnico|roma|rome|torino|turin\b|pisa|bologna|trento|napoli|naples|siena|florence"),
    ("ES", r"madrid|barcelona|imdea|valencia|carlos iii|catalunya|malaga|vigo|sevilla|zaragoza"),
    ("US", r"\buiuc\b|stanford|carnegie mellon|\bcmu\b|illinois|berkeley|university of california|\bucla\b|\bucsd\b|uc san diego|princeton|harvard|columbia university|cornell|duke|purdue|penn state|"
           r"pennsylvania|university of texas|ut austin|maryland|virginia|wisconsin|university of chicago|michigan|university of washington|washington university|vanderbilt|rutgers|johns hopkins|george mason|"
           r"stony brook|drexel|nebraska|southern california|\busc\b|nasa|northeastern|georgia tech|georgia institute|caltech|california institute|new york university|\bnyu\b|yale|brown university|"
           r"boston|rice university|northwestern|university of minnesota|ohio state|arizona|utah|colorado|oregon|florida|north carolina|iowa|indiana|kansas|kentucky|tennessee|notre dame|dartmouth|"
           r"lehigh|syracuse|case western|ibm|microsoft|nvidia|amazon|meta|google|qualcomm|intel|bell labs|nist|mitre|\bmit\b|massachusetts|texas a&m|university at buffalo|clemson|auburn|houston"),
]
_COUNTRY_RX = [(cc, re.compile(rx, re.I)) for cc, rx in _COUNTRY_HINTS]


def country_of(text):
    t = (text or "").strip()
    if not t:
        return ""
    t = re.sub(r"\s+\([A-Za-z][A-Za-z&.-]{1,11}\)$", "", t) or t
    last = t.rsplit(",", 1)[-1].strip().lower().rstrip(".")
    if last in _COUNTRY_WORDS:
        return _COUNTRY_WORDS[last]
    for cc, rx in _COUNTRY_RX:
        if rx.search(t):
            return cc
    return ""
