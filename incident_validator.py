#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
import re
from typing import Dict, List, Optional

from language_terms import LANGUAGE_ALIASES, LANGUAGE_TERMS as _TRANSLATED_LANGUAGE_TERMS, LanguageTerms


@dataclass(frozen=True)
class IncidentValidation:
    status: str
    incident_type: Optional[str]
    severity: Optional[str]
    reason: str
    evidence_text: str = ""
    matched_subject: str = ""
    matched_action: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


MEDIA_SUBJECT_TERMS = [
    "student journalist",
    "student journalists",
    "journalism student",
    "journalism students",
    "student reporter",
    "student reporters",
    "campus journalist",
    "campus journalists",
    "campus reporter",
    "campus reporters",
    "photojournalist",
    "photojournalists",
    "video journalist",
    "video journalists",
    "media worker",
    "media workers",
    "press worker",
    "press workers",
    "news crew",
    "news crews",
    "camera operator",
    "camera operators",
    "cameraman",
    "cameramen",
    "videographer",
    "videographers",
    "war correspondent",
    "war correspondents",
    "foreign correspondent",
    "foreign correspondents",
    "correspondent",
    "correspondents",
    "journalist",
    "journalists",
    "reporter",
    "reporters",
    "editor",
    "editors",
    "columnist",
    "columnists",
    "broadcaster",
    "broadcasters",
    "newspaper",
    "newsroom",
    "news outlet",
    "radio station",
    "tv station",
    "television station",
]


ACTION_TERMS_BY_TYPE = {
    "KILLING": [
        "shot dead",
        "shot and killed",
        "stabbed to death",
        "beaten to death",
        "found dead",
        "killed",
        "murdered",
        "assassinated",
        "slain",
        "fatally shot",
        "fatally stabbed",
    ],
    "DETENTION": [
        "taken into custody",
        "placed in custody",
        "detained",
        "detain",
        "detains",
        "arrest",
        "arrested",
        "arrests",
        "jailed",
        "imprisoned",
        "sentenced",
        "held by police",
    ],
    "ATTACK": [
        "physically attacked",
        "violently attacked",
        "beaten",
        "assaulted",
        "attacked",
        "shot",
        "stabbed",
        "wounded",
        "injured",
        "abducted",
        "kidnapped",
        "tortured",
    ],
    "THREAT": [
        "death threat",
        "death threats",
        "threatened",
        "harassed",
        "intimidated",
        "stalked",
    ],
    "CENSORSHIP": [
        "raided",
        "censored",
        "banned",
        "blocked",
        "shut down",
        "suspended",
        "license revoked",
        "licence revoked",
    ],
    "DISAPPEARANCE": [
        "forcibly disappeared",
        "went missing",
        "missing",
        "disappeared",
    ],
}


SEVERITY_BY_TYPE = {
    "KILLING": "CRITICAL",
    "DISAPPEARANCE": "CRITICAL",
    "DETENTION": "HIGH",
    "ATTACK": "HIGH",
    "THREAT": "MEDIUM",
    "CENSORSHIP": "MEDIUM",
}


SOURCE_ATTRIBUTION_PATTERNS = [
    # A small filler window (0-3 words) between the role noun and the verb --
    # real text often inserts a modifier ("journalist in Baghdad told...",
    # "reporter who witnessed the attack said...") that a strict \s+
    # adjacency requirement misses. Found 2026-08-26: 7 real incidents all
    # sharing "A journalist in Baghdad told Iran International..." (the
    # journalist is the source describing others' arrests, not a victim)
    # slipped through because "in Baghdad" broke the old immediate-adjacency
    # pattern.
    # Filler tokens must not cross a comma -- "journalist in Baghdad told" is
    # one clause (journalist is the subject of "told"), but "journalist in
    # Gaza, says he was..." has "says" belonging to a subject several words
    # further back (Israel's military), not "journalist" -- the comma marks
    # that clause boundary. Found and fixed together 2026-08-26: loosening
    # this from strict \s+ adjacency to fix the Baghdad-shaped cases first
    # broke this Gaza one, which is how the comma restriction was found.
    r"\b(?:journalist|reporter|correspondent|editor)(?:\s+[^\s,]+){0,3}\s+(?:reports?|reported|says?|said|writes?|wrote|claims?|claimed|told)\b",
    r"\baccording to\s+(?:a|an|the)?\s*(?:journalist|reporter|correspondent|editor)\b",
    # Object-position phrasing ("X told reporters that Y was killed") -- the
    # subject-first pattern above misses this, and it's common in full
    # article body text (rare in short titles, where this was first tuned).
    r"\btold\s+(?:reporters?|journalists?|correspondents?|the (?:press|media))\b",
    r"\bspoke\s+to\s+(?:reporters?|journalists?|correspondents?|the (?:press|media))\b",
    r"\b(?:said|says?)\s+to\s+(?:reporters?|journalists?)\b",
    r"\bmedia reports?\b",
    r"\bpress release\b",
    r"\bpress conference\b",
    # Organizational source terms (newspaper/broadcaster/outlet) cited as the
    # SOURCE of a report, not its subject -- e.g. "China's state broadcaster
    # said at least three people were killed" (a flood story, nothing to do
    # with journalists) or "the newspaper 'Israel Hayom' reported that two
    # people were injured" (a drone strike). These org nouns are also in
    # MEDIA_SUBJECT_TERMS because they can legitimately be victims ("the
    # newspaper's office was raided"), so this has to be attribution-shaped
    # (org term immediately driving a reporting verb) to disambiguate, not a
    # blanket exclusion. Found 2026-08-26: 15 real false positives across a
    # Nepal/Tibet flood story cluster, a drone-strike story, and 7 duplicate
    # Iran International articles all containing the same boilerplate
    # paragraph about a shipping-lane closure misread as CENSORSHIP.
    r"\b(?:newspaper|broadcasters?|news outlet|radio station|tv station|television station)\b(?:\s+[^\s,]+){0,5}\s+(?:reports?|reported|says?|said|writes?|wrote|claims?|claimed|confirms?|confirmed|states?|stated|notes?|noted)\b",
]


