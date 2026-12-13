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
    "Normalization of quotes, case, whitespace, and punctuation is reported and is used only to find a real student span."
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
    window = 48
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


def validate_feedback(raw, student_text: str, criterion_id: str, concepts: list, exemplar: str, allowed_text: str) -> dict:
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


def student_quote(text: str, length: int = 24) -> str:
    snippet = str(text or "").strip()
    if len(snippet) <= length:
        return snippet
    return snippet[:length]
