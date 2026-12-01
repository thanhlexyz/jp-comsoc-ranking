# AGENTS.md: how to operate and maintain this site

You are maintaining an English-only Hugo site that ranks **communications and networking researchers working in
Japan** by their papers in SJR Q1 journals and in CORE B-or-above (or CSRankings) conferences, scored as CSRankings
does (1/N per paper). The maintainer gives short requests in plain words; this file tells you how to carry them out.
Read it before changing anything. It is the only instruction file: keep it up to date when the code or the rules
change. It is distilled from the sibling projects `../vn-ai-ranking` and `../awesome-nnv` (same layout, CSS and
`site.js`); look there for a feature before writing it again.

## Code style (the maintainer's rules, as in the siblings)

- No comments in any code: Python, JavaScript, CSS, Hugo templates, TOML, the makefile, `.gitignore`. Explanations
  belong in this file or the commit message. Command-line help texts are strings and stay.
- Short names, compact code. Keep only code the site uses; delete the rest (git history keeps it).

## Layout

The top level holds only `backend/`, `frontend/`, `README.md` (when written), `makefile`, `AGENTS.md`, `LICENSE`, `.gitignore`.

- `backend/code/` (run scripts from here; `common.py` holds paths and constants):
  - `fetch_dblp.py`: every 2010+ `Article` and `Inproceedings` record of each roster dblp pid (`dblp_pids` and
    `shared_pids`) from dblp's SPARQL service (`sparql.dblp.org`), with stream, table-of-contents page, pages, author
    count and every author signature, into `backend/work/papers.jsonl.gz`. Answers are cached gzip in
    `backend/data/raw/dblp/` and re-read after 7 days. dblp.org itself answers scripts with a bot check: never get
    around it, use SPARQL.
  - `fetch_ranks.py`: the CORE export (`CORE_EDITION`, ICORE2026) and CSRankings' venue map (`util/csrankings.py`
    `areadict` on GitHub) into `backend/data/json/ranks.json`; the SJR files in `backend/data/raw/sjr/*.csv` into
    `backend/data/raw/sjr.json`.
  - `match_venues.py`: one row per dblp stream the roster published in, in `backend/data/csv/venues.csv` (below).
  - `build_site_data.py`: the counting rules; writes `frontend/data/*.json`, the page stubs and
    `backend/work/build_report.txt`.
  - `tests/`: `make test`.
- `backend/data/csv/`: hand-kept tables. `backend/data/json/`: snapshots kept in the repository.
  `backend/data/raw/` and `backend/work/` are git-ignored.
