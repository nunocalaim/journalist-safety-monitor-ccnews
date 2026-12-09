# Journalists killed in 2026: our data compared with CPJ, RSF and UNESCO

Snapshot of 9 December 2026. Compares the killings in our curated incident
data with the 2026 lists of three monitors that verify each case by hand.

## Files

| File | Content |
|---|---|
| `cpj_killed_2026.csv` | CPJ (Committee to Protect Journalists), 38 people, from the CSV export of cpj.org/data/killed |
| `rsf_killed_2026.csv` | RSF (Reporters Without Borders) Barometer, 32 people |
| `unesco_killed_2026.csv` | UNESCO Observatory of Killed Journalists, 34 people (open dataset `fej001`) |
| `victims_comparison.csv` | The 47 distinct people across the three lists, which lists include them, and what our data has on each |
| `our_events_not_listed.csv` | Killings in our data that none of the three lists includes (17 events) |

Refresh the three source files with `python3 scripts/fetch_external_killed.py --year 2026`.

## Method

1. **Our side: articles grouped into events.** Our data counts articles, so
   the 202 curated KILLING articles were grouped by hand into distinct
   events (one killing or one strike), recorded in
   `data/manual_review/events.csv` and `article_events.csv`. Result: 30
   killing events (3 articles turned out to describe non-fatal attacks and
   were retyped). The number of articles per event is kept: it shows how
   much coverage each killing received.
2. **Their side: one list of people.** The three lists were merged by hand
   into 47 distinct people. Spellings differ between lists ("Ali Shoaib" /
   "Ali Shaib", "Mohammed Washah" / "Wishah", "Cristian Herrera Nariño" /
   "Niño").
3. **Matching.** Each person was matched to our events by name, date and
   country, and their name was also searched in **every** article the
   pipeline stored, including borderline and rejected ones. Searches were
   accent-insensitive with full names; every hit was read to discard
   namesakes.
4. **Coverage window.** Our collection is uneven over 2026, so each person
   is also marked by whether we were collecting when they were killed:

   | Published month (2026) | Articles stored |
   |---|---|
   | January, February | 162, 230 (practically no collection) |
   | March–June | 18,000–225,000 per month (GDELT backlog merged from the earlier repository) |
   | **July** | **1,863 (gap between the two collections)** |
   | August–November | 42,000–382,000 per month (this pipeline) |

## Results

**The three lists together: 47 people.** 24 are on all three lists; CPJ has
38, RSF 32, UNESCO 34. CPJ includes several cases with the motive only
"suspected"; RSF lists only cases it has confirmed as work-related.

**9 of the 47 were killed when we were not collecting** (5 in
January–February, 4 in July). Even so, one was found through a later
follow-up article (Alejandro Leyva Aguilar), and Roxana Guzmán's June
abduction is in our data (8 incidents, typed ATTACK), though not her death.

**Of the 38 killed while we were collecting:**

| Our data | People |
|---|---|
| In our curated incidents | **15** |
| Article collected, but rejected or left borderline by the validator | **3** |
| No article about them collected at all | **20** |

For the **16 people on all three lists** and inside our window, 10 are in
our incidents, 2 more were collected but not validated, and 4 were never
collected.

**The validator gaps found, and what was done (2026-12-09):**
- Mohammed Aydah (Yemen): "Saudi TV reporter killed in Yemen car bomb
  blast" was held back because a background sentence said he had been
  warned "about a month ago". **Fixed**: a headline that reports a current
  killing or attack now outweighs a retrospective phrase elsewhere. Now
  captured.
- RJ Nichole Ledesma (Philippines): GDELT returned "Statement on the
  Killing of RJ Nichole Ledesma", but the page couldn't be fetched and the
  headline has no media term, so it was rejected. **Partly fixed**: GDELT
  results whose page can't be fetched are now kept borderline (for review)
  instead of rejected. Applies to new collections; this stored article
  stays as it was.
- Ricardo Zúñiga Rosas (Mexico): described only as "creador de contenido"
  (content creator). **Not fixed**: adding the term brought in many
  influencer stories. Stays borderline.
- Aimable Karasira (Rwanda): an Italian article calls him "dissidente".
  **Not fixed**: correct by our criteria; CPJ counts his YouTube
  commentary channel as journalism.

Also added: "comunicador" (Spanish, Portuguese) and "radialista"
(Portuguese) as media terms, which brought in 3 more articles on Julián
Hincapié; masking of author bios ("Comunicador social y periodista
egresado de…"), "rádio comunicador" (a device), and related-article links
("Lee también:", "Le podría interesar:", "Leia também:", "Read more:").

**The 20 never collected** are mostly outside our sources' reach rather than
filtered out:
- 7 in Lebanon and Gaza (March–May), mostly listed by CPJ only and reported
  mainly in Arabic, which the validator doesn't support.
- Others in the Philippines (2), Yemen (2), Somalia (2), Mexico (2), Iran,
  Guatemala, Haiti, Ecuador, Ukraine.

**Coverage per event (articles in our curated data, after Arabic support
was added):** Amal Khalil 52; the 28 March strike in Lebanon (Ali Shoaib,
Fatima and Mohamad Ftouni) 36; Cristian Herrera 20; Luis Ángel López 19;
Mohammed Washah 19; Mateo Pérez Rueda 15. Joe Nam, Nestor Micator, Tomás
Beltrán and Camilo Rodríguez have 1 article each.

**Arabic support (added 2026-12-09)** brought 29 Arabic articles into these
killing events, but no new victims: none of the missed Lebanese and
Palestinian names appear in the stored Arabic articles. Those killings are
from March–May, before the Arabic sites in our Common Crawl list were being
collected (August onward), so that gap is about collection, not language.

**17 killings in our data are on none of the three lists**
(`our_events_not_listed.csv`). They include Ahmed Washah (Al Jazeera
cameraman, Gaza, 20 June), Susy Aponte (journalist and regional candidate,
Peru), Hamurabi Huesca (Oaxaca, investigated as a criminal dispute), Julián
Hincapié (community communicator, Colombia), Semyon Skrepetsky (cartoonist,
Poland), Grigory Nekhoroshev (found dead in Riga), and several unnamed cases
(South Africa, Pakistan, DR Congo, Argentina, Gaza). Likely reasons, case by
case: the link to journalistic work isn't established, the person isn't
counted as a journalist by these lists, or the case is still being verified.
These are leads for checking, not errors in either dataset.

## Caveats

- The external lists are themselves updated over time; RSF and UNESCO
  differ from CPJ on several Lebanese and Palestinian cases.
- Our name search covers the stored headline and evidence snippet of each
  article, not full article text (full text isn't stored).
- "Not collected" means no stored article mentions the name. An article
  reporting the killing without naming the victim would not be found this
  way.