RETROSPECTIVE_PATTERNS = [
    # Number words too ("Five years after journalist was killed", found
    # 2026-12-09): only digits and "a/an/one" were recognised before.
    r"\b(?:\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|several|many)\s+(?:years?|months?)\s+(?:ago|later|on|after)\b",
    # Headline-style elliptical phrasing that drops the leading article,
    # e.g. "Year after Israeli strikes killed journalists..." -- common
    # enough in real headlines to be worth its own pattern rather than
    # relying on "a year after" always being spelled out.
    r"^\s*years?\s+after\b",
    r"\bit'?s been\s+(?:\d+|a|an|one)\s+(?:years?|months?)\s+since\b",
    r"\b(?:anniversary|commemorates?|remembering|look back|looking back)\b",
    r"\b(?:on this day|this day in history|history|historical)\b",
    r"\b(?:identified body|finally identifies body|remains identified)\b",
    r"\b(?:first journalist killed|battle of little bighorn)\b",
    # "In 2018, journalist X was killed" -- a different retrospective shape
    # than "X years ago": naming the specific past year directly, common
    # when an old killing is mentioned in passing within an unrelated
    # current story (found 2026-09-07 via GDELT: a Gulf-security article
    # mentioning Khashoggi's 2018 murder, a US-detention story mentioning
    # Shireen Abu Akleh's 2022 killing). Deliberately doesn't check the
    # year is actually in the past -- if a genuinely fresh story happens to
    # use "In 2026, ..." framing, downgrading it to candidate is the safe
    # failure mode (still reviewable), not losing it outright.
    r"\bin\s+(?:19|20)\d{2},?\s+(?:\S+\s+){0,10}(?:killed|murdered|assassinated|arrested|detained|kidnapped|abducted)\b",
    # Legal proceedings ABOUT a past killing (verdict/trial/acquittal) --
    # distinct from a fresh incident. Found 2026-09-07: a single 2017
    # murder's 2026 trial verdict (Daphne Caruana Galizia) was independently
    # picked up by GDELT from ~10 different outlets, every one validating
    # as a fresh CRITICAL killing.
    r"\b(?:jury|court|trial|acquit(?:s|ted|tal)?|convict(?:s|ed|ion)?|found (?:not )?guilty|verdict)\b(?:\s+\S+){0,10}\s+(?:murder(?:ed|er)?|killing|killed|assassinat(?:ion|ed))\b",
    r"\b(?:murder(?:ed|er)?|killing|killed|assassinat(?:ion|ed))\b(?:\s+\S+){0,10}\s+(?:trial|verdict|acquit(?:s|ted|tal)?|convict(?:s|ed|ion)?|jury)\b",
    # A journalist being RELEASED from detention means the detention has
    # already ended -- not a fresh incident, even when the release itself is
    # today's news. Found 2026-09-22: "Sophia Huang Xueqin the imprisoned
    # journalist ... was released from prison, five years after her arrest"
    # validated as a fresh CRITICAL/HIGH detention. Deliberately doesn't
    # require the "years after" qualifier -- any release framing means the
    # acute harm is over, so downgrading to candidate is safe here too.
    r"\breleased? from (?:prison|jail|custody|detention)\b",
]

