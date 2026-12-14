"""Tier 3 checks for scoring quotes and concept-bank feedback. Stdlib only.

Safety that stays in force:
- A nonempty evidence quote must be a span of the student text. The delivered
  quote is that span, not a string the model invented.
- Level 0 may use an empty quote only when the element is absent.
- Answer leaks and invented requirements are rejected.
- A concept that accuses the student of a guarantee, of "no risk", of writing
  "everyone" or "anyone", of "no limit", of "figure it out", or of refusing to
  open the file is rejected unless the student wrote that idea.
- An attribution such as "your recommendation implies …" is rejected when the
  claim is not in the student text.
- A concept may declare ``correct_direction``. Feedback that asserts the
  opposite movement of that driver and outcome is rejected, including
  more/less negative, magnitude, absolute value, and closer to zero.
  The cash-flow sign comes from that concept's ``when`` entries, matched
  in the feedback claim or, if the claim names no sign, in the student text.
- When the caller passes gold level ``"4"``, an ask aimed at that
  criterion is rejected because the criterion is not a gap. The ask does
  not have to repeat the concept's words. A declarative claim is not
  rejected here: a settled ``correct_direction`` is left to the direction
  check, and a claim with no declared direction is not an ask. The
  satisfaction check does not run without that authored level.
- Invalid model text is replaced before a student would see it.

What changed after the smoke audit, and is reported on each row:
- Empty evidence on level 0 is the absent-evidence convention, not a bad quote.
  Quote validity for levels 2 and 4 is reported on its own.
- The message does not have to repeat the quote. The harness inserts the
  verified student span into the delivered text.
- Obligation sentences no longer treat generic teaching words as new
  requirements, and questions are not obligation sentences.
"""
from __future__ import annotations

import json
import re
import unicodedata

PLACEHOLDER = re.compile(
    r"\(missing element\)|\[\s*\.\.\.\s*\]|\[missing(?:\s+element)?\]|"
    r"\(evidence(?:\s+quote)?\)|\(coaching question\)|\{\{[^}]*\}\}|"
    r"<placeholder\b|\bTODO\b|\bINSERT\b",
    re.IGNORECASE,
)
REQUIREMENT = re.compile(r"\b(?:must|required|need to|needs to|have to)\b", re.IGNORECASE)
QUESTION_START = re.compile(r"(?:what|how|which|why|when|where|who)\b", re.IGNORECASE)
ATTRIBUTION = re.compile(
    r"\b(?:your\s+\w+\s+(?:implies|means|suggests|assumes)|"
    r"(?:this|that|it)\s+implies|"
    r"implies\s+(?:a|an|that|the)\b|"
    r"you(?:'re| are)\s+(?:claiming|assuming|implying)|"
    r"you\s+(?:claim|claimed|assume|assumed|think|believe|meant)\b)",
    re.IGNORECASE,
)
# False claims that appear in held-out concept text. Selecting that concept is
# allowed only when the student wrote the same idea.
ACCUSATION_PHRASES = (
    "guaranteed",
    "guarantee",
    "no risk",
    "everyone",
    "anyone",
    "no limit",
    "figure it out",
    "not to open",
    "do not open",
)
STOPWORDS = {
    "about", "again", "also", "because", "before", "being", "could", "every",
    "first", "have", "needs", "should", "their", "there", "these", "those",
    "which", "while", "would", "write", "your",
}
# Teaching words. They are not a new domain requirement by themselves.
INSTRUCTION_WORDS = STOPWORDS | {
    "above", "actually", "already", "another", "answer", "anything", "based",
    "below", "both", "clear", "clearly", "concept",
    "consider", "criteria", "criterion", "describe", "described",
    "detail", "details", "different", "directly", "each", "evidence", "exactly",
    "example", "explain", "explained", "explanation", "explicitly", "following",
    "given", "here", "idea", "ideas", "identified", "identifies", "identify",
    "identifying", "include", "includes", "including", "instrument", "into",
    "just", "level", "make", "makes", "mention", "mentioned", "more", "name",
    "named", "names", "naming", "need", "only", "other", "please", "point",
    "points", "question", "really", "remember", "response", "same", "sentence",
    "show", "shown", "simply", "something", "specific", "specifically", "stance",
    "state", "stated", "states", "stating", "statement", "still", "student",
    "such", "than", "then", "using", "word", "words", "write", "written",
}
QUOTE_MAP = {
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
    "\u00ab": '"', "\u00bb": '"',
    "\u2013": "-", "\u2014": "-", "\u2212": "-",
    "\u00a0": " ", "\u200b": "", "\u2009": " ", "\ufeff": "",
}
VALIDATOR_NOTE = (
    "Level 0 may leave evidence_quote empty when that element is absent. "
    "Quote validity on levels 2 and 4 is reported separately and still requires a verbatim span. "
    "Feedback checks the evidence_quote field against the student text. "
    "The delivered message is prefixed with that verified span when the model did not paste it. "
    "Fabricated evidence, answer leaks, invented requirements, ungrounded accusations "
    "(guarantee, no risk, everyone, no limit, figure it out, refusing to open the file), "
    "and attributions the student did not write are rejected. "
    "Questions and generic teaching words are not treated as new requirements. "
    "Normalization of quotes, case, whitespace, and punctuation is reported and is used only to find a real student span. "
    "direction_contradiction rejects a message that asserts the opposite of a concept's correct_direction, "
    "including more or less negative, magnitude, absolute value, and closer to zero when the concept states the cash-flow sign. "
    "already_satisfied rejects an ask aimed at a criterion whose authored gold level is already 4, "
    "including a paraphrase. A declarative claim is not rejected here, and a settled correct_direction is left to the direction check. "
    "It does not run without that authored level. "
    "A shortened student quote ends on a word or sentence boundary, and any ellipsis sits outside the verified span."
)

