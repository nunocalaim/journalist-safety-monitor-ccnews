#!/usr/bin/env python3
"""
Per-language term lists for incident_validator.py.

English's term lists live in incident_validator.py itself (unchanged, so its
regression tests stay byte-for-byte identical); this module adds a
registry of LanguageTerms for the languages picked up by the 2026-08-25
source expansion (see PLAN.md) that aren't English: Spanish, Portuguese,
Russian, Italian, French. All are whitespace-delimited scripts where the
existing \\b-based term matching works mechanically as-is.

Arabic was added 2026-12-09. Its definite article and several
prepositions attach directly to the noun ("الصحفي" = "the journalist" as one
token), so a plain whole-word match misses it; LanguageTerms.attached_prefixes
/ attached_suffixes handle that, and incident_validator.py folds Arabic
spelling variants first. Farsi has the same issue and isn't supported yet.

Translations here are rule-based vocabulary lists, not run through a
translation API or reviewed by a native speaker of each language -- treat
them as a first pass tuned for common journalism-safety reporting register,
worth revisiting if a language's false-positive/negative rate looks off in
practice.

negation_prefixes: unlike English's negation (auxiliary verb + n't/not,
e.g. "did not"), these languages put a negation particle directly before
the verb (Spanish/Portuguese/Italian: no/não/non; French: pas/jamais/plus,
appearing after the auxiliary in compound tenses like "n'a pas tué";
Russian: не). Each prefix is matched the same way English's is: only when
it sits within a couple of words directly before a recognized action term,
not just anywhere nearby in the sentence (see incident_validator.py's
NEGATED_ACTION_RE comment for why that distinction matters).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class LanguageTerms:
    media_subject_terms: List[str]
    action_terms_by_type: Dict[str, List[str]]
    source_attribution_patterns: List[str]
    retrospective_patterns: List[str]
    # negation_prefixes: a word/phrase that appears directly before the verb
    # (no/não/non, French "pas" after the auxiliary, Russian "не"). Doesn't
    # fit every language -- Turkish negates by inserting a suffix inside the
    # verb itself (öldürüldü "was killed" -> öldürülmedi "was not killed"),
    # so there's no preceding word to match. negated_action_terms covers
    # that case instead: literal fully-inflected negated verb forms, matched
    # directly rather than via a prefix+window template. A language can use
    # either mechanism, both, or neither.
    negation_prefixes: List[str] = field(default_factory=list)
    negated_action_terms: List[str] = field(default_factory=list)
    extra_negatable_actions: List[str] = field(default_factory=list)
    # Sentence-level patterns that block a positive-frame match regardless of
    # subject/action proximity, same role as source_attribution_patterns but
    # for other "looks like a match, isn't" shapes found in real data
    # (2026-08-26): a media-subject term naming someone *related to* the
    # actual victim rather than the victim itself ("the mother of journalist
    # X disappeared" -- X's mother disappeared, not X), and an action term
    # used in a non-harm sense ("missing his sister" -- longing, not
    # disappearance). English-only for now; extend as real cases surface in
    # other languages.
    exclusion_patterns: List[str] = field(default_factory=list)
    # Phrases where a media-subject term names someone who is NOT the
    # victim: bylines and mastheads ("Redacción La Prensa", "– Periódico
    # Zócalo"), author credits, a journalist acting as the source ("el
    # periodista X informó sobre el asesinato"), venue/organization names
    # ("Club de Periodistas"). Unlike exclusion_patterns, these don't block
    # the whole sentence -- a real headline often carries a masthead in the
    # same sentence ("Asesinan al periodista X – Periódico Zócalo") -- they
    # only blank out the matched span, so a subject term inside it can't
    # count as the victim; the rest of the sentence is still checked.
    non_victim_subject_patterns: List[str] = field(default_factory=list)
    # Prefixes and suffixes written attached to a word, for languages where
    # a plain whole-word match misses most occurrences. Arabic: "الصحفي"
    # (the journalist), "والصحفي" (and the journalist), "للصحفيين" (to the
    # journalists), "مراسلها" (its correspondent). Each term then matches
    # with any one of these prefixes and/or suffixes. Empty for languages
    # written with separate words.
    attached_prefixes: List[str] = field(default_factory=list)
    attached_suffixes: List[str] = field(default_factory=list)


SPANISH = LanguageTerms(
    media_subject_terms=[
        "periodista", "periodistas",
        "periodista estudiantil", "periodistas estudiantiles",
        "estudiante de periodismo", "estudiantes de periodismo",
        "reportero", "reportera", "reporteros", "reporteras",
        "corresponsal", "corresponsales",
        "corresponsal de guerra", "corresponsales de guerra",
        "fotoperiodista", "fotoperiodistas",
        "camarógrafo", "camarógrafa", "camarógrafos", "camarógrafas",
        "editor", "editora", "editores", "editoras",
        "columnista", "columnistas",
        "locutor", "locutora", "locutores", "locutoras",
        # Added 2026-12-09 from the CPJ/RSF/UNESCO comparison: Latin
        # American outlets routinely call local journalists "comunicador"
        # (Julián Hincapié, "comunicador comunitario"). "creador de
        # contenido" was tried too (Ricardo Zúñiga Rosas, on all three
        # lists, is described only that way) but mostly brought in
        # influencer stories, so it was left out.
        "comunicador", "comunicadora", "comunicadores", "comunicadoras",
        "trabajador de prensa", "trabajadora de prensa",
        "trabajadores de prensa", "trabajadoras de prensa",
        "trabajador de medios", "trabajadores de medios",
        "equipo de prensa", "equipo periodístico",
        "periódico",
        "redacción",
        "medio de comunicación", "medio de prensa",
        "estación de radio",
        "estación de televisión", "canal de televisión",
    ],
    action_terms_by_type={
        "KILLING": [
            "asesinado", "asesinada", "asesinados", "asesinadas",
            "muerto a tiros", "murió a tiros",
            "apuñalado hasta la muerte", "apuñalada hasta la muerte",
            "golpeado hasta la muerte", "golpeada hasta la muerte",
            "encontrado muerto", "encontrada muerta",
            "asesinado a tiros",
            # Headline forms, added 2026-11-25. The list above only had past
            # participles, so the noun and active-verb forms Spanish
            # headlines actually use ("denuncia el asesinato del periodista",
            # "Asesinan al periodista", "Matan a periodista") found no
            # killing term at all. Real misses: Evelio Lisandro López
            # Sánchez (Guatemala, Oct 2026) left as "candidate"; the CPJ
            # article on Luis Ángel López's murder (Veracruz, Jun 2026)
            # typed ATTACK from a later sentence. Trial/verdict coverage of
            # an old "asesinato" is still caught first by
            # retrospective_patterns.
            # Deliberately NOT added: "homicidio" and "mató". Re-validating
            # the ~168k stored Spanish articles with them, they validated 9
            # and 8 unrelated crime stories (a byline "Periodista" or an
            # "editor"/"reporteros" boilerplate word landing near the verb)
            # against 1 and 4 real journalist killings -- and the real ones
            # were already caught via "mata"/"matan"/"asesinato" in other
            # outlets' coverage.
            "asesinato", "asesinatos",
            "asesinan", "asesinaron", "asesinó",
            "matan", "mataron", "mata",
            "ultimado", "ultimada",
            "acribillado", "acribillada",
            "muerto a balazos", "muerta a balazos", "muerta a tiros",
        ],
        "DETENTION": [
            "detenido", "detenida", "detenidos", "detenidas",
            "arrestado", "arrestada", "arrestados", "arrestadas",
            "encarcelado", "encarcelada",
            "sentenciado", "sentenciada", "condenado", "condenada",
            "bajo custodia", "puesto en custodia", "puesta en custodia",
        ],
        "ATTACK": [
            "atacado", "atacada", "atacados", "atacadas",
            "agredido", "agredida",
            "golpeado", "golpeada",
            "baleado", "baleada",
            "apuñalado", "apuñalada",
            "herido", "herida",
            "secuestrado", "secuestrada",
            "torturado", "torturada",
        ],
        "THREAT": [
            "amenazado", "amenazada",
            "amenaza de muerte", "amenazas de muerte",
            "acosado", "acosada",
            "intimidado", "intimidada",
        ],
        "CENSORSHIP": [
            "censurado", "censurada",
            "prohibido", "prohibida",
            "bloqueado", "bloqueada",
            "clausurado", "clausurada", "cerrado", "cerrada",
            "suspendido", "suspendida",
            "allanado", "allanada",
        ],
        "DISAPPEARANCE": [
            "desaparecido", "desaparecida", "desaparecidos", "desaparecidas",
            "desaparecido forzosamente", "desaparecida forzosamente",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:periodista|reportero|reportera|corresponsal|editor|editora)\s+(?:informa|inform[oó]|dice|dijo|escribe|escribi[oó]|afirma|afirm[oó]|se[nñ]ala|se[nñ]al[oó])\b",
        # Reversed order, narrowly scoped -- "afirmó la periodista, quien
        # añadió que conoció a personas que negaron haber agredido a sus
        # parejas..." is a journalist quoted commenting on OTHER people's
        # situation, not her own. But a bare verb-then-role quote tag
        # ('"Me cayó uno en el brazo," dijo la reportera') is the standard
        # Spanish attribution for a VICTIM narrating her own experience --
        # tried a plain "(dijo|afirmó|...) (el|la) periodista" reversed
        # pattern first and it wrongly rejected two real attacks (a reporter
        # hit by a tear-gas canister) where that's exactly the shape. Scoped
        # down to require the "quien <verb> que" continuation clause that
        # signals the journalist is narrating someone ELSE's situation, not
        # just being quoted.
        r"\b(?:dice|dijo|afirma|afirm[oó]|se[nñ]ala|se[nñ]al[oó])\s+(?:el|la|los|las)?\s*(?:periodista|reportero|reportera|corresponsal|editor|editora)\b,?\s+quien\s+(?:a[nñ]adi[oó]|coment[oó]|explic[oó]|dijo|afirm[oó])\s+que\b",
        # "periódico" included alongside the person roles below: found
        # 2026-08-26 that "según el periódico Kathmandu Post" (a Nepal
        # floods story citing a newspaper as its source) was validating as
        # a real DISAPPEARANCE incident -- same organizational-source-as-
        # subject bug as incident_validator.py's English patterns, just not
        # yet ported to the other languages.
        # Filler tokens allowed between "según"/"de acuerdo con" and the
        # role noun -- found 2026-09-07 auditing GDELT-sourced incidents:
        # "Según explicó el periodista, ..." (a journalist explaining what
        # happened to someone ELSE) and "De acuerdo con reportes del
        # periodista Carlos Jiménez, ..." both slipped through the old
        # strict-adjacency versions of these patterns, the same
        # too-strict-adjacency shape already fixed for English's
        # "journalist ... told" pattern.
        r"\bseg[uú]n\s+(?:[^\s,]+\s+){0,2}(?:un|una|el|la)?\s*(?:periodista|reportero|reportera|corresponsal|peri[oó]dico)\b",
        r"\bde acuerdo con\s+(?:[^\s,]+\s+){0,3}(?:periodista|reportero|reportera|corresponsal|peri[oó]dico)\b",
        r"\bdijo\s+a\s+(?:los\s+|las\s+)?(?:periodistas|reporteros|reporteras|corresponsales|la prensa)\b",
        r"\bhabl[oó]\s+con\s+(?:periodistas|reporteros|la prensa)\b",
        r"\breportes?\s+de\s+(?:prensa|medios)\b",
        r"\brueda de prensa\b|\bconferencia de prensa\b",
        r"\bcomunicado de prensa\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|un|una)\s+(?:a[nñ]os?|meses?)\s+(?:despu[eé]s|m[aá]s tarde)\b",
        r"\baniversario\b",
        r"\brecordando\b|\ba un a[nñ]o (?:de|del)\b",
        r"\ben esta fecha\b|\bhace \d+ a[nñ]os?\b",
        # Legal proceedings about a past killing (verdict/trial/acquittal),
        # not a fresh incident -- found 2026-09-07: a single 2017 murder's
        # 2026 trial verdict (Daphne Caruana Galizia) was independently
        # picked up by GDELT across ~10 outlets/languages, all validating
        # as fresh CRITICAL killings. See incident_validator.py's English
        # version of this pattern for the fuller story.
        r"\b(?:jurado|juicio|absuelv[eo]|absoluci[oó]n|condena)\b(?:\s+\S+){0,10}\s+(?:asesinat[oa]|homicidio)\b",
        r"\b(?:asesinat[oa]|homicidio)\b(?:\s+\S+){0,10}\s+(?:jurado|juicio|absuelv[eo]|absoluci[oó]n)\b",
    ],
    negation_prefixes=[r"\bno", r"\bnunca", r"\bjam[aá]s"],
    extra_negatable_actions=["da[nñ]ado", "da[nñ]ada", "lastimado", "lastimada"],
    exclusion_patterns=[
        # Generic/historical reference to journalists as a class ("the
        # families of murdered journalists"), not the actual subject of the
        # story. Found 2026-09-22: a lawyer's death story mentioned she had
        # supported "periodistas agredidos y ... las familias de los
        # periodistas asesinados" (attacked journalists and the families of
        # murdered journalists) -- a plural, definite-article reference to
        # journalists broadly, not a specific fresh victim -- but matched as
        # a fresh KILLING on "periodista"+"asesinado".
        r"\bfamilias? de (?:los |las )?periodistas\b",
        # Idiomatic/figurative use of a harm-action term: "sentirse atacado"
        # (to feel [rhetorically] attacked in conversation/debate) is not
        # physical violence. Found 2026-09-22: a football-coach profile used
        # "periodista ... contestar cuando se siente atacado" as a
        # hypothetical example of temperament, misclassified as an ATTACK.
        r"\bsentirse atacad[oa]\b|\bse siente atacad[oa]\b",
    ],
    # Found 2026-11-25 reviewing the Spanish re-validation (see the KILLING
    # terms' comment): most false KILLINGs had the "journalist" match in
    # one of these shapes, not in the story itself.
    non_victim_subject_patterns=[
        # Bylines / mastheads / page boilerplate. laprensa.hn's related-links
        # block repeats "Redacción La Prensa <section>" next to other
        # stories' headlines, which validated football results and a court
        # case as killings.
        # El Heraldo (same Honduran publishing group, same layout) found
        # 2026-12-08 with "Redacción El Heraldo Videos Sucesos".
        r"\bredacci[oó]n\s+(?:la\s+prensa|el\s+heraldo)\b",
        r"\b(?:autor|autora|por)\s*:?\s+redacci[oó]n\b",
        r"[–|-]\s*peri[oó]dico\s+\w+",
        r"\bnota del?\s+(?:la\s+)?editor(?:a)?\b",
        r"\([^)]*\beditor(?:a|es|as)\b[^)]*\)",
        # Author credits / bios.
        r"\b(?:supervisad[oa]|revisad[oa]|elaborad[oa]|redactad[oa])\s+por\s+(?:nuestros\s+|los\s+)?periodistas\b",
        # Author bio: "Comunicador social y periodista egresado de la
        # Universidad del Cauca" (Colombian outlets, 2026-12-09).
        r"\bcomunicador(?:a)?\s+social(?:\s+y\s+periodista)?,?\s+(?:egresad[oa]|graduad[oa]|de\s+la\s+universidad|con\s+(?:enfoque|experiencia|maestr[ií]a)|especialista|mag[ií]ster|narrador)\b",
        # Related-article links repeat other stories' headlines inside an
        # article ("Le recomendamos: Hallan el cuerpo de Julián Hincapié,
        # comunicador..." on an unrelated story). Up to 120 characters after
        # the marker are ignored.
        r"\b(?:le\s+recomendamos|lea\s+tambi[eé]n|lee\s+tambi[eé]n|(?:tambi[eé]n\s+)?(?:le|te)\s+(?:puede|podr[ií]a)\s+interesar|vea\s+tambi[eé]n|puede\s+leer|lea)\s*:?[^.)]{0,120}",
        r"\bperiodistas?\s+(?:audiovisual(?:es)?\s+)?egresad[oa]s?\b",
        # The journalist is the source / author, not the victim: "el
        # periodista Carlos Jiménez informó sobre el asesinato de un
        # árbitro". Up to three tokens allowed for a name. Requires the
        # reported-on harm noun after the verb -- a bare "informó" would
        # also mask "el periodista X informó sobre corrupción y fue
        # asesinado", where the journalist IS the victim.
        r"\b(?:el|la|los|las)\s+periodistas?\s+(?:[^\s,]+\s+){0,3}(?:informó|informa|difundió|difunde|reveló|revela|contó|cuenta|narró|narra|relató|relata|documentó)\s+(?:sobre\s+|acerca\s+de\s+)?(?:el|la|los|las|un|una)\s+(?:asesinatos?|muertes?|crímenes|crimen|homicidios?|ataques?|caso)\b",
        r"\b(?:periodistas|reporteros|reporteras)\s+(?:le\s+|les\s+)?preguntaron\b",
        r"\bante\s+(?:los\s+|las\s+)?(?:periodistas|reporteros|medios)\b",
        r"\b(?:este|nuestro)\s+peri[oó]dico\b",
        r"\b(?:contó|publicó|escribió)\s+en\s+el\s+peri[oó]dico\b",
        r"\b(?:art[ií]culo|columna|libro|cr[oó]nica)\s+(?:del|de\s+la)\s+periodista\b",
        # Venue / organization names that contain a media term.
        r"\bclub\s+de\s+periodistas\b",
        # "la cena de corresponsales de la Casa Blanca" -- three Spanish
        # White House security stories typed KILLING (2026-12-08).
        r"\b(?:cena|asociaci[oó]n)\s+de\s+(?:los\s+)?corresponsales\b",
        r"\basociaci[oó]n\s+de\s+corresponsales\b",
    ],
)


PORTUGUESE = LanguageTerms(
    media_subject_terms=[
        "jornalista", "jornalistas",
        "estudante de jornalismo", "estudantes de jornalismo",
        "repórter", "repórteres",
        "correspondente", "correspondentes",
        "correspondente de guerra",
        "fotojornalista", "fotojornalistas",
        "cinegrafista", "cinegrafistas",
        "editor", "editora", "editores", "editoras",
        "colunista", "colunistas",
        "locutor", "locutora", "locutores", "locutoras",
        # Added 2026-12-09, same reasoning as the Spanish entries.
        "comunicador", "comunicadora", "comunicadores", "comunicadoras",
        "radialista", "radialistas",
        "trabalhador de imprensa", "trabalhadora de imprensa",
        "trabalhadores de imprensa", "trabalhadoras de imprensa",
        "equipe de reportagem",
        "jornal",
        "redação",
        "veículo de comunicação", "veículo de imprensa",
        "estação de rádio",
        "emissora de televisão", "canal de televisão",
    ],
    action_terms_by_type={
        "KILLING": [
            "assassinado", "assassinada", "assassinados", "assassinadas",
            "morto a tiros", "morta a tiros",
            "esfaqueado até a morte", "esfaqueada até a morte",
            "espancado até a morte", "espancada até a morte",
            "encontrado morto", "encontrada morta",
        ],
        "DETENTION": [
            "detido", "detida", "detidos", "detidas",
            "preso", "presa", "presos", "presas",
            "encarcerado", "encarcerada",
            "sentenciado", "sentenciada", "condenado", "condenada",
            "sob custódia",
        ],
        "ATTACK": [
            "atacado", "atacada",
            "agredido", "agredida",
            "espancado", "espancada",
            "baleado", "baleada",
            "esfaqueado", "esfaqueada",
            "ferido", "ferida",
            "sequestrado", "sequestrada",
            "torturado", "torturada",
        ],
        "THREAT": [
            "ameaçado", "ameaçada",
            "ameaça de morte", "ameaças de morte",
            "assediado", "assediada",
            "intimidado", "intimidada",
        ],
        "CENSORSHIP": [
            "censurado", "censurada",
            "proibido", "proibida",
            "bloqueado", "bloqueada",
            "fechado", "fechada",
            "suspenso", "suspensa",
            "invadido", "invadida",
        ],
        "DISAPPEARANCE": [
            "desaparecido", "desaparecida", "desaparecidos", "desaparecidas",
            "desaparecido à força", "desaparecida à força",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:jornalista|repórter|correspondente|editor|editora)\s+(?:informa|informou|diz|disse|escreve|escreveu|afirma|afirmou)\b",
        r"\bsegundo\s+(?:um|uma)?\s*(?:jornalista|repórter|correspondente)\b",
        r"\bdisse\s+a(?:os)?\s+(?:jornalistas|repórteres|à imprensa)\b",
        r"\bfalou\s+com\s+(?:jornalistas|repórteres|a imprensa)\b",
        r"\brelatos? da imprensa\b",
        r"\bcoletiva de imprensa\b|\bentrevista coletiva\b",
        r"\bnota (?:de|à) imprensa\b|\bcomunicado de imprensa\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|um|uma)\s+(?:anos?|meses?)\s+(?:depois|ap[oó]s|mais tarde)\b",
        r"\baniversário\b",
        r"\brelembrando\b|\bum ano depois\b",
        r"\bnesta data\b",
    ],
    negation_prefixes=[r"\bn[ãa]o", r"\bnunca", r"\bjamais"],
    extra_negatable_actions=["prejudicado", "prejudicada", "machucado", "machucada"],
    exclusion_patterns=[
        # Word-sense ambiguity: "redação" means both "newsroom" (a
        # legitimate media_subject_terms entry -- "a redação foi atacada",
        # the newsroom was attacked, is real) and "essay/wording/writing
        # style". Found 2026-09-22: a grammar/style op-ed about banned
        # punctuation ("pontuação proibida pelos manuais de redação" --
        # punctuation banned by style-writing manuals) matched "redação" +
        # "proibida" as a fresh CENSORSHIP incident. Scoped narrowly to the
        # "manual(is) de redação" (style guide) idiom rather than removing
        # "redação" from media_subject_terms entirely, since the newsroom
        # sense is real and worth keeping.
        r"\bmanuais? de reda[çc][aã]o\b",
    ],
    # Found 2026-11-25: "informou o jornal The Guardian", "como informou o
    # colunista Lauro Jardim" -- outlet/columnist as the source, not the
    # victim. Blanked before subject matching (see
    # LanguageTerms.non_victim_subject_patterns).
    non_victim_subject_patterns=[
        # "rádio comunicador" is a two-way radio, not a person (police
        # seizure reports, 2026-12-09).
        r"\br[aá]dios?\s+comunicador(?:es)?\b",
        # Related-article links ("Leia também: ...").
        r"\b(?:leia\s+tamb[eé]m|veja\s+tamb[eé]m|leia\s+mais|saiba\s+mais)\s*:?[^.]{0,120}",
        r"\b(?:informou|informa|disse|noticiou|noticia|publicou|revelou|apurou)\s+(?:o|a|os|as)\s+(?:\S+\s+){0,1}?(?:jornal|colunista|emissora|redação|jornalista|repórter)\b",
        r"\bsegundo\s+(?:o|a)\s+(?:\S+\s+){0,2}?(?:jornal|colunista|emissora|redação)\b",
        r"\b(?:disse|afirmou|declarou|contou)\s+(?:ao|à)\s+(?:\S+\s+){0,1}?(?:jornal|colunista|emissora)\b",
    ],
)


ITALIAN = LanguageTerms(
    media_subject_terms=[
        "giornalista", "giornalisti", "giornaliste",
        "studente di giornalismo", "studentessa di giornalismo",
        "cronista", "cronisti", "croniste",
        "corrispondente", "corrispondenti",
        "corrispondente di guerra",
        "fotoreporter",
        "operatore video", "operatrice video", "operatori video",
        "redattore", "redattrice", "redattori", "redattrici",
        "editorialista", "editorialisti",
        "conduttore", "conduttrice",
        "lavoratore dei media", "lavoratrice dei media", "lavoratori dei media",
        "troupe giornalistica",
        "giornale",
        "redazione",
        "testata giornalistica", "testata",
        "stazione radiofonica",
        "emittente televisiva", "canale televisivo",
    ],
    action_terms_by_type={
        "KILLING": [
            "assassinato", "assassinata", "assassinati", "assassinate",
            "ucciso", "uccisa", "uccisi", "uccise",
            "ucciso a colpi di arma da fuoco", "uccisa a colpi di arma da fuoco",
            "accoltellato a morte", "accoltellata a morte",
            "picchiato a morte", "picchiata a morte",
            "trovato morto", "trovata morta",
        ],
        "DETENTION": [
            "detenuto", "detenuta", "detenuti", "detenute",
            "arrestato", "arrestata", "arrestati", "arrestate",
            "incarcerato", "incarcerata",
            "condannato", "condannata",
            "in custodia",
        ],
        "ATTACK": [
            "attaccato", "attaccata",
            "aggredito", "aggredita",
            "picchiato", "picchiata",
            "colpito con arma da fuoco", "colpita con arma da fuoco",
            "accoltellato", "accoltellata",
            "ferito", "ferita",
            "rapito", "rapita",
            "torturato", "torturata",
        ],
        "THREAT": [
            "minacciato", "minacciata",
            "minaccia di morte", "minacce di morte",
            "molestato", "molestata",
            "intimidito", "intimidita",
        ],
        "CENSORSHIP": [
            "censurato", "censurata",
            "vietato", "vietata",
            "bloccato", "bloccata",
            "chiuso", "chiusa",
            "sospeso", "sospesa",
            "perquisito", "perquisita",
        ],
        "DISAPPEARANCE": [
            "scomparso", "scomparsa",
            "fatto sparire", "fatta sparire",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:giornalista|cronista|corrispondente|redattore|redattrice)\s+(?:riferisce|ha riferito|dice|ha detto|scrive|ha scritto|afferma|ha affermato)\b",
        r"\bsecondo\s+(?:un|una)?\s*(?:giornalista|cronista|corrispondente)\b",
        r"\bha detto\s+ai\s+(?:giornalisti|cronisti|reporter)\b",
        r"\bha parlato\s+con\s+(?:i\s+)?(?:giornalisti|cronisti|la stampa)\b",
        r"\bfonti di stampa\b",
        r"\bconferenza stampa\b",
        r"\bcomunicato stampa\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|un|una)\s+(?:anni|mesi)\s+(?:dopo|fa)\b",
        r"\banniversario\b",
        # No trailing \b after "da": Italian elides it directly onto the
        # next word with an apostrophe ("dall'assassinio"), so requiring a
        # boundary right after "da" would miss the contracted form.
        r"\bricordando\b|\bad un anno da",
        r"\bin questo giorno\b",
        # Legal proceedings about a past killing (verdict/trial/acquittal),
        # not a fresh incident -- see incident_validator.py's English
        # version of this pattern for the fuller story (a single 2017
        # murder's 2026 trial verdict picked up as ~10 separate fresh
        # CRITICAL killings across outlets/languages via GDELT). Unlike the
        # English/Spanish/French versions, this checks same-sentence
        # co-occurrence with no adjacency/distance requirement (two
        # lookaheads, order-independent) rather than a token window: real
        # GDELT Italian text for this cluster (the Daphne Caruana Galizia
        # trial) came back as long, punctuation-stripped run-on "sentences"
        # where the legal term and the kill term are 15-40 words apart, and
        # often uses the verb "uccisa/uccise" (was killed) rather than the
        # noun "omicidio/assassinio". A same-sentence check is still safe:
        # over-suppressing into "candidate" is the intended safe failure
        # mode here, not losing the article outright.
        r"(?=.*\b(?:giuria|processo|assolv[eo]|assolt[oa]|assoluzione|condann[ao])\b)(?=.*\b(?:omicidio|assassinio|uccis[ao])\b)",
    ],
    negation_prefixes=[r"\bnon", r"\bmai"],
    extra_negatable_actions=["danneggiato", "danneggiata", "leso", "lesa"],
    exclusion_patterns=[
        # Idiomatic use of a CENSORSHIP action term: "col fiato sospeso"
        # ("with bated/held breath") uses "sospeso" ("suspended") as a fixed
        # idiom about anticipation, nothing to do with a suspended license
        # or broadcast. Found 2026-09-22: a German-election piece describing
        # journalists listening "col fiato sospeso" (breathlessly) matched
        # "giornalisti" + "sospeso" as a fresh CENSORSHIP incident.
        r"\bfiato sospeso\b",
    ],
    # Found 2026-11-25: "il giornale riporta che...", "secondo il
    # giornalista Clément Garin" -- outlet/journalist as the source, not the
    # victim. Blanked before subject matching (see
    # LanguageTerms.non_victim_subject_patterns).
    non_victim_subject_patterns=[
        r"\bsecondo\s+(?:il|la|lo|l'|i|le|gli)\s*(?:\S+\s+){0,2}?(?:giornale|giornalista|testata|redazione|cronista|corrispondente)\b",
        r"\b(?:il|la)\s+(?:giornale|testata|redazione)\s+(?:\S+\s+){0,2}?(?:riporta|riferisce|scrive|ha scritto|ha riportato|ha riferito)\b",
        # "in un'intervista a 'Il Giornale'" (2026-12-08).
        r"\bintervista\s+(?:a|al|alla|con)\s+['‘’\"«]?\s*(?:il\s+|la\s+)?(?:giornale|testata|giornalista)\b",
        # "scomparso" also means "passed away": obituary phrasing, not a
        # disappearance. Found 2026-12-08: memorials for Corrado Augias
        # and Paolo Graldi, "il grande giornalista recentemente scomparso".
        r"\b(?:recentemente|da\s+poco|improvvisamente|prematuramente)\s+scompars[oaie]\b",
        r"\bscompars[oaie]\s+(?:lo\s+scorso|la\s+scorsa|il\s+\d|nel\s+\d{4}|a\s+\d+\s+anni|all'et[aà])",
        r"\bha\s+(?:detto|dichiarato|raccontato|spiegato|riferito)\s+(?:al|alla|ai|alle)\s+(?:\S+\s+){0,2}?(?:giornale|giornalisti|cronisti|testata|redazione)\b",
    ],
)


FRENCH = LanguageTerms(
    media_subject_terms=[
        "journaliste", "journalistes",
        "étudiant en journalisme", "étudiante en journalisme",
        "reporter", "reporters",
        "correspondant", "correspondante", "correspondants", "correspondantes",
        "correspondant de guerre",
        "photojournaliste", "photojournalistes",
        "cadreur", "cadreuse", "cadreurs", "cadreuses",
        "caméraman", "caméramans",
        "rédacteur", "rédactrice", "rédacteurs", "rédactrices",
        "chroniqueur", "chroniqueuse", "chroniqueurs", "chroniqueuses",
        "animateur", "animatrice",
        "travailleur des médias", "travailleuse des médias", "travailleurs des médias",
        "équipe de reportage",
        "journal",
        "rédaction",
        "média", "organe de presse",
        "station de radio",
        "chaîne de télévision",
    ],
    action_terms_by_type={
        "KILLING": [
            "assassiné", "assassinée", "assassinés", "assassinées",
            "tué", "tuée", "tués", "tuées",
            "tué par balles", "tuée par balles",
            "poignardé à mort", "poignardée à mort",
            "battu à mort", "battue à mort",
            "retrouvé mort", "retrouvée morte",
        ],
        "DETENTION": [
            "détenu", "détenue", "détenus", "détenues",
            "arrêté", "arrêtée", "arrêtés", "arrêtées",
            "emprisonné", "emprisonnée",
            "condamné", "condamnée",
            "placé en garde à vue", "placée en garde à vue",
        ],
        "ATTACK": [
            "attaqué", "attaquée",
            "agressé", "agressée",
            "battu", "battue",
            "abattu", "abattue",
            "poignardé", "poignardée",
            "blessé", "blessée",
            "enlevé", "enlevée",
            "torturé", "torturée",
        ],
        "THREAT": [
            "menacé", "menacée",
            "menace de mort", "menaces de mort",
            "harcelé", "harcelée",
            "intimidé", "intimidée",
        ],
        "CENSORSHIP": [
            "censuré", "censurée",
            "interdit", "interdite",
            "bloqué", "bloquée",
            "fermé", "fermée",
            "suspendu", "suspendue",
            "perquisitionné", "perquisitionnée",
        ],
        "DISAPPEARANCE": [
            "disparu", "disparue",
            "porté disparu", "portée disparue",
            "fait disparaître de force", "faite disparaître de force",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:journaliste|reporter|correspondant|correspondante|r[eé]dacteur|r[eé]dactrice)\s+(?:rapporte|a rapport[eé]|dit|a dit|[eé]crit|a [eé]crit|affirme|a affirm[eé])\b",
        r"\bselon\s+(?:un|une)?\s*(?:journaliste|reporter|correspondant|correspondante)\b",
        r"\ba dit aux\s+(?:journalistes|reporters)\b",
        r"\ba parl[eé] aux\s+(?:journalistes|reporters)\b|\ba parl[eé] [aà] la presse\b",
        r"\brapports? de presse\b",
        r"\bconf[eé]rence de presse\b",
        r"\bcommuniqu[eé] de presse\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|un|une)\s+(?:ans?|mois)\s+(?:plus tard|apr[eè]s)\b",
        r"\banniversaire\b",
        r"\ben souvenir\b|\bun an apr[eè]s\b",
        r"\bce jour-l[àa]\b",
        # Legal proceedings about a past killing (verdict/trial/acquittal),
        # not a fresh incident -- see incident_validator.py's English
        # version of this pattern for the fuller story (a single 2017
        # murder's 2026 trial verdict picked up as ~10 separate fresh
        # CRITICAL killings across outlets/languages via GDELT).
        r"\b(?:jury|proc[eè]s|acquitt[eé]|acquittement|condamn[eé])\b(?:\s+\S+){0,10}\s+(?:meurtre|assassinat)\b",
        r"\b(?:meurtre|assassinat)\b(?:\s+\S+){0,10}\s+(?:jury|proc[eè]s|acquitt[eé]|acquittement|condamn[eé])\b",
    ],
    negation_prefixes=[r"\bpas", r"\bjamais", r"\bplus"],
    extra_negatable_actions=["endommag[eé]", "endommag[eé]e", "bless[eé]", "bless[eé]e"],
    # Found 2026-11-25: "selon le journal local de Gelderlander", "selon le
    # média Need to Know" -- an outlet cited as the source of an unrelated
    # story. Blanked before subject matching (see
    # LanguageTerms.non_victim_subject_patterns).
    non_victim_subject_patterns=[
        r"\b(?:selon|d'apr[eè]s)\s+(?:le|la|les|l')\s*(?:\S+\s+){0,2}?(?:journal|m[eé]dia|m[eé]dias|r[eé]daction|cha[iî]ne de t[eé]l[eé]vision|station de radio|journaliste|reporter|correspondant|correspondante|chroniqueur)\b",
        # Masthead recap, not a newsroom under attack (2026-12-08: "la
        # rédaction de « Libération » récapitule les principales actualités"
        # next to "Kyiv massivement attaqué").
        r"\bla\s+r[eé]daction\b(?:\s+\S+){0,4}?\s+(?:r[eé]capitule|r[eé]sume|vous\s+propose|a\s+s[eé]lectionn[eé])\b",
        # "disparu" also means "died": obituary phrasing, not a disappearance.
        r"\bdisparue?s?\s+(?:le\s+\d|à\s+l'[âa]ge|à\s+\d+\s+ans|en\s+\d{4})",
        r"\b(?:a|ont)\s+(?:indiqu[eé]|d[eé]clar[eé]|confi[eé]|dit|racont[eé]|expliqu[eé])\s+(?:au|[aà]\s+la|aux)\s+(?:\S+\s+){0,2}?(?:journal|m[eé]dia|journalistes|cha[iî]ne de t[eé]l[eé]vision|station de radio)\b",
    ],
)


RUSSIAN = LanguageTerms(
    media_subject_terms=[
        "журналист", "журналистка", "журналисты", "журналистки",
        "репортёр", "репортер", "репортёры", "репортеры",
        "корреспондент", "корреспондентка", "корреспонденты",
        "военный корреспондент",
        "фотожурналист", "фотожурналисты",
        "оператор", "операторы",
        "редактор", "редакторы",
        "обозреватель", "обозреватели",
        "диктор", "дикторы",
        "сотрудник СМИ", "сотрудники СМИ",
        "съёмочная группа", "съемочная группа",
        "газета",
        "редакция",
        "СМИ", "издание",
        "радиостанция",
        "телеканал", "телестанция",
        "студент журналистики", "студентка журналистики",
    ],
    action_terms_by_type={
        "KILLING": [
            "убит", "убита", "убиты",
            "застрелен", "застрелена",
            "зарезан", "зарезана",
            "забит до смерти", "забита до смерти",
            "найден мёртвым", "найдена мёртвой",
            "найден мертвым", "найдена мертвой",
            "застрелен насмерть", "застрелена насмерть",
        ],
        "DETENTION": [
            "задержан", "задержана", "задержаны",
            "арестован", "арестована", "арестованы",
            "заключён в тюрьму", "заключена в тюрьму",
            "приговорён", "приговорена",
            "под стражей",
        ],
        "ATTACK": [
            "атакован", "атакована",
            "избит", "избита",
            "ранен", "ранена",
            "похищен", "похищена",
            "подвергся пыткам", "подверглась пыткам",
        ],
        "THREAT": [
            "угрожали", "угрожал", "угрожала",
            "угроза убийством", "угрозы убийством",
            "преследовали", "преследовал", "преследовала",
            "запугивали", "запугивал", "запугивала",
        ],
        "CENSORSHIP": [
            "подвергся цензуре", "подверглась цензуре",
            "запрещён", "запрещена",
            "заблокирован", "заблокирована",
            "закрыт", "закрыта",
            "приостановлен", "приостановлена",
            "обыскан", "обыскана",
        ],
        "DISAPPEARANCE": [
            "пропал без вести", "пропала без вести",
            "насильственно исчез", "насильственно исчезла",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:журналист\w*|репортёр\w*|репортер\w*|корреспондент\w*|редактор\w*)\s+(?:сообщ\w+|заяв\w+|расска\w+|пиш\w+|написал\w*)\b",
        r"\bпо словам\s+(?:журналиста|репортёра|репортера|корреспондента)\b",
        r"\bсказал\w*\s+журналистам\b|\bсообщил\w*\s+журналистам\b",
        r"\bсообщил\w*\s+прессе\b|\bпоговорил\w*\s+с\s+журналистами\b",
        r"\bсообщения СМИ\b",
        r"\bпресс-конференци\w+\b",
        r"\bпресс-релиз\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|один|одна)\s+(?:год|года|лет|месяц\w*)\s+(?:спустя|назад|после)\b",
        r"\bгодовщина\b",
        r"\bвспомина\w+\b",
        r"\bв этот день\b",
    ],
    negation_prefixes=[r"\bне", r"\bникогда"],
    extra_negatable_actions=["повреждён", "повреждена", "пострадал", "пострадала"],
    # Found 2026-11-25 checking every incident's matched subject: ~45 of the
    # 99 Russian incidents matched only on an outlet cited as the SOURCE --
    # 30 vz.ru articles (weather, box office, diplomacy) ending in the
    # boilerplate "как писала газета Взгляд", 7 unrelated UK stories with
    # "сообщила газета Sun", plus "пишет издание", "по данным СМИ", "со
    # ссылкой на телеканал", "СМИ сообщили". Blanked before subject
    # matching (see LanguageTerms.non_victim_subject_patterns).
    non_victim_subject_patterns=[
        r"\b(?:как\s+)?(?:писала|писал|писало|пишет|пишут|сообщила|сообщил|сообщило|сообщает|сообщают|сообщили|передает|передаёт|передают|отмечает|утверждает|уточняет|уточнила|рассказала|выяснила|выяснило)\s+(?:\S+\s+){0,2}?(?:газета|издание|телеканал|сми|радиостанция|редакция|оператор)\b",
        r"\b(?:газета|издание|телеканал|сми|радиостанция)\s+(?:\S+\s+){0,2}?(?:пишет|писала|сообщ\w+|переда[её]т|отмечает|утверждает|уточняет)\b",
        r"\bпо\s+данным\s+(?:\S+\s+){0,2}?сми\b",
        r"\bсо\s+ссылкой\s+на\s+(?:\S+\s+){0,2}?(?:газету|издание|телеканал|сми|радиостанцию)\b",
    ],
)


# Turkish is agglutinative: negation is a suffix inserted inside the verb
# itself (öldürüldü "was killed" -> öldürülmedi "was not killed"), not a
# preceding word, so there's no negation_prefixes list here -- see
# negated_action_terms below instead, and the LanguageTerms docstring for
# why the two mechanisms exist separately. Also unhandled for this first
# pass: "asla" (never) and "artık ... değil" (no longer) as separate
# negation constructions, and Turkish's dotted/dotless I casefolding
# (Python's str.lower() turns capital İ into "i" + a stray combining dot,
# not plain "i", under the default non-Turkish locale) -- mainly affects
# sentence-initial capitalized words, worth revisiting if it causes missed
# matches in practice.
TURKISH = LanguageTerms(
    media_subject_terms=[
        "gazeteci", "gazeteciler",
        "gazetecilik öğrencisi", "gazetecilik öğrencileri",
        "muhabir", "muhabirler",
        "savaş muhabiri", "savaş muhabirleri",
        "yabancı muhabir", "yabancı muhabirler",
        "foto muhabiri", "foto muhabirleri",
        "kameraman", "kameramanlar",
        "editör", "editörler",
        "köşe yazarı", "köşe yazarları",
        "sunucu", "sunucular",
        "basın mensubu", "basın mensupları",
        "medya çalışanı", "medya çalışanları",
        "haber ekibi",
        "gazete",
        "haber merkezi",
        "medya kuruluşu", "haber kuruluşu",
        "radyo istasyonu",
        "televizyon kanalı", "tv kanalı",
    ],
    action_terms_by_type={
        "KILLING": [
            "öldürüldü",
            "katledildi",
            "suikaste uğradı",
            "vurularak öldürüldü",
            "bıçaklanarak öldürüldü",
            "dövülerek öldürüldü",
            "ölü bulundu",
        ],
        "DETENTION": [
            "gözaltına alındı",
            "tutuklandı",
            "hapsedildi",
            "mahkum edildi",
            "gözaltında",
        ],
        "ATTACK": [
            "saldırıya uğradı",
            "dövüldü",
            "vuruldu",
            "bıçaklandı",
            "yaralandı",
            "kaçırıldı",
            "işkence gördü",
        ],
        "THREAT": [
            "tehdit edildi",
            "ölüm tehdidi",
            "taciz edildi",
            "gözdağı verildi",
        ],
        "CENSORSHIP": [
            "sansürlendi",
            "yasaklandı",
            "engellendi",
            "kapatıldı",
            "askıya alındı",
            "baskın yapıldı",
        ],
        "DISAPPEARANCE": [
            "kayboldu",
            "zorla kaybedildi",
        ],
    },
    source_attribution_patterns=[
        r"\b(?:gazeteci|muhabir|editör)\w*\s+(?:bildirdi|açıkladı|söyledi|yazdı|iddia etti)\b",
        r"\bbir\s+(?:gazeteciye|muhabire|editöre)\s+göre\b",
        r"\bgazetecilere\s+(?:söyledi|konuştu|anlattı)\b",
        r"\bbasına\s+konuştu\b",
        r"\bmedya\s+raporlarına\s+göre\b",
        r"\bbasın\s+açıklaması\b",
        r"\bbasın\s+toplantısı\b",
    ],
    retrospective_patterns=[
        r"\b(?:\d+|bir)\s+yıl\s+(?:sonra|önce)\b",
        r"\byıl\s*dönümü\b",
        r"\bhatırlatıyor\b|\banma\b",
        r"\bbu\s+tarihte\b",
    ],
    # No negation_prefixes -- see the module comment above. These are the
    # literal negated forms of every action term above (suffix -me/-ma
    # inserted before the final tense/agreement suffix), matched directly
    # rather than via a preceding-word window.
    negated_action_terms=[
        "öldürülmedi",
        "katledilmedi",
        "suikaste uğramadı",
        "ölü bulunmadı",
        "gözaltına alınmadı",
        "tutuklanmadı",
        "hapsedilmedi",
        "mahkum edilmedi",
        "saldırıya uğramadı",
        "dövülmedi",
        "vurulmadı",
        "bıçaklanmadı",
        "yaralanmadı",
        "kaçırılmadı",
        "işkence görmedi",
        "tehdit edilmedi",
        "taciz edilmedi",
        "gözdağı verilmedi",
        "sansürlenmedi",
        "yasaklanmadı",
        "engellenmedi",
        "kapatılmadı",
        "askıya alınmadı",
        "kaybolmadı",
        "zorla kaybedilmedi",
    ],
)



# Arabic, added 2026-12-09. Arabic was collected (about 70,000 stored
# articles from Lebanese, Syrian, Egyptian, Gulf and Iraqi sites, plus GDELT
# hits) but always rejected as unsupported, and the CPJ/RSF/UNESCO
# comparison showed the Lebanese and Palestinian killings missed were
# reported mainly in Arabic. incident_validator.py folds Arabic text first
# (vowel marks and tatweel removed, أ/إ/آ -> ا, ى -> ي, Arabic-Indic digits ->
# 0-9), so terms below are matched in that folded form; the regex patterns
# are written folded already. attached_prefixes/suffixes let "صحفي" match
# "الصحفي", "والصحفي", "للصحفيين", "مراسلها".
#
# Like the other non-English lists: rule-based vocabulary for the usual news
# register (Modern Standard Arabic), not reviewed by a native speaker; worth
# revisiting once real results show the false-positive/negative rate.
ARABIC = LanguageTerms(
    media_subject_terms=[
        "صحفي", "صحفية", "صحفيون", "صحفيين", "صحفيات",
        "صحافي", "صحافية", "صحافيون", "صحافيين", "صحافيات",
        "مراسل", "مراسلة", "مراسلون", "مراسلين", "مراسلات",
        "مصور صحفي", "مصورة صحفية", "مصورون صحفيون", "مصورين صحفيين",
        "مصور صحافي", "مصورين صحافيين", "مصور تلفزيوني",
        # Plural only: singular "إعلامي/إعلامية" is also the adjective "media"
        # ("تقارير إعلامية", media reports; "المركز الإعلامي") and the usual
        # title of TV hosts giving opinions ("الإعلامي أحمد موسى"), which
        # made most Arabic false positives in the first test run.
        "إعلاميون", "إعلاميين", "إعلاميات",
        "ناشط إعلامي", "ناشطة إعلامية", "ناشطين إعلاميين",
        # Not bare "محرر": also "liberated" (الأسرى المحررين) and "drafted"
        # (محرر رسمي, an official document).
        "رئيس تحرير", "رئيسة تحرير",
        "مذيع", "مذيعة", "كاتب صحفي", "كاتبة صحفية", "مدون",
        "طاقم صحفي", "فريق صحفي", "طواقم صحفية", "الطواقم الإعلامية",
        # Outlets. Not bare "قناة" (also "canal": قناة السويس) or bare
        # "موقع" (also "site/location").
        "صحيفة", "جريدة", "وكالة أنباء", "قناة تلفزيونية", "قناة فضائية",
        "مؤسسات إعلامية", "منافذ إعلامية", "قنوات إعلامية",
        "محطة إذاعية", "إذاعة", "مؤسسة إعلامية", "وسيلة إعلامية", "موقع إخباري",
    ],
    action_terms_by_type={
        "KILLING": [
            "قتل", "قتلت", "قتلوا", "مقتل", "قتيل",
            "اغتيال", "اغتيل", "اغتيلت", "اغتالت", "اغتالوا",
            # "martyred": the standard verb for journalists killed in Gaza and
            # Lebanon in Arab media.
            "استشهد", "استشهدت", "استشهدوا", "استشهاد",
            "لقي حتفه", "لقيت حتفها", "لقوا حتفهم",
            "إعدام", "أعدم", "أعدمت",
            # Present tense, common in headlines ("إسرائيل تقتل صحفيا").
            "يقتل", "تقتل", "يغتال", "تغتال",
        ],
        "DETENTION": [
            "اعتقال", "اعتقل", "اعتقلت", "اعتقلوا", "معتقل", "معتقلة",
            "احتجاز", "احتجز", "احتجزت", "محتجز", "محتجزة",
            "توقيف", "أوقف", "أوقفت", "موقوف",
            "القبض على", "قبض على", "ألقي القبض", "ألقت القبض",
            # Not bare "السجن" ("prison"): "بالسجن" is "sentenced to prison".
            "حبس", "بالسجن",
            "يعتقل", "تعتقل", "يحتجز", "تحتجز",
        ],
        "ATTACK": [
            "اعتداء", "اعتدى", "اعتدت", "الاعتداء على",
            "استهداف", "استهدف", "استهدفت",
            "إصابة", "أصيب", "أصيبت", "أصيبوا", "جرح", "جريح", "جرحى",
            # Not bare "ضرب" (also a military strike) or "طعن" (also a legal
            # appeal).
            "بالضرب", "طعن بسكين", "بالسكين", "إطلاق النار على", "تعذيب", "عذب",
            "اختطاف", "اختطف", "اختطفت", "خطف",
            "هجوم على",
            # Not present-tense "يستهدف/تستهدف", which usually means "aims to".
            "يعتدي", "تعتدي", "يختطف", "تختطف",
        ],
        "THREAT": [
            "تهديد", "هدد", "هددت", "تهديدات", "تهديدات بالقتل",
            "تحريض ضد", "ترهيب", "مضايقة", "مضايقات",
            "يهدد", "تهدد",
        ],
        "CENSORSHIP": [
            # Not "رقابة" (also financial oversight) or "إيقاف" (also a sports
            # suspension).
            "حجب", "إغلاق", "أغلق", "أغلقت", "مصادرة", "صادرت",
            "تعليق عمل", "تعليق بث", "علقت بث", "تعلق بث", "وقف بث", "منع من التغطية",
            "سحب ترخيص", "سحب اعتماد",
            "يغلق", "تغلق", "يحجب", "تحجب", "يصادر", "تصادر",
        ],
        "DISAPPEARANCE": [
            "اختفاء", "اختفى", "اختفت", "مختف", "مفقود", "مفقودة",
            "إخفاء قسري", "مخفي قسريا", "فقدان الاتصال",
        ],
    },
    source_attribution_patterns=[
        r"(?<!\w)(?:مؤتمر|بيان|تصريح|تصريحات)\s+(?:صحفي|صحافي)",
        r"(?<!\w)(?:و|ف)?(?:قال|قالت|صرح|صرحت|اكد|اكدت)\s+(?:لل|ل)(?:صحفيين|صحافيين|اعلاميين|مراسل\w*)",
    ],
    retrospective_patterns=[
        r"(?<!\w)(?:ال)?ذكري(?!\w)",
        r"(?<!\w)قبل\s+\d+\s+(?:سنوات|سنة|عاما|اعوام)",
        r"(?<!\w)(?:محاكمة|المحاكمة|الحكم)\s+(?:\S+\s+){0,5}(?:قتل|مقتل|اغتيال)",
    ],
    # Negation before the verb ("لم يقتل"). Not "لا يزال/لا تزال" or "ما زال"
    # ("still"), which come before a continuing detention.
    negation_prefixes=[
        r"(?<!\w)لم", r"(?<!\w)لن", r"(?<!\w)ليس", r"(?<!\w)ليست",
        r"(?<!\w)لا(?!\s+(?:يزال|تزال|يزالون|تزالان|زال))",
        r"(?<!\w)ما(?!\s+(?:زال|زالت|يزال|تزال))",
    ],
    exclusion_patterns=[
        # Families of journalists, not the journalists themselves.
        r"(?<!\w)(?:عائلة|عائلات|اسر|اسرة|ذوي)\s+(?:ال)?(?:صحفي|صحفيين|صحافيين|اعلاميين)",
        # "the assassination of the press / of the word" is a metaphor.
        r"(?<!\w)اغتيال\s+(?:ال)?(?:صحافة|كلمة|حقيقة)",
    ],
    non_victim_subject_patterns=[
        # The outlet or journalist as the source: "قال مراسل الجزيرة",
        # "ذكرت صحيفة ...", "نقلت وكالة ...".
        # Up to three words between the verb and the outlet, for a name:
        # "قال غيث مناف مراسل قناة القاهرة الاخبارية".
        r"(?<!\w)(?:و|ف)?(?:قال|قالت|افاد|افادت|ذكر|ذكرت|نقل|نقلت|اكد|اكدت|اوضح|اوضحت|اضاف|اضافت|كشف|كشفت|اشار|اشارت|نشر|نشرت|بث|بثت|حذر|حذرت|اعلن|اعلنت|زعم|زعمت|اورد|اوردت)\s+(?:\S+\s+){0,3}?(?:ل|لل)?(?:ال)?(?:مراسل|مراسلة|صحيفة|جريدة|وكالة|قناة|موقع|صحفي|صحفية|مصادر|هيئة\s+الاذاعة)\w*",
        r"(?<!\w)(?:و|ف)?(?:حسب|بحسب|وفق|وفقا|نقلا\s+عن|طبقا)\s*(?:ل|لل)?(?:ال)?(?:مراسل|صحيفة|جريدة|وكالة|قناة|موقع|مصادر|صحفي)\w*",
        # A headline label naming the source: "صحيفة فرنسية: ...",
        # "مراسل القاهرة الاخبارية: ...", "اذاعة جيش الاحتلال: ...".
        r"(?:^|\s)(?:ال)?(?:صحيفة|جريدة|وكالة|اذاعة|قناة|موقع|مراسل|مراسلة)(?:\s+[^:\s]+){0,4}\s*:",
        r"(?<!\w)(?:ال)?اذاعة\s+(?:جيش\s+الاحتلال|الجيش)",
        # "in a conversation with journalists", "a report by the agency",
        # a newspaper as the speaker ("صحيفة كيهان تنتقد ..."), mastheads
        # ("جريدة الرياض |").
        r"(?<!\w)(?:في\s+)?(?:حديث|حوار|مقابلة|لقاء)\s+(?:مع\s+)?(?:ال)?(?:صحفيين|صحافيين|اعلاميين|صحفي|صحافي)",
        r"(?<!\w)تقرير\s+(?:ل|لل)?(?:ال)?(?:وكالة|صحيفة|قناة|موقع)\w*(?:\s+\S+){0,2}",
        r"(?<!\w)(?:ب|ل|ال)?صحيفة\s+(?:\S+\s+){0,3}?(?:تنتقد|تطالب|تقول|تكشف|تري|تؤكد|تحذر|تتهم)",
        r"(?<!\w)(?:جريدة|صحيفة)\s+\S+\s*\|",
        # Organisation names: Reporters Without Borders, journalists' unions
        # and press-freedom centres.
        r"(?<!\w)مراسل(?:ون|ين)\s+بلا\s+حدود",
        r"(?<!\w)(?:نقابة|نقيب|الاتحاد\s+الدولي|اتحاد|مركز\s+حماية\s+وحرية|لجنة\s+حماية)\s+(?:ال|لل|ل)?(?:صحفيين|صحافيين|صحافة)",
        # Bylines: "مراسلنا" (our correspondent), "مراسل الجزيرة نت في".
        r"(?<!\w)(?:و)?مراسلنا(?!\w)",
        # Related-article links ("اقرا ايضا: ...").
        r"(?<!\w)(?:اقرا|إقرأ)\s+(?:ايضا|المزيد)\s*:?[^.]{0,120}",
    ],
    attached_prefixes=["و", "ف", "ب", "ل", "ك", "ال", "وال", "فال", "بال", "كال", "لل", "ولل", "فلل", "وب", "ول"],
    # "ا": the accusative ending once vowel marks are folded ("معتقلاً" -> "معتقلا").
    attached_suffixes=["ه", "ها", "هم", "هما", "هن", "نا", "كم", "ا"],
)

LANGUAGE_TERMS: Dict[str, LanguageTerms] = {
    "es": SPANISH,
    "pt": PORTUGUESE,
    "it": ITALIAN,
    "fr": FRENCH,
    "ru": RUSSIAN,
    "tr": TURKISH,
    "ar": ARABIC,
}

# Full language names, in case metadata ever carries them instead of an
# ISO 639-1 code (older GDELT-style fixtures used e.g. "Spanish").
LANGUAGE_ALIASES: Dict[str, str] = {
    "spanish": "es",
    "portuguese": "pt",
    "italian": "it",
    "french": "fr",
    "russian": "ru",
    "turkish": "tr",
    "arabic": "ar",
    "ara": "ar",
}