# Sentence-level exclusions: the sentence contains a media-subject term and
# a harm-action term close together, but not describing harm TO that
# subject. Two real shapes found 2026-08-26:
ENGLISH_EXCLUSION_PATTERNS = [
    # Relational/possessive: the media-subject term names someone RELATED
    # to the actual subject of the harm, not the harmed person themselves --
    # "the mother of NBC journalist Savannah Guthrie disappeared" means
    # Guthrie's mother disappeared, not Guthrie. 5 real duplicate incidents
    # (same ongoing story, re-collected across days) all matched "journalist"
    # + "disappeared"/"missing" this way.
    r"\b(?:mother|father|wife|husband|son|daughter|sister|brother|parent|relative|family member)s?\s+of(?:\s+(?:a|an|the))?(?:\s+[^\s,]+){0,3}\s+(?:journalist|reporter|correspondent|editor|photojournalist)\b",
    r"\b(?:journalist|reporter|correspondent|editor|photojournalist)(?:'s|s')\s+(?:mother|father|wife|husband|son|daughter|sister|brother|parent|relative)\b",
    # Word-sense: "missing" as in emotionally longing for someone, not
    # physically disappeared -- "journalists ran stories that Kasab was
    # missing his sister" is about homesickness, not a disappearance.
    r"\bmissing\s+(?:his|her|their|my|your)\s+(?:mother|father|sister|brother|wife|husband|family|home|children|kids|parents)\b",
    # Byline/bio noise -- found 2026-09-07 auditing GDELT-sourced incidents:
    # aggregator-style pages (e.g. newsx.com) bundle an unrelated "Also
    # Read: ..." teaser and the CURRENT article's own author bio directly
    # into the extracted text, with no sentence boundary between them --
    # "...Woman Driver Arrested Khalid Lateef is a Sub-Editor at NewsX..."
    # reads as a media subject sitting right next to a harm action, but
    # "editor" is the byline of the article being read, not a victim of the
    # unrelated teaser's arrest. Uses a character-window (not a word-token
    # window like the other exclusion patterns) because the role noun is
    # often hyphenated ("Sub-Editor") -- a \S+-based filler either swallows
    # the whole hyphenated token as one "word" or doesn't touch it at all,
    # so it can never land the match on the "-Editor" tail the way a lazy
    # character window can.
    r"\bis\s+an?\b.{0,30}?\b(?:editor|correspondent|reporter|journalist)s?\b.{0,30}?\b(?:at|for|with)\b",
    r"\beditor'?s note\b",
    # Bare dateline byline, no "is a ... at" framing -- found 2026-09-22:
    # "Guwahati: Man Seriously Injured in Alleged Machete Attack ... STAFF
    # REPORTER GUWAHATI: A man sustained serious injuries..." is an
    # aggregator gluing the same headline to its own wire-style byline
    # ("<ROLE> <CITY>:") with no sentence boundary -- "reporter" reads as
    # sitting right next to "injured"/"attacked", but it's the byline of the
    # piece, not the victim. The negative lookahead excludes common
    # reporting verbs so a genuine quote lead-in ("the reporter said:
    # 'I was attacked'") doesn't get swept up by the same pattern.
    r"\b(?:staff\s+)?(?:reporter|correspondent)\b\s+(?!said\b|says\b|stated\b|told\b|added\b|explained\b|noted\b|wrote\b)[a-z]+\s*:",
]

# Negation attached directly to a harm-action term flips its meaning (e.g.
# "didn't harm them", "was never attacked"). Deliberately narrow: only
# triggers when the negation is immediately followed by a recognized
# action-like word, not just anywhere nearby in the sentence -- an earlier,
# broader "negation somewhere near the match" version incorrectly rejected
# "journalist shot dead, police have not named a suspect" (unrelated
# negation later in the sentence, about the investigation, not the killing).
# This structure -- a negator fragment, then a small filler window, then
# a recognized action term -- is shared across languages (see
# language_terms.py's negation_prefixes), so it's built once by
# _build_negated_action_re() below and reused for every language, English
# included.
ENGLISH_NEGATION_PREFIXES = [
    r"\b(?:did|does|do|has|have|had|is|are|was|were|will|wo|can|could|would|should)\s*(?:n['’]?t|not)",
    r"\bnever",
    r"\bno longer",
]
ENGLISH_EXTRA_NEGATABLE_ACTIONS = ["harm", "harmed", "hurt", "injure"]