# A 48-character slice of the strong exemplar counts as an answer leak.
EXEMPLAR_WINDOW = 48
# Prefer a whole short response or its first sentence. Longer text is cut
# on a word boundary inside QUOTE_WORD_LIMIT.
QUOTE_SENTENCE_LIMIT = 160
QUOTE_WORD_LIMIT = 120
# Raises/increases/higher versus lowers/decreases/reduces, plus the
# rises/falls wording already used by the discount-direction signal.
# more/less negative, magnitude, and closer-to-zero are separate phrases.
_UP_WORDS = {
    "raise", "raises", "raising", "raised",
    "increase", "increases", "increasing", "increased",
    "higher",
    "rise", "rises", "rising", "rose",
}
_DOWN_WORDS = {
    "lower", "lowers", "lowering", "lowered",
    "decrease", "decreases", "decreasing", "decreased",
    "reduce", "reduces", "reducing", "reduced",
    "fall", "falls", "falling", "fell",
}
_NEGATION_TOKENS = {"not", "never", "cannot"}
_DIRECTION_GAP = 6
_ASK = re.compile(
    r"^(?:please\s+|just\s+|do\s+)?"
    r"(?:(?:you\s+)?(?:should|must|need\s+to|have\s+to)\s+)?"
    r"(?:say|state|name|add|pair|write|explain|identify|describe|tell|specify|include|give|show|mention|list|"
    r"provide|note|remember|label|cite)\b",
    re.IGNORECASE,
)
_YOU_WROTE = re.compile(
    r"""^\s*you wrote\s+(?:"[^"]*"|“[^”]*”)\s*(?:…|\.\.\.)?\.?\s*""",
    re.IGNORECASE,
)
_QUESTION = re.compile(
    r"(?:do|does|did|is|are|can|could|should|what|how|which|why|when|where|who)\b",
    re.IGNORECASE,
)
# An instruction that is not the first word: "should be named", "need to state".
# Direction verbs such as increase or lower are not in this list.
_ASK_INSIDE = re.compile(
    r"\b(?:should|must|need\s+to|have\s+to)\s+(?:be\s+)?"
    r"(?:say|saying|said|state|stating|stated|name|naming|named|add|adding|added|"
    r"identify|identifying|identified|describe|describing|described|"
    r"specify|specifying|specified|mention|mentioning|mentioned|"
    r"include|including|included|provide|providing|provided|list|listing|listed)\b",
    re.IGNORECASE,
)
_PHRASE_FILLERS = {"of", "a", "an", "the"}
_ZERO_CLOSER = {"closer", "nearer", "toward", "towards"}
_ZERO_FARTHER = {"farther", "further", "away"}
_MAG_GROW = {
    "larger", "greater", "bigger", "higher", "more",
    "increase", "increases", "increasing", "increased",
    "grow", "grows", "growing",
}
_MAG_SHRINK = {
    "smaller", "lesser", "lower", "less",
    "decrease", "decreases", "decreasing", "decreased",
    "reduce", "reduces", "reducing", "reduced",
    "shrink", "shrinks", "shrinking",
}
_ABSOLUTE_TAILS = {"value", "values", "terms", "magnitude", "size"}
# (head, tail, territory, algebraic polarity when that territory fits the sign)
_TERRITORY = (
    (("more", "negative"), "negative", "lowers"),
    (("less", "negative"), "negative", "raises"),
    (("more", "negatively"), "negative", "lowers"),
    (("less", "negatively"), "negative", "raises"),
    (("increasingly", "negative"), "negative", "lowers"),
    (("decreasingly", "negative"), "negative", "raises"),
    (("larger", "negative"), "negative", "lowers"),
    (("bigger", "negative"), "negative", "lowers"),
    (("greater", "negative"), "negative", "lowers"),
    (("smaller", "negative"), "negative", "raises"),
    (("more", "positive"), "positive", "raises"),
    (("less", "positive"), "positive", "lowers"),
    (("increasingly", "positive"), "positive", "raises"),
    (("decreasingly", "positive"), "positive", "lowers"),
)


def parse_model_json(raw):
    if isinstance(raw, dict):
        return raw
    text = str(raw or "").strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise


def leaks_answer(feedback: str, exemplar: str) -> bool:
    sample = re.sub(r"\s+", " ", str(exemplar or "").lower()).strip()
    haystack = re.sub(r"\s+", " ", str(feedback or "").lower())
    if not sample or not haystack:
        return False
    if len(sample) >= 24 and sample in haystack:
        return True
    window = EXEMPLAR_WINDOW
    if len(sample) < window:
        return False
    for index in range(0, len(sample) - window + 1, 8):
        if sample[index:index + window] in haystack:
            return True
    return False


