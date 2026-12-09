# Manual quality check of incidents

The incident dataset is produced automatically: the pipeline collects
articles several times a day and the rule-based validator
(`incident_validator.py`) decides which ones report an incident. As an
additional quality-control step on top of that, the incidents are
periodically read by hand (by Claude, at Nuno's request) and each one is
kept, given a corrected type, or removed as a false positive. Every decision
is recorded in [`reviews.csv`](reviews.csv), one row per incident URL, with
the date of the check. Findings from these checks also feed back into the
validator rules.

## Check history

| Date | Incidents checked | Kept | Retyped | Removed | Scope |
|---|---|---|---|---|---|
| 2026-12-08 | 1,822 | 1,080 | 69 | 673 | Every incident in `data/incidents.db` on that date (published 2026-03 to 2026-12) |
| 2026-12-09 | 13 | 2 | 6 | 5 | 10 articles newly validated after the validator fixes from the CPJ/RSF/UNESCO comparison, plus 3 KILLING articles found to be non-fatal attacks while grouping events |
| 2026-12-09 | 98 | 54 | 12 | 32 | Arabic articles newly validated when Arabic support was added (re-run over the ~68,000 stored Arabic articles) |

## How the next check works

Check only incidents whose URL is **not** already in `reviews.csv`; those
are the ones collected since the last check. Append their decisions to
`reviews.csv` with the new date, add a row to the table above, and update
the "Last manual quality check" date in the main README.

## What the pipeline does with these decisions

- When the validator rules change and stored articles are re-validated, a
  manually checked incident keeps its manual decision: the re-run only adds
  or changes incidents that haven't been checked yet.

- All incident exports carry a `manually_reviewed_on` column: the date an
  incident passed this check, empty for incidents collected since the last
  one. Every run also writes `data/exports/incidents_reviewed.csv`, the
  subset that has passed it.
- **remove**: the incident is deleted from `data/incidents.db` and recorded
  as `rejected` in a candidates fragment (reason starting "manual review").
  `IncidentDatabase.bulk_insert_incidents` skips this URL on every later
  run, so it cannot come back, and the candidates export leaves it out.
- **retype**: the incident stays, with `final_type` as its type.
- **keep**: no change; recorded only so the next review skips it.

Decisions are by URL. The same story from another outlet is a separate URL
and is reviewed separately.

## Events: grouping articles that report the same incident

The dataset counts **articles**, which shows how much coverage each
incident gets. To count **distinct incidents** (for example to compare with
CPJ, RSF or UNESCO), articles reporting the same incident are grouped into
an event during the manual check:

- [`events.csv`](events.csv): one row per event: `event_id` (country, date
  and a short name, e.g. `lb-2026-04-22-amal-khalil`), type, date, country,
  victims, a one-line description, and the number of articles.
- [`article_events.csv`](article_events.csv): which event each article URL
  belongs to. The incident exports carry this as an `event_id` column.

Grouped so far (2026-12-09): all KILLING incidents (202 articles, 30
killing events). Other incident types are grouped as they are needed.

## Criteria

Keep an incident when a journalist, media worker or media outlet is the
**target** of a **new** harm event reported in the article: killed,
detained or arrested, attacked or injured, threatened or harassed,
censored (outlet closed, blocked, banned, raided), or missing/abducted.
Follow-up coverage of a current case (funeral, investigation, arrest of
suspects, release, continued detention) is kept. A journalist detained on
charges linked to their work, or on charges commonly used against the press
(espionage, "false information", terrorism propaganda), is kept.

Remove it under one of these reason codes:

| Code | Meaning | Example |
|---|---|---|
| `NJ` | No journalist or media victim; unrelated story | "animateur" meaning a youth worker; a stadium story |
| `NV` | A journalist is present but is not the victim: source, byline, interviewer, witness, commentator, perpetrator, or someone posing as a journalist | "told reporters", "the journalist revealed that...", journalists witnessing an execution |
| `OLD` | An old case recalled, or a later development in one (trial, sentence, anniversary, film, book) | Politkovskaya 20th anniversary; David Rohde's 2008 kidnapper sentenced |
| `STAT` | Statistics, annual or monthly reports, general statements, opinion pieces with no specific new incident | UNESCO impunity report; World Press Freedom Day tributes |
| `BOIL` | Page boilerplate or a sidebar headline from another article | related-links blocks, newsletter roundups, byline lines |
| `CRIME` | A journalist arrested or convicted for an ordinary crime unrelated to their work | sexual abuse, fraud, drug trafficking, illegal betting |
| `ACC` | Accidental death or injury, or an obituary | news helicopter crash, journalists lost at sea, house fire, dog attack |
| `FIC` | Fiction, film, books, TV shows | a thriller about a journalist |

Retype (`T=TYPE` in the review notes) when the incident is real but the
automatic type is wrong; for example a "suspect arrested over the
kidnapping" is the kidnapping (ATTACK), not a DETENTION.

Judgement calls made in the 2026-12-08 check, so later checks stay
consistent:

- A domestic killing of a journalist with no link to their work is `NJ`.
- Accidents during coverage (helicopter crash, boat lost at sea) are `ACC`.
- Releases of detained journalists are kept, as DETENTION.
- An ongoing detention reported again (hunger strike, prison conditions,
  calls for release) is kept.
- Pre-trial and trial developments in killings from earlier years are
  `OLD`; developments in cases from the same year are kept.
- Verbal attacks, stigmatisation and AI videos depicting violence against
  journalists by officials are kept as THREAT.