# Spans where a media term names an outlet or journalist acting as the
# SOURCE of the story, or a venue -- blanked before subject matching (see
# LanguageTerms.non_victim_subject_patterns). Found 2026-11-25 checking
# every incident's matched subject: ~30 English incidents matched only on
# "told radio broadcaster RTL", "according to state broadcaster CCTV",
# "told the Dutch newspaper De Telegraaf", "in his conversation with
# reporters", "when journalists asked". SOURCE_ATTRIBUTION_PATTERNS above
# already covers the plain forms ("told reporters"); these allow the
# adjectives/outlet names in between that slipped past it.
ENGLISH_NON_VICTIM_SUBJECT_PATTERNS = [
    r"\b(?:according to|told|reported by|as reported by|quoted by|cited by|speaking to|in an interview with)\s+(?:the\s+|a\s+|an\s+)?(?:[\w'.-]+\s+){0,3}?(?:newspaper|broadcasters?|news outlet|radio station|tv station|television station|reporters?|journalists?|correspondents?|editors?|columnists?)\b",
    r"\b(?:the\s+)?(?:newspaper|broadcaster|news outlet)\s+(?:added|quoted|cited|reported|said)\b",
    r"\b(?:conversations?|interviews?|exchange)\s+with\s+(?:the\s+)?(?:reporters|journalists)\b",
    r"\b(?:when|as|after)\s+(?:a\s+|the\s+|some\s+)?(?:reporters?|journalists?|photojournalists?)\s+(?:asked|questioned|pressed)\b",
    r"\basked by\s+(?:a\s+|the\s+|some\s+)?(?:reporters?|journalists?|photojournalists?)\b",
    # Venue / outlet names containing a media term.
    r"\b(?:white house\s+)?correspondents?['’]?\s*(?:'s\s+)?(?:association|club|dinner)\b",
    r"\bthe hollywood reporter\b",
    # Related-article links repeat other stories' headlines inside an
    # article (2026-12-09); up to 120 characters after the marker are ignored.
    r"\b(?:also\s+read|read\s+more|read\s+also|related|recommended|see\s+also|you\s+may\s+also\s+like)\s*:[^.]{0,120}",
    # Found 2026-12-08: "followed reports by The Sun, a British tabloid
    # newspaper, that..." (three Thomas Markle stories typed DETENTION).
    r"\breports?\s+(?:by|from|in)\s+(?:the\s+)?(?:[\w'.-]+,?\s+){0,4}?(?:a\s+|an\s+|the\s+)?(?:[\w'-]+\s+){0,2}?(?:newspaper|broadcaster|news outlet)\b",
    # Not a subject phrase but the same masking job: a camera "shot" is not
    # gunfire ("correspondent ... was preparing for a live shot").
    r"\b(?:live|camera|photo|video)\s+shots?\b",
]

# The "killing of a journalist"-style nominal frame ("harm-noun of subject")
# is only implemented for English for now -- it's a bonus pattern on top of
# the subject/action proximity match below, not required for basic
# validation, so it's not worth translating in this first non-English pass.
ENGLISH_NOMINAL_FRAME_PATTERN = (
    r"\b(?:killing|murder|assassination|arrest|detention|attack|abduction|disappearance)"
    r"\s+of\s+(?:a|an|the)?\s*{subject}"
)


@dataclass(frozen=True)
class _CompiledLanguage:
    terms: LanguageTerms
    negated_action_re: re.Pattern
    nominal_frame_pattern: Optional[str] = None


# Arabic spelling variation that doesn't change the word: optional vowel
# marks and tatweel, the alef forms (أ إ آ ٱ), final alef maqsura (ى) vs ya,
# Arabic punctuation, and Arabic-Indic digits (needed by the past-year rule).
# Only Arabic characters are touched, so other languages are unaffected.
_ARABIC_MARKS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
_ARABIC_FOLD = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
    "؟": "?", "،": ",", "؛": ";",
    **{chr(0x0660 + d): str(d) for d in range(10)},
    **{chr(0x06F0 + d): str(d) for d in range(10)},
})


def _fold(text: str) -> str:
    return _ARABIC_MARKS_RE.sub("", text).translate(_ARABIC_FOLD)


def _term_re(term: str, terms: Optional[LanguageTerms] = None) -> str:
    escaped = re.escape(_fold(term.lower()))
    escaped = escaped.replace(r"\ ", r"\s+")
    if terms is None or not (terms.attached_prefixes or terms.attached_suffixes):
        return rf"\b{escaped}\b"
    # Attached-affix languages (Arabic): "\b" alone would miss "الصحفي",
    # so the term may carry one known prefix and/or suffix. Longest first,
    # so "وال" is tried before "و".
    prefixes = "|".join(re.escape(_fold(p)) for p in sorted(terms.attached_prefixes, key=len, reverse=True))
    suffixes = "|".join(re.escape(_fold(s)) for s in sorted(terms.attached_suffixes, key=len, reverse=True))
    prefix_re = f"(?:{prefixes})?" if prefixes else ""
    suffix_re = f"(?:{suffixes})?" if suffixes else ""
    return rf"(?<!\w){prefix_re}{escaped}{suffix_re}(?!\w)"