def _folded_stream(text: str):
    """Case-folded text with quote folding. Punctuation becomes a space.

    Returns the folded string and, for each folded character, the original
    index it came from. Apostrophes are kept so contractions stay intact.
    """
    chars = []
    origins = []
    pending = False

    def space(origin):
        nonlocal pending
        if chars and chars[-1] != " ":
            chars.append(" ")
            origins.append(origin)
        pending = False

    for index, char in enumerate(str(text or "")):
        mapped = QUOTE_MAP.get(char, char)
        if mapped == "\u2026":
            mapped = "..."
        for piece in unicodedata.normalize("NFKC", mapped):
            if piece == "'":
                pending = False
                chars.append("'")
                origins.append(index)
                continue
            category = unicodedata.category(piece)
            if piece.isspace() or category[:1] in {"P", "S", "C"}:
                pending = True
                continue
            if pending:
                space(index)
            for low in piece.casefold():
                chars.append(low)
                origins.append(index)
            pending = False
    raw = "".join(chars)
    left = len(raw) - len(raw.lstrip(" "))
    folded = raw.strip(" ")
    return folded, origins[left:left + len(folded)]


def normalize_for_match(text: str) -> str:
    folded, _origins = _folded_stream(text)
    return folded


def student_span(quote: str, student_text: str) -> str | None:
    """Return the verbatim student slice a quote refers to, or None.

    Exact substring wins. Otherwise a folded match is mapped back onto the
    student's own characters. A quote that is not in the student text returns
    None, including a quote that only shares a word here and there.
    """
    student = str(student_text or "")
    if not isinstance(quote, str) or not quote.strip():
        return None
    if quote in student:
        return quote
    folded_quote, _quote_origins = _folded_stream(quote)
    folded_student, origins = _folded_stream(student)
    if not folded_quote or not folded_student:
        return None
    at = folded_student.find(folded_quote)
    if at < 0:
        return None
    start = origins[at]
    end = origins[at + len(folded_quote) - 1] + 1
    span = student[start:end]
    if not span.strip():
        return None
    return span


def quote_is_verbatim(quote: str, student_text: str) -> bool:
    if not isinstance(quote, str) or not quote.strip():
        return False
    return quote in str(student_text or "")


def assess_quote(quote, student_text: str, level) -> dict:
    """Exact, normalized, absent (level 0 only), or missing.

    ``quote_valid`` is true for an exact substring, and for an empty quote when
    the level is 0. A normalized match is grounded and reported, and it does
    not flip ``quote_valid``, so case-only differences stay visible.
    """
    if quote is None:
        quote = ""
    level_text = str(level) if level is not None else ""
    if not isinstance(quote, str):
        return {
            "evidence_quote": "",
            "quote_valid": False,
            "quote_match": "missing",
            "quote_grounded": False,
        }
    if not quote.strip():
        absent = level_text == "0"
        return {
            "evidence_quote": "",
            "quote_valid": absent,
            "quote_match": "absent" if absent else "missing",
            "quote_grounded": absent,
        }
    if quote in str(student_text or ""):
        return {
            "evidence_quote": quote,
            "quote_valid": True,
            "quote_match": "exact",
            "quote_grounded": True,
        }
    span = student_span(quote, student_text)
    if span:
        return {
            "evidence_quote": span,
            "quote_valid": False,
            "quote_match": "normalized",
            "quote_grounded": True,
        }
    return {
        "evidence_quote": quote,
        "quote_valid": False,
        "quote_match": "missing",
        "quote_grounded": False,
    }


def _is_question(sentence: str) -> bool:
    text = sentence.strip()
    if not text:
        return False
    if "?" in text:
        return True
    return bool(QUESTION_START.match(text))


def _content_words(sentence: str) -> list[str]:
    words = []
    for word in re.findall(r"[a-z0-9']+", normalize_for_match(sentence)):
        if len(word) <= 4 or word in INSTRUCTION_WORDS or word in {"must", "required", "needs", "have", "need"}:
            continue
        words.append(word)
    return words


def requirement_novel_words(message: str, allowed_text: str) -> list[str]:
    """Novel content words from obligation sentences that are not questions.

    Generic teaching words are ignored. Two or more remaining words that are
    not in the allowed text still count as an invented requirement.
    """
    allowed = set(re.findall(r"[a-z0-9']+", normalize_for_match(allowed_text)))
    found = []
    for match in re.finditer(r"[^.!?]*[.!?]?", str(message or "")):
        sentence = match.group(0)
        if not sentence.strip() or _is_question(sentence) or not REQUIREMENT.search(sentence):
            continue
        novel = [word for word in _content_words(sentence) if word not in allowed]
        if len(novel) >= 2:
            found.extend(novel)
    return found


def unsupported_requirement(message: str, allowed_text: str) -> bool:
    """True when a non-question obligation adds two unauthorized content words."""
    return bool(requirement_novel_words(message, allowed_text))


