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
  opposite movement of that driver and outcome is rejected.
- When the caller passes gold level ``"4"``, feedback that only asks the
  student to do that criterion again is rejected. The check does not run
  without that authored level.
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
    "direction_contradiction rejects a message that asserts the opposite of a concept's correct_direction. "
    "already_satisfied rejects a message that only repeats the ask when the authored gold level is 4. "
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
    r"^(?:please\s+|just\s+)?"
    r"(?:(?:you\s+)?(?:should|must|need\s+to|have\s+to)\s+)?"
    r"(?:say|state|name|add|pair|write|explain|identify|describe|tell|specify|include|give|show|mention|list)\b",
    re.IGNORECASE,
)
_YOU_WROTE = re.compile(
    r"""^\s*you wrote\s+(?:"[^"]*"|“[^”]*”)\s*(?:…|\.\.\.)?\.?\s*""",
    re.IGNORECASE,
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


def _expected_when_driver_rises(tokens: list[str], spec: dict) -> str | None:
    default = _normalize_polarity(spec.get("higher"))
    matched = []
    for entry in spec.get("when") or []:
        if not isinstance(entry, dict):
            continue
        polarity = _normalize_polarity(entry.get("higher"))
        if polarity is None:
            continue
        if _terms_present(tokens, entry.get("terms")):
            matched.append(polarity)
    if len(set(matched)) == 1:
        return matched[0]
    return default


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


def _sentence_direction(sentence: str, spec: dict) -> dict:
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
    driver_moves = []
    outcome_moves = []
    for index, token in enumerate(tokens):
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
    if len(set(driver_moves)) != 1 or len(set(outcome_moves)) != 1:
        return blank
    expected = _expected_when_driver_rises(tokens, spec)
    if expected is None:
        return blank
    if driver_moves[0] != "raises":
        expected = _flip_polarity(expected)
    asserted = outcome_moves[0]
    return {"settled": True, "contradicts": asserted != expected}


def _sentences(message: str) -> list[str]:
    sentences = []
    for match in re.finditer(r"[^.!?]*[.!?]?", str(message or "")):
        sentence = match.group(0).strip()
        if sentence:
            sentences.append(sentence)
    return sentences


def direction_findings(message: str, concepts: list, chosen: dict | None = None) -> dict:
    """Settled means one driver-to-outcome claim. Contradicts means it is the wrong way."""
    spec = _direction_spec(concepts, chosen)
    if not spec:
        return {"settled": False, "contradicts": False}
    settled = False
    contradicts = False
    for sentence in _sentences(_model_claim(message)):
        finding = _sentence_direction(sentence, spec)
        settled = settled or finding["settled"]
        contradicts = contradicts or finding["contradicts"]
    return {"settled": settled, "contradicts": contradicts}


def _without_you_wrote(message: str) -> str:
    return _YOU_WROTE.sub("", str(message or ""), count=1).strip()


def _is_only_request(message: str) -> bool:
    body = _without_you_wrote(message)
    if not body:
        return False
    first = re.split(r"[.!?]", body, maxsplit=1)[0].strip()
    if _ASK.match(first):
        return True
    if body.rstrip().endswith("?") and re.match(
        r"(?:do|does|did|is|are|can|could|should|what|how|which|why|when|where|who)\b",
        first,
        re.IGNORECASE,
    ):
        return True
    return False


def _concept_vocab(concepts: list) -> set[str]:
    words = set()
    for concept in concepts or []:
        if isinstance(concept, dict):
            words.update(re.findall(r"[a-z0-9']+", normalize_for_match(concept.get("text", ""))))
    return words


def already_satisfied(message: str, concepts: list, gold_level, chosen: dict | None = None) -> bool:
    """True when gold is 4 and the message only asks for that criterion again.

    The signal is the authored gold level on the item, the same field the
    harness uses to pick the weakest criterion. ``"4"`` means the response
    already meets the criterion. Keyword patterns are not used, because a
    direction keyword matches a reversed claim as well as a correct one.
    When ``gold_level`` is omitted, this returns false.

    A message that settles ``correct_direction`` is not only an ask. The
    direction check accepts or rejects that claim on its own.
    """
    if str(gold_level or "").strip() != "4":
        return False
    if direction_findings(message, concepts, chosen)["settled"]:
        return False
    if not _is_only_request(message):
        return False
    content = _content_words(_without_you_wrote(message))
    if not content:
        return False
    vocab = _concept_vocab(concepts)
    return all(word in vocab for word in content)


def validate_feedback(raw, student_text: str, criterion_id: str, concepts: list, exemplar: str, allowed_text: str, gold_level=None) -> dict:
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
    findings = direction_findings(message, concepts, chosen)
    if findings["contradicts"]:
        return _failure("direction_contradiction", **fields)
    if already_satisfied(message, concepts, gold_level, chosen):
        return _failure("already_satisfied", **fields)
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
