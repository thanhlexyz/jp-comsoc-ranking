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

## Reward score (weighted)

The tables can also show a **weighted** score, which accounts for the standing of each venue. Each paper's 1 / N share
is multiplied by its venue's weight, measured from citations (OpenAlex, papers of 2019-2023, a sample of up to 400 per
venue): the share of the venue's papers that are among the top 1% most cited in their own field and year (quality,
fair across fields), times the square root of the citations each paper receives from other fields (influence: a field
that others build on, such as machine learning, counts for more). Weights are scaled so the strongest venue weighs 1,
then square-rooted to keep the spread moderate. Venues not measured yet take the median of measured venues of the same
kind and rank. Measuring is in progress (December 2026), so weights still change; acceptance rates stay on the Venues
page for reference. The plain CSRankings score stays the default.

## ICLR records

For researchers with a public OpenReview profile, their page shows their ICLR main-track submissions that are public
on OpenReview. Rejected submissions are listed for reference only and never counted. Submissions under review,
withdrawn or desk-rejected submissions, and anything that is not public are never shown.

## Sources

dblp (CC0) for papers, authors and venues; CORE for conference ranks; SCImago Journal Rank for journal quartiles;
CSRankings' venue list; ORCID, KAKEN and lab pages for posts and titles; OpenReview for ICLR records.
