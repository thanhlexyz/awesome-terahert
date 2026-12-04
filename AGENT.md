# AGENT.md: how to operate and maintain this site

You are maintaining an English-only Hugo site, **Awesome Terahertz**, that tracks state-of-the-art papers, researchers, and groups on **terahertz communications (`thz`)**, **indoor THz propagation & channel modeling (`indoor`)**, and **terahertz integrated sensing & communications (`isac`)** at 14 IEEE journals and conferences since 2019. It is seeded from Hirokazu Sawada's (NICT, OpenAlex `A5052554000`) research on 300 GHz corridor power delay profiles, OFDM-based THz communications with LDPC and Turbo codes, and industrial ray-tracing channel modeling. The codebase is a fork of `../awesome-adv-ml`.

## Code style

- Write no comments in code: Python, JavaScript, CSS, Hugo templates, and shell. Explanations belong in this file, the README, or commit messages.
- Keep variable names short and code compact.
- Never print or commit `OPENALEX_API_KEY`. Run `fetch_openalex.py` via `zsh -ic` so the environment key is loaded.
- Never start `make run` (port 1818) or another local HTTP server yourself; the maintainer runs it by hand.

## Scope

- **Area & Topics** (`common.AREAS`, single area `thz` -> 1 Hugo view):
  - `thz` (**THz Comms**, since 2019, formal/theory topic `thz-theory`) with 10 topics: channel modeling/measurements/ray tracing (`thz-channel`), waveforms & coding (`thz-phy`), UM-MIMO/RIS/beamforming (`thz-mimo`), experimental testbeds & transceivers (`thz-testbed`), MAC/networking (`thz-mac`), information theory & capacity (`thz-theory`), **AI/ML** (`thz-aiml`), **ISAC** (`thz-isac`), **Indoor localization** (`thz-indoor`), and `thz-other`.
  - **Expanding to other lab areas**: the header multi-area selector (`frontend/layouts/partials/area-chips.html`) and variant generator (`site_languages.py`) are kept intact and stay hidden while `len(AREAS) == 1`. To expand the survey to another Wireless Systems Laboratory area later, append the area to `common.AREAS`, add its topics to `common.TOPIC_LIST`, add pie colors in `style.css`, and rerun `python3 site_languages.py && make data`; the header chips will appear automatically.
- **Venues** (`common.VENUES`, 12 IEEE/flagship venues in 4 categories):
  - Comms J. (`commj`): JSAC, TWC, TCOM, ComMag
  - THz & RF J. (`rfj`): T-TST, TAP, TMTT
  - Comms Conf. (`commc`): ICC, GLOBECOM, VTC, PIMRC
  - Ant. & Prop. Conf. (`rfc`): EuCAP
- **Out of scope**: pure THz spectroscopy, biomedical/cancer imaging, astronomy, and laser physics without a wireless communication, propagation, or sensing-comms contribution.
- **Data source**: OpenAlex (`fetch_openalex.py`) provides works, DOIs, abstracts, OpenAlex author IDs (`A...`, stored in `dblp_pids` for pipeline compatibility), affiliations, countries, and citation counts.
- **Views**: all views enabled (`HIDDEN = []`), including Researchers and Collaboration graph.

## Conference & journal schedule (`csconfs` workflow)

Since `roars.dev/csconfs` covers CS venues only, Awesome Terahertz maintains its own schedule in `backend/data/json/conferences.json` (synced to `frontend/static/data/conferences.json`) with an audit log in `backend/data/json/conference_checks.json`, following `../cspicks/MAINTENANCE.md`:

- **Ground rule**: unknown beats wrong. Never fabricate a deadline, date, or location; leave unannounced fields `null`.
- **Official-URL-first**: verify dates and deadlines on official IEEE / EurAAP / VTS / IRMMW-THz / WPMC sites (`link` -> `seriesLink` -> next-year URL pattern -> sponsor society). Aggregators are leads only, never evidence.
- **Schema**: `ConferenceRecord` (`name`, `venueKeys`, `year`, `description`, `link`, `seriesLink`, `date`, `place`, `abstractDeadline`, `deadline`, `rebuttalDate`, `notificationDate`, `note`, `estimated`, `verified`, plus `rolling: true` for IEEE journals).
- **Cadence**: weekly check for conferences with deadlines within ~2 months; monthly full audit across all 14 venues. Record every check in `conference_checks.json`.

## Cycle

`make fetch`, `make topics`, `python3 find_candidates.py --promote`, `python3 find_candidates.py --regroup`, `make data`, `make build`, `make test`.