def _term_in_text(term: str, text: str, terms: Optional[LanguageTerms] = None) -> bool:
    return re.search(_term_re(term, terms), text) is not None


def _build_negated_action_re(terms: LanguageTerms) -> re.Pattern:
    actions = sorted(
        {action for actions in terms.action_terms_by_type.values() for action in actions}
        | set(terms.extra_negatable_actions),
        key=len,
        reverse=True,
    )
    actions_re = "|".join(re.escape(a).replace(r"\ ", r"\s+") for a in actions)
    alternatives = [
        rf"{prefix}(?:\s+\w+){{0,2}}\s+(?:{actions_re})\b" for prefix in terms.negation_prefixes
    ]
    # Languages that negate by fusing the negation into the verb itself
    # (Turkish: öldürüldü "was killed" -> öldürülmedi "was not killed") have
    # no preceding word to anchor a prefix+window match against, so they
    # list the fully-inflected negated forms directly instead.
    alternatives += [_term_re(term, terms) for term in terms.negated_action_terms]
    if not alternatives:
        # `"|".join([])` is "", and re.compile("") matches every position in
        # any string -- which would make every sentence look "negated" and
        # silently block all validation for a language with neither
        # mechanism configured. Use a pattern that never matches instead.
        return re.compile(r"(?!)")
    return re.compile("|".join(alternatives))


def _compile_language(terms: LanguageTerms, nominal_frame_pattern: Optional[str] = None) -> _CompiledLanguage:
    return _CompiledLanguage(
        terms=terms,
        negated_action_re=_build_negated_action_re(terms),
        nominal_frame_pattern=nominal_frame_pattern,
    )


_ENGLISH_TERMS = LanguageTerms(
    media_subject_terms=MEDIA_SUBJECT_TERMS,
    action_terms_by_type=ACTION_TERMS_BY_TYPE,
    source_attribution_patterns=SOURCE_ATTRIBUTION_PATTERNS,
    retrospective_patterns=RETROSPECTIVE_PATTERNS,
    negation_prefixes=ENGLISH_NEGATION_PREFIXES,
    extra_negatable_actions=ENGLISH_EXTRA_NEGATABLE_ACTIONS,
    exclusion_patterns=ENGLISH_EXCLUSION_PATTERNS,
    non_victim_subject_patterns=ENGLISH_NON_VICTIM_SUBJECT_PATTERNS,
)

# Language code -> compiled term set. "en" plus the 2026-08-25 non-English
# addition (see PLAN.md and language_terms.py). Any language not in this
# dict falls back to the pre-2026-08-25 behavior: validated against English
# terms only (in case metadata is wrong/missing but the text is actually
# English) and capped at "candidate" if it looks non-English (see
# _is_language_supported below).
LANGUAGES: Dict[str, _CompiledLanguage] = {
    "en": _compile_language(_ENGLISH_TERMS, nominal_frame_pattern=ENGLISH_NOMINAL_FRAME_PATTERN),
    **{code: _compile_language(terms) for code, terms in _TRANSLATED_LANGUAGE_TERMS.items()},
}

_ENGLISH_ALIASES = {"", "en", "eng", "english"}


# Rejection reasons that, for a headline-only GDELT result, mean "we couldn't
# read enough", not "this isn't an incident".
_TITLE_ONLY_SOFT_REJECTIONS = {
    "no media subject or harm action found",
    "harm action found but no media subject in returned text",
}


def validate_incident(article: dict) -> IncidentValidation:
    """See _validate_incident. Adds one rule on top: a GDELT result whose
    article page couldn't be fetched (only its headline is available) is
    kept borderline instead of rejected, because GDELT's own query already
    matched "journalist ... killed/arrested/..." on the full article. Found
    2026-12-09: "Statement on the Killing of RJ Nichole Ledesma" (on all
    three of CPJ, RSF and UNESCO's lists) was rejected that way."""
    result = _validate_incident(article)
    if (
        article.get("text_is_title_only")
        and result.status == "rejected"
        and result.reason in _TITLE_ONLY_SOFT_REJECTIONS
    ):
        return IncidentValidation(
            status="candidate",
            incident_type=None,
            severity=None,
            reason="only the headline was available (article page could not be fetched); "
                   "GDELT matched its journalist-safety query on the full article",
            evidence_text=result.evidence_text,
        )
    return result


