"""Tier 3 check for optional model feedback. Mirrors docs/rubric_engine.js."""
from __future__ import annotations

import json
import re

PLACEHOLDER = re.compile(
    r"\(missing element\)|\[\s*\.\.\.\s*\]|\[missing(?:\s+element)?\]|"
    r"\(evidence(?:\s+quote)?\)|\(coaching question\)|\{\{[^}]*\}\}|"
    r"<placeholder\b|\bTODO\b|\bINSERT\b",
    re.IGNORECASE,
)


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


def validate_ai_feedback(raw, student_text: str, criterion_ids, exemplar_4: str = "") -> dict:
    try:
        parsed = parse_model_json(raw)
    except (json.JSONDecodeError, TypeError, ValueError):
        return {"ok": False, "reason": "json_parse", "criteria": []}
    if not isinstance(parsed, dict) or not isinstance(parsed.get("criteria"), list):
        return {"ok": False, "reason": "schema", "criteria": []}
    rows = parsed["criteria"]
    expected = list(criterion_ids)
    if len(rows) != len(expected):
        return {"ok": False, "reason": "schema", "criteria": []}
    seen = set()
    clean = []
    for row in rows:
        if not isinstance(row, dict):
            return {"ok": False, "reason": "schema", "criteria": []}
        criterion_id = row.get("criterion_id")
        if not isinstance(criterion_id, str) or criterion_id not in expected or criterion_id in seen:
            return {"ok": False, "reason": "schema", "criteria": []}
        seen.add(criterion_id)
        if not isinstance(row.get("met"), bool):
            return {"ok": False, "reason": "schema", "criteria": []}
        evidence = row.get("evidence_quote")
        missing = row.get("missing_element")
        question = row.get("coaching_question")
        if not all(isinstance(value, str) for value in (evidence, missing, question)):
            return {"ok": False, "reason": "schema", "criteria": []}
        if any(PLACEHOLDER.search(value) for value in (evidence, missing, question)):
            return {"ok": False, "reason": "placeholder", "criteria": []}
        if row["met"]:
            if not evidence or evidence not in str(student_text):
                return {"ok": False, "reason": "evidence_not_in_response", "criteria": []}
            if missing:
                return {"ok": False, "reason": "schema", "criteria": []}
        else:
            if evidence:
                return {"ok": False, "reason": "schema", "criteria": []}
            if not missing.strip() or len(question.strip()) < 8:
                return {"ok": False, "reason": "schema", "criteria": []}
        if leaks_answer(missing + "\n" + question, exemplar_4):
            return {"ok": False, "reason": "answer_leak", "criteria": []}
        clean.append({
            "criterion_id": criterion_id,
            "met": row["met"],
            "evidence_quote": evidence,
            "missing_element": missing,
            "coaching_question": question,
        })
    return {"ok": True, "reason": "", "criteria": clean}


def review_model_output(content, lil_context) -> dict:
    if not lil_context:
        return {"ok": None, "reason": "not_requested", "criteria": []}
    return validate_ai_feedback(
        content or "",
        lil_context.get("student_response") or "",
        list(lil_context.get("criterion_ids") or []),
        lil_context.get("exemplar_4") or "",
    )


def screened_content(content, lil_context):
    """Drop model text that fails Tier 3. Returns (content, verdict)."""
    verdict = review_model_output(content, lil_context)
    if lil_context and verdict.get("ok") is False:
        return "", verdict
    return content if content is not None else "", verdict
