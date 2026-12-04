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

AI_STRONG = re.compile(
    r"\b(?:deep learning|machine learning|neural network\w*|reinforcement learning|deep reinforcement|"
    r"convolutional neural|cnn\b|gnn\b|graph neural|transformer\w*|large language model\w*|llm\b|llms\b|"
    r"federated learning|autoencoder\w*|generative adversarial|diffusion model\w*|meta-?learning|"
    r"transfer learning|supervised learning|unsupervised learning|self-?supervised|contrastive learning|"
    r"ai-?enabled|ai-?driven|ai-?based|ai-?assisted|ml-?based|learning-?based|deep neural|dnn\b|drl\b|dqn\b|"
    r"ppo\b|ddpg\b|lstm\b|mlp\b|resunet|unet\b|u-?net\b|artificial intelligence|semantic commun\w*|foundation model\w*)\b",
    re.I,
)
AI_ABS_VERB = re.compile(
    r"\b(?:propos\w*|design\w*|develop\w*|train\w*|employ\w*|leverag\w*|adopt\w*|introduc\w*|present\w*|formulat\w*|"
    r"based|driven|aided|assisted|enabled|powered|unfold\w*|architecture|network|agent|policy|autoencoder)\b",
    re.I,
)
AI_MOTIV = re.compile(r"\b(?:applications? such as|for example|e\.g\.|workloads?|data centers?)\s+[^.]{0,40}\b(?:machine learning|deep learning|artificial intelligence|ai)\b", re.I)

LOC_TERM = re.compile(
    r"\b(?:localiz\w*|position\w*|fingerprint\w*|slam\b|simultaneous localization|indoor tracking|"
    r"target tracking|user tracking|mobile tracking|location estimation|indoor navigat\w*)\b",
    re.I,
)
INDOOR_CTX = re.compile(
    r"\b(?:indoor|corridor|office|room|hallway|in-?building|building|warehouse|factory|industrial|laboratory|lab environment)\b",
    re.I,
)

ISAC_STRONG = re.compile(
    r"\b(?:isac|jcas|integrated sensing and commun|joint commun\w* and sens|joint radar[- ]?commun|"
    r"dual[- ]?function\w* radar|radar[- ]?commun|comm\w* and sens\w*|sens\w* and comm\w*|df?rc\b)\b",
    re.I,
)
ISAC_SENS = re.compile(
    r"\b(?:target estimation|target sensing|radar|imaging|environment\w* mapping|3d mapping|"
    r"sensing-assisted|sensing aided|joint channel and target|integrated localization)\b",
    re.I,
)

THZ_CHAN = re.compile(r"\b(?:channel model\w*|channel measurement\w*|propagation|ray[- ]?trac\w*|power delay profiles?|pdp\b|path loss|multipath|scattering|reflection|penetration|blockage|channel sound\w*|wireless emulator|channel emulator|channel characteriz\w*)\b", re.I)
THZ_THEORY = re.compile(r"\b(?:capacity|information[- ]?theoret\w*|outage probability|ergodic|asymptotic|fundamental limit|shannon|secrecy capacity|scaling law|bound|cram[eé]r[- ]?rao|crb\b|crlb\b)\b", re.I)
THZ_PHY = re.compile(r"\b(?:ofdm|dft-?s-?ofdm|otfs|ldpc|turbo|polar code|modulation|qam|psk|ook|single-?carrier|phase noise|nonlinearity|papr|equaliz\w*|coding|waveform|channel estimation|pilot)\b", re.I)
THZ_MIMO = re.compile(r"\b(?:mimo|um-?mimo|xl-?mimo|beamform\w*|precod\w*|ris\b|irs\b|reconfigurable intelligent|metasurface|near-?field|beam squint|beam split|true-?time delay|hybrid|holographic|lens antenna|phased array)\b", re.I)
THZ_TESTBED = re.compile(r"\b(?:experimental|experiment\w*|testbed|demonstrat\w*|prototype|over-?the-?air|field trial|transceiver|cmos|sige|inp|gan|utc-?pd|photonics-?aided|photonic|mixer|multiplier|front-?end|real-?time|gbps|tbps)\b", re.I)
THZ_MAC = re.compile(r"\b(?:mac\b|medium access|beam alignment|beam tracking|beam training|beam management|scheduling|resource allocation|routing|handover|backhaul|fronthaul|network|interference|multi-?user|cellular|6g)\b", re.I)

