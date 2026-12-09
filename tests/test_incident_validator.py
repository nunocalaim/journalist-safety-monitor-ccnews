import json
from pathlib import Path

import pytest

from incident_validator import validate_incident


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "articles.json"


@pytest.mark.parametrize("article", json.loads(FIXTURE_PATH.read_text()))
def test_validate_incident_fixture(article):
    result = validate_incident(article)

    assert result.status == article["expected"]


@pytest.mark.parametrize(
    ("article", "expected_status", "expected_type"),
    [
        (
            {
                "title": "Mexican journalist shot dead outside his home",
                "description": "",
            },
            "validated",
            "KILLING",
        ),
        (
            {
                "title": "Police detain reporter covering demonstration",
                "description": "",
            },
            "validated",
            "DETENTION",
        ),
        (
            {
                "title": "Sudanese journalists murdered after militia raid",
                "description": "",
            },
            "validated",
            "KILLING",
        ),
        (
            {
                "title": "Authorities arrest reporters covering the protest",
                "description": "",
            },
            "validated",
            "DETENTION",
        ),
        (
            {
                "title": "Newspaper office raided by security forces",
                "description": "",
            },
            "validated",
            "CENSORSHIP",
        ),
        (
            {
                "title": "Press conference held after deadly mine collapse",
                "description": "",
            },
            "rejected",
            None,
        ),
        (
            {
                "title": "Journalist writes about attacks on schools",
                "description": "",
            },
            "candidate",
            None,
        ),
        # Spanish now has its own term list (2026-08-25 language support --
        # see PLAN.md and language_terms.py), so this validates instead of
        # being capped at "candidate" the way any other non-English text
        # still is below.
        (
            {
                "title": "Periodista asesinado en Mexico",
                "description": "",
                "language": "Spanish",
            },
            "validated",
            "KILLING",
        ),
        (
            {
                "title": "AP first journalist killed in action was at the Battle of Little Bighorn 150 years ago",
                "description": "",
            },
            "candidate",
            None,
        ),
        (
            {
                "title": "Six Years Later, DNA Finally Identifies Body of Missing #EndSARS Reporter",
                "description": "",
            },
            "candidate",
            None,
        ),
        # Real false positives found running against CC-NEWS/RSS full article
        # text (2026-08-24): "X told reporters that Y was killed/attacked" is
        # common in full-length body text and was missed by the
        # subject-first-only SOURCE_ATTRIBUTION_PATTERNS regex, which only
        # caught "reporter told/said X", not "X told reporters".
        (
            {
                "title": "Landslide at waste mound in Guinea capital kills 30, government says",
                "description": (
                    "One woman, Cire Diallo, told reporters at the scene "
                    "that her five children were killed."
                ),
            },
            "rejected",
            None,
        ),
        (
            {
                "title": "Trump lashes out after US-Canada talks devolve into trade war",
                "description": (
                    "\"You're at war when you're attacked, and we got "
                    "attacked,\" the Canadian prime minister told reporters "
                    "in Ottawa."
                ),
            },
            "rejected",
            None,
        ),
        # Headline-style anniversary phrasing ("Year after X", "it's been a
        # year since X") -- the original RETROSPECTIVE_PATTERNS only caught
        # numeric forms like "6 years later".
        (
            {
                "title": (
                    "Year after Israeli strikes killed journalists at "
                    "hospital, no one has been held accountable"
                ),
                "description": (
                    "It's been a year since Israeli soldiers killed 22 "
                    "Palestinians, including journalists and rescue "
                    "workers, in a double strike on a hospital in Gaza."
                ),
            },
            "candidate",
            None,
        ),
        # Negation directly attached to a harm-action term flips its
        # meaning; the validator originally had no negation handling.
        (
            {
                "title": "",
                "description": (
                    "Traditionally the KGB harassed and intimidated "
                    "foreign reporters, but did not harm them."
                ),
            },
            "candidate",
            None,
        ),
        # Negation elsewhere in the sentence, about something unrelated to
        # the harm action, must NOT suppress a real positive match -- a
        # first attempt at the negation fix (window-based, not
        # action-attached) regressed exactly this case.
        (
            {
                "title": "Journalist shot dead, police have not named a suspect",
                "description": "",
            },
            "validated",
            "KILLING",
        ),
        # Real false positives found reviewing live CRITICAL alerts
        # (2026-08-26): MEDIA_SUBJECT_TERMS includes organizational nouns
        # (newspaper, broadcaster) that can legitimately be victims ("the
        # newspaper's office was raided") but far more often cite one --
        # "China's state broadcaster said at least three people were
        # killed" is a flood story, not a journalist-safety incident. Fixed
        # by extending SOURCE_ATTRIBUTION_PATTERNS to organizational roles,
        # not just person roles.
        (
            {
                "title": "",
                "description": "In Tibet, China's state broadcaster said at least three people were killed and 265 were missing.",
            },
            "rejected",
            None,
        ),
        (
            {
                "title": "",
                "description": "The newspaper \"Israel Hayom\" reported that two people were injured after a Hezbollah drone struck Misgav Am in the Galilee.",
            },
            "rejected",
            None,
        ),
        # Relational/possessive false positive: the media-subject term names
        # someone RELATED to the actual subject of the harm, not the harmed
        # person -- "the mother of NBC journalist Savannah Guthrie
        # disappeared" means Guthrie's mother disappeared, not Guthrie.
        (
            {
                "title": "",
                "description": "The 84-year-old mother of NBC journalist Savannah Guthrie disappeared from her Tucson, Arizona, home on January 31, 2026.",
            },
            "candidate",
            None,
        ),
        # Source-attribution pattern was too strict (required the reporting
        # verb to immediately follow the role noun) and missed real
        # modifier-phrase cases like this one, where the journalist is the
        # source describing OTHERS' arrests, not a detention victim
        # themselves.
        (
            {
                "title": "",
                "description": "A journalist in Baghdad told Iran International that the arrests included current and former members of parliament.",
            },
            "rejected",
            None,
        ),
        # Loosening that same pattern to fix the case above had to stop at a
        # comma, or it wrongly attaches a reporting verb belonging to a
        # different, distant clause: here "says" belongs to "Israel army"
        # from earlier in the sentence, not to "journalist" -- this is a
        # real validated KILLING (Al Jazeera's Ahmed Wishah) that a
        # comma-blind version of the fix above would have wrongly rejected.
        (
            {
                "title": "Israel army confirms killing of journalist in Gaza, says he was 'Hamas terrorist'",
                "description": "The Israeli military said Saturday it had carried out a strike that killed Al Jazeera journalist Ahmed Wishah in Gaza, saying he was a \"Hamas terrorist\".",
            },
            "validated",
            "KILLING",
        ),
    ],
)
def test_validate_incident_types(article, expected_status, expected_type):
    result = validate_incident(article)

    assert result.status == expected_status
    assert result.incident_type == expected_type


