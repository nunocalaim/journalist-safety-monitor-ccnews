# Project assessment: strengths and current weaknesses

State on 9 December 2026. Based on the comparison with CPJ, RSF and UNESCO
([`killings_2026/`](killings_2026/README.md)), the manual quality checks
([`data/manual_review/`](../data/manual_review/README.md)) and the
pipeline's own collection statistics. To be updated as the project changes.

## What the project is

An automatic monitor of news reports about harm to journalists, media
workers and outlets (killings, detentions, attacks, threats, censorship,
disappearances). It collects articles several times a day from three
sources (Common Crawl News, 68 RSS feeds, GDELT's keyword search), keeps the
ones a rule-based validator recognises as incidents, and adds a periodic
manual quality check on top.

Current dataset: **1,216 incidents** (articles): 509 detentions, 322
attacks, 225 killings, 80 threats, 61 censorship, 19 disappearances.
1,930 articles have been through the manual check (1,133 kept, 87 with a
corrected type, 710 removed).

## Strengths

**1. Coverage per event, not just a count.** The dataset counts articles,
so it shows how much attention each incident received, across outlets and
languages. In 2026: Amal Khalil (Lebanon) 52 articles; the 28 March strike
that killed three journalists in Lebanon 36; Cristian Herrera (Colombia) 20;
while Joe Nam (Uganda), Nestor Micator (Philippines), Tomás Beltrán
(Ecuador) and Camilo Rodríguez (Costa Rica) have one article each. Articles
reporting the same incident are grouped into events (`event_id`), so
distinct incidents can be counted too.

**2. Cases outside the established lists.** 17 killings in the 2026 data
are on none of the CPJ, RSF or UNESCO lists, e.g. Ahmed Washah (Al Jazeera
cameraman, Gaza), Susy Aponte (journalist and candidate, Peru), Hamurabi
Huesca (Oaxaca), Julián Hincapié (community communicator, Colombia),
Semyon Skrepetsky (cartoonist, Poland). Some will not meet those lists'
criteria (link to journalistic work), but they are leads that the
verified lists don't offer.

**3. Broader than killings.** Most incidents are non-fatal: detentions
(e.g. the Delhi protest detentions, Turkey's fund-probe arrests, the
Matsadaash newsroom in Egypt), attacks (Heidi Levine and other journalists
attacked by settlers in the West Bank), threats (bomb threats against Irish
media outlets), censorship (Novaya Gazeta's closure, Halk TV and Sözcü TV
taken over in Turkey). The killing-focused lists don't cover these.

**4. Continuous and multilingual.** Updated several times a day; validates
eight languages (English, Spanish, Portuguese, Italian, French, Russian,
Turkish, Arabic) across 306 sources in 59 countries, plus whatever GDELT
finds worldwide.

**5. Transparent and reproducible.** Every rule is in the code with the
real example that motivated it; 203 automated tests; every manual decision
is recorded with a reason; borderline and rejected articles are kept so
missed incidents can be traced; the comparison with CPJ, RSF and UNESCO
can be rerun with one script.

## Current weaknesses

**1. Recall: many verified killings are missed.** Of the 38 journalists
on the CPJ, RSF or UNESCO lists killed in 2026 while we were collecting, 15
are in our incidents, 3 were collected but not recognised, and 20 were
never collected. For the 16 cases on all three lists: 10 found, 2
collected but not recognised, 4 never collected. Most misses are in
Lebanon and Gaza (mostly CPJ-only cases), the Philippines, Yemen, Somalia,
Haiti, Iran and Ukraine.

**2. Gaps in collection.**
- 2026 coverage is uneven: practically nothing in January–February, and a
  gap in July between the earlier GDELT data and this pipeline.
- Only part of Common Crawl News is processed: 27% of its files in
  October, 17% in November (one archive file per run).
- GitHub skips about half of the scheduled runs.

**3. Automatic precision needs the manual check.** Without it, a large
share of automatic incidents are wrong: 37% of all incidents were removed in
the first full check (8 December); about a third of new Arabic validations
were removed. Typical errors: a journalist present but not the victim
(source, byline, interviewer), old cases recalled, statistics and reports,
page boilerplate. Incidents collected since the last check are in the main
file unchecked (marked by an empty `manually_reviewed_on`).

**4. Languages collected but not validated.** Large volumes of stored
articles are rejected only because their language isn't supported: Hindi
(about 96,000), Farsi (61,000), German (59,000), Ukrainian (52,000),
Vietnamese (23,000), Chinese (19,000), Greek (19,000).

**5. The validator can't judge the link to journalism.** CPJ, RSF and
UNESCO only count harm linked to the person's work; our rules only see
that a journalist was harmed. A killing investigated as a criminal dispute,
or a journalist arrested for an unrelated crime, looks the same to the
validator and is only filtered in the manual check. Journalists described
in non-standard terms are missed (e.g. Ricardo Zúñiga Rosas, called only a
"content creator", which also matches influencer stories).

**6. Limited stored text, no paywall information.** Only the headline and
a short snippet of each article are stored, not the full text, which
limits re-checking and searching (e.g. a victim named only deeper in an
article can't be found). Paywalled articles are read as an anonymous
visitor; we don't record which ones were behind a paywall.

**7. Event grouping is manual and partial.** Only killings are grouped
into events so far, which is needed before comparing non-fatal incidents
with regional monitors.

## Suggested next steps (in order of expected impact)

1. **Collect more of Common Crawl News** (more archive files per run) and
   backfill July 2026; this addresses the largest source of misses.
2. **Group the other incident types into events**, then compare regionally:
   Mapping Media Freedom (Europe), bianet (Turkey), Artículo 19 (Mexico),
   FLIP (Colombia), U.S. Press Freedom Tracker.
3. **Add languages** with the most collected-but-rejected articles (Farsi,
   German, Ukrainian, Hindi), following the Arabic approach.
4. **Keep a regular manual-check cadence** (e.g. weekly), so the unchecked
   share of the main file stays small.
5. **Store full article text or at least a paywall flag**, if storage and
   copyright allow.
6. **Rerun the CPJ/RSF/UNESCO comparison in January**, when the 2026 lists
   are final.