def _validate_incident(article: dict) -> IncidentValidation:
    """
    Validate the full extracted article text (title + body).

    Note: this originally took a `matched_query` argument, from when this
    validator was shared with the GDELT-based sibling repo -- there, a
    keyword-search match on a title/snippet with no other evidence was
    genuinely ambiguous (the full article, which GDELT doesn't return, might
    have confirmed it), so it was treated as a candidate rather than
    rejected. This repo already validates the full extracted article body,
    not a snippet, so "matched_query" carried no real signal here -- both
    CC-NEWS and RSS collectors always set it to a constant per-domain label,
    never a real search match -- and "no evidence anywhere in the full
    text" is a confident rejection, not genuine uncertainty. Removed
    2026-08-26 (see PLAN.md); see git history if the GDELT-style behavior
    is ever needed again.
    """
    text = _article_text(article)
    if not text:
        return IncidentValidation(
            status="candidate",
            incident_type=None,
            severity=None,
            reason="no returned title/snippet text available",
        )

    language_code = _article_language(article)
    supported = language_code in LANGUAGES or language_code in _ENGLISH_ALIASES
    compiled = LANGUAGES.get(language_code, LANGUAGES["en"])

    sentences = _split_sentences(text)
    reference_year = _reference_year(article)

    retrospective_sentence = _matching_sentence(
        sentences, lambda s: _is_retrospective_context(s, compiled.terms)
    )
    if retrospective_sentence and not _headline_reports_current_incident(article, compiled, reference_year):
        return IncidentValidation(
            status="candidate",
            incident_type=None,
            severity=None,
            reason="returned text appears retrospective or historical",
            evidence_text=retrospective_sentence,
        )

    past_dated: list[str] = []
    for sentence in sentences:
        positive = _find_positive_incident_frame(sentence, compiled, reference_year, past_dated)
        if positive:
            incident_type, subject, action = positive
            return IncidentValidation(
                status="validated",
                incident_type=incident_type,
                severity=SEVERITY_BY_TYPE[incident_type],
                reason="media subject and harm action found in returned text",
                evidence_text=sentence.strip(),
                matched_subject=subject,
                matched_action=action,
            )

    if past_dated:
        return IncidentValidation(
            status="candidate",
            incident_type=None,
            severity=None,
            reason="harm to media subject dated to a past year",
            evidence_text=past_dated[0].strip(),
        )

    if _has_source_attribution(text, compiled.terms) and _has_any_harm_action(text, compiled.terms):
        return IncidentValidation(
            status="rejected",
            incident_type=None,
            severity=None,
            reason="media term appears to be source/attribution, not victim",
            evidence_text=_first_matching_sentence(
                sentences, lambda s: _has_source_attribution(s, compiled.terms)
            ),
        )

    if _has_source_attribution(text, compiled.terms) and not _has_media_subject(text, compiled.terms):
        return IncidentValidation(
            status="rejected",
            incident_type=None,
            severity=None,
            reason="source/attribution phrase found without media subject incident evidence",
            evidence_text=_first_matching_sentence(
                sentences, lambda s: _has_source_attribution(s, compiled.terms)
            ),
        )

    if not supported:
        return IncidentValidation(
            status="rejected",
            incident_type=None,
            severity=None,
            reason="unsupported language; no term list to validate against yet",
            evidence_text=sentences[0].strip() if sentences else "",
        )

    if _has_any_harm_action(text, compiled.terms) and not _has_media_subject(text, compiled.terms):
        return IncidentValidation(
            status="rejected",
            incident_type=None,
            severity=None,
            reason="harm action found but no media subject in returned text",
            evidence_text=_first_matching_sentence(
                sentences, lambda s: _has_any_harm_action(s, compiled.terms)
            ),
        )

    if _has_media_subject(text, compiled.terms):
        return IncidentValidation(
            status="candidate",
            incident_type=None,
            severity=None,
            reason="media subject found but no clear harm action in returned text",
            evidence_text=_first_matching_sentence(
                sentences, lambda s: _has_media_subject(s, compiled.terms)
            ),
        )

    return IncidentValidation(
        status="rejected",
        incident_type=None,
        severity=None,
        reason="no media subject or harm action found",
    )


def _headline_reports_current_incident(article: dict, compiled: _CompiledLanguage, reference_year: int) -> bool:
    """A headline that itself reports harm to a journalist, and is neither
    retrospective nor dated to a past year, outweighs a retrospective
    phrase elsewhere in the text. Found 2026-12-09: "Saudi TV reporter
    killed in Yemen car bomb blast" (Mohammed Aydah, on the CPJ, RSF and
    UNESCO lists) was held back because a background sentence said
    authorities "had warned Aydah about a month ago". Anniversary and trial
    pieces almost always say so in the headline, which keeps them blocked.
    The headline is checked on its own, because without end punctuation it
    otherwise merges with the first sentence of the snippet."""
    title = _normalize(str(article.get("title", "") or ""))
    if not title:
        return False
    headline = _split_sentences(title)
    if any(_is_retrospective_context(s, compiled.terms) for s in headline):
        return False
    # Only one-off events: a DETENTION headline such as "Imprisoned
    # journalist freed after years behind bars" describes a state that has
    # ended (tests/fixtures/articles.json), not a new incident.
    for sentence in headline:
        frame = _find_positive_incident_frame(sentence, compiled, reference_year, [])
        if frame and frame[0] in ("KILLING", "ATTACK"):
            return True
    return False