- `frontend/`: Hugo, own layouts (no theme), `static/style.css` and `static/site.js` copied from awesome-nnv
  (sorting, cups, pinned columns, period buttons, theme), logo `static/favicon.svg` (Hinomaru-red disc with radio
  waves, the maintainer's request of 2026-12-01). Stubs in `frontend/content/{researchers,institutions,venues}/` are
  rewritten on every build: never edit them by hand. `about.md` and `papers.md` are hand-written.

## The usual cycle

1. Edit the hand-kept files or code.
2. `make fetch` (dblp, ranks, venue rows), then `make data`. Read `backend/work/build_report.txt`.
3. `make build` (no warnings) and `make test` (must pass).
4. `make run` serves the site at <http://localhost:1414/>. Look at what changed: diff the numbers you expected to
   move, take headless screenshots (`chromium --headless --screenshot`) in light and dark
   (`--blink-settings=preferredColorScheme=0`).
5. Say what changed in numbers and anything uncertain. Do not stop at a passing build.

## Hand-kept files (`backend/data/csv/`)

| file | what it holds |
|---|---|
| `roster.csv` | everyone considered: `approved` (`yes` on the site, `no` with the reason in `notes`, empty = waiting for the maintainer), `slug`, `name`, `lab` (a `labs.csv` key; empty = their own one-person lab), `dblp_pids` (`;`), `shared_pids` (dblp's unresolved buckets, e.g. 61/7969 for Thanh Le: only papers with a `yes` in `paper_decisions.csv` count), `orcid`, `homepage`, `to_confirm` (shown only in the local build), `notes` (who asked, when, sources). |
| `posts.csv` | each person's posts: `slug`, `institution` (an `institutions.csv` key), `from`, `to` (years, inclusive; empty = now), `role`, `eligible`, `source`. The current post (the latest eligible one at an eligible institution) is where the person is shown and which institution gets all their papers; the other rows are shown on their page for information. |
| `institutions.csv` | `key`, `name`, `short`, `kind` (`university`, `institute`, `company`), `eligible` (`yes` for universities and publicly funded research institutes in Japan; `no` for companies and anything abroad), `url`, `notes`. |
| `labs.csv` | `key`, `name`, `leader` (a roster slug, or empty when the head is not tracked), `institution`, `url`, `notes`. A lab is a tracked researcher with the tracked researchers who work with them (the maintainer's request, 2026-12-01). All of a member's counted papers count for their current lab (as awesome-nnv's groups); lab score adds members' shares, lab paper counts count a shared paper once. |
| `accepted.csv` | official acceptances dblp has not indexed yet (e.g. NeurIPS 2026 on neurips.cc): `stream` (the dblp stream the venue will have), `venue`, `year`, `title`, `authors` (all, in order, `;`: 1/N needs them), `pages`, `source_url`, `added`, `note`. Tracked authors are matched by roster name. A row is ignored as soon as dblp lists the same title and year. |
| `paper_decisions.csv` | `slug`, `key` (dblp record), `decision` (`yes`/`no`), `note` (dated, with the evidence). The build lists undecided shared-pid papers in the report. |
| `venues.csv` | generated by `match_venues.py`, one row per dblp stream: `kind`, `title`, `acronym`, `issn`, `core_rank`, `core_acronym`, `csrankings` (area keys), `sjr_quartile`, `sjr_title`, `counted`, `checked`, `papers`, `note`. A row with `checked = yes` is kept as it is on the next run (use it to fix a wrong match by hand, with a dated `note`); other rows are proposed again each time. |

## Who is counted (the maintainer's rules, 2026-12-01)

- Researchers **in communications and networking** whose post is at a **university in Japan** (professor, lecturer,
  assistant professor, postdoc, project researcher; private universities included) or at a **publicly funded research
  institute** in Japan (NICT, NII, ...). Not students (a SOKENDAI or other doctoral enrolment does not count, even
  inside an institute's lab), not company staff (NTT, Ericsson).
- **All papers count** (the maintainer's rule, 2026-12-01, replacing "Japan years only"): once a person is listed,
  every 2010+ paper of theirs counts, wherever they were (abroad, in industry, as a student). The current post decides
  only who is listed and which institution they are shown at; `posts.csv` is kept for that and for the posts list on
  their page. Posts come from ORCID employments first (`pub.orcid.org/v3.0/<id>/employments`, public, no key), else
  the yearly affiliations dblp records on their signatures; when the current role is unknown, say so in `to_confirm`.
- "Track X" requests: run `python3 find_person.py "<name>"` (dblp candidates with yearly signature affiliations, ORCID posts and co-authors already on the roster), pick the pid (SPARQL on `dblp:creatorName`; with namesakes, the pid whose signatures carry
  a Japanese affiliation or that co-authors with people on the roster), read ORCID, write a roster row and posts with
  sources, `make fetch data`, report the papers. Google Scholar and researchmap links from the maintainer are for
  identification only: Scholar answers scripts with a bot check, never scrape it. If someone is not eligible (e.g. a
  student), add `approved = no` with the reason and tell the maintainer.
- A person with no counted paper is hidden (the report names them).
- **Simply counting** (the maintainer's rule, 2026-12-01): the site counts papers and never judges their substance or
  topic. A ranked venue counts whatever the paper is about; no topic filter, no "is this communications?" check.

## What is counted

- dblp records from `FIRST_YEAR` (1970, i.e. all of dblp; the maintainer's request of 2026-12-01, was 2010) to now; CoRR
  preprints never count. The person cache is `raw/dblp/person<FIRST_YEAR>/`.
- **Journals**: SJR **Q1**, best quartile over the journal's categories (from the `Categories` column, else
  `SJR Best Quartile`), latest edition for every year (the maintainer's choice). Matched by ISSN between dblp's
  stream and Scimago's `Issn`. Scimago sits behind a Cloudflare bot check: the maintainer downloads the CSV in a
  browser (journalrank.php, "Download data") and you copy it into `backend/data/raw/sjr/`; every CSV there is read.
  The first file (2026-12-01) was the "Computer Networks and Communications" category only: journals filed under
  other categories (IEEE TCOM and TWC are under Electrical and Electronic Engineering) show as "not in the SJR files"
  in the report until the all-areas file is added.
- **Conferences**: CORE **A\*, A or B** (`CORE_OK`) in the ICORE2026 edition for every year, **only in CORE's networking field** (FoR 4606, or 4006; `NETWORK_FIELDS`, `core_field` in `venues.csv`; the maintainer's rule of 2026-12-01, so CEC, COMPSAC, SMC, ICIP, BigData and the like no longer count), matched by acronym
  (dblp stream key or the acronym in brackets of the stream title); and **every CSRankings venue** (the maintainer's
  choice), matched on dblp's booktitle against the `areadict` names. Several CORE rows with one acronym are left
  unranked with a note: decide them by hand (`checked = yes`).
- IEEE ICC is not in CORE at all (2026 edition); the maintainer decided on 2026-12-01 to count it as B, like
  GLOBECOM (its `venues.csv` row is `checked = yes`). ICC Workshops still never count. ISIT does not count (the maintainer, 2026-12-01). IEEE TCOM and TWC are
  marked Q1 by hand (`checked = yes`) until the all-areas SJR file is added. Journals outside communications that the maintainer excluded by name (2026-12-01; `counted = no`, `checked = yes`):
  IEEE TCAD, ACM TECS, IEEE Intelligent Systems, IEEE Security & Privacy, IEEE THMS, Multimedia Tools and Applications,
  IEEE TNNLS, Cluster Computing, JPDC, IMWUT, IEEE TIFS. Magazines never count (the maintainer's rule,
  2026-12-01): IEEE Communications Magazine, IEEE Network, IEEE Internet of Things Magazine, IEEE Communications
  Standards Magazine, IEEE Wireless Communications, and any other magazine stream (mark it `counted = no`, `checked = yes`).
- **Main track only** (the maintainer's rule), at every venue, CSRankings ones included:
  - workshop, companion, adjunct, poster, demo, doctoral and extended-abstract volumes never count (`WORKSHOP` on the
    booktitle; `WORKSHOP_TOC` on the table-of-contents page: `globecom2023w`, `ubicomp2013ap`, `www2017c`,
    `siggraph2022posters`, and `<stream>w<year>` such as `ainaw2016`), unless the venue itself is a ranked
    "workshop" (IWQoS);
  - titles starting "Demo", "Demonstration", "Poster", "WIP" never count (`SHORT_TITLE`);
  - page counts (`MIN_PAGES` 4 by default, when dblp gives pages; `VENUE_MIN_PAGES` per stream): INFOCOM main papers
    need 10 pages from 2019 (the maintainer's rule: INFOCOM mixes 6-page workshop papers and 2-page demos into its
    main volume) and 9 pages before 2019 (the limit was then 9 pages with references; 2013-2017 main papers have 9);
    ICRA and IROS 6 (CSRankings' value; ICRA allows 6 pages plus 2 paid; the maintainer thought 8: all counted ICRA
    papers so far have 8, ask before raising it);
  - a venue counted only through CSRankings counts a paper only when its own booktitle is one of CSRankings' names
    for it.
- CORE matching ignores `IEEE`/`ACM`/`IFIP` prefixes of CORE acronyms ("IEEE CCNC", "IEEE-IV") and, among several
  rows with one acronym, takes the one whose title shares most words with dblp's (below 0.1 word overlap is no
  match). All counted conference rows were checked title against title on 2026-12-01.

## Score

As CSRankings: each counted paper gives 1 / (number of authors) to every listed researcher on it. A researcher's
score adds these; an institution's (like a lab's) adds the shares of the researchers who are there now, over all
their papers (paper counts count a shared paper once); a venue's counts each paper once. Ranking tables (researchers, labs,
institutions) open on "Total" and carry two button groups (`partials/period-tools.html`, the `table[data-mix]` block
of `site.js`): period (This year, Last 5 years, Last 10 years, Total; `mix_*` arrays have these four entries) and venue category (Q1 journals; A\* conferences = CORE A\*
plus CSRankings venues CORE does not rank; A/B conferences), at least one category on. Each Score and Papers cell
carries its figures per category and period (`mix_json`, from `mix_score`/`mix_papers` in the build); the page adds
up the chosen ones and re-sorts; a row whose papers come to 0 under the chosen period and categories is folded (`tr.more-row` in a `rows-collapsed` table) behind a "+ Show N more" button under the table, as in awesome-nnv (the maintainer's request, 2026-12-01; it replaced hiding them); folded rows take no number, cup or rank marker. The Papers page shows 250 papers a page (`ol.papers[data-page-size]`, `nav.paper-pager` above and below). The Venues page has three tables in the same categories (`group` in `venues.json`).
The same controls filter the paper list below on researcher, lab and institution pages (`li[data-year][data-group]`;
researcher pages carry their own controls above the list). Institution pages (wide): charts first, then a sticky lab
column (hovering a lab highlights its researchers, `table.lab-picker`) beside a researcher table with a Lab column
and no all-years columns. Cups go to the top three distinct values.

## Collaboration graph

`/collaboration/` (the maintainer's request, 2026-12-01): `graph.py` (from awesome-nnv: Kamada-Kawai per connected
component with networkx, `separate` for label boxes, components packed in rows on a `WIDTH` 1800 canvas) draws every
shown researcher with a counted paper shared with another listed researcher; a line per pair, width by shared papers,
the number from 2. Nodes are coloured by current institution: the eight institutions with the most shown researchers
take `.hue1`-`.hue8`, the rest are hollow grey ("Other institutions"). Two views, All years and Last 5 years
(`graph.json` `all` and `five`). Hover, pinning, the institution card, search and zoom are awesome-nnv's `site.js`
blocks (country, description and tool fields removed). A new data file such as `graph.json` is not picked up by a
running `hugo serve`: restart `make run`.

## Growing the roster from the largest cluster

The maintainer's request of 2026-12-01: add the co-authors of the largest connected component of the collaboration
graph who meet the rules. Method (scripts were run inline; rerun the same steps):
1. Untracked dblp co-authors of the component's members, scored by shared papers (weight 1/sqrt(authors), doubled
   from 2022) and the number of listed co-authors; kept with 2+ shared papers since 2022 (`work/grow_candidates.json`).
2. For the top 400, their 2024-2026 signature affiliations with the institution's `dblp:hasLocation` country, first
   year, paper count and ORCID (`work/grow_aff.json`).
3. Added when the latest affiliation is in Japan and not a company (NTT, KDDI, Hitachi, Fujitsu, NEC, ATR, ...), and
   the record starts by 2018 with 10+ papers; records starting 2019-2021 with 15+ papers are added with "check this
   is a staff post"; the rest (likely students) are listed in `work/grow_review.json` for the maintainer. NICT has no
   students, so NICT people from that list are added. Clearly non-communications co-authors (HCI, mathematics,
   computer architecture, HPC, neuromorphic and photonic computing, web services) are left out by name.
4. New people get a post at their latest dblp institution from 2024 (role unknown, to confirm) and new institutions
   rows (`added 2026-12-01 from dblp affiliation`, public/private to check).
Result on 2026-12-01: 146 people added, the largest cluster went from 87 to about 225 researchers.

## Ranks, standing, labs, charts, nationalities (2026-12-01)

- **Rank** next to every name (the maintainer's rule): Professor, Associate Professor, Emeritus Professor, Assistant
  Professor (lecturers too); every other known title (researcher, research manager, project researcher, postdoc, ...)
  shows as Postdoc, and so does an unknown title (the maintainer's rule, 2026-12-01). `rank_of` in `build_site_data.py`
  reads the current post's `role`. Roles come from ORCID employment `role-title`, then `fetch_kaken.py`: KAKEN's
  researcher search (nrid.nii.ac.jp, public HTML, cached in `raw/kaken/`), accepted only when the romanized name
  matches and the KAKEN institution (`JA` map of Japanese names) is the person's current one; the first affiliation
  listed is used (教授, 准教授, 助教/講師, 名誉教授; 特任 titles keep their level). It fills roles that are unknown, so
  run it after adding people.
- **Standing** on each researcher's page: top X% among the shown researchers by score, overall and per category
  (Q1 journal, A* conference, A/B conference), this year and total (`analysis.percent`: rank / N, rounded up).
- **NICT lab inference** (the maintainer's rule, 2026-12-01): an NICT researcher with no lab in `roster.csv` joins
  the NICT lab whose members share the most dblp records with them (all venues), when that is 3 or more and not a
  tie (`infer_labs` in `build_site_data.py`; many such people moved from a lab to management posts but still work
  with it). The page says the lab is inferred. A lab set in `roster.csv` always wins.
- **Labs are only the rows of `labs.csv`**: a researcher without one shows "No lab recorded" (never an invented
  "<Name> Lab"). Institution pages show the institution's labs (grouped from its current members) on the left and
  its researchers, with a Lab column, on the right.
- **Charts** (`charts.py` from awesome-nnv, `analysis.py`): Analysis page (papers per year by category, score by
  institution pie, leading institutions by category), each institution (papers per year of current members, score by
  lab, papers shared with other institutions) and each lab (papers per year, score by member); skipped under 2
  researchers or 10 papers. The "Score by member" (lab pages) and "Score by lab" (institution pages) pies are redrawn in the browser from the table's own figures whenever the period, category or Plain/Weighted buttons change (`window.drawPies` in `site.js`; largest 8 slices, the rest as Other; the build's SVG stays as the no-JavaScript fallback). Year axes label every 5th year once a chart spans more than 16 years. Category colours are `.hue1` (Q1 journal), `.hue2` (A*), `.hue3` (A/B), validated with
  the dataviz palette script in both themes (light: contrast warning, relieved by labels and tables). Pies use score
  so shared papers are not counted twice.
- **Nationalities** tab: country of origin (Japan, China, Vietnam, Other; Korea is grouped with Other, the maintainer's choice of 2026-12-01) estimated from the name
  (`analysis.origin_of`: Vietnamese, Chinese, Korean surname lists and a Japanese-syllable check; hyphenated
  Chinese-style given names, likely Taiwan, go to Other); `origin.csv` (`name,origin,source`) overrides with a
  source. Said on the page to be an estimate, never citizenship.
- Profiles held (`approved` empty) because dblp may merge a namesake abroad: Yue Su, Yue Yin, Wenqi Zhu, Peng Li,
  Yuanhao Feng, Yu Nakayama; Trung Thanh Nguyen (ORCID: student researcher). Yang Xiang removed (namesake).

## Lab check of the top 100 (2026-12-01)

Four agents read the official lab pages of the 66 senior people in the top 100 (`work/labs_found_*.json`: lab name,
URL, head, current faculty and research staff, never students). Merged by a script: a lab page sets the person's lab
unless the maintainer set it; a member joins only when at the lab's institution (adjunct posts elsewhere do not move
anyone); new members were added when dblp has exactly one person of that name with a Japanese affiliation since 2022
(28 added); project staff, visiting, part-time, industry co-creation chairs, JST project researchers from other
universities and the security and complex-systems labs were left out. Unmatched names (no dblp person) are in the
agents' files. dblp 10/155 (Takeshi Ikenaga) and 03/954 (Kohei Yamamoto) merge different people and are held.

## Japanese site, OpenReview and privacy (2026-12-01)

- **Two languages** (the maintainer's request): English at `/`, Japanese at `/ja/` (Hugo multilingual; `[languages]`
  and per-language menus in `hugo.toml`; every template string is a key in `frontend/i18n/{en,ja}.toml`; content pages
  have `*.ja.md` twins; the build writes `<slug>.md` and `<slug>.ja.md` stubs and `_index.ja.md` titles
  (`JA_TITLES`)). Internal links use `relLangURL`; static files use `relURL`. Chart SVGs are built once in English and
  `partials/svg.html` swaps their legend and tooltip words for Japanese. Any text change goes in both i18n files and
  both content twins. Names, lab names and paper titles stay as printed.
- **OpenReview** (`fetch_openreview.py`, run under `zsh -ic` for `OPENREVIEW_USERNAME` / `OPENREVIEW_PASSWORD`): finds
  each person's profile (a profile linking their dblp pid, else the only one of that name with a Japanese post), saves
  `raw/openreview/<slug>.json` and the ids in `roster.csv` `openreview_ids`. Accepted ICLR/NeurIPS/ICML main-track
  papers dblp lacks are counted (`openreview_papers`). On 2026-12-01 the run stopped answering after 63 people
  (profile search hung: rate limit or challenge); rerun later, it skips people already cached.
- **Privacy (the maintainer's rule):** the fetch is logged in as the maintainer, so it can see non-public records.
  Only public data is shown: ICLR main-track submissions with status accepted or rejected (ICLR publishes rejected
  papers). Never shown anywhere: submissions under review, withdrawn and desk-rejected submissions, rejections at
  other venues, and every forum listed in `backend/data/csv/hidden_submissions.csv` (git-ignored, local only: it names private
  submissions, so it must never be committed).
  Check the public build for such titles before every publish.
- **Tracked-institution scan** (`grow_institutions.py`; the maintainer's request to cover the faculty of every tracked
  university and institute): dblp institutions of tracked members, their untracked authors since 2024 with 5+
  records at counted venues and one since 2022, kept when KAKEN lists exactly one such person at a tracked
  institution (title from KAKEN); `--add` writes them, others go to `work/grow_institutions.json` for review.
  Only networking venues count toward the 5 (networking-field CORE conferences, ICC, CSRankings networking areas,
  counted journals), they must be at least 25% of the person's dblp records, and the KAKEN institution must be the
  dblp institution where the person was found. Run of 2026-12-01: 72 added (Bourque and Xue removed as outside
  communications; a second Ohtsuki profile merged); about 550 others need review.
- **OpenReview status:** after 63 people OpenReview stopped answering this account (searches hang even with a 60 s
  socket timeout). 12 people have profile ids; rerun `fetch_openreview.py` later (it retries people with no profile).

## Weighted score (2026-12-01)

The maintainer chose acceptance-rate weights (approach 2 of three discussed). `weights.py`: weight =
min(1, `TARGET` 0.20 / rate). Rates come from `backend/data/csv/venue_rates.csv` (one row per venue-year: submitted,
accepted, printed rate, `source_kind` official/secondary, `preferred`, source URL and the verbatim quote; collected
2026-12-01 from programmes, proceedings front matter, Almeroth's UCSB statistics and Berger's csconferences CSV; never
add a rate from memory). One rate per venue, pooled over its preferred rows from 2015 on (all rows if fewer than two
from 2015). A venue with no rate takes its peers' mean: same CORE rank in networking (CSRankings venues count as A*;
A rank, which has no sourced venue, takes the midpoint of the A* and B means). Journals publish no rates: the
maintainer chose tiers, `FLAGSHIP` (JSAC, TWC, TCOM, ToN, TMC) weigh 1, other Q1 journals the weight of the B mean.
Each paper carries `w`; `mix_wscore` and `wscore` sit beside the plain figures and the "Plain / Weighted" buttons
(`.weight-view`) switch the Score columns. Plain stays the default; standing percentages, pies, graphs and labs use
plain scores. With Weighted on, each shown row gets a marker after its rank (`td.rank .move`, ▲n green / ▼n
red, tooltip in both languages): its rank among the rows shown under plain scores minus its weighted rank, for the
same period and categories (competition ranking, ties share a rank); no marker when unchanged or under Plain. Known limits (in About): rates are per venue, some printed rates mix paper types (VTC includes recent
results; NOMS/CNSM/NetSoft/IM count full papers only), several venues have only pre-2018 data.



- **Scan the venues' official sites** to validate dblp and find missing papers (the maintainer's request,
  2026-12-01): accepted lists of the current and coming year (neurips.cc, icml.cc, iclr.cc virtual-site JSON as in
  awesome-nnv's `fetch_virtual.py`; conf.researchr.org; the IEEE ComSoc conference programmes) matched against
  roster names, written into `accepted.csv` automatically, and a check that every counted dblp paper of a venue-year
  is on its official main-track list. Until then, add such papers to `accepted.csv` by hand.
- Chaofeng Zhang (waiting for the maintainer).
- NICT comms labs (added 2026-12-01 from official member lists: Photonic Network, Optical Access Technology,
  Sustainable ICT Systems, Space Communication Systems, plus the Network Architecture head and Wireless Networks
  Research Center leadership): NICT publishes no member list for Network Architecture, Social ICT System, Industrial
  Wireless System and the terahertz labs; ask the maintainer who works there. Not added: the Space-Time Standards lab
  (time and frequency), research engineers and assistants not listed as researchers, and NICT authors on no
  official list (Puttnam, Kafle, Teranishi, Hayamizu, Martinez-Julia, Kojima, Ohori, Itaya, Harai, ...).

## Things to remember

- Thanh Le (the maintainer, NICT since 05/2025) is dblp 230/9643 plus papers in the unresolved bucket 61/7969 decided
  in `paper_decisions.csv`. Since the "all papers count" rule, his earlier years need no exception.
- The Yusheng Ji lab page (klab-nii.github.io/member.html) lists current members and alumni with their present
  posts: alumni still at Japanese universities or public institutes were added on 2026-12-01; Lei Zhong (Toyota) and
  Xiaoyu Wang (PhD candidate) are `approved = no`.
- VietProfs (`../vietprofs/public/data.json`, CC BY-NC-ND): its Japan entries were screened for networking and
  communications on 2026-12-01 (Gia Khanh Tran, Anh T. Pham, Truong Cong Thang, Hoang D. Le added; Kien Nguyen and
  Thanh V. Pham already in). Read it locally only and record just the profile id (`vp-NNNN`) as a source; never copy
  its text.
- Lab member pages read on 2026-12-01: Nakao lab (UTokyo; professor, project assistant professor and research
  associates only, not project staff), Koibuchi (NII); people with no dblp person are `approved = no`.
- dblp 04/6584-1 (Bo Qian) may merge two people (V2X perception and cell-free/FD-RAN work): check before trusting it.
- The NICT list (`~/Resource/download/nict-rankings-main.zip`, a sibling site counting OpenAlex citations) was added
  on 2026-12-01 into the `nict-wsl` lab (to confirm); Ekolle Zie Eya has no dblp person (`approved = no`). The Sekiya
  & Nguyen lab page (s-lab.nd.chiba-u.jp/english/member/member.htm) gave Hiroo Sekiya and Ayano Komanaka; its
  "research collaborators" are not lab members and were not added.
- Ask the maintainer when a decision is theirs (who is on the list, uncertain identities and roles, rule changes);
  otherwise choose the sensible default and say what you chose.

## Git and publishing

- Repository: `github.com/thanhlexyz/jp-comsoc-ranking` (public); live site <https://thanhlexyz.github.io/jp-comsoc-ranking/>.
- Commit only when the maintainer asks ("ship" means commit, push and publish), as
  `thanhlexyz <thanhlexyz@users.noreply.github.com>` (repo-local config) with a UTC date (`TZ=UTC git commit ...`),
  ending with the attribution trailer your harness gives. Publish only when the maintainer says so in the current
  request.
- `make publish` builds with `frontend/publish.toml` (`local = false`: indexable, hides `to_confirm` and local notes,
  base path `/jp-comsoc-ranking/`) and force-pushes the built site to the `gh-pages` branch (GitHub Pages, deploy from
  a branch), then asks Pages to build. It does not rebuild the data or push `main`: do both first. Embedded SVG charts
  go through `partials/svg.html`, which prefixes their root links with the base path.
- The Nationalities tab is public (the maintainer's decision, 2026-12-01), with its "estimate from the name" caveat.
- The repository is public: no private files, local paths, e-mails or credentials in commits.

## Japanese names, language flags and conference sessions (2026-12-01)

- Japanese names (the maintainer's request): `institutions.csv` `name_ja`, `short_ja` (official names, usual short forms such
  as 東大, 阪大); `labs.csv` `name_ja` (official NICT unit names; other labs default to "<leader's surname>研究室");
  researchers in `names_ja.csv` (`slug,name_ja,source`), filled by `fetch_names_ja.py` from KAKEN (romanized name
  and current institution must match, exactly one hit; long vowels ou/oo/oh/uu folded) and the nict-rankings roster.
  Names KAKEN cannot settle are added by hand with the reason in `source` ("to confirm" when not from a record).
  `/ja/` pages show the Japanese name when there is one (`partials/loc.html`), the romanized name under the title.
- The header language switch is 🇬🇧 EN / 🇯🇵 JA (as vn-ai-ranking), each linking to the same page in that language.
- Conference sessions (`schedule.py`): for this year's NeurIPS, ICML and ICLR papers, the official virtual-site schedule
  (`<site>/static/virtual/data/<conf>-<year>-orals-posters.json`, cached 7 days) gives a line under the paper in every
  paper list: city flag, city, session, room, poster number and local time (multi-site NeurIPS 2026: Sydney, Atlanta,
  Paris). Matched by normalized title.