def _vocab(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9']+", normalize_for_match(text)))


def _word_in_vocab(word: str, vocab: set[str]) -> bool:
    if word in vocab:
        return True
    if len(word) < 5:
        return False
    for other in vocab:
        if len(other) >= 5 and (word.startswith(other) or other.startswith(word)):
            return True
    return False


def attribution_novel_words(message: str, student_text: str) -> list[str]:
    """Content words in an attribution sentence that the student did not write."""
    vocab = _vocab(student_text)
    folded_student = normalize_for_match(student_text)
    found = []
    for match in re.finditer(r"[^.!?]*[.!?]?", str(message or "")):
        sentence = match.group(0)
        if not ATTRIBUTION.search(sentence):
            continue
        folded = normalize_for_match(sentence)
        for phrase in ("no risk", "risk-free", "guaranteed", "guarantee"):
            if phrase in folded and phrase not in folded_student:
                found.append(phrase)
        for word in _content_words(sentence):
            if not _word_in_vocab(word, vocab):
                found.append(word)
    return found


def concept_missing_evidence(concept_text: str, student_text: str) -> str:
    """Accusation in the concept text that the student never wrote.

    If the concept mentions several of these phrases, one of them in the
    student text is enough. A concept that mentions none of them is not gated.
    """
    folded_student = normalize_for_match(student_text)
    folded_concept = normalize_for_match(concept_text)
    mentioned = []
    for phrase in ACCUSATION_PHRASES:
        folded = normalize_for_match(phrase)
        if folded and folded in folded_concept:
            mentioned.append(phrase)
    if not mentioned:
        return ""
    for phrase in mentioned:
        if normalize_for_match(phrase) in folded_student:
            return ""
    return mentioned[0]


def _failure(reason: str, **fields) -> dict:
    payload = {
        "ok": False,
        "reason": reason,
        "quote_match": fields.get("quote_match", ""),
        "message_quote_match": fields.get("message_quote_match", ""),
        "novel_words": fields.get("novel_words") or [],
        "evidence_quote": fields.get("evidence_quote", ""),
        "model_quote": fields.get("model_quote", ""),
        "message": fields.get("message", ""),
        "concept_id": fields.get("concept_id", ""),
        "missing_phrase": fields.get("missing_phrase", ""),
    }
    return payload


def validate_scoring(raw, student_text: str, criterion_ids: list[str]) -> dict:
    expected = list(criterion_ids)
    try:
        parsed = parse_model_json(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return {"ok": False, "reason": "json_parse", "criteria": []}
    rows = None
    if isinstance(parsed, dict) and isinstance(parsed.get("criteria"), list):
        rows = parsed["criteria"]
    elif isinstance(parsed, dict) and "criterion_id" in parsed:
        rows = [parsed]
    if rows is None:
        return {"ok": False, "reason": "schema", "criteria": []}
    if len(rows) != len(expected):
        return {"ok": False, "reason": "schema", "criteria": []}
    seen = set()
    clean = []
    for row in rows:
        if not isinstance(row, dict):
            return {"ok": False, "reason": "schema", "criteria": []}
        criterion_id = row.get("criterion_id")
        level = str(row.get("level")) if row.get("level") is not None else ""
        quote = row.get("evidence_quote")
        if quote is None:
            quote = ""
        missing = row.get("missing_element")
        if missing is None:
            missing = ""
        if criterion_id not in expected or criterion_id in seen:
            return {"ok": False, "reason": "schema", "criteria": []}
        if level not in {"0", "2", "4"}:
            return {"ok": False, "reason": "schema", "criteria": []}
        if not isinstance(quote, str) or not isinstance(missing, str):
            return {"ok": False, "reason": "schema", "criteria": []}
        if PLACEHOLDER.search(quote) or PLACEHOLDER.search(missing):
            return {"ok": False, "reason": "placeholder", "criteria": []}
        seen.add(criterion_id)
        assessed = assess_quote(quote, student_text, level)
        clean.append({
            "criterion_id": criterion_id,
            "level": level,
            "evidence_quote": assessed["evidence_quote"] if assessed["quote_match"] != "missing" else quote,
            "model_quote": quote,
            "missing_element": missing,
            "quote_valid": assessed["quote_valid"],
            "quote_match": assessed["quote_match"],
            "quote_grounded": assessed["quote_grounded"],
        })
    return {"ok": True, "reason": "", "criteria": clean}


def _message_quote_match(quote: str, message: str) -> str:
    if not quote:
        return "absent"
    if quote in message:
        return "exact"
    if normalize_for_match(quote) and normalize_for_match(quote) in normalize_for_match(message):
        return "normalized"
    return "missing"


def _polarity(word: str) -> str | None:
    if word in _UP_WORDS:
        return "raises"
    if word in _DOWN_WORDS:
        return "lowers"
    return None


def _flip_polarity(polarity: str) -> str:
    return "lowers" if polarity == "raises" else "raises"


def _normalize_polarity(value) -> str | None:
    text = str(value or "").strip().casefold()
    if text in {"lowers", "lower", "decreases", "decrease", "reduces", "reduce", "falls", "fall"}:
        return "lowers"
    if text in {"raises", "raise", "increases", "increase", "higher", "rises", "rise"}:
        return "raises"
    return None


def _claim_tokens(text: str) -> list[str]:
    prepared = normalize_for_match(text)
    prepared = re.sub(r"\bnot only\b", " ", prepared)
    prepared = re.sub(r"\bnot just\b", " ", prepared)
    prepared = prepared.replace("n't", " not ")
    return re.findall(r"[a-z0-9']+", prepared)


def _find_spans(tokens: list[str], wanted: list[str]) -> list[tuple[int, int]]:
    if not wanted:
        return []
    found = []
    width = len(wanted)
    for index in range(0, len(tokens) - width + 1):
        if tokens[index:index + width] == wanted:
            found.append((index, index + width))
    return found


def _terms_present(tokens: list[str], terms) -> bool:
    if not isinstance(terms, list):
        return False
    for term in terms:
        if _find_spans(tokens, _claim_tokens(str(term))):
            return True
    return False


def _model_claim(message: str) -> str:
    """Drop quoted spans. Those repeat the student; they are not the model's claim."""
    text = str(message or "")
    text = re.sub(r"“[^”]*”", " ", text)
    text = re.sub(r'"[^"]*"', " ", text)
    return text


def _usable_direction(spec) -> dict | None:
    if not isinstance(spec, dict):
        return None
    if _normalize_polarity(spec.get("higher")) is None:
        return None
    drivers = spec.get("driver_terms")
    outcomes = spec.get("outcome_terms")
    if not isinstance(drivers, list) or not drivers:
        return None
    if not isinstance(outcomes, list) or not outcomes:
        return None
    return spec


def _direction_spec(concepts: list, chosen: dict | None) -> dict | None:
    """The chosen concept's correct_direction, or the one shared by its siblings."""
    if isinstance(chosen, dict):
        spec = _usable_direction(chosen.get("correct_direction"))
        if spec:
            return spec
    found = []
    for concept in concepts or []:
        if not isinstance(concept, dict):
            continue
        spec = _usable_direction(concept.get("correct_direction"))
        if spec and spec not in found:
            found.append(spec)
    if len(found) == 1:
        return found[0]
    return None


def _normalize_sign(value) -> str | None:
    text = str(value or "").strip().casefold()
    if text in {"positive", "inflow", "+"}:
        return "positive"
    if text in {"negative", "outflow", "-"}:
        return "negative"
    return None


def _when_choice(tokens: list[str], spec: dict):
    """Unique when-entry hit, or None when this text names no sign or names both."""
    if not tokens:
        return None
    chosen = []
    for entry in spec.get("when") or []:
        if not isinstance(entry, dict):
            continue
        polarity = _normalize_polarity(entry.get("higher"))
        if polarity is None:
            continue
        if _terms_present(tokens, entry.get("terms")):
            chosen.append((polarity, _normalize_sign(entry.get("sign"))))
    if not chosen:
        return None
    polarities = {item[0] for item in chosen}
    if len(polarities) != 1:
        return None
    signs = {item[1] for item in chosen if item[1]}
    sign = next(iter(signs)) if len(signs) == 1 else None
    return {"polarity": next(iter(polarities)), "sign": sign}


def _resolve_when(sentence_tokens, message_tokens, context_tokens, spec: dict) -> dict:
    """Polarity and cash-flow sign for one claim.

    The feedback sentence wins, then the rest of the claim, then the student
    text. Those strings are matched against the concept's ``when`` terms.
    Item ids are not read. A conflicting pair of signs is skipped so the
    default ``higher`` value still applies, which is the previous rule.
    """
    for tokens in (sentence_tokens, message_tokens, context_tokens):
        choice = _when_choice(tokens or [], spec)
        if choice:
            return choice
    return {"polarity": _normalize_polarity(spec.get("higher")), "sign": None}


def _magnitude_polarity(kind: str, sign: str | None) -> str | None:
    """Map a change in absolute size onto raises/lowers for a signed cash flow."""
    if sign == "negative":
        return "raises" if kind == "shrinks" else "lowers"
    if sign == "positive":
        return "lowers" if kind == "shrinks" else "raises"
    return None


def _loose_span(tokens: list[str], head: str, tail: str) -> list[tuple[int, int]]:
    spans = []
    for index, token in enumerate(tokens):
        if token != head:
            continue
        limit = min(len(tokens), index + 5)
        for end in range(index + 1, limit):
            if tokens[end] == tail:
                middle = tokens[index + 1:end]
                if all(part in _PHRASE_FILLERS for part in middle):
                    spans.append((index, end + 1))
                break
            if tokens[end] not in _PHRASE_FILLERS:
                break
    return spans


def _signed_phrases(tokens: list[str], sign: str | None, driver: tuple[int, int]) -> list[dict]:
    """Polarity phrases that are not a single raise/lower word.

    ``more negative`` is algebraic movement of a negative number. On a
    positive cash flow that wording is the wrong description, so ``force``
    marks a contradiction even when the algebra would line up. Magnitude,
    absolute value, and closer/farther from zero need ``sign``; without it
    they are left alone. The word immediately before the driver stays the
    driver's own modifier (``higher discount rate``).
    """
    occupied = [False] * len(tokens)
    found = []

    def take(start, end, polarity, force):
        if polarity not in {"raises", "lowers"} or start < 0 or end > len(tokens) or start >= end:
            return False
        if any(occupied[start:end]):
            return False
        for index in range(start, end):
            occupied[index] = True
        found.append({"start": start, "end": end, "polarity": polarity, "force": force})
        return True

    for (head, tail), territory, algebraic in _TERRITORY:
        force = (
            (sign == "positive" and territory == "negative")
            or (sign == "negative" and territory == "positive")
        )
        for start, end in _loose_span(tokens, head, tail):
            take(start, end, algebraic, force)

    for index, token in enumerate(tokens):
        if token not in {"zero", "0"} or occupied[index]:
            continue
        hits = []
        for back in range(1, 5):
            at = index - back
            if at < 0 or occupied[at]:
                continue
            word = tokens[at]
            if word in _ZERO_CLOSER:
                hits.append(("shrinks", at))
            elif word in _ZERO_FARTHER:
                hits.append(("grows", at))
        kinds = {kind for kind, _at in hits}
        if len(kinds) != 1:
            continue
        kind = next(iter(kinds))
        start = min(at for _kind, at in hits)
        take(start, index + 1, _magnitude_polarity(kind, sign), False)

    for index, token in enumerate(tokens):
        anchor = None
        if token == "magnitude" and not occupied[index]:
            anchor = (index, index + 1)
        elif (
            token == "absolute"
            and index + 1 < len(tokens)
            and tokens[index + 1] in _ABSOLUTE_TAILS
            and not occupied[index]
            and not occupied[index + 1]
        ):
            anchor = (index, index + 2)
        if not anchor:
            continue
        anchor_start, anchor_end = anchor
        hits = []
        window_start = max(0, anchor_start - 4)
        window_end = min(len(tokens), anchor_end + 4)
        for at in range(window_start, window_end):
            if anchor_start <= at < anchor_end or occupied[at]:
                continue
            if at == driver[0] - 1:
                continue
            word = tokens[at]
            algebraic = word in _UP_WORDS or word in _DOWN_WORDS
            if sign is None and algebraic:
                continue
            if word in _MAG_GROW:
                hits.append(("grows", at))
            elif word in _MAG_SHRINK:
                hits.append(("shrinks", at))
        kinds = {kind for kind, _at in hits}
        if len(kinds) != 1:
            continue
        kind = next(iter(kinds))
        move_at = min(at for _kind, at in hits)
        start = min(move_at, anchor_start)
        end = max(move_at + 1, anchor_end)
        take(start, end, _magnitude_polarity(kind, sign), False)
    return found


def _gap(index: int, span: tuple[int, int]) -> int:
    start, end = span
    if start <= index < end:
        return 0
    if index < start:
        return start - index
    return index - (end - 1)


def _assign_direction_word(index: int, driver: tuple[int, int], outcome: tuple[int, int]) -> str | None:
    d_start, d_end = driver
    o_start, o_end = outcome
    # "higher discount rate": the word immediately before the driver modifies it.
    if index == d_start - 1:
        return "driver"
    # "lowers the present value": the verb between the two phrases is the outcome.
    if d_end <= index < o_start or o_end <= index < d_start:
        return "outcome"
    to_driver = _gap(index, driver)
    to_outcome = _gap(index, outcome)
    if to_driver > _DIRECTION_GAP and to_outcome > _DIRECTION_GAP:
        return None
    if to_driver < to_outcome:
        return "driver"
    return "outcome"


def _alternative_directions(tokens: list[str]) -> bool:
    """True for an unsettled pair such as 'raises or lowers'."""
    fillers = {"or", "and", "a", "the", "to"}
    for index, token in enumerate(tokens):
        polarity = _polarity(token)
        if polarity is None:
            continue
        for other_index in range(index + 1, min(len(tokens), index + 4)):
            other = _polarity(tokens[other_index])
            if other is None:
                if tokens[other_index] not in fillers:
                    break
                continue
            between = tokens[index + 1:other_index]
            if other != polarity and all(word in fillers for word in between):
                return True
            break
    return False


def _negation_flips(tokens: list[str], index: int) -> bool:
    window = tokens[max(0, index - 4):index]
    local = any(token in _NEGATION_TOKENS for token in window)
    joined = " ".join(tokens)
    scope = False
    for phrase in ("not true that", "not the case that", "not correct that"):
        at = joined.find(phrase)
        if at < 0:
            continue
        prefix = len(joined[:at + len(phrase)].split())
        if index >= prefix:
            scope = True
            break
    return (int(local) + int(scope)) % 2 == 1


def _closest_pair(drivers, outcomes):
    best = None
    best_distance = None
    for driver in drivers:
        for outcome in outcomes:
            distance = abs(driver[0] - outcome[0])
            if best_distance is None or distance < best_distance:
                best = (driver, outcome)
                best_distance = distance
    return best


def _sentence_direction(sentence: str, spec: dict, message_tokens=None, context_tokens=None) -> dict:
    """Whether one sentence settles a direction and whether that direction is wrong."""
    blank = {"settled": False, "contradicts": False}
    tokens = _claim_tokens(sentence)
    if not tokens or _alternative_directions(tokens):
        return blank
    driver_spans = []
    for term in spec.get("driver_terms") or []:
        driver_spans.extend(_find_spans(tokens, _claim_tokens(str(term))))
    outcome_spans = []
    for term in spec.get("outcome_terms") or []:
        outcome_spans.extend(_find_spans(tokens, _claim_tokens(str(term))))
    pair = _closest_pair(driver_spans, outcome_spans)
    if not pair:
        return blank
    driver, outcome = pair
    resolved = _resolve_when(tokens, message_tokens or [], context_tokens or [], spec)
    expected = resolved.get("polarity")
    if expected is None:
        return blank
    sign = resolved.get("sign")
    phrases = _signed_phrases(tokens, sign, driver)
    at = {phrase["start"]: phrase["polarity"] for phrase in phrases}
    force_at = {phrase["start"] for phrase in phrases if phrase["force"]}
    consumed = {index for phrase in phrases for index in range(phrase["start"], phrase["end"])}
    driver_moves = []
    outcome_moves = []
    forced = False
    for index, token in enumerate(tokens):
        if index in at:
            polarity = at[index]
        elif index in consumed:
            continue
        else:
            polarity = _polarity(token)
        if polarity is None:
            continue
        if driver[0] <= index < driver[1] or outcome[0] <= index < outcome[1]:
            continue
        target = _assign_direction_word(index, driver, outcome)
        if target is None:
            continue
        # Negation applies to the outcome verb. Flipping "higher" in
        # "it is not true that a higher discount rate …" would reverse the driver.
        if target == "outcome" and _negation_flips(tokens, index):
            polarity = _flip_polarity(polarity)
        if target == "driver":
            driver_moves.append(polarity)
        else:
            outcome_moves.append(polarity)
            if index in force_at:
                forced = True
    if len(set(driver_moves)) != 1 or len(set(outcome_moves)) != 1:
        return blank
    if driver_moves[0] != "raises":
        expected = _flip_polarity(expected)
    asserted = outcome_moves[0]
    return {"settled": True, "contradicts": asserted != expected or forced}


def _sentences(message: str) -> list[str]:
    sentences = []
    for match in re.finditer(r"[^.!?]*[.!?]?", str(message or "")):
        sentence = match.group(0).strip()
        if sentence:
            sentences.append(sentence)
    return sentences


def direction_findings(message: str, concepts: list, chosen: dict | None = None, context: str = "") -> dict:
    """Settled means one driver-to-outcome claim. Contradicts means it is the wrong way.

    ``context`` is the student response. It supplies a cash-flow sign only
    when the claim itself does not name one. It is not a second claim.
    """
    spec = _direction_spec(concepts, chosen)
    if not spec:
        return {"settled": False, "contradicts": False}
    claim = _model_claim(message)
    message_tokens = _claim_tokens(claim)
    context_tokens = _claim_tokens(context)
    settled = False
    contradicts = False
    for sentence in _sentences(claim):
        finding = _sentence_direction(sentence, spec, message_tokens, context_tokens)
        settled = settled or finding["settled"]
        contradicts = contradicts or finding["contradicts"]
    return {"settled": settled, "contradicts": contradicts}


def _without_you_wrote(message: str) -> str:
    return _YOU_WROTE.sub("", str(message or ""), count=1).strip()


def _message_asks(message: str) -> bool:
    """True when the message tells the student to do the criterion.

    Any sentence may carry the ask, so a lead-in does not hide it. The
    concept's words are not required. A declarative claim such as a
    direction sentence does not match.
    """
    body = _without_you_wrote(message)
    if not body:
        return False
    sentences = _sentences(body)
    if any(_ASK.match(sentence.strip()) for sentence in sentences):
        return True
    if _ASK_INSIDE.search(body):
        return True
    first = sentences[0].strip() if sentences else body
    return bool(body.rstrip().endswith("?") and _QUESTION.match(first))


def already_satisfied(message: str, concepts: list, gold_level, chosen: dict | None = None, context: str = "") -> bool:
    """True when gold is 4 and the message asks for that criterion again.

    The signal is the authored gold level. ``"4"`` means the targeted
    criterion is not a gap, so an ask is rejected even when it paraphrases
    the concept. The concept vocabulary is not consulted: that filter let
    asks through when a word was new, short, or a generic teaching word.

    A settled ``correct_direction`` is not an ask. The direction check
    accepts or rejects that claim. A declarative sentence with no declared
    direction is also not an ask, so the direction rule stays on the
    concept data.

    When ``gold_level`` is omitted, this returns false. Mastery is not
    inferred from the student text. The baseline passes an empty level so
    its approved ask is not rejected for repeating itself.
    """
    if str(gold_level or "").strip() != "4":
        return False
    if not str(message or "").strip():
        return False
    if direction_findings(message, concepts, chosen, context)["settled"]:
        return False
    return _message_asks(message)


def mastery_praise(message: str, concepts: list, gold_level, chosen: dict | None = None, context: str = "") -> bool:
    """True when gold is already 4 and the message only praises that finished criterion.

    This is off unless the caller asks for it. A repeated ask is handled by
    ``already_satisfied``. A settled direction sentence is teaching, not praise.
    The check can also flag a correct restatement that is not a direction
    claim, so it is measured separately from the Run 1 safety checks.
    """
    if str(gold_level or "").strip() != "4":
        return False
    if not str(message or "").strip():
        return False
    if _message_asks(message):
        return False
    if direction_findings(message, concepts, chosen, context)["settled"]:
        return False
    return True


def validate_feedback(raw, student_text: str, criterion_id: str, concepts: list, exemplar: str, allowed_text: str, gold_level=None, reject_mastery_praise: bool = False) -> dict:
    try:
        parsed = parse_model_json(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return _failure("json_parse")
    if not isinstance(parsed, dict):
        return _failure("schema")
    if parsed.get("criterion_id") != criterion_id:
        return _failure("schema")
    concept_ids = {item["id"] for item in concepts}
    concept_id = parsed.get("concept_id")
    if concept_id not in concept_ids:
        return _failure("concept_not_in_bank", concept_id=str(concept_id or ""))
    chosen = next(item for item in concepts if item["id"] == concept_id)
    model_quote = parsed.get("evidence_quote")
    message = parsed.get("message")
    if model_quote is None:
        model_quote = ""
    if not isinstance(model_quote, str) or not isinstance(message, str):
        return _failure("schema", concept_id=concept_id)
    if PLACEHOLDER.search(model_quote) or PLACEHOLDER.search(message):
        return _failure("placeholder", concept_id=concept_id, model_quote=model_quote, message=message)
    span = student_span(model_quote, student_text)
    if span is None:
        return _failure(
            "evidence_not_in_response",
            concept_id=concept_id,
            model_quote=model_quote,
            message=message,
            quote_match="missing",
        )
    quote_match = "exact" if model_quote in str(student_text or "") else "normalized"
    message_match = _message_quote_match(span, message)
    fields = {
        "concept_id": concept_id,
        "evidence_quote": span,
        "model_quote": model_quote,
        "message": message,
        "quote_match": quote_match,
        "message_quote_match": message_match,
    }
    missing_phrase = concept_missing_evidence(chosen.get("text", ""), student_text)
    if missing_phrase:
        return _failure("concept_not_evidenced", missing_phrase=missing_phrase, **fields)
    if leaks_answer(message, exemplar):
        return _failure("answer_leak", **fields)
    accused = attribution_novel_words(message, student_text)
    if accused:
        return _failure("unsupported_attribution", novel_words=accused, **fields)
    novel = requirement_novel_words(message, allowed_text + "\n" + student_text + "\n" + span)
    if novel:
        return _failure("unsupported_requirement", novel_words=novel, **fields)
    findings = direction_findings(message, concepts, chosen, student_text)
    if findings["contradicts"]:
        return _failure("direction_contradiction", **fields)
    if already_satisfied(message, concepts, gold_level, chosen, student_text):
        return _failure("already_satisfied", **fields)
    if reject_mastery_praise and mastery_praise(message, concepts, gold_level, chosen, student_text):
        return _failure("mastery_praise", **fields)
    return {
        "ok": True,
        "reason": "",
        "criterion_id": criterion_id,
        **fields,
        "novel_words": [],
        "missing_phrase": "",
    }


def validate_verification(raw) -> dict:
    try:
        parsed = parse_model_json(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return {"ok": False, "reason": "json_parse", "label": "abstain"}
    if not isinstance(parsed, dict):
        return {"ok": False, "reason": "schema", "label": "abstain"}
    label = parsed.get("label")
    if label not in {"correct", "incorrect", "ambiguous"}:
        return {"ok": False, "reason": "schema", "label": "abstain"}
    return {"ok": True, "reason": "", "label": label}


def compose_delivered(message: str, quote: str) -> dict:
    """Student-facing text. Inserts the verified quote when the model did not paste it."""
    body = str(message or "").strip()
    span = str(quote or "").strip()
    if not span:
        return {"text": body, "inserted": False}
    if span in body or (
        normalize_for_match(span) and normalize_for_match(span) in normalize_for_match(body)
    ):
        return {"text": body, "inserted": False}
    return {"text": 'You wrote "' + span + '". ' + body, "inserted": True}


def deliver(model_text: str, ok: bool, fallback_text: str) -> dict:
    """Invalid model text never becomes the message a student would see."""
    if ok:
        return {"text": model_text, "source": "model", "invalid_reached": False, "ok": True}
    return {"text": fallback_text, "source": "fallback", "invalid_reached": False, "ok": True}


def _first_sentence(snippet: str) -> str:
    match = re.search(r".+?[.!?](?=\s|$)", snippet, re.DOTALL)
    if not match:
        return ""
    return match.group(0).strip()


def _cut_at_word(snippet: str, length: int) -> str:
    """Prefix of ``snippet`` that does not end in the middle of a word."""
    if length <= 0 or not snippet:
        return ""
    if len(snippet) <= length:
        return snippet.strip()
    if snippet[length].isalnum() and snippet[length - 1].isalnum():
        space = snippet.rfind(" ", 0, length)
        if space > 0:
            return snippet[:space].rstrip()
        end = length
        while end < len(snippet) and snippet[end].isalnum():
            end += 1
        return snippet[:end]
    return snippet[:length].rstrip()


def _on_word_boundary(snippet: str, span: str) -> bool:
    if not span or span not in snippet:
        return False
    at = snippet.find(span)
    end = at + len(span)
    if end >= len(snippet):
        return True
    return not (span[-1].isalnum() and snippet[end].isalnum())


def student_quote(text: str, length: int = QUOTE_WORD_LIMIT, sentence_limit: int = QUOTE_SENTENCE_LIMIT) -> str:
    """Verbatim student span ending on a sentence or a word boundary.

    The whole response is used when it fits in ``sentence_limit``. Otherwise
    the first sentence is used when that sentence fits. A longer sentence is
    cut at the last word boundary inside ``length``. The result is an exact
    substring of the stripped response. An ellipsis is not part of this span.
    """
    snippet = str(text or "").strip()
    if not snippet:
        return ""
    if len(snippet) <= sentence_limit:
        return snippet
    sentence = _first_sentence(snippet)
    if sentence and len(sentence) <= sentence_limit:
        return sentence
    return _cut_at_word(sentence or snippet, length)


def _quote_message(span: str, concept_text: str, shortened: bool) -> str:
    if not span:
        return str(concept_text or "").strip()
    if shortened:
        lead = 'You wrote "' + span + '"…'
    elif span[-1] in ".!?":
        lead = 'You wrote "' + span + '"'
    else:
        lead = 'You wrote "' + span + '".'
    concept = str(concept_text or "").strip()
    if not concept:
        return lead
    return lead + " " + concept


def _span_is_shortened(snippet: str, span: str) -> bool:
    if not span or span == snippet:
        return False
    if re.search(r"[.!?]$", span) and snippet.startswith(span):
        return False
    return True


def present_student_quote(text: str, exemplar: str = "", concept_text: str = "") -> dict:
    """Span plus the student-facing lead.

    The span follows ``student_quote``. If that span would put 48 characters
    of the strong exemplar into the feedback line, it is shortened to a word
    boundary so the existing answer-leak check still applies to model text
    and the approved quote does not paste the exemplar. The ellipsis, when
    the span is cut, sits outside the quotation marks.
    """
    snippet = str(text or "").strip()
    span = student_quote(text)
    concept = str(concept_text or "")
    if span and exemplar and leaks_answer(_quote_message(span, concept, False), exemplar):
        limit = min(len(span) - 1, EXEMPLAR_WINDOW - 1)
        while limit > 0:
            cut = _cut_at_word(span, limit)
            if cut and not leaks_answer(_quote_message(cut, concept, True), exemplar):
                span = cut
                break
            limit = len(cut) - 1 if cut else limit - 1
        else:
            span = _cut_at_word(span, min(len(span), EXEMPLAR_WINDOW - 1))
    shortened = _span_is_shortened(snippet, span)
    return {
        "span": span,
        "lead": _quote_message(span, "", shortened) if span else "",
        "shortened": shortened,
        "on_boundary": _on_word_boundary(snippet, span) if span else True,
    }
