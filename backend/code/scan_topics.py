import argparse
import collections
import re
import sys

from common import TOPICS, WORK, all_papers, read_csv, read_json, write_csv

FIELDS = ["key", "venue", "year", "title", "decision", "area", "topic", "tags", "screen", "checked", "note"]

THZ_BAND = re.compile(
    r"\b(?:terahertz|thz|sub-?thz|300[- ]?ghz|2[0-9]{2}[- ]?ghz|1[1-9][0-9][- ]?ghz|d-?band|j-?band|h-?band|g-?band|wr-?3\.?4|wr-?2\.?2)\b",
    re.I,
)
COMM_SYS = re.compile(
    r"\b(?:communicat\w*|wireless|6g|5g|ofdm|dft-?s-?ofdm|otfs|ldpc|turbo code|polar code|modulat\w*|demodulat\w*|"
    r"beamform\w*|precod\w*|mimo|um-?mimo|xl-?mimo|ris\b|irs\b|reconfigurable intelligent|metasurface|"
    r"transceiver|transmitter|receiver|baseband|link\b|links\b|backhaul|fronthaul|access point|cellular|"
    r"network\w*|mac\b|beam alignment|beam tracking|beam squint|beam split|channel|propagation|ray[- ]?trac\w*|"
    r"path loss|power delay|multipath|indoor|corridor|isac|jcas|sensing|localization|positioning|radar|throughput|data rate|gbps|tbps|ber\b|snr\b|sinr\b|outage|capacity|spectral efficiency)\b",
    re.I,
)
OFF_TOPIC = re.compile(
    r"\b(?:spectroscop\w*|cancer|tumor|tumour|biomedic\w*|biological|protein|dna|glucose|pharmaceut\w*|chemical|"
    r"astronom\w*|astrophys\w*|telescope|cryogenic|superconduct\w*|bolometer|synchrotron|free-electron laser|"
    r"quantum cascade laser|qcl\b|tokamak|plasma|graphene absorber|metamaterial absorber|solar cell|photovoltaic|"
    r"art conservation|painting|archaeolog\w*|explosive|drug detection|skin|tissue|blood|moisture|leaf|plant)\b",
    re.I,
)

ISAC_STRONG = re.compile(
    r"\b(?:isac|jcas|integrated sensing and commun|joint commun\w* and sens|joint radar[- ]?commun|"
    r"dual[- ]?function\w* radar|radar[- ]?commun|comm\w* and sens\w*|sens\w* and comm\w*|df?rc\b|"
    r"simultaneous localization and mapping|slam\b)\b",
    re.I,
)
ISAC_LOC = re.compile(
    r"\b(?:localization|positioning|target estimation|target sensing|radar|imaging|environment\w* mapping|"
    r"3d mapping|angle estimation|range estimation|velocity estimation|sensing-assisted|sensing aided|"
    r"joint channel and target|integrated localization)\b",
    re.I,
)
INDOOR_STRONG = re.compile(
    r"\b(?:indoor|corridor|office|conference room|hallway|classroom|laboratory|lab environment|data center|"
    r"datacenter|smart factory|industrial environment|factory floor|in-building|building material|"
    r"power delay profile|pdp\b|ray[- ]?trac\w*|wireless emulator|channel emulator|channel sound\w*|"
    r"channel measurement|propagation measurement|channel characterization|channel model\w*|"
    r"penetration loss|reflection loss|rough surface|diffuse scattering|human blockage|human body blockage|"
    r"multipath cluster|delay spread|angular spread|path loss model)\b",
    re.I,
)

ISAC_THEORY = re.compile(r"\b(?:cram[eé]r[- ]?rao|crb\b|crlb\b|capacity[- ]?distortion|fundamental limit|information[- ]?theoret\w*|pareto|achievable rate|trade-?off bound)\b", re.I)
ISAC_WAVE = re.compile(r"\b(?:waveform|ofdm|otfs|chirp|fmcw|pilot|signal processing|channel estimation|compressed sensing|sparse recovery|delay-doppler|ambiguity function)\b", re.I)
ISAC_BEAM = re.compile(r"\b(?:beamform\w*|precod\w*|mimo|ris\b|irs\b|reconfigurable intelligent|holographic|near-?field|beam squint|beam split|true-?time delay|hybrid)\b", re.I)

