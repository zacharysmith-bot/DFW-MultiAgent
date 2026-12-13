"""Tier 3 checks for scoring quotes and concept-bank feedback. Stdlib only."""
from __future__ import annotations

import json
import re

PLACEHOLDER = re.compile(
    r"\(missing element\)|\[\s*\.\.\.\s*\]|\[missing(?:\s+element)?\]|"
    r"\(evidence(?:\s+quote)?\)|\(coaching question\)|\{\{[^}]*\}\}|"
    r"<placeholder\b|\bTODO\b|\bINSERT\b",
    re.IGNORECASE,
)
REQUIREMENT = re.compile(r"\b(?:must|required|need to|needs to|have to)\b", re.IGNORECASE)
STOPWORDS = {
    "about", "again", "also", "because", "before", "being", "could", "every",
    "first", "have", "needs", "should", "their", "there", "these", "those",
    "which", "while", "would", "write", "your",
}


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


def quote_is_verbatim(quote: str, student_text: str) -> bool:
    if not isinstance(quote, str) or not quote.strip():
        return False
    return quote in str(student_text or "")


def unsupported_requirement(message: str, allowed_text: str) -> bool:
    """True when a requirement sentence adds two content words the bank did not authorize."""
    allowed = set(re.findall(r"[a-z0-9']+", str(allowed_text or "").lower()))
    for sentence in re.split(r"[.!?]", str(message or "")):
        if not REQUIREMENT.search(sentence):
            continue
        words = []
        for word in re.findall(r"[a-z0-9']+", sentence.lower()):
            if len(word) <= 4 or word in STOPWORDS or word in {"must", "required", "needs", "have"}:
                continue
            words.append(word)
        novel = [word for word in words if word not in allowed]
        if len(novel) >= 2:
            return True
    return False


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
        missing = row.get("missing_element")
        if criterion_id not in expected or criterion_id in seen:
            return {"ok": False, "reason": "schema", "criteria": []}
        if level not in {"0", "2", "4"}:
            return {"ok": False, "reason": "schema", "criteria": []}
        if not isinstance(quote, str) or not isinstance(missing, str):
            return {"ok": False, "reason": "schema", "criteria": []}
        if PLACEHOLDER.search(quote) or PLACEHOLDER.search(missing):
            return {"ok": False, "reason": "placeholder", "criteria": []}
        seen.add(criterion_id)
        clean.append({
            "criterion_id": criterion_id,
            "level": level,
            "evidence_quote": quote,
            "missing_element": missing,
            "quote_valid": quote_is_verbatim(quote, student_text),
        })
    return {"ok": True, "reason": "", "criteria": clean}


def validate_feedback(raw, student_text: str, criterion_id: str, concepts: list, exemplar: str, allowed_text: str) -> dict:
    try:
        parsed = parse_model_json(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return {"ok": False, "reason": "json_parse"}
    if not isinstance(parsed, dict):
        return {"ok": False, "reason": "schema"}
    if parsed.get("criterion_id") != criterion_id:
        return {"ok": False, "reason": "schema"}
    concept_ids = {item["id"] for item in concepts}
    if parsed.get("concept_id") not in concept_ids:
        return {"ok": False, "reason": "concept_not_in_bank"}
    quote = parsed.get("evidence_quote")
    message = parsed.get("message")
    if not isinstance(quote, str) or not isinstance(message, str):
        return {"ok": False, "reason": "schema"}
    if PLACEHOLDER.search(quote) or PLACEHOLDER.search(message):
        return {"ok": False, "reason": "placeholder"}
    if not quote_is_verbatim(quote, student_text):
        return {"ok": False, "reason": "evidence_not_in_response"}
    if quote not in message:
        return {"ok": False, "reason": "evidence_not_referenced"}
    if leaks_answer(message, exemplar):
        return {"ok": False, "reason": "answer_leak"}
    if unsupported_requirement(message, allowed_text + "\n" + student_text + "\n" + quote):
        return {"ok": False, "reason": "unsupported_requirement"}
    return {
        "ok": True,
        "reason": "",
        "criterion_id": criterion_id,
        "concept_id": parsed["concept_id"],
        "evidence_quote": quote,
        "message": message,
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