# 2026-08-25 language support (see PLAN.md, language_terms.py): each of
# Spanish, Portuguese, Italian, French, and Russian gets the same shape of
# regression coverage as English above -- a validated killing, a validated
# detention, a source-attribution rejection, a retrospective candidate, and
# a negated-action candidate -- to confirm the per-language term/negation
# dispatch actually produces validated/rejected outcomes, not just "doesn't
# crash". A final case confirms a language with no term list yet (Arabic)
# still gets capped at "candidate" the way every non-English language did
# before this support was added.
@pytest.mark.parametrize(
    ("language", "text", "expected_status", "expected_type"),
    [
        ("es", "Periodista fue asesinado a tiros en la capital", "validated", "KILLING"),
        # Noun / active-verb headline forms (2026-11-25), from real missed or
        # mistyped headlines.
        ("es", "La Asociación de Prensa de Huehuetenango denuncia el asesinato del periodista Evelio Lisandro López Sánchez ante el Ministerio Público", "validated", "KILLING"),
        ("es", "CPJ Américas exige investigación por el asesinato del periodista Luis López en Veracruz. Es la segunda agresión en menos de una semana.", "validated", "KILLING"),
        ("es", "Asesinan al reportero Luis Ángel López en Poza Rica", "validated", "KILLING"),
        ("es", "Matan a periodista Luis Ángel López en Poza Rica, Veracruz", "validated", "KILLING"),
        ("es", "Israel mata al periodista Mohamed Wishah de Al Jazeera al bombardear su coche", "validated", "KILLING"),
        ("es", "El juicio por el asesinato de la periodista comenzará en marzo.", "candidate", None),
        # Media term in a byline / masthead / source phrase, not the victim
        # (2026-11-25, from real false KILLINGs).
        ("es", "Olimpia doblega a Lobos en su debut Redacción La Prensa Sucesos Matan a hombre en Choloma", "rejected", None),
        ("es", "Mató exreo a árbitro tras molestarse por sus decisiones. El periodista Carlos Jiménez informó sobre el asesinato de un árbitro.", "rejected", None),
        ("es", "Fuentes consultadas por este periódico apuntan a un posible asesinato por encargo.", "rejected", None),
        ("es", "Buxadé denuncia el saqueo: \"la corrupción mata\" en declaraciones ante los periodistas en Miranda de Ebro.", "rejected", None),
        ("es", "El encuentro se llevará a cabo en el Club de Periodistas de México, en Filomeno Mata 8.", "rejected", None),
        ("es", "Revelan que suegra asesinó a exreina de belleza por un presunto robo – Periódico Zócalo", "rejected", None),
        # ...but the masking must not swallow a real victim.
        ("es", "Asesinan al periodista Luis Ángel López en Veracruz – Periódico Zócalo", "validated", "KILLING"),
        ("es", "El periodista Juan Pérez informó sobre corrupción y fue asesinado días después.", "validated", "KILLING"),
        ("es", "Un reportero fue detenido por la policía durante la protesta", "validated", "DETENTION"),
        ("es", "Una testigo dijo a los reporteros que su hijo fue asesinado en el ataque.", "rejected", None),
        ("es", "A un año del asesinato de la periodista, sigue sin justicia.", "candidate", None),
        ("es", "El periodista no fue asesinado durante la redada, según la policía.", "candidate", None),
        # Real false positive (2026-08-26): a flood story citing a
        # newspaper as its source ("según el periódico") was validating as
        # a DISAPPEARANCE incident -- "periódico" is in media_subject_terms
        # (can legitimately be a victim) but wasn't in the "según"
        # source-attribution pattern, so citing one as a source didn't
        # exclude the match the way citing a periodista/reportero already did.
        ("es", "Según el periódico Kathmandu Post, más de 934 personas siguen desaparecidas tras las inundaciones.", "rejected", None),
        # Real false positives (2026-09-07, GDELT): "según"/"de acuerdo con"
        # tolerating filler words before the role noun, the same
        # too-strict-adjacency shape already fixed for English's
        # "journalist ... told" pattern.
        ("es", "Según explicó el periodista, la víctima fue secuestrada por hombres armados.", "rejected", None),
        ("es", "De acuerdo con reportes del periodista Carlos Jiménez, el alcalde fue detenido esta mañana.", "rejected", None),
        # Real false positive (2026-09-07, GDELT): a jury verdict about a
        # years-old killing (Daphne Caruana Galizia, killed 2017) picked up
        # as a fresh CRITICAL killing.
        ("es", "Un jurado absolvió al empresario acusado de ordenar el asesinato de la periodista en 2017.", "candidate", None),
        # Real false positives (2026-09-22, GDELT): reversed-order reporting-
        # verb attribution ("afirmó la periodista", verb before the role
        # noun) -- the forward-order pattern above only covered "periodista
        # afirmó", not this shape.
        ("es", "\"Yo tiendo a creer a la mujer\", afirmó la periodista, quien añadió que conoció a personas que negaron haber agredido a sus parejas.", "rejected", None),
        ("es", "El periodista señaló que la actriz presuntamente había agredido físicamente a la hija de un actor.", "rejected", None),
        # Real false positive (2026-09-22, GDELT): a generic/historical
        # reference to journalists as a class ("the families of murdered
        # journalists"), not the actual subject of the story (a lawyer's
        # death).
        ("es", "La abogada dio apoyo a periodistas agredidos y a las familias de los periodistas asesinados.", "candidate", None),
        # Real false positive (2026-09-22, GDELT): idiomatic "sentirse
        # atacado" (feel rhetorically attacked), not physical violence.
        ("es", "El periodista sabe contestar cuando se siente atacado en una entrevista.", "candidate", None),

        ("pt", "Jornalista foi assassinado a tiros na capital.", "validated", "KILLING"),
        ("pt", "Um repórter foi detido pela polícia durante o protesto.", "validated", "DETENTION"),
        ("pt", "Uma testemunha disse aos jornalistas que seu filho foi assassinado no ataque.", "rejected", None),
        ("pt", "Um ano depois do assassinato da jornalista, a justiça segue ausente.", "candidate", None),
        ("pt", "O jornalista não foi assassinado durante a operação, segundo a polícia.", "candidate", None),
        # Real false positive (2026-09-22, GDELT): "redação" is ambiguous
        # between "newsroom" (a real media_subject_terms sense) and "essay/
        # writing style" -- a grammar op-ed about banned punctuation matched
        # "manuais de redação" (style guides) as a fresh CENSORSHIP incident.
        ("pt", "Aquela pontuação é proibida pelos manuais de redação, mas indispensável neste caso.", "candidate", None),

        ("it", "Il giornalista è stato ucciso a colpi di arma da fuoco nella capitale.", "validated", "KILLING"),
        ("it", "Un cronista è stato arrestato dalla polizia durante la protesta.", "validated", "DETENTION"),
        ("it", "Un testimone ha detto ai giornalisti che suo figlio è stato ucciso nell'attacco.", "rejected", None),
        ("it", "Ad un anno dall'omicidio della giornalista, la giustizia resta assente.", "candidate", None),
        ("it", "Il giornalista non è stato ucciso durante l'operazione, secondo la polizia.", "candidate", None),
        # Real false positive (2026-09-22, GDELT): idiomatic "col fiato
        # sospeso" ("with bated breath") uses "sospeso" ("suspended") as a
        # fixed anticipation idiom, nothing to do with a suspended license.
        ("it", "Tutti i giornalisti stavano ascoltando col fiato sospeso la promessa del governo.", "candidate", None),
        # Real false positive (2026-09-07, GDELT): a jury acquittal over a
        # years-old killing (Daphne Caruana Galizia, killed 2017), matched
        # as same-sentence co-occurrence since real GDELT text for this
        # cluster came back as long run-on sentences with the legal term
        # and "uccisa" far apart -- see language_terms.py's comment on this
        # pattern for why it doesn't use a token-window like the others.
        ("it", "Una giuria ha assolto l'imprenditore maltese dalle accuse relative all'attentato del 2017 in cui fu uccisa la giornalista investigativa.", "candidate", None),

        ("fr", "Le journaliste a été tué par balles dans la capitale.", "validated", "KILLING"),
        ("fr", "Un correspondant a été arrêté par la police pendant la manifestation.", "validated", "DETENTION"),
        ("fr", "Un témoin a dit aux journalistes que son fils a été tué dans l'attaque.", "rejected", None),
        ("fr", "Un an après l'assassinat du journaliste, la justice reste absente.", "candidate", None),
        ("fr", "Le journaliste n'a pas été tué pendant l'opération, selon la police.", "candidate", None),
        # Real false positive (2026-09-07, GDELT): a trial verdict about a
        # years-old killing, same Daphne Caruana Galizia cluster.
        ("fr", "Le tycoon maltais a été acquitté du meurtre de la journaliste survenu en 2017.", "candidate", None),

        ("ru", "Журналист был застрелен в столице.", "validated", "KILLING"),
        ("ru", "Репортёр был задержан полицией во время протеста.", "validated", "DETENTION"),
        ("ru", "Свидетель сказал журналистам, что его сын был убит в ходе нападения.", "rejected", None),
        ("ru", "Годовщина смерти журналиста напоминает о безнаказанности.", "candidate", None),
        ("ru", "Журналист не был убит во время операции, по данным полиции.", "candidate", None),

        # Turkish (added 2026-08-25, after es/pt/it/fr/ru): negates by
        # fusing a suffix into the verb itself (öldürüldü "was killed" ->
        # öldürülmedi "was not killed"), handled via negated_action_terms
        # instead of the negation_prefixes every other language uses -- see
        # language_terms.py.
        ("tr", "Gazeteci başkentte vurularak öldürüldü.", "validated", "KILLING"),
        ("tr", "Bir muhabir protesto sırasında polis tarafından gözaltına alındı.", "validated", "DETENTION"),
        ("tr", "Bir tanık gazetecilere konuştu: Oğlu saldırıda öldürüldü.", "rejected", None),
        ("tr", "Gazetecinin öldürülmesinin yıl dönümü, cezasızlığı hatırlatıyor.", "candidate", None),
        ("tr", "Gazeteci operasyon sırasında polise göre öldürülmedi.", "candidate", None),

        # Outlet / journalist named as the story's SOURCE, not its victim
        # (2026-11-25, from real false incidents) -- and real incidents in
        # the same shapes that must still validate.
        ("ru", "Синоптик спрогнозировал потепление в Москве. Ранее задержаны двое подозреваемых, как писала газета Взгляд, в воскресенье.", "rejected", None),
        ("ru", "Врач королевской семьи найдена мертвой в своем доме у поместья Сандрингем, сообщила газета Sun.", "rejected", None),
        ("ru", "Основателя канала задержали в Черногории по запросу США, пишет издание Vijesti.", "rejected", None),
        ("ru", "Журналист задержан в Москве по обвинению в госизмене.", "validated", "DETENTION"),
        ("ru", "Газета закрыта после блокировки сайта властями.", "validated", "CENSORSHIP"),
        ("en", "Several dead after tourist coach crashes, the driver told the Dutch newspaper De Telegraaf.", "rejected", None),
        ("en", "Students were arrested, Nunez told radio broadcaster RTL early Wednesday.", "rejected", None),
        ("en", "Trump said in his conversation with reporters that the suspects were arrested.", "rejected", None),
        ("en", "Secret Service agent shot at White House Correspondents' Dinner", "rejected", None),
        ("en", "Journalist arrested by ICE released after 15 days in detention", "validated", "DETENTION"),
        ("fr", "Une fusillade aux Pays-Bas fait un mort, selon le journal local De Gelderlander.", "rejected", None),
        ("fr", "La journaliste libanaise Amal Khalil a été tuée par une frappe israélienne.", "validated", "KILLING"),
        ("it", "Brucia un'azienda a Monaco, il giornale riporta che due persone sono state arrestate.", "rejected", None),
        ("it", "Giornalista del Washington Post aggredita da coloni israeliani", "validated", "ATTACK"),
        ("pt", "Dois suspeitos foram presos, informou o jornal The Guardian.", "rejected", None),
        ("pt", "Repórter é agredido ao vivo durante cobertura de acidente", "validated", "ATTACK"),

        # Arabic supported since 2026-12-09 (vowel marks are folded away).
        ("arabic", "قُتل الصحفي على يد مسلحين في المدينة، وفقا لما أفاد به شهود محليون.", "validated", "KILLING"),
        # A language without a term list is still rejected (2026-08-26:
        # unsupported languages reject instead of being capped at
        # "candidate", see PLAN.md).
        ("de", "Ein Journalist wurde in der Stadt von Bewaffneten getötet.", "rejected", None),
    ],
)
def test_validate_incident_multilanguage(language, text, expected_status, expected_type):
    result = validate_incident({"title": text, "description": "", "language": language})

    assert result.status == expected_status
    assert result.incident_type == expected_type


