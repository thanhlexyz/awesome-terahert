# AGENT.md: how to operate and maintain this site

You are maintaining an English-only Hugo site, **Awesome Terahertz**, that tracks state-of-the-art papers, researchers, and groups on **terahertz communications (`thz`)**, **indoor THz propagation & channel modeling (`indoor`)**, and **terahertz integrated sensing & communications (`isac`)** at 14 IEEE journals and conferences since 2019. It is seeded from Hirokazu Sawada's (NICT, OpenAlex `A5052554000`) research on 300 GHz corridor power delay profiles, OFDM-based THz communications with LDPC and Turbo codes, and industrial ray-tracing channel modeling. The codebase is a fork of `../awesome-adv-ml`.

## Code style

- Write no comments in code: Python, JavaScript, CSS, Hugo templates, and shell. Explanations belong in this file, the README, or commit messages.
- Keep variable names short and code compact.
- Never print or commit `OPENALEX_API_KEY`. Run `fetch_openalex.py` via `zsh -ic` so the environment key is loaded.
- Never start `make run` (port 1818) or another local HTTP server yourself; the maintainer runs it by hand.

## Scope

- **Areas** (`common.AREAS`, 3 areas -> 7 Hugo variants):
  - `thz` (**THz Comms**, since 2019, formal/theory topic `thz-theory`): 300 GHz / sub-THz / D-band wireless communications — waveforms & coding (`thz-phy`), UM-MIMO/RIS/beamforming (`thz-mimo`), experimental testbeds & transceivers (`thz-testbed`), MAC/networking (`thz-mac`), capacity & information theory (`thz-theory`), and `thz-other`.
  - `indoor` (**Indoor**, since 2019, formal/modeling topic `in-model`): indoor THz/sub-THz channel measurements & PDPs (`in-meas`), ray tracing & wireless emulators (`in-raytrace`), material/reflection/blockage (`in-material`), statistical/analytical channel models (`in-model`), and `in-other`.
  - `isac` (**ISAC**, since 2019, formal/theory topic `isac-theory`): THz integrated sensing and communications — localization/imaging/mapping (`isac-loc`), joint beamforming/MIMO/RIS (`isac-beam`), joint waveforms & signal processing (`isac-waveform`), CRB/capacity-distortion theory (`isac-theory`), and `isac-other`.
- **Venues** (`common.VENUES`, 14 IEEE venues in 4 categories):
  - Comms J. (`commj`): JSAC, TWC, TCOM, ComMag
  - THz & RF J. (`rfj`): T-TST, TAP, TMTT
  - Comms Conf. (`commc`): ICC, GLOBECOM, VTC, PIMRC, WPMC
  - Ant. & THz Conf. (`rfc`): EuCAP, IRMMW-THz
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
