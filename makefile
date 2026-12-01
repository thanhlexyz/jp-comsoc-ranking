PYTHON ?= python3

install:
	sudo pacman -S hugo

fetch:
	cd backend/code && $(PYTHON) fetch_dblp.py && $(PYTHON) fetch_ranks.py && $(PYTHON) match_venues.py

refresh:
	cd backend/code && $(PYTHON) fetch_dblp.py --refresh && $(PYTHON) fetch_ranks.py --refresh && $(PYTHON) match_venues.py

data:
	cd backend/code && $(PYTHON) build_site_data.py

run:
	cd frontend && hugo serve --port 1414 --buildDrafts --noHTTPCache --disableFastRender

build:
	rm -rf frontend/public
	cd frontend && hugo

test:
	cd backend/code && $(PYTHON) -m unittest discover -s tests

clean:
	rm -rf frontend/public frontend/resources backend/work