def _article_text(article: dict) -> str:
    fields = [
        article.get("title", ""),
        article.get("description", ""),
        article.get("snippet", ""),
        article.get("summary", ""),
    ]
    return _normalize(" ".join(str(field) for field in fields if field))


def _article_language(article: dict) -> str:
    raw = str(article.get("language", "") or article.get("sourcelang", "")).strip().lower()
    return LANGUAGE_ALIASES.get(raw, raw)


def _normalize(text: str) -> str:
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = _fold(text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _split_sentences(text: str) -> list[str]:
    chunks = re.split(r"(?<=[.!?])\s+| \| | - ", text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def _mask_non_victim_subjects(lowered: str, terms: LanguageTerms) -> str:
    """Blank out bylines, mastheads, source phrases etc. (see
    LanguageTerms.non_victim_subject_patterns) so a media term inside them
    can't be taken as the victim. Replaced with a non-word placeholder
    rather than deleted, so the words on either side don't become
    adjacent and form a new match."""
    for pattern in terms.non_victim_subject_patterns:
        lowered = re.sub(pattern, " \u00a4 ", lowered)
    return lowered


def _has_media_subject(text: str, terms: LanguageTerms) -> bool:
    lowered = _mask_non_victim_subjects(text.lower(), terms)
    return any(_term_in_text(term, lowered, terms) for term in terms.media_subject_terms)


def _has_any_harm_action(text: str, terms: LanguageTerms) -> bool:
    lowered = text.lower()
    return any(
        _term_in_text(action, lowered, terms)
        for actions in terms.action_terms_by_type.values()
        for action in actions
    )


def _has_source_attribution(text: str, terms: LanguageTerms) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in terms.source_attribution_patterns)


def _has_exclusion(text: str, terms: LanguageTerms) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in terms.exclusion_patterns)


def _is_retrospective_context(text: str, terms: LanguageTerms) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in terms.retrospective_patterns)


# A four-digit year near the matched harm term that is earlier than the
# article's own year means the sentence is recalling an old case, not
# reporting a new one. Found 2026-12-08: ~13 of 66 recent incidents were
# passing mentions -- "Austin Tice, who was abducted in Syria in 2012" in
# three stories about an arrested Syrian ex-general, "murdered ... Jamal
# Khashoggi in 2018" in an opinion column, "Hugo Bustíos, asesinado en
# 1988", Kim Wall, Marie Colvin, Walter Tobagi. Checked per matched
# sentence, not per article (unlike retrospective_patterns), so a current
# story that also recalls an old case still validates on its own sentence.
_YEAR_RE = re.compile(r"\b(19[5-9]\d|20\d\d)\b")
# Only a year introduced as a date counts ("in 2012", "en 1988", "nel 1980",
# "em 2017", "в 2020 году", "el 20 de enero de 2025", "in October 2025",
# "on November 7, 2003") -- not "over 2016 statement" or "Sakharov 2025".
# Up to three day/month tokens may sit between the date word and the year.
_DATE_WORD_BEFORE_YEAR_RE = re.compile(
    r"(?:^|\s)(?:in|on|of|en|el|em|no|na|nel|nell'|nei|negli|di|à|au|en|du|de|del|в|во|في|عام|سنة|العام)\s+(?:[^\s.;]+\s+){0,3}$"
)
# Turkish marks the date with a suffix and puts it BEFORE the verb:
# "2011 yılında öldürüldü", "2019'da tutuklandı".
_TURKISH_DATE_AFTER_YEAR_RE = re.compile(r"^(?:\s+yılında|['’](?:de|da|te|ta)\b)")
# "the fifth journalist killed since 2022", "since October 7, 2023": a range
# start next to a CURRENT killing, not the date of the harm.
_SINCE_BEFORE_YEAR_RE = re.compile(
    r"(?:\bsince|\bdesde|\bdal|\bdall'|\bdepuis|\bс|\bсо|\bbetween|\bentre|\bfra|\btra|(?<!\w)منذ|(?<!\w)بين)\s+(?:\S+\s+){0,3}$"
)
_SINCE_AFTER_YEAR_RE = re.compile(r"^['’]?\w*\s+(?:beri|itibaren)\b")
# "Maria Michelmann, born in 1989" is a birth year.
_BIRTH_BEFORE_YEAR_RE = re.compile(
    r"(?:\bborn|\bnacid[oa]|\bnat[oa]|\bnée?|\bnascid[oa]|\bродил\w*)\s+(?:\S+\s+){0,3}$"
)
_YEAR_WINDOW_BEFORE = 7  # tokens before the harm term ("In 2012, American journalist X was abducted")
_YEAR_WINDOW_AFTER = 9  # tokens after it ("murdered ... columnist Jamal Khashoggi in 2018")


