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
- A person with neither a counted paper nor an Other paper is hidden (the report names them); people with only Other (uncounted or weak-venue) papers are shown (`shown` in `researchers.json`; the maintainer, 2026-12-02, for Ekolle Zie Eya).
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
institutions) open on "This year" and "Weighted" (the maintainer, 2026-12-02; Weighted comes before Plain; `apply()` runs on load) and carry two button groups (`partials/period-tools.html`, the `table[data-mix]` block
of `site.js`): period (This year, Last 5 years, Last 10 years, Total; `mix_*` arrays have these four entries) and venue category (Q1 journals; A\* conferences = CORE A\*
plus CSRankings venues CORE does not rank; A/B conferences), at least one category on. A "Score / paper" column (removed 2026-12-02; was score divided by papers, computed in
`apply()` from the two cells beside it; the maintainer's request of 2026-12-01, to show efficiency) follows Papers. Each Score and Papers cell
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
  shows as Researcher (研究員), and so does an unknown title (the maintainer's rule, 2026-12-01). `rank_of` in `build_site_data.py`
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
  Only public data is shown: accepted papers, and ICLR main-track submissions that were rejected or withdrawn and that
  `check_public.py` marked public (readable by `everyone`, with a PDF). Never shown anywhere: submissions under review,
  desk-rejected submissions, withdrawn title-and-abstract registrations, rejections at other venues, and every forum
  listed in `backend/data/csv/hidden_submissions.csv` (git-ignored, local only: it names private submissions, so it
  must never be committed). `backend/data/raw/` (the OpenReview caches) is git-ignored for the same reason.
  Before every commit and publish, run the audit of 2026-12-02: collect every non-public forum id and title from the
  caches and the hidden file, and search the files to be committed, the history of `main` and `gh-pages`, and the
  public build for them; also search for local paths and e-mail addresses.
- **Audit of 2026-12-02:** nothing private in the tree, the history or the live site. Three OpenReview profiles had
  been matched to people with longer names (Onohara for Ono, Shigenobu for Shigeno, Nishio for Nishi): removed, and
  `fetch_openreview.py` now requires the profile name to equal the roster name. dblp 25/799 (Yusuke Hirota) merges the
  NICT researcher with a vision namesake: it is now a shared pid decided in `paper_decisions.csv`. Heming Sun's own
  OpenReview profile says Institute of Science Tokyo since 2026 (roster: Waseda): to confirm.
- **Tracked-institution scan** (`grow_institutions.py`; the maintainer's request to cover the faculty of every tracked
  university and institute): dblp institutions of tracked members, their untracked authors since 2024 with 5+
  records at counted venues and one since 2022, kept when KAKEN lists exactly one such person at a tracked
  institution (title from KAKEN); `--add` writes them, others go to `work/grow_institutions.json` for review.
  Only networking venues count toward the 5 (networking-field CORE conferences, ICC, CSRankings networking areas,
  counted journals), they must be at least 25% of the person's dblp records, and the KAKEN institution must be the
  dblp institution where the person was found. Run of 2026-12-01: 72 added (Bourque and Xue removed as outside
  communications; later Tatebe, Taura, Endo, Fujiki, Hirofuchi, Hashimoto, Yao Hu, Hamano and Koki Ito removed by the
  maintainer as systems/HPC/architecture/other fields, while the Koibuchi and Matsutani interconnect people stay; a second Ohtsuki profile merged); about 550 others need review.
- **Public ICLR rejections and withdrawals** (the maintainer, 2026-12-02: "withdraw is reject"): rejected and withdrawn
  ICLR main-track submissions are listed (never counted) on researcher pages and in a section of the ICLR venue page,
  only when `check_public.py` found the record readable by `everyone` and carrying a PDF (`public: true` in the cache).
  The fetch is logged in as the maintainer and can see what the public cannot; a title-and-abstract registration that
  was withdrawn is not public (the maintainer's own such records). Anonymous API access hits a bot check: never get
  around it. Run `check_public.py` after `fetch_openreview.py`.
- **OpenReview rerun of 2026-12-02:** login works again but name search finds few profiles; 69 shown researchers now have a
  profile (dblp link, or the only one of that name with a Japanese post), 7 with public ICLR records. The script now
  writes only `openreview_ids` back to `roster.csv` (an earlier run had rewritten the whole file and undone edits).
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
- The NICT list (a zip of nict-rankings the maintainer supplied, a sibling site counting OpenAlex citations) was added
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
- `make publish` (its `git init` is pinned to `--object-format=sha1`: GitHub rejects SHA-256 repositories, and the global git default became sha256 by 2026-12-18) builds with `frontend/publish.toml` (`local = false`: indexable, hides `to_confirm` and local notes,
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

## Paper lines, rank colours and OpenReview records (2026-12-02)

- **Paper line format** (the maintainer's): line 1 year, venue, rank tag, decision tag ("accepted" at ICLR, NeurIPS and
  ICML), then "· venue weight"; line 2 ends "· weighted score" (1/N x weight), line 3 "· plain score" (1/N); all dimmed (`.dimnum`), two decimals; 0.00 for Other and rejected/withdrawn (the maintainer, 2026-12-02); line 2 the title; line 3 all authors, tracked ones bold and linked, then the share (1/N, or "not counted").
  `partials/paper-list.html` and `partials/submission-list.html` (public rejected and withdrawn submissions on
  researcher pages and on the venue's page; `rejected` in `venues.json`; ICLR, NeurIPS and ICML main tracks).
- **Rank colour = selectivity** (`partials/rank-tag.html`, `.tag.tier1`-`.tier4`, key in `partials/tier-key.html`): one
  violet ramp, darker for more selective, by the paper's or venue's weight in the weighted score: 1 (acceptance about
  20% or lower, or a flagship journal), 0.75-0.95, 0.5-0.75, below 0.5 (plain). The rank letter stays, so colour is
  never the only carrier; the tooltip gives the weight. Green and red stay reserved for accepted and rejected/withdrawn.
  The advisor tool was not available when this was designed; the maintainer may revise it.
- **OpenReview matching**: besides the name search, `fetch_openreview.py` asks for `~First_Last<n>` ids directly, keeps
  only profiles whose name equals the roster name, and settles several candidates by a submission that is also in the
  person's dblp record. `openreview_ids = -` in `roster.csv` means "no profile, do not search" (Yusuke Hirota: the only
  profile of that name is a namesake's). New-format author lists (objects with `fullname`) are read by `author_name`.
- **Rates outside networking** (the maintainer, 2026-12-02: "some A* is harder than the other", grounded in facts from
  the conferences and CSRankings): 391 venue-years from 2015 on for 35 non-networking venues (ICRA, NeurIPS, CVPR, ECCV,
  AAAI, ...) were imported into `venue_rates.csv` from Emery Berger's csconferences CSV (the CSRankings author; each row
  keeps the CSV line and its underlying source; rounds of one year are added up). Before this they all took the
  networking A* peer mean and weighed 1. Now ICRA is 0.47 (42.1%), NeurIPS 0.83 (24.1%), CVPR 0.81, ECCV 0.72, ICLR 0.60.
  Peer means are kept per rank and per area (`net` in `weights.py`: CORE networking field or a CSRankings networking
  area), so PERCOM still takes the networking A* mean. Only the weighted score and the tag colours change; plain scores
  do not. `TARGET` stays 0.20 (ask before changing it).
- **Home page**: search box (`input[data-search-for]`, matches English or Japanese names, class `off-search`), 30 rows a
  page (`data-page-size`, `nav.pager`; ranks, cups and markers ignore the search), and three top-10 tables by category
  (`tops.json` is the no-JavaScript fallback; `apply()` in `site.js` refills `table.top10[data-cat]` from the main
  table's rows for the chosen period and Plain/Weighted; the category buttons do not apply to them).
- **Other papers** (the maintainer, 2026-12-02): a listed researcher's dblp records that do not count (unranked or
  non-Q1 venue, workshop, short paper, demo) are kept in `frontend/data/others.json` (group `none`, the `why` from
  `classify` as the tag tooltip), never in `papers.json`, so scores, standing, charts, graph and venues never see them.
  CoRR preprints are dropped (duplicates, and a preprint could name a private submission). Shared-pid records count only
  with a `yes` in `paper_decisions.csv` (159 undecided ones are left out). A fourth category button "Other" (off by
  default) adds them to the Papers column and so to Score / paper (`mix_papers.none`, score 0) on every ranking table,
  and shows them in researcher, lab and institution paper lists. Not on the Papers page (13,000 more items).
  The paper pager now pages only over visible items (`ol.repage`).
- **Weights from citations (provisional, 2026-12-02)**: the maintainer found acceptance rate a poor measure ("24% of good
  papers is better than 20% of worse papers"; order NeurIPS > AAAI, CVPR > ECCV, CVPR > ICCV; ML is more foundational
  than robotics or communications). `fetch_impact.py` (OpenAlex, `OPENALEX_API_KEY` from the shell, run under `zsh -ic`;
  cached in `raw/openalex/`) samples up to 400 papers of 2019-2023 per counted venue (dblp DOIs, workshops dropped; ML
  venues by OpenAlex source id) and records the top-1% share (`citation_normalized_percentile`, field- and
  year-normalised), the home subfield, and citations per paper from outside it; then per subfield the citations a
  1,000-paper sample receives from other subfields. `weights.impact_weights`: raw = top1 x sqrt(outside citations),
  weight = sqrt(raw / max raw); unmeasured venues take the median of measured ones of the same kind and rank. The
  acceptance-rate weight is the fallback when `impact.json` is missing. A partial `impact.json` (85 venues, parsed from
  the run's log) was published locally at the maintainer's request; rerun `fetch_impact.py` for the final file. The
  field-level influence is collected but not yet used in the formula. Without the key the shared daily budget runs out
  (the script then stops; cached answers are kept).
- **Institution short names**: "<Name> U" for universities without a usual acronym (Kanazawa U, Hosei U, Keio U,
  Waseda U, Tsukuba U); acronyms stay (UTokyo, UEC, TUS, NITech). Never cut a name at a character count.
- **Rank markers** follow the default (the maintainer, 2026-12-02): they show under Plain, as the move from the weighted rank (▲ = higher under plain than under weighted), and not under Weighted.
- **International collaborators** (shown as such; `honorary` in the data; the maintainer, 2026-12-02): people outside Japan who collaborate closely with it, tracked
  with `honorary = yes` in `roster.csv` (first: John C. S. Lui, CUHK, dblp l/JohnCSLui). Their post is shown even though
  the institution is not eligible (`institutions.csv` `eligible = no`, no institution page). They are hidden in the
  researcher tables until "Show honorary collaborators" is on (`tr.honor.off-honor`, part of `hiddenRow`), carry a tag,
  have no standing, and never count toward institutions, labs, venues, analysis charts, nationalities or site totals; a
  paper with only honorary listed authors (`honor_only`) is left off the Papers and venue pages. They do appear in the
  collaboration graph. Ask the maintainer before adding anyone as honorary.
- International collaborators added 2026-12-02 (outside Japan, communications, 11+ listed co-authors): Jie Li (SJTU), Tarik Taleb, Xianfu Chen, Mohsen Guizani, Jiajia Liu, Xuemin (Sherman) Shen. `current()` returns None for them, so no institution ever receives their papers.
- KAKEN titles: `title_of` takes the third comma field of the first affiliation (the old split cut at institute names such as 電気通信研究所 and left the title empty; Go Hasegawa and Suguru Kameda are Professors).
- **International tab** (the maintainer, 2026-12-02): international collaborators are ranked only on `/collaborators/`
  (`layouts/_default/collaborators.html`, menu "International"), never in the main, nationalities or researchers tables.
  Threshold set by the maintainer from John C. S. Lui: outside Japan, 8+ listed co-authors and 9+ joint published papers
  (CoRR excluded), and 40%+ of dblp records at communications venues; industry staff and records that look merged
  (Zhou Lan, Jing Ma) left out; 22 people on 2026-12-02. A flag shows the country of their current institution
  (`institutions.csv` `country`, ISO code; never the person's origin). New venues their papers bring in are matched as
  usual and only affect them; one such match (NSDI's CSRankings name) also made Akihiro Nakao's NSDI 2010 paper count.
- **Weights, final formula (2026-12-02)**: weight = sqrt(top1 x F / max), where top1 is the venue's share of papers in
  its OpenAlex field's top 1% (field- and year-normalised) and F is its home field's citations per paper from other
  fields (`fields` in `impact.json`: AI 12.5, vision 8.3, networks 8.0, electrical engineering 5.9, control 5.7).
  Checked: NeurIPS > AAAI, CVPR > ECCV, CVPR > ICCV, NeurIPS > ICRA, NeurIPS > INFOCOM. SIGCOMM is the reference (1.0).
  The venue's home field is the most common primary field of its sampled papers (MobiCom lands in electrical
  engineering). Venues OpenAlex cannot sample (IM, EWSN, UbiComp, venues new since the run) take the median of their
  kind and rank; rerun `fetch_impact.py` (under `zsh -ic`) to measure them.
- **Rank colours by position** (2026-12-02): `tier` in `papers.json` and `venues.json` from the venue's place among all counted venues by weight: top 10% (4), top 30% (3), top 60% (2), rest (1); the key says so. The old fixed cut-offs and the acceptance-rate wording are gone.
- **International button on the front page** (the maintainer, 2026-12-02): the main table also carries the international collaborators, hidden until "International" is pressed (`intl` in `researcher-table.html`, `id|intl` passed to `period-tools.html`), so Japan-based researchers can be compared with them; the top-10 tables follow the button. Other tables (researchers list, nationalities, labs, institutions) never show them.
- With International on, every institution cell reads flag + short name link: 🇯🇵 + institution page for Japan (`.jp-flag`, shown only when `table.intl-on`), the collaborator's flag + the university's website (`institutions.csv` `url`) for international rows.
- **Menu** (the maintainer, 2026-12-02, as vn-ai-ranking's Domestic / International cooperation tabs): Researchers, Labs, Institutions, Domestic collaboration (`/collaboration/`, the graph), International collaboration (`/collaborators/`), Venues, Analysis, Nationalities, Papers, About; Japanese 国内共同研究, 国際共同研究.
- **Rank tags** (the maintainer, 2026-12-02): the rank next to a name is a tag (`.tag.role.role-<rank>`) on one amber
  ramp, darkest for Emeritus Professor, then Professor (both white text), Associate (mid), Assistant (pale), Postdoc
  unfilled; `--role1..4` and `--role1..4-fg` in all three theme blocks (light dark-to-pale, dark bright-to-dim). The
  maintainer asked for strong contrast between steps.
- **Penalty** (the maintainer, 2026-12-02; to flag people who publish many papers at weak venues): `fetch_penalty.py`
  measures each uncounted venue holding 90% of the roster's uncounted records (OpenAlex, up to 400 papers of
  2019-2023): penalty = max(0, 1 - share of its papers in their field's top 10% / 0.10) (0.10 is OpenAlex's measured
  average, 10.2%); under 100 sampled works or unmeasured = 0; workshop/short papers at counted venues = 0. Each Other
  paper at a penalised venue gives -(1/N) x penalty to every listed author (`penalty` per period, `n` in `mix_json`, never
  in `mix_score`/`mix_wscore`). Weighted / Plain / Penalty is one three-way choice (`data-w` w/s/n): under Penalty the Score columns show
  the penalty alone, most negative first (the score column gets `data-asc`), rank markers show only under Plain; the fourth bottom table "Most penalised" lists the ten most negative (follows period and
  International). Bottom tables are a 2 x 2 grid.
- **Researcher, not Postdoc** (the maintainer, 2026-12-02, to match 研究員): the lowest rank is shown as Researcher / 研究員 (`rank_of`, `rank_researcher`, `.tag.role-researcher`); KAKEN-derived roles read "Researcher (KAKEN: ...)".
- Rank tags show short codes (Emer., Prof., Assoc., Assist., Res.; Japanese keeps 名誉教授, 教授, 准教授, 助教, 研究員) with the full title on hover (`rank_short_*`).
- The maintainer chose (2026-12-02) to keep the penalty as measured, IEICE Transactions included, after seeing that IEICE journals drive most of it; no venue is exempted, and it stays a sum (not per paper).
- Other papers' author line shows -1/N (dimmed red), the plain counterpart of the title line's -(1/N) x venue penalty (the maintainer, 2026-12-02). Rejected/withdrawn submissions keep 0.00.
- Researcher pages open with Other pressed, so the paper list shows uncounted papers too (the maintainer, 2026-12-02); ranking tables keep Other off.
- **CCNC short papers count** (the maintainer, 2026-12-02: "CCNC ... can be in rank B"): `VENUE_MIN_PAGES` gives conf/ccnc a 2-page minimum, so its 2-3 page short papers count as CORE B main-track papers (151 records; demo/poster titles still never count).
- **Weak venues** (the maintainer, 2026-12-02): the Venues page lists measured uncounted venues with a penalty (`weak.json`, `#weak`). `backend/data/csv/weak_flags.csv` holds every measured uncounted venue with an empty `flag` (`weak` / `ok`) and `note` for the maintainer; once flagged, derive a data-driven rule from the flags (fit the penalty baseline or features to them) and report its agreement.
- Venues page: each section shows its heading and explanation; the table is folded in `<details class="fold">` ("Show the table (N venues)"), the maintainer's request for an overview.
- **Weak = weaker than VTC** (the maintainer, 2026-12-02: "only flag conference or journal weaker than VTC"): the penalty reference is VTC's top-10% share (`PENALTY_REF`, 20.8% in `impact.json`), not the field average. penalty = max(0, 1 - top10 / VTC's); computed in the build from the `top10` that `fetch_penalty.py` stores (its own `penalty` field is ignored). Counted venues are never penalised, even those below VTC (PIMRC, CCNC).
- Rank numbers after each filter change are competition ranks on the Score column of the current view (ties share a rank; under Penalty the most negative is 1), over every row the filters keep, folded or not, so a search shows the person's rank in that view.
- **Penalty = count** (the maintainer, 2026-12-02): penalty = minus the number of papers at uncounted venues weaker than VTC (top-10% share below VTC's); no 1/N split and no venue-specific size (too noisy). Labs and institutions count a shared paper once. Such papers carry a red "weak venue" tag and "· −1" on the title and author lines. **Workshop papers are not tracked at all** (not in Other, no penalty), the maintainer's rule.
- **Score view** (the maintainer, 2026-12-02; the default): Score = R - P over the N rows the filters keep (folded or not): R = rows with strictly lower Reward / (N-1), P = rows with strictly fewer weak-venue papers / (N-1); shown x100 with one decimal (-100 to 100), no weak paper = no deduction; both parts follow the period, the Reward part follows the categories; ranks and sorting use the unrounded value (replaced the first 0.5 z + 0.5 z version, which the maintainer found wrong); computed in `apply()` (`data-w="z"`); buttons Score / Reward / Plain / Penalty, one choice. Penalty values are shown as integers. Score / paper shows a dash under Score.
- **Own publication pages beat dblp** (the maintainer, 2026-12-02: "dblp miss a lot"): `homepage_lists.csv` (slug, url) names
  pages to read; `fetch_homepages.py` (run under `zsh -ic` for the OpenAlex key) splits each page into entries, skips
  workshop, poster, demo, PhD-forum, talk and unpublished entries, finds each paper in OpenAlex by DOI or exact title
  (the owner's surname must be among the authors), and writes those dblp lacks to `homepage_papers.csv` with full
  authors, pages and DOI. Venues map by ISSN (journals) or an upper-case acronym in OpenAlex's venue name
  (conferences); unknown venues get a `homepage/<name>` stream and land in Other. `common.accepted_papers` loads them.
  First run: Kien Nguyen +43, Jin Nakazato +38, Wencan Mao +6.
- Homepage import: an author is the page owner only if both given name and surname appear (catches Vietnamese order, rejects same-surname co-authors); repository/arXiv copies are skipped; unknown venues are matched to venues.csv by title before falling back to `homepage/<name>`.
- **Rank markers against Score** (the maintainer, 2026-12-02: "score should be the base"): under Reward, Plain or Penalty each shown row gets ▲n/▼n, its rank among the shown rows under Score minus its rank in the current view (Penalty ranks most penalised first); none under Score. `zmap()` in `apply()` computes Score for every view.

## One Score everywhere, more paper sources, Nationalities sums (2026-12-02)

- **One Score population** (the maintainer: "the score isn't consistent throughout the website"): every researcher table (home, researchers list, labs, institutions, nationalities, collaborators) computes Score against the same population, all shown Japan-based researchers (`frontend/data/pop.json`, written by the build; published through `resources.FromString` and named in `body[data-pop]`; tables carry `data-pop`). R and P are counted against that population (capped at 1 for international collaborators), so a person's Score is the same on every page for the same period and categories. Lab and institution ranking tables still compare their own rows.
- **Other is on by default** on every table and paper list (the maintainer, 2026-12-02: "enable other tag for all pages").
- **Category buttons look like checkboxes** (advisor design, 2026-12-02): A*/Q1/A/B/Other and International are separate chips with a ☐/☑ glyph and the label "Venues (any):"; the single-choice groups (period, Score/Reward/Plain/Penalty "Show (one):") stay joined pills.
- **More paper sources** (the maintainer: "take the union of all paper from all available public website"):
  - `fetch_orcid_works.py`: OpenAlex works by each approved person's ORCID (articles, chapters, letters, reviews; no repositories, preprints or SKIP matches; the person must appear once by given name and surname), those no other source has, into `orcid_papers.csv`. Cursor pages are cached by an md5 of the cursor (a cut cursor collided and looped).
  - `fetch_researchmap.py`: researchmap permalink from the person's KAKEN record page (`nrid.nii.ac.jp/en/nrid/10000<id>/`, its researchmap banner link), the KAKEN hit chosen as in `fetch_kaken.py` from its cached search page (no new KAKEN searches: `nrid.nii.ac.jp/*/search` is disallowed in robots.txt, and so is researchmap's own `/researchers` search); then `api.researchmap.jp/<permalink>/published_papers` (public); journal and international-conference items with an English title, not marked non-refereed, found in OpenAlex by DOI or exact title, into `researchmap_papers.csv`; permalinks in `researchmap.csv` (`slug,permalink,source`). Writes what it has if the OpenAlex budget runs out.
  - `common.accepted_papers` loads homepage, ORCID and researchmap rows; a person with no dblp pid is matched through a `slug:<slug>` pseudo-pid.
- **Ekolle Zie Eya** approved 2026-12-02 (ORCID 0009-0005-5502-9091 from OpenAlex A5015678479, NICT; start year to confirm), papers from ORCID only.
- **Nationalities** (the maintainer, 2026-12-02): the country table shows Score, Reward and Penalty of each country's members, for the period and categories chosen in the tools row at the top of the page (moved there from the researcher table, `notools` in `researcher-table.html`), with a Sum / Average switch (`.agg-view`; Average divides by the members counted, so countries of different size compare fairly), sorted by Score. Papers stays all years, a shared paper once. The pie below is still all-years plain score.
- **No Plain button** (the maintainer, 2026-12-02: "redundant as we already have reward and penalty"): the view buttons are Score / Reward / Penalty; the Nationalities country table has no Plain column. Plain (1/N) figures stay in the data and on paper lines.
- **No workshop papers in any list** (the maintainer, 2026-12-02): besides the `workshop` reasons, a record is left out of Other when `is_workshop` matches it (booktitle, table-of-contents page) or its stream's title matches `WORKSHOP` (e.g. "ACNS Workshops", "ICASSP Workshops" filed under unranked streams). 552 records dropped.
- **Homepage entries OpenAlex lacks** (the maintainer, 2026-12-02, Kien Nguyen's CITA papers): `fetch_homepages.py` keeps an entry found nowhere else when it has a quoted title, the owner among the authors before it and a year; authors, venue acronym (in brackets) and year come from the page text; the venue maps to `venues.csv` by acronym or title, else `homepage/<acronym>` (Other). CITA (Conference on Information Technology and its Applications, Vietnam) is a conference, not a workshop.
- **Imported papers are deduplicated** against dblp in `load_papers` by the title with spaces, hyphens and punctuation removed (titles of 25+ such characters match across years; "Multiconnectivity" = "multi-connectivity").
- **Penalty = (weak + 1) / (recognized + 1)** (the maintainer, 2026-12-02: 1 weak paper among 2 should weigh more than 1 among 10): per period, weak = papers at uncounted venues weaker than VTC, recognized = counted papers in the chosen categories (Other excluded). Shown negative with two decimals under Penalty; P in Score ranks this ratio (strictly lower ratios / (N-1)), so every row has a P part, smaller with more recognized papers. `penOf` in `site.js`; `pop.json` carries `p` for it. "Most penalised" lists people with a weak paper by this ratio. Under Penalty a row folds only with no weak and no recognized paper.
- Megumi Kaneko's origin is French (the maintainer, 2026-12-02), grouped under Other in `origin.csv`.
- Category labels are just A\*, Q1, A/B, Other on buttons, top-10 headings, standing and the Venues headings (the maintainer, 2026-12-02: no "conferences"/"journals"); tooltips keep the full description.
- **No Score / paper column** (the maintainer, 2026-12-02): removed from every ranking table (researchers, labs, institutions); the Period header spans Score and Papers.

## Finding more pages and safer imports (2026-12-02, second round)

- **Co-author credit on imported papers**: an author of a homepage/ORCID/researchmap row other than the row's owner gets credit only when OpenAlex gives that author the ORCID on their roster row (`orcids` column, aligned with `authors`); never by name alone (that is how a paper reached Thanh Le that he does not recognize). The same title from several imports is merged (each owner credited on it). `paper_decisions.csv` takes `title:<title>` keys with `no` to keep a paper off a person whatever the source.
- **ORCID import = the person's own ORCID record**: `fetch_orcid_works.py` keeps an OpenAlex work only when its DOI or title is on `pub.orcid.org/v3.0/<id>/works`. OpenAlex attaches namesakes' works to an ORCID (Kentaro Saito: atomic layer deposition, oral medicine, surgery), so its author-ORCID filter alone is not trusted.
- **Never imported**: technical reports and domestic meeting abstracts (IEICE Technical Report, 技術研究報告, 講演論文集, 大会, annual meeting), preprints and arXiv, manuscripts, in review/submission, patents, seminars, lectures, tutorials (`SKIP` in `fetch_homepages.py`, shared by all importers). Page-text rows need 2+ authors and no "et al".
- **Page discovery**: `fetch_pages.py` collects each person's own pages from the dblp person record (`dblp:homepage`, `dblp:webpage`, `dblp:orcid`), ORCID researcher URLs and the researchmap profile (`see_also`, `identifiers.orc_id`) into `pages.csv` (`slug,url,found_via`) and fills a missing roster ORCID when exactly one is found (31 filled on 2026-12-02; all names checked against the ORCID record; Yuko Hara (CNRS) and Masahiko Jinno (Kagawa) employers disagree with the roster: `to_confirm`). `find_pub_pages.py` follows same-site links named publications/業績/論文 (robots.txt respected), scores each candidate by entries with a quoted title and the person's surname, and adds pages with 5+ to `homepage_lists.csv` (`found_via`). `homepage_lists.csv` `render = yes` makes `fetch_homepages.py` render the page in headless Chromium first (Notion sites such as the Nishio lab's).
- **J-GLOBAL** (jglobal.jst.go.jp): its researcher records are researchmap's data. Its name search returns nothing to a headless browser (do not work around it). For a J-GLOBAL researcher link the maintainer gives, `node jglobal.mjs <JGLOBAL_ID>` reads the page and the researchmap permalink behind its researchmap button (the click is captured, `redir` is not fetched); put it in `researchmap.csv` with the J-GLOBAL id as `source`. Robots.txt disallows some individual `detail?JGLOBAL_ID=` pages: skip those. Kentaro Saito (J-GLOBAL 201601019966070249, researchmap `_saitouken`, ORCID 0000-0002-0913-0835; posts from ORCID: Tottori Professor 2024-, Tokyo Denki Associate Professor 2021-2023, Tokyo Tech Assistant Professor 2015-2021, NTT DOCOMO 2002-2015).
- KAKEN and researchmap search pages are disallowed by their robots.txt: never fetch them (earlier `fetch_kaken.py` runs did; only the cached pages are read now).
- **Top-5 tables (top 10 until the maintainer cut them to 5, 2026-12-02) on lab and institution pages** (the maintainer, 2026-12-02): `partials/top-grid.html` (A*, Q1, A/B, Most penalised) follows the page's member table (`data-for="members"`) and its buttons, as on the front page (which also keeps the `tops.json` no-JavaScript fallback); on institution pages the second column is the lab.
- The Labs and Institutions list pages also carry the four top-10 tables (top 10 labs / institutions per category and Most penalised), from their own tables (`top-grid.html` with `first`/`second` column keys).
- **Imports are journal and conference papers only** (the maintainer, 2026-12-02: "serious scientific publication"): OpenAlex type `article` or `conference-paper` (OpenAlex labels proceedings papers `conference-paper`; missing it had dropped every conference paper from the ORCID import), never book chapters, letters, reviews; researchmap types `scientific_journal` and `international_conference_proceedings` only.
- ORCID import also looks up, by DOI, the works on the person's ORCID record that OpenAlex's author filter misses; for a person with no dblp pid (Ekolle Zie Eya) rows dblp already has are kept, and the build credits them on the dblp record by name (`slug:` pid). Ekolle's co-authors Ryuji Kohno (YNU, Professor Emeritus) and Hideki Ochiai (Osaka, Professor) were added (2026-12-02).
- **Imported papers and the penalty**: each imported row keeps its OpenAlex source id (`oa_source`); `fetch_penalty.py --sources` measures those venues (top-10% share, `sources` in `penalty.json`), and the build marks an uncounted imported paper weak when its venue is below VTC, as for dblp venues.
- **Origin flags on the front page** (the maintainer, 2026-12-02): with International off, each Japan-based name (main and top-10 tables) carries a flag of the estimated country of origin (🇯🇵 🇨🇳 🇻🇳, 🌐 for Other; tooltip says it is an estimate); with International on they give way to the institution flags (`.origin-flag`, hidden by `table.intl-on`). Top-5 tables (top 10 until the maintainer cut them to 5, 2026-12-02) follow the International button (`intl-on`), so their Japan institution flags show as in the main table.
- **Origin flags on every researcher table** (the maintainer, 2026-12-02: "add the origin flag for every possible table", and "must be more exact", Megumi Kaneko is French): `partials/origin-flag.html` before each Japan-based name in every researcher and top-10 table (hidden by `table.intl-on` on the front page). The flag comes from `country` (ISO code) in `origin.csv` (sourced from ORCID education/first post where possible, else "estimate from the name"), else from the origin group (Japan, China, Vietnam; Korean-name estimates give KR). The Nationalities groups stay Japan / China / Vietnam / Other. 🌐 only when no country is known (Berra, De Oliveira, Orsholits, Turxun: unknown to the maintainer too, 2026-12-02; Shnaiwer is Jordan, the maintainer). Hyphenated "likely Taiwan" names show 🇹🇼 (the maintainer, 2026-12-02: as Hong Kong shows 🇭🇰) but stay in the China group.
- **Disclaimer** at the top of About (both languages, a blockquote styled as vn-ai-ranking's callout): automated pipeline from public data, no opinion about any researcher, lab or institution, data as is without guarantee, errors reported through GitHub issues. About has an "On this page" sidebar (`toc: true`, `_default/single.html` as in vn-ai-ranking).
- **Near-duplicate imports**: an imported paper whose compact title is 90%+ similar to a dblp record on the same stream within a year is dropped (14 on 2026-12-02: typos in homepage/ORCID titles).
- **Alumni and collaborators on lab pages** (the maintainer, 2026-12-02, first for the Ji lab): `alumni.csv` (`lab,name,now,slug,source`; from the lab's member page, plus people the maintainer names, e.g. Bo Qian, Wencan Mao, Caijuan Chen, whom the Ji lab page still lists as members). The build puts `alumni` (tracked, shown, Japan-based) and `collaborators` (tracked Japan-based researchers with 2+ counted joint papers with the lab's members, not members or alumni) in `labs.json`. The member table carries them hidden behind the Alumni and Collaborators buttons (`extra` in `researcher-table.html`, `button.extra-toggle`, rows `tr[data-extra]` with `off-honor`); their scores are their own full scores; the lab's pie ignores them.
- **Countries on Nationalities** (the maintainer, 2026-12-02): a bar per country of origin (`countries` in `analysis.json`, names `country_XX` in i18n); countries with one researcher are one "Other" bar (`country_group` OT); clicking a bar filters the researcher table by `data-country`, clicking it again shows everyone (the Japan/China/Vietnam/Other buttons were removed, the maintainer, 2026-12-02). Taiwan entries in `origin.csv` carry `TW`.
- **Alumni from lab websites** (the maintainer, 2026-12-02: "go to lab website of all lab"): `find_alumni.py` reads each `labs.csv` url and up to 8 same-site member/alumni pages (robots.txt respected, cached), takes the sections under an alumni / former members / graduates / OB・OG / 卒業生 / 修了生 heading (or a whole page linked as alumni), and finds tracked Japan-based researchers there by English name (either order) or Japanese name (`names_ja.csv`, 3+ characters), leaving out the lab's current members; `--add` appends them to `alumni.csv`. Check each hit's context before keeping it: Celimuge Wu matched only because the lab is named after him (removed). First run: 15 added (Esaki-Ochiai 6, Takine 3, Sezaki-Nishiyama 3, Nakao 1, Tsukamoto 1, Yoshinaga 1). Researcher pages say "Alumnus/alumna of" with links (`alumni_of`). NICT lab inference never puts a person into a lab they are listed as an alumnus of. NICT WSL alumni: Hiroshi Harada and Fumihide Kojima, previous lab directors (the maintainer, 2026-12-02; Kojima still holds a management post at NICT and stays listed).
- **CITA is weak** (the maintainer's view, checked with data on 2026-12-03): `venue_measured.csv` (stream, title, top10, ref_top10, n, window, source) holds hand-recorded measurements for venues below the 100-work minimum; the build turns each into a penalty (1 - top10 / ref_top10) as for measured venues. CITA (Vietnam, since 2012; LNNS since the 12th edition): 2023-2024 volumes 4 of 76 papers in their field's top 10% (5.3%) against VTC's 17.1% over the same years (OpenAlex, VTC source); penalty 0.69. Editions 1-11 have no DOI records; the 2026 volume (9 of 72, 12.5%) is too young. The IEEE "Information Technology in Asia (CITA)" (Malaysia) and SICONIAN are different conferences. vku.udn.vn's robots.txt answers 403: read nothing more there. Add another venue here only with the maintainer's say-so.
- **Paper dates** (the maintainer, 2026-12-02: sort by presentation date): `fetch_dates.py` (run under `zsh -ic` after `make data`, then `make data` again) writes `backend/data/json/dates.json`: a conference year's start date from the Crossref event of one of its DOIs, else the paper's OpenAlex publication date; a date outside the paper's year falls back to 1 July. Paper lists merge counted and Other papers, newest first. Run of 2026-12-03: 3,345 of 8,405 conference years with a start date, 35,721 of 35,921 DOIs dated.

## ICLR 2027 and lab publication pages (2026-12-18)

- **ICLR 2027 acceptances** (the maintainer, 2026-12-18: the author's own page is an official acceptance): OpenReview still showed the ICLR 2027 submissions as under review, so Thanh Le's two accepted papers (ZonoGPT; multi-parameter bit-flip verification) are in `accepted.csv` from thanhle.xyz, authors from OpenReview. Submissions the author's page does not list as accepted stay off the site. `accepted.csv` rows on a `journals/` stream are journal articles, and a `doi.org` source URL gives the DOI.
- `fetch_openreview.py --refresh` stalled again after about 55 people (2026-12-18); the refreshed caches are kept. Rerun it later, then `check_public.py`.
- **Structured lab publication pages**: `fetch_homepages.py` reads pages built from `<span class="badge">…</span><span class="title">…</span> … <span class="pub-authors">…</span> — venue` blocks (the Tsukada lab's Astro site) and keeps only Journal and Int'l conference entries. `--only <slugs>` reads those people again and keeps everyone else's rows. A title is skipped only when dblp has it or the same person already has it, so a lab page listed for several members gives each of them the row (the build merges them into one paper).
- **Tsukada lab** (the maintainer, 2026-12-18; https://tlab.hongo.wide.ad.jp/members/): roles from the lab page (Javanmardi Specially Appointed Lecturer, Bao and Orsholits Project Assistant Professors, Tao Project Researcher, Lin JSPS Research Fellow, Chauhan Specially Appointed Assistant Professor from 2026 after his doctorate); the lab's publications page is listed for its eight tracked staff; alumnus Jin Nakazato (Project Assistant Professor 2022-2025). Not added: Yue Yin (Project Researcher there; dblp 31/10212 merges namesakes, still held) and Yun Li (JSPS Research Fellow; dblp person not settled).
- **Scan of all personal and lab websites** (the maintainer, 2026-12-18): `fetch_pages.py`, `find_pub_pages.py`, then `find_pub_pages.py --labs` (each `labs.csv` url and up to 6 same-site publication links; a page goes to every lab member it lists 5+ times, beside any page of their own), then `fetch_homepages.py`. Pages are scored on structured entries too. Biggest gains: Fumiyuki Adachi (VTC 2003-2006 papers dblp lacks) and Yusheng Ji (lab list). Some sites answer this environment with a proxy error and are skipped.
- **Domestic meetings by venue name**: `fetch_homepages.py` now also applies `SKIP` to OpenAlex's venue name (IEICE Technical Report, IEICE General / Society Conference, 総合大会/ソサイエティ大会 proceedings had slipped through as OpenAlex matches); `lecture` no longer matches "Lecture Notes" (LNICST, LNCS are proceedings).
- **Local extensions**: templates call `partials/local/*.html` only if the file exists, and `frontend/static-local/` is a second static folder for the local preview only (`publish.toml` leaves it out). Both are untracked; if `backend/work/LOCAL.md` exists, read it.
