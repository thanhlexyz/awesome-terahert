# Awesome Terahertz

A data-driven static site that surveys state-of-the-art research in **terahertz communications** since 2019.

Twelve IEEE journals and conferences are tracked across four venue categories:

- **Comms J.:** IEEE JSAC, IEEE TWC, IEEE TCOM, IEEE ComMag
- **THz & RF J.:** IEEE T-TST, IEEE TAP, IEEE TMTT
- **Comms Conf.:** IEEE ICC, IEEE GLOBECOM, IEEE VTC, IEEE PIMRC
- **Ant. & Prop. Conf.:** EuCAP

Papers are organized into ten topics within THz communications: channel modeling & ray tracing, PHY/OFDM & coding, UM-MIMO/RIS, experimental testbeds, MAC/networks, information theory, AI/ML, ISAC, indoor localization, and other THz communications. All bibliographic records, author IDs, affiliations, abstracts, and citation counts come from [OpenAlex](https://openalex.org/).

Forked from [awesome-adv-ml](https://github.com/dynaroars/awesome-adv-ml). See [AGENT.md](AGENT.md) for operating rules and workflows.

## Requirements

- Python 3.10+ with `networkx`
- Hugo extended 0.156+
- `OPENALEX_API_KEY` set in the shell environment (for `make fetch`)

```bash
make fetch       # download 2019+ THz communications papers from OpenAlex
make topics      # classify papers into areas and topics in topics.csv
make candidates  # rank undecided authors of tracked papers
make data        # rebuild frontend/data/<variant> and frontend/generated/<variant>
make run         # local server at http://localhost:1818
make build       # production build (must show no warnings)
make test        # unit tests
make publish     # build and force-push the site to the gh-pages branch
```

## Licence

MIT licence (see [LICENSE](LICENSE)). Country flags in `frontend/static/img/flags/` are from [flag-icons](https://github.com/lipis/flag-icons) (MIT licence).
