---
title: "About"
---
This site counts the research papers of communications and networking researchers working in Japan, in the style of
[CSRankings](https://csrankings.org).

## Who is listed

Researchers in communications and networking whose current post is at a university in Japan (professors, associate and
assistant professors, lecturers, postdocs and other research staff) or at a publicly funded research institute (such
as NICT, NII or AIST). Students and company staff are not listed. Once someone is listed, all their papers count,
wherever they were working when they wrote them; their posts are shown on their page for information.

## What is counted

All papers listed by [dblp](https://dblp.org) (preprints on arXiv/CoRR are not counted), plus accepted papers that the
conference has announced but dblp does not list yet (from the conference's own site or OpenReview):

- **Journal papers** in journals ranked **Q1** by [SCImago (SJR)](https://www.scimagojr.com) (latest edition, best
  quartile over the journal's categories). Magazines (such as IEEE Communications Magazine and IEEE Network) and
  journals outside communications are not counted.
- **Conference papers** at networking conferences ranked **A\*, A or B** by [CORE](https://portal.core.edu.au/conf-ranks/)
  (2026 ICORE edition), at IEEE ICC, and at every venue counted by CSRankings. Only main-track papers count:
  workshop, companion, poster, demo and short papers are not counted.

## Score

Each counted paper gives 1 / (number of authors) to every listed author on it (CSRankings' adjusted count). A
researcher's score adds these shares. An institution's or a lab's score adds the shares of the researchers who are
there now; its paper count counts a shared paper once. The tables can show this year, the last 5 or 10 years, or all
years, and any mix of Q1 journals, A\* conferences and A/B conferences.

## Weighted score

The tables can also show a **weighted** score, which accounts for how selective a venue is. Each paper's 1 / N share
is multiplied by its venue's weight, min(1, 0.20 / acceptance rate), so a venue accepting 20% of submissions or fewer
weighs 1 and one accepting 40% weighs 0.5. Acceptance rates are pooled over the years with a published figure (2015
on where possible), from the conferences' own programmes and proceedings or from Kevin Almeroth's networking
conference statistics; the Venues page shows each weight and its basis. A conference with no published rate takes the
average rate of its peers (same CORE rank in networking; CSRankings venues count as A\*; A-rank conferences take the
midpoint of the A\* and B averages). Journals publish no acceptance rates: IEEE JSAC, TWC, TCOM, IEEE/ACM ToN and
TMC weigh 1, other Q1 journals take the weight of a typical B conference. Rates are per venue, not per year, and some
published rates mix paper types, so the weights are approximate. The plain CSRankings score stays the default.

## ICLR records

For researchers with a public OpenReview profile, their page shows their ICLR main-track submissions that are public
on OpenReview. Rejected submissions are listed for reference only and never counted. Submissions under review,
withdrawn or desk-rejected submissions, and anything that is not public are never shown.

## Sources

dblp (CC0) for papers, authors and venues; CORE for conference ranks; SCImago Journal Rank for journal quartiles;
CSRankings' venue list; ORCID, KAKEN and lab pages for posts and titles; OpenReview for ICLR records.