def _reference_year(article: dict) -> int:
    """The article's own publication year, so a backfill replaying old
    months compares against the year the article came out, not today.
    Every collector's date format (RFC-822, GDELT's 20260409T..., ISO,
    localized "ven, 28 ago 2026") contains a plain four-digit year."""
    for key in ("published_date", "date", "seendate"):
        match = re.search(r"(?:19|20)\d\d", str(article.get(key) or ""))
        if match:
            return int(match.group(0))
    return datetime.now().year


def _action_dated_to_past_year(lowered: str, action_re: str, reference_year: int) -> bool:
    for action_match in re.finditer(action_re, lowered):
        before_window = " ".join(lowered[:action_match.start()].split()[-_YEAR_WINDOW_BEFORE:])
        after_window = " ".join(lowered[action_match.end():].split()[:_YEAR_WINDOW_AFTER])
        for window, is_before in ((before_window, True), (after_window, False)):
            for year_match in _YEAR_RE.finditer(window):
                if int(year_match.group(1)) >= reference_year:
                    continue
                preceding = " " + window[:year_match.start()]
                following = window[year_match.end():]
                if _SINCE_BEFORE_YEAR_RE.search(preceding) or _SINCE_AFTER_YEAR_RE.search(following):
                    continue
                if _BIRTH_BEFORE_YEAR_RE.search(preceding):
                    continue
                if _DATE_WORD_BEFORE_YEAR_RE.search(preceding) and (
                    not is_before or following.startswith(",")
                ):
                    # Before the harm term only the fronted form counts
                    # ("In 2012, journalist X was abducted"): stored text is
                    # often headline + snippet run together, so "...armas
                    # em 2017 Deputado detido..." would otherwise date the
                    # repeated headline's verb.
                    return True
                if is_before and _TURKISH_DATE_AFTER_YEAR_RE.search(following):
                    return True
    return False


def _find_positive_incident_frame(
    sentence: str,
    compiled: _CompiledLanguage,
    reference_year: Optional[int] = None,
    past_dated: Optional[list] = None,
) -> Optional[tuple[str, str, str]]:
    terms = compiled.terms
    lowered = sentence.lower()

    if _has_source_attribution(lowered, terms) or _has_exclusion(lowered, terms):
        return None

    # Negation is still checked against the unmasked sentence below.
    unmasked = lowered
    lowered = _mask_non_victim_subjects(lowered, terms)

    # Find which terms occur once, then pair only those: same order and
    # result as checking every (subject, action) pair, without thousands of
    # regex searches per sentence.
    present_subjects = [s for s in terms.media_subject_terms if _term_in_text(s, lowered, terms)]
    if not present_subjects:
        return None
    for incident_type, all_actions in terms.action_terms_by_type.items():
        actions = [a for a in all_actions if _term_in_text(a, lowered, terms)]
        for subject in present_subjects:
            for action in actions:

                subject_re = _term_re(subject, terms)
                action_re = _term_re(action, terms)
                subject_before_action = re.search(
                    rf"{subject_re}(?:\W+\w+){{0,10}}\W+{action_re}",
                    lowered,
                )
                action_before_subject = re.search(
                    rf"{action_re}(?:\W+\w+){{0,8}}\W+{subject_re}",
                    lowered,
                )
                nominal_frame = None
                if compiled.nominal_frame_pattern:
                    nominal_frame = re.search(
                        compiled.nominal_frame_pattern.format(subject=subject_re),
                        lowered,
                    )

                if subject_before_action or action_before_subject or nominal_frame:
                    if compiled.negated_action_re.search(unmasked):
                        continue
                    if reference_year and _action_dated_to_past_year(lowered, action_re, reference_year):
                        if past_dated is not None:
                            past_dated.append(sentence)
                        continue
                    return incident_type, subject, action

    return None


def _first_matching_sentence(sentences: list[str], predicate) -> str:
    for sentence in sentences:
        if predicate(sentence):
            return sentence.strip()
    return sentences[0].strip() if sentences else ""


def _matching_sentence(sentences: list[str], predicate) -> str:
    for sentence in sentences:
        if predicate(sentence):
            return sentence.strip()
    return ""
