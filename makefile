PYTHON ?= python3

fetch:
	cd backend/code && zsh -ic '$(PYTHON) fetch_openalex.py'

refresh:
	cd backend/code && zsh -ic '$(PYTHON) fetch_openalex.py --refresh' && $(PYTHON) scan_topics.py && $(PYTHON) find_candidates.py

topics:
	cd backend/code && $(PYTHON) scan_topics.py

candidates:
	cd backend/code && $(PYTHON) find_candidates.py

data:
	cd backend/code && $(PYTHON) find_candidates.py && $(PYTHON) build_site_data.py

run:
	cd frontend && hugo serve --port 1818 --bind 127.0.0.1 --buildDrafts --noHTTPCache --disableFastRender

build:
	rm -rf frontend/public
	cd frontend && hugo

PAGES_REPO ?= thanhlexyz/awesome-terahert
PAGES_REMOTE ?= $(shell git remote get-url origin)
GIT_NAME := $(shell git config user.name)
GIT_EMAIL := $(shell git config user.email)

publish:
	rm -rf frontend/.publish
	cd frontend && hugo --config hugo.toml,publish.toml -d .publish
	touch frontend/.publish/.nojekyll
	cd frontend/.publish && git init -q --object-format=sha256 -b gh-pages && git add -A \
		&& TZ=UTC git -c user.name="$(GIT_NAME)" -c user.email="$(GIT_EMAIL)" commit -q -m "site of $$(date -u +%F)" \
		&& git push -f $(PAGES_REMOTE) gh-pages
	rm -rf frontend/.publish

test:
	cd backend/code && $(PYTHON) -m unittest discover -s tests

clean:
	rm -rf frontend/public frontend/resources backend/work