def test_build_negated_action_re_with_no_negation_config_never_matches():
    # A language with neither negation_prefixes nor negated_action_terms
    # set (Turkish, added for this mechanism, has the latter but not the
    # former) must not silently treat every sentence as negated:
    # "|".join([]) is "", and re.compile("") matches at position 0 of any
    # string, which would block every positive match for that language.
    from incident_validator import _build_negated_action_re
    from language_terms import LanguageTerms

    empty_terms = LanguageTerms(
        media_subject_terms=[],
        action_terms_by_type={},
        source_attribution_patterns=[],
        retrospective_patterns=[],
    )

    pattern = _build_negated_action_re(empty_terms)

    assert pattern.search("any text at all, including an empty string") is None
    assert pattern.search("") is None


# Past-year dating and the 2026-12-08 masking additions. These need a
# published_date, so they live outside the title-only multilanguage table.
@pytest.mark.parametrize(
    ("language", "text", "published_date", "expected_status", "expected_type"),
    [
        # An old case recalled in passing -> not a new incident.
        ("en", "Lebanon arrests Syrian ex-general. He had been in the chain of command when American journalist Austin Tice was abducted in Syria in 2012.", "2026-12-04", "candidate", None),
        ("en", "Saudi agents brutally murdered the Washington Post opinion columnist Jamal Khashoggi in 2018.", "2026-12-04", "candidate", None),
        ("es", "Familiares de Hugo Bustíos, periodista asesinado en 1988, piden justicia.", "2026-12-04", "candidate", None),
        # ...but a range start next to a current killing is not a date of harm.
        ("en", "Mexican journalist shot dead on Monday, the fifth journalist killed in the state since 2022.", "2026-12-04", "validated", "KILLING"),
        ("es", "Asesinan a periodista en Veracruz, el tercero desde 2024.", "2026-12-04", "validated", "KILLING"),
        ("tr", "Gazeteci dün öldürüldü; 2022'den beri öldürülen beşinci gazeteci.", "2026-12-04", "validated", "KILLING"),
        ("en", "Journalist killed in Gaza strike, the 2026 death toll rises.", "2026-12-04", "validated", "KILLING"),
        ("tr", "Gazeteci 2011 yılında öldürüldü, dava sürüyor.", "2026-10-05", "candidate", None),
        ("ru", "Журналист был убит в 2020 году в Москве.", "2026-10-19", "candidate", None),
        # A nearby year that isn't the date of the harm must not count (real
        # current incidents a first, looser version of this rule hid).
        ("en", "Journalist sentenced for insulting the president over 2016 statement", "2026-04-14", "validated", "DETENTION"),
        ("tr", "Gazeteci Selahattin Günday gözaltına alındı. Gazeteci Selahattin Günday, eski MİT görevlisi Kaşif Kozinoğlu'nun 2011 yılında ölümüne ilişkin", "2026-09-10", "validated", "DETENTION"),
        ("pt", "Deputado detido após atingir jornalista com um tiro defendeu liberação de armas em 2017", "2026-10-22", "validated", "DETENTION"),
        ("en", "He was arrested alongside German journalist Maria Michelmann, born in 1989, who has worked as a correspondent", "2026-09-13", "validated", "DETENTION"),
        ("en", "Gaza journalists say they had been detained since October 7, 2023, and tortured.", "2026-08-31", "validated", "DETENTION"),
        # Compared with the ARTICLE's year, not today's: a backfilled 2025
        # article about a 2025 killing is still current for that article.
        ("en", "Journalist killed in 2025 attack, court hears.", "2025-11-03", "validated", "KILLING"),
        # Outlet names / venues / obituaries.
        ("es", "Servicio Secreto activa protocolo; hubo un intento de asesinato durante la cena de corresponsales de la Casa Blanca del pasado 25 de abril.", "2026-11-27", "rejected", None),
        ("es", "Muere hombre en río Guayape. Redacción El Heraldo Videos Sucesos ¿Por qué lo mataron?", "2026-12-07", "rejected", None),
        ("it", "Il memorial dedicato al giornalista e scrittore, scomparso lo scorso 19 novembre a 91 anni.", "2026-11-28", "candidate", None),
        ("it", "Un giallo firmato nel 1992 dal grande giornalista recentemente scomparso.", "2026-11-26", "candidate", None),
        ("it", "Giornalista scomparso in Messico, la famiglia chiede ricerche.", "2026-11-26", "validated", "DISAPPEARANCE"),
        ("it", "Bossetti in un'intervista a 'Il Giornale': condannato all'ergastolo, dice di essere innocente.", "2026-11-30", "rejected", None),
        ("fr", "La rédaction de « Libération » récapitule les principales actualités : Kyiv massivement attaqué.", "2026-12-02", "rejected", None),
        ("fr", "La rédaction de Charlie Hebdo attaquée par deux hommes armés.", "2026-12-02", "validated", "ATTACK"),
        ("en", "The arrest followed reports by The Sun, a British tabloid newspaper, that his son had been detained.", "2026-11-29", "rejected", None),
        ("en", "Fox News correspondent Natalie Chuck was preparing for a live shot at the terminal.", "2026-11-29", "candidate", None),
        ("en", "Fox News correspondent shot while covering protest.", "2026-11-29", "validated", "ATTACK"),
    ],
)
def test_validate_incident_dated(language, text, published_date, expected_status, expected_type):
    result = validate_incident({"title": text, "language": language, "published_date": published_date})

    assert result.status == expected_status
    assert result.incident_type == expected_type