SAWADA_PID = "A5052554000"


def has_ai(title, ab):
    return bool(AI_STRONG.search(title) or (
        AI_STRONG.search(ab) and not AI_MOTIV.search(ab) and
        re.search(r"(?:" + AI_STRONG.pattern + r")[^.]{0,60}(?:" + AI_ABS_VERB.pattern + r")|(?:" + AI_ABS_VERB.pattern + r")[^.]{0,60}(?:" + AI_STRONG.pattern + r")", ab, re.I)
    ))


def classify(p, ab):
    title = p["title"]
    text = f"{title} {ab}"
    has_sawada = any(a.get("pid") == SAWADA_PID for a in p["authors"])
    has_thz = bool(THZ_BAND.search(text))
    has_comm = bool(COMM_SYS.search(text))
    is_off = bool(OFF_TOPIC.search(title)) and not bool(COMM_SYS.search(title))

    if has_sawada:
        if not has_thz and not (INDOOR_CTX.search(title)
                                and re.search(r"\b(?:ray[- ]?trac\w*|channel|propagation|emulator|measurement|radio)\b", title, re.I)
                                and not re.search(r"\b(?:920\s*mhz|2\.4\s*ghz|5\.2\s*ghz|satellite)\b", title, re.I)):
            return "no", "", "", "", "sawada-non-thz"
    else:
        if not has_thz or not has_comm or is_off:
            return "no", "", "", "", "off-topic"

    tags = []
    ai = has_ai(title, ab)
    isac = bool(ISAC_STRONG.search(text) or (ISAC_SENS.search(title) and re.search(r"\b(?:communicat\w*|wireless|6g|isac|mimo|ris\b|ofdm|beamform\w*)\b", text, re.I)))
    indloc = bool(LOC_TERM.search(title) and (INDOOR_CTX.search(text) or not ISAC_STRONG.search(text)))

    if indloc and not ISAC_STRONG.search(title):
        topic = "thz-indoor"
        if isac:
            tags.append("thz-isac")
        if ai:
            tags.append("thz-aiml")
    elif isac:
        topic = "thz-isac"
        if ai:
            tags.append("thz-aiml")
        if LOC_TERM.search(title):
            tags.append("thz-indoor")
    elif ai:
        topic = "thz-aiml"
        if THZ_CHAN.search(title):
            tags.append("thz-channel")
        elif THZ_MIMO.search(title):
            tags.append("thz-mimo")
        elif THZ_PHY.search(title):
            tags.append("thz-phy")
    elif THZ_CHAN.search(title):
        topic = "thz-channel"
    elif THZ_PHY.search(title):
        topic = "thz-phy"
    elif THZ_TESTBED.search(title):
        topic = "thz-testbed"
    elif THZ_MIMO.search(title):
        topic = "thz-mimo"
    elif THZ_MAC.search(title):
        topic = "thz-mac"
    elif THZ_THEORY.search(title):
        topic = "thz-theory"
    elif THZ_CHAN.search(text):
        topic = "thz-channel"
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
    if topic != "thz-testbed" and topic not in ("thz-indoor", "thz-isac", "thz-aiml") and THZ_TESTBED.search(title):
        tags.append("thz-testbed")
    return "yes", "thz", topic, "; ".join(dict.fromkeys(tags)), "openalex title+abstract"


def main():
    ap = argparse.ArgumentParser(description="Screen and classify OpenAlex papers into THz Comms topics.")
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
            "screen": area or "none", "checked": "thz", "note": note,
        })
        counts[(dec, area, topic)] += 1
    rows.sort(key=lambda r: (-int(r["year"]), r["venue"], r["key"]))
    write_csv(TOPICS, FIELDS, rows)
    yes_n = sum(v for (d, _, _), v in counts.items() if d == "yes")
    no_n = sum(v for (d, _, _), v in counts.items() if d == "no")
    print(f"classified {len(rows)} papers: {yes_n} yes, {no_n} no", file=sys.stderr)
    for (d, a, t), n in sorted(counts.items()):
        if d == "yes":
            print(f"  {a:6s} {t:14s} {n:4d}", file=sys.stderr)


if __name__ == "__main__":
    main()