IN_RAYTRACE = re.compile(r"\b(?:ray[- ]?trac\w*|emulator|deterministic|site-?specific|industrial|smart factory|factory)\b", re.I)
IN_MATERIAL = re.compile(r"\b(?:material|reflection|penetration|scattering|rough surface|blockage|human body|wall|glass|concrete|drywall|attenuation|diffraction)\b", re.I)
IN_MEAS = re.compile(r"\b(?:measurement|measured|sounder|sounding|corridor|office|conference room|power delay profile|pdp\b|empirical|campaign|characterization)\b", re.I)
IN_MODEL = re.compile(r"\b(?:channel model|stochastic|saleh-?valenzuela|statistical|analytical|cluster model|multipath model|path loss model|geometry-?based|gbscm)\b", re.I)

THZ_THEORY = re.compile(r"\b(?:capacity|information[- ]?theoret\w*|outage probability|ergodic|asymptotic|fundamental limit|shannon|secrecy capacity|scaling law|bound)\b", re.I)
THZ_PHY = re.compile(r"\b(?:ofdm|dft-?s-?ofdm|otfs|ldpc|turbo|polar code|modulation|qam|psk|ook|single-?carrier|phase noise|nonlinearity|papr|equaliz\w*|coding|waveform|channel estimation|pilot)\b", re.I)
THZ_MIMO = re.compile(r"\b(?:mimo|um-?mimo|xl-?mimo|beamform\w*|precod\w*|ris\b|irs\b|reconfigurable intelligent|metasurface|near-?field|beam squint|beam split|true-?time delay|hybrid|holographic|lens antenna|phased array)\b", re.I)
THZ_TESTBED = re.compile(r"\b(?:experimental|experiment\w*|testbed|demonstrat\w*|prototype|over-?the-?air|field trial|transceiver|cmos|sige|inp|gan|utc-?pd|photonics-?aided|photonic|mixer|multiplier|front-?end|real-?time|gbps|tbps)\b", re.I)
THZ_MAC = re.compile(r"\b(?:mac\b|medium access|beam alignment|beam tracking|beam training|beam management|scheduling|resource allocation|routing|handover|backhaul|fronthaul|network|interference|multi-?user|cellular|6g)\b", re.I)

SAWADA_PID = "A5052554000"