def test_past_year_before_the_harm_term_needs_the_fronted_comma_form():
    # Real stored text: headline + snippet with the headline repeated.
    text = ("Deputado detido após atingir jornalista com um tiro defendeu liberação de armas em 2017 "
            "Deputado detido após atingir jornalista com um tiro")
    assert validate_incident({"title": text, "language": "pt", "published_date": "2026-10-22"}).status == "validated"
    fronted = "In 2012, American journalist Austin Tice was abducted near Damascus."
    assert validate_incident({"title": fronted, "language": "en", "published_date": "2026-12-01"}).status == "candidate"


# 2026-12-09 fixes from the CPJ/RSF/UNESCO comparison.
@pytest.mark.parametrize(
    ("article", "expected_status", "expected_type"),
    [
        # Headline reports a current killing; a background "a month ago" no
        # longer marks the whole article as historical.
        ({"title": "Saudi TV reporter killed in Yemen car bomb blast; government vows to track down perpetrators",
          "description": "According to Al Arabiya, local security authorities had warned Aydah about a month ago that his life was under threat.",
          "language": "en", "published_date": "2026-06-25"}, "validated", "KILLING"),
        # ...but an anniversary headline still blocks it.
        ({"title": "Five years after journalist was killed, family still seeks justice",
          "description": "The reporter was shot dead outside his home.", "language": "en", "published_date": "2026-06-25"},
         "candidate", None),
        # ...and the override doesn't apply to detention "states".
        ({"title": "Imprisoned journalist freed after years behind bars",
          "description": "She was released from prison, five years after her arrest.", "language": "en"},
         "candidate", None),
        # New Spanish media terms.
        # "creador de contenido" deliberately not a media term (influencer
        # stories); this real case stays borderline.
        ({"title": "SIP exige a México esclarecer asesinato de Ricardo Zúñiga Rosas; el creador de contenido denunció amenazas en su contra",
          "language": "es", "published_date": "2026-09-01"}, "rejected", None),
        # Bylines, devices and related-article links don't count.
        ({"title": "Un soldado profesional fue asesinado en La Vega, sur del Cauca",
          "description": "Richar Vidal Comunicador social y periodista egresado de la Universidad del Cauca.",
          "language": "es", "published_date": "2026-09-01"}, "rejected", None),
        ({"title": "Decisión de ampliar el plazo de la ZUT en Putumayo seguiría sin respetar fallo de juez",
          "description": "Le recomendamos: Hallan el cuerpo de Julián Hincapié, comunicador comunitario desaparecido en Antioquia",
          "language": "es", "published_date": "2026-10-04"}, "rejected", None),
        ({"title": "Alcalde de Yondó denunció amenazas de muerte tras homicidio de líder del municipio",
          "description": "Laura Sampedro Comunicadora social y periodista con enfoque en territorio, género y derechos humanos.",
          "language": "es", "published_date": "2026-09-01"}, "rejected", None),
        ({"title": "Petro responde al registrador reiterando acusaciones que lo llevaron a una tutela",
          "description": "(Le podría interesar: Hallan el cuerpo de Julián Hincapié, comunicador comunitario desaparecido en Antioquia) El segundo señalamiento se refiere a una tutela.",
          "language": "es", "published_date": "2026-10-04"}, "rejected", None),
        ({"title": "Em ações distintas, PM recupera celulares roubados",
          "description": "Um homem foi preso com drogas, rádios comunicadores e dinheiro durante uma ocorrência.",
          "language": "pt", "published_date": "2026-10-04"}, "rejected", None),
        ({"title": "Defensoría del Pueblo pidió esclarecer el asesinato del comunicador Julián Hincapié en Antioquia",
          "language": "es", "published_date": "2026-10-04"}, "validated", "KILLING"),
        ({"title": "Radialista é assassinado a tiros no interior da Bahia", "language": "pt", "published_date": "2026-10-04"},
         "validated", "KILLING"),
        # Headline-only GDELT result: borderline, not rejected.
        ({"title": "Statement on the Killing of RJ Nichole Ledesma", "language": "en", "text_is_title_only": True},
         "candidate", None),
        ({"title": "Statement on the Killing of RJ Nichole Ledesma", "language": "en"}, "rejected", None),
    ],
)
def test_comparison_fixes(article, expected_status, expected_type):
    result = validate_incident(article)
    assert (result.status, result.incident_type) == (expected_status, expected_type)


@pytest.mark.parametrize(
    ("text", "expected_status", "expected_type"),
    [
        # Attached prefixes and suffixes: "الصحفية", "والمصور", "للصحفيين".
        ("استشهاد الصحفية أمل خليل في غارة إسرائيلية على جنوب لبنان", "validated", "KILLING"),
        ("اعتقلت قوات الاحتلال الصحفي محمد في الخليل", "validated", "DETENTION"),
        ("إصابة مراسل قناة الميادين ومصورها في قصف على النبطية", "validated", "ATTACK"),
        ("اختطاف صحفية أمريكية في بغداد على يد مسلحين", "validated", "ATTACK"),
        ("السلطات تغلق صحيفة مستقلة وتحجب موقعها", "validated", "CENSORSHIP"),
        # Negation; "لا يزال" (still) is not a negation.
        ("لم يقتل الصحفي في القصف بحسب مصادر طبية", "candidate", None),
        ("لا يزال الصحفي معتقلا منذ ثلاثة أشهر", "validated", "DETENTION"),
        # The outlet / journalist as the source, not the victim.
        ("قال مراسل الجزيرة إن الغارة أدت إلى مقتل ثلاثة مدنيين", "rejected", None),
        ("ذكرت صحيفة الشرق الأوسط أن قوات الأمن اعتقلت عشرة أشخاص", "rejected", None),
        # Families of journalists; a canal is not a TV channel.
        ("التقى الوزير عائلات الصحفيين المعتقلين في السجون", "candidate", None),
        ("إغلاق قناة السويس أمام السفن بسبب العاصفة", "rejected", None),
        # Past year in Arabic-Indic digits.
        ("الصحفي الذي اغتيل في عام ٢٠١٢ في بيروت", "candidate", None),
    ],
)
def test_arabic(text, expected_status, expected_type):
    result = validate_incident({"title": text, "language": "ar", "published_date": "2026-11-01"})
    assert (result.status, result.incident_type) == (expected_status, expected_type)