def classify(p, ab):
    title = p["title"]
    text = f"{title} {ab}"
    has_sawada = any(a.get("pid") == SAWADA_PID for a in p["authors"])
    has_thz = bool(THZ_BAND.search(text))
    has_comm = bool(COMM_SYS.search(text))
    is_off = bool(OFF_TOPIC.search(title)) and not bool(COMM_SYS.search(title))

    if has_sawada:
        if not has_thz and not (re.search(r"\b(?:indoor|corridor|office|industrial|factory)\b", title, re.I)
                                and re.search(r"\b(?:ray[- ]?trac\w*|channel|propagation|emulator|measurement)\b", title, re.I)
                                and not re.search(r"\b(?:920\s*mhz|2\.4\s*ghz|5\.2\s*ghz|satellite)\b", title, re.I)):
            return "no", "", "", "", "sawada-non-thz"
    else:
        if not has_thz or not has_comm or is_off:
            return "no", "", "", "", "off-topic"
        if p["venue"] == "irmmw" and not (ISAC_STRONG.search(text) or INDOOR_STRONG.search(title) or
                                          re.search(r"\b(?:communicat\w*|wireless|ofdm|mimo|ris\b|beamform\w*|6g|data rate|gbps|channel|propagation|indoor|corridor|isac)\b", title, re.I)):
            return "no", "", "", "", "irmmw-non-comm"

    if ISAC_STRONG.search(text) or (ISAC_LOC.search(title) and re.search(r"\b(?:communicat\w*|wireless|6g|isac|mimo|ris\b|ofdm|beamform\w*)\b", text, re.I)):
        area = "isac"
        tags = []
        if ISAC_THEORY.search(title):
            topic = "isac-theory"
        elif ISAC_LOC.search(title):
            topic = "isac-loc"
        elif ISAC_WAVE.search(title):
            topic = "isac-waveform"
        elif ISAC_BEAM.search(title):
            topic = "isac-beam"
        elif ISAC_THEORY.search(text):
            topic = "isac-theory"
        elif ISAC_LOC.search(text):
            topic = "isac-loc"
        elif ISAC_WAVE.search(text):
            topic = "isac-waveform"
        elif ISAC_BEAM.search(text):
            topic = "isac-beam"
        else:
            topic = "isac-other"
        if topic != "isac-theory" and ISAC_THEORY.search(text):
            tags.append("isac-theory")
        if topic != "isac-beam" and ISAC_BEAM.search(title):
            tags.append("isac-beam")
        return "yes", area, topic, "; ".join(tags), "openalex title+abstract"

    if INDOOR_STRONG.search(title) or (re.search(r"\b(?:indoor|corridor|office|factory|industrial)\b", text, re.I) and
                                       re.search(r"\b(?:channel|propagation|measurement|ray[- ]?trac\w*|path loss|power delay|multipath|blockage|reflection|scattering)\b", title, re.I)):
        area = "indoor"
        tags = []
        if IN_RAYTRACE.search(title):
            topic = "in-raytrace"
        elif IN_MATERIAL.search(title):
            topic = "in-material"
        elif IN_MEAS.search(title):
            topic = "in-meas"
        elif IN_MODEL.search(title):
            topic = "in-model"
        elif IN_RAYTRACE.search(text):
            topic = "in-raytrace"
        elif IN_MEAS.search(text):
            topic = "in-meas"
        else:
            topic = "in-other"
        if topic != "in-model" and IN_MODEL.search(title):
            tags.append("in-model")
        if topic != "in-meas" and IN_MEAS.search(title):
            tags.append("in-meas")
        return "yes", area, topic, "; ".join(tags), "openalex title+abstract"

    area = "thz"
    tags = []
    if THZ_PHY.search(title):
        topic = "thz-phy"
    elif THZ_TESTBED.search(title):
        topic = "thz-testbed"
    elif THZ_MIMO.search(title):
        topic = "thz-mimo"
    elif THZ_MAC.search(title):
        topic = "thz-mac"
    elif THZ_THEORY.search(title):
        topic = "thz-theory"
    elif THZ_PHY.search(text):
        topic = "thz-phy"
    elif THZ_MIMO.search(text):
        topic = "thz-mimo"
    elif THZ_TESTBED.search(text):
        topic = "thz-testbed"
    elif THZ_MAC.search(text):
        topic = "thz-mac"
    else:
        topic = "thz-other"
    if topic != "thz-theory" and THZ_THEORY.search(title):
        tags.append("thz-theory")
    if topic != "thz-testbed" and THZ_TESTBED.search(title):
        tags.append("thz-testbed")
    return "yes", area, topic, "; ".join(tags), "openalex title+abstract"


def main():
    ap = argparse.ArgumentParser(description="Screen and classify OpenAlex papers into THz, Indoor, and ISAC topics.")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    existing = {} if args.overwrite else {r["key"]: r for r in read_csv(TOPICS)}
    abstracts = read_json(WORK / "abstracts.json", {})
    rows = []
    counts = collections.Counter()
    for p in all_papers():
        if p["key"] in existing and existing[p["key"]].get("decision"):
            rows.append(existing[p["key"]])
            r = existing[p["key"]]
            counts[(r["decision"], r["area"], r["topic"])] += 1
            continue
        dec, area, topic, tags, note = classify(p, abstracts.get(p["key"], ""))
        rows.append({
            "key": p["key"], "venue": p["venue"], "year": p["year"], "title": p["title"],
            "decision": dec, "area": area, "topic": topic, "tags": tags,
            "screen": area or "none", "checked": "thz; indoor; isac", "note": note,
        })
        counts[(dec, area, topic)] += 1
    rows.sort(key=lambda r: (-int(r["year"]), r["venue"], r["key"]))
    write_csv(TOPICS, FIELDS, rows)
    yes_n = sum(v for (d, _, _), v in counts.items() if d == "yes")
    no_n = sum(v for (d, _, _), v in counts.items() if d == "no")
    print(f"classified {len(rows)} papers: {yes_n} yes, {no_n} no", file=sys.stderr)
    for (d, a, t), n in sorted(counts.items()):
        if d == "yes":
            print(f"  {a:8s} {t:14s} {n:4d}", file=sys.stderr)


if __name__ == "__main__":
    main()
