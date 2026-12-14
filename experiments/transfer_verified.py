"""Solve-and-repair transfer questions.

The model writes a plain question and its own answer. A second call sees
only the question and solves it. One repair is allowed. A question that
still fails is marked for the instructor and is not shown to a student.

The free-form ``transfer_questions`` stage and the rigid
``transfer_questions_computed`` stage are not changed here.
"""
from __future__ import annotations

import csv
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

_ABSOLUTE = re.compile(r"\b(?:always|never)\b", re.IGNORECASE)
_COURSE = re.compile(r"syllabus|in this course|in our class", re.IGNORECASE)
_RIGHT_RATE = re.compile(r"\bthe right (?:discount )?rate\b", re.IGNORECASE)
_ASK = re.compile(r"\?|\b(?:compute|calculate|find|what|how\s+much|determine)\b", re.IGNORECASE)
_ANSWER_LINE = re.compile(r"(?im)^\s*(?:final\s+)?answer\s*:\s*")
_QUESTION_LINE = re.compile(r"(?im)^\s*question\s*:\s*")
_NUMBER = re.compile(
    r"(?<![\d.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s*(%|percent\b|percentage\b))?"
    r"(?:\s*(million|billion)\b)?",
    re.IGNORECASE,
)

STATUS_FIRST = "accepted_first_try"
STATUS_REPAIR = "accepted_after_repair"
STATUS_ESCALATED = "ESCALATED_TO_INSTRUCTOR"
_NEAR_COPY = 0.97

_GATE_TEXT = {
    "empty": "The question is empty.",
    "no_ask": "The question does not ask the student to compute or decide anything.",
    "answer_leaked": "The question gives away the answer.",
    "copies_source": "The question copies the original source sentence.",
    "near_copy": "The question is a near-copy of the original item.",
    "missing_number": "The question needs a number and does not have one.",
    "missing_answer": "The answer line is empty.",
    "absolute_wording": "The question uses always or never.",
    "course_context": "The question mentions a course or a syllabus.",
    "rate_without_problem": "The question asks for the right rate without stating the problem.",
}

WRITE_SYSTEM = (
    "You write one new practice question the way a teacher would. "
    "Use a different scenario and different numbers from the original item. "
    "End with an explicit question for the student. "
    "Do not put the answer in the question. Do not copy the original wording. "
    "Do not use the words always or never. Do not mention a course or a syllabus. "
    "Reply in exactly this form:\n"
    "QUESTION:\n"
    "<the question>\n"
    "ANSWER:\n"
    "<the final answer. If it is a number, include the units. If it is a decision such as yes, no, higher, or lower, give that short answer.>"
)

REPAIR_SYSTEM = (
    "Revise one practice question. "
    "The question must ask the student something, must not reveal the answer, and must not copy the original item. "
    "Reply in exactly this form:\n"
    "QUESTION:\n"
    "<the corrected question>\n"
    "ANSWER:\n"
    "<the corrected final answer, with units when it is a number>"
)

SOLVE_SYSTEM = (
    "Solve the question. Reply with the final answer only. "
    "If it is a number, include the units. If it is not a number, give a short answer."
)

JUDGE_SYSTEM = "Do these two answers state the same idea? Reply yes or no."


def _folded(text: str) -> str:
    return " ".join(str(text or "").lower().split())


def parse_numbers(text: str) -> list[dict]:
    """Numbers in reading order. Percent stays as written (5 percent is 5, not 0.05)."""
    found = []
    for match in _NUMBER.finditer(str(text or "")):
        value = float(match.group(1).replace(",", ""))
        scale = (match.group(3) or "").lower()
        if scale == "million":
            value *= 1000000
        elif scale == "billion":
            value *= 1000000000
        found.append({"value": value, "percent": bool(match.group(2))})
    return found


def _within(left: float, right: float) -> bool:
    diff = abs(left - right)
    if diff <= 0.01 + 1e-9:
        return True
    scale = max(abs(left), abs(right))
    if scale == 0:
        return True
    return diff / scale <= 0.01 + 1e-9


def _can_fold_percent(left: float, right: float) -> bool:
    big = max(abs(left), abs(right))
    small = min(abs(left), abs(right))
    return small < 1 and 1 < big <= 100


def numbers_close(left: dict, right: dict) -> bool:
    pairs = [(left["value"], right["value"])]
    if left["percent"] and not right["percent"]:
        pairs.append((left["value"] / 100.0, right["value"]))
    elif right["percent"] and not left["percent"]:
        pairs.append((left["value"], right["value"] / 100.0))
    elif not left["percent"] and not right["percent"] and _can_fold_percent(left["value"], right["value"]):
        pairs.append((left["value"] / 100.0, right["value"]))
        pairs.append((left["value"], right["value"] / 100.0))
    return any(_within(one, other) for one, other in pairs)


def numbers_agree(left: str, right: str) -> bool:
    parsed_left = parse_numbers(left)
    parsed_right = parse_numbers(right)
    if not parsed_left or not parsed_right:
        return False
    return numbers_close(parsed_left[-1], parsed_right[-1])


def is_qualitative(item: dict) -> bool:
    """True when the gold answer has no number. Those items are model-judged."""
    from experiments.heldout_v2 import expected_answer

    for value in expected_answer(item).values():
        if isinstance(value, bool):
            continue
        if isinstance(value, (int, float)):
            return False
        if parse_numbers(str(value)):
            return False
    return True


def is_quantitative(item: dict) -> bool:
    return not is_qualitative(item)


def planned_calls(items: list[dict]) -> int:
    """First-try calls. A repair repeats the solve, and the judge when the answer is not numeric."""
    total = 0
    for item in items:
        total += 3 if is_qualitative(item) else 2
    return total


def parse_qa(text: str) -> tuple[str, str]:
    raw = str(text or "").strip()
    if raw.startswith("{") or raw.startswith("```"):
        body = raw
        if body.startswith("```"):
            body = re.sub(r"^```(?:json)?\s*", "", body)
            body = re.sub(r"\s*```$", "", body)
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict):
            question = payload.get("question") or payload.get("QUESTION") or ""
            answer = payload.get("answer") or payload.get("ANSWER") or ""
            if str(question).strip() or str(answer).strip():
                return str(question).strip(), str(answer).strip()
    match = None
    for candidate in _ANSWER_LINE.finditer(raw):
        match = candidate
    if match is not None:
        answer = raw[match.end():].strip()
        question = _QUESTION_LINE.sub("", raw[:match.start()]).strip()
        return question, answer
    if "?" in raw:
        head, tail = raw.rsplit("?", 1)
        question = _QUESTION_LINE.sub("", head).strip() + "?"
        return question.strip(), tail.strip()
    return _QUESTION_LINE.sub("", raw).strip(), ""


def parse_yes(text: str) -> bool:
    folded = _folded(text)
    if folded.startswith("yes"):
        return True
    if folded.startswith("no"):
        return False
    has_yes = re.search(r"\byes\b", folded) is not None
    has_no = re.search(r"\bno\b", folded) is not None
    return has_yes and not has_no


def _copies_source(item: dict, question: str) -> bool:
    source = _folded(item.get("source_explanation") or "")
    return bool(source) and source in _folded(question)


def _hashed(text: str) -> str:
    return re.sub(r"\d+(?:\.\d+)?", "#", _folded(text))


def _near_copy(item: dict, question: str) -> bool:
    folded = _folded(question)
    gold = _folded(item.get("gold_question") or "")
    source = _folded(item.get("source_explanation") or "")
    if gold and (gold in folded or folded in gold):
        return True
    if source and folded and folded in source:
        return True
    hashed = _hashed(question)
    for original in (item.get("gold_question") or "", item.get("source_explanation") or ""):
        if not str(original).strip():
            continue
        if SequenceMatcher(None, hashed, _hashed(original)).ratio() >= _NEAR_COPY:
            return True
    return False


def answer_leaked(question: str, answer: str) -> bool:
    numbers = parse_numbers(answer)
    if numbers:
        final = numbers[-1]
        for found in parse_numbers(question):
            if numbers_close(final, found):
                return True
    phrase = _folded(answer).strip(" .")
    if len(phrase) >= 12 and phrase in _folded(question):
        return True
    return False


def sanity_gates(item: dict, question: str, answer: str) -> list[str]:
    problems = []
    text = str(question or "").strip()
    if not text:
        problems.append("empty")
    else:
        if _ASK.search(text) is None:
            problems.append("no_ask")
        if _ABSOLUTE.search(text):
            problems.append("absolute_wording")
        if _COURSE.search(text):
            problems.append("course_context")
        if _RIGHT_RATE.search(text):
            problems.append("rate_without_problem")
        if _copies_source(item, text):
            problems.append("copies_source")
        if _near_copy(item, text):
            problems.append("near_copy")
        if is_quantitative(item) and not parse_numbers(text):
            problems.append("missing_number")
    if not str(answer or "").strip():
        problems.append("missing_answer")
    elif answer_leaked(text, answer):
        problems.append("answer_leaked")
    return problems


def write_messages(item: dict) -> list[dict]:
    return [
        {"role": "system", "content": WRITE_SYSTEM},
        {
            "role": "user",
            "content": (
                "Item id: " + item["id"] + "\n"
                "Concept: " + item["concept_id"] + "\n"
                "Topic: " + item["topic"] + "\n"
                "Student's misconception: " + item["diagnosis"] + "\n"
                "Original question, for context only. Write a different scenario. Do not copy it:\n"
                + item.get("gold_question", "") + "\n"
                "Source sentence to avoid copying:\n"
                + item.get("source_explanation", "")
            ),
        },
    ]


def solve_messages(question: str) -> list[dict]:
    return [
        {"role": "system", "content": SOLVE_SYSTEM},
        {"role": "user", "content": question},
    ]


def judge_messages(model_answer: str, blind_answer: str) -> list[dict]:
    return [
        {"role": "system", "content": JUDGE_SYSTEM},
        {
            "role": "user",
            "content": "First answer:\n" + model_answer + "\n\nSecond answer:\n" + blind_answer,
        },
    ]


def failure_reason(attempt: dict) -> str:
    lines = [_GATE_TEXT[code] for code in attempt["gates"] if code in _GATE_TEXT]
    if attempt.get("compared") and not attempt["answers_agreed"]:
        blind = str(attempt.get("blind_answer") or "").strip()
        if blind:
            lines.append("The independent solve does not match the answer. Independent solve: " + blind)
        else:
            lines.append("The independent solve does not match the answer.")
    if not lines:
        lines.append("The question did not pass.")
    return " ".join(lines)


def repair_messages(item: dict, attempt: dict, reason: str) -> list[dict]:
    blind = str(attempt.get("blind_answer") or "").strip() or "(no independent solve)"
    return [
        {"role": "system", "content": REPAIR_SYSTEM},
        {
            "role": "user",
            "content": (
                "Item id: " + item["id"] + "\n"
                "Concept: " + item["concept_id"] + "\n"
                "Student's misconception: " + item["diagnosis"] + "\n"
                "Source sentence to avoid copying:\n"
                + item.get("source_explanation", "") + "\n"
                "Your question:\n" + attempt.get("question", "") + "\n"
                "Your answer:\n" + attempt.get("model_answer", "") + "\n"
                "Independent solve, which saw only the question:\n" + blind + "\n"
                "What failed:\n" + reason + "\n"
                "Write a corrected question and answer."
            ),
        },
    ]


def _attempt(item: dict, question: str, answer: str, once) -> dict:
    qualitative = is_qualitative(item)
    gates = sanity_gates(item, question, answer)
    blind = ""
    agreed = False
    compared = False
    if question.strip():
        blind = once("solve", solve_messages(question)).strip()
    if not gates:
        compared = True
        if qualitative:
            agreed = parse_yes(once("judge", judge_messages(answer, blind)))
        else:
            agreed = numbers_agree(answer, blind)
    return {
        "question": question,
        "model_answer": answer,
        "blind_answer": blind,
        "gates": gates,
        "answers_agreed": agreed,
        "compared": compared,
    }


def run_verified_item(item: dict, ask) -> dict:
    """``ask(kind, messages)`` returns ``{content, latency_ms, error}`` or plain text."""
    calls = []

    def once(kind: str, messages: list[dict]) -> str:
        result = ask(kind, messages)
        if not isinstance(result, dict):
            result = {"content": result}
        content = str(result.get("content") or "")
        calls.append({
            "role": kind,
            "latency_ms": int(result.get("latency_ms") or 0),
            "content": content,
            "error": str(result.get("error") or ""),
        })
        return content

    question, answer = parse_qa(once("write", write_messages(item)))
    first = _attempt(item, question, answer, once)
    repair = None
    final = first
    passed = not first["gates"] and first["answers_agreed"]
    if not passed:
        reason = failure_reason(first)
        revised_question, revised_answer = parse_qa(once("repair", repair_messages(item, first, reason)))
        final = _attempt(item, revised_question, revised_answer, once)
        repair = {
            "reason": reason,
            "question": final["question"],
            "model_answer": final["model_answer"],
            "blind_answer": final["blind_answer"],
            "gates": final["gates"],
            "answers_agreed": final["answers_agreed"],
        }
        passed = not final["gates"] and final["answers_agreed"]
    if passed and repair is None:
        status = STATUS_FIRST
    elif passed:
        status = STATUS_REPAIR
    else:
        status = STATUS_ESCALATED
    return {
        "item_id": item["id"],
        "concept_id": item.get("concept_id") or "",
        "status": status,
        "model_judged": is_qualitative(item),
        "question": final["question"],
        "model_answer": final["model_answer"],
        "blind_answer": final["blind_answer"],
        "gates": final["gates"],
        "answers_agreed": final["answers_agreed"],
        "first_attempt": {
            "question": first["question"],
            "model_answer": first["model_answer"],
            "blind_answer": first["blind_answer"],
            "gates": first["gates"],
            "answers_agreed": first["answers_agreed"],
        },
        "repair": repair,
        "calls": calls,
    }


def summarize_verified(records: list[dict], spec: dict) -> dict:
    latencies = [int(call.get("latency_ms") or 0) for row in records for call in row.get("calls") or []]
    mean = round(sum(latencies) / len(latencies), 1) if latencies else 0
    return {
        "condition": spec.get("name") or "",
        "model": spec.get("model") or "",
        "accepted_first_try": sum(1 for row in records if row.get("status") == STATUS_FIRST),
        "accepted_after_repair": sum(1 for row in records if row.get("status") == STATUS_REPAIR),
        "escalated": sum(1 for row in records if row.get("status") == STATUS_ESCALATED),
        "total_calls": len(latencies),
        "mean_latency_ms": mean,
        "items": len(records),
        "model_judged_items": sum(1 for row in records if row.get("model_judged")),
    }


def render_summary(summary: dict) -> str:
    lines = [
        "# Verified transfer questions",
        "",
        "Condition: " + str(summary.get("condition") or "") + ". Model: " + str(summary.get("model") or "") + ".",
        "",
        "Accepted on the first try: " + str(summary["accepted_first_try"]) + ".",
        "Accepted after one repair: " + str(summary["accepted_after_repair"]) + ".",
        "Escalated to the instructor: " + str(summary["escalated"]) + ".",
        "Model calls: " + str(summary["total_calls"]) + ".",
        "Mean latency: " + str(summary["mean_latency_ms"]) + " ms.",
        "",
        "Items whose answer is not numeric were compared by a judge call to the same model. That count is "
        + str(summary["model_judged_items"]) + ".",
        "Escalated items are not shown to a student.",
        "",
    ]
    return "\n".join(lines)


def render_review(records: list[dict], summary: dict) -> str:
    accepted = [row for row in records if row.get("status") in {STATUS_FIRST, STATUS_REPAIR}]
    lines = [
        "# Accepted transfer questions for hand review",
        "",
        "Check these for false accepts: a bad question that this stage accepted. "
        "Escalated items are omitted. They are not shown to a student.",
        "",
        "Accepted on the first try: " + str(summary["accepted_first_try"])
        + ". Accepted after repair: " + str(summary["accepted_after_repair"])
        + ". Escalated: " + str(summary["escalated"]) + ".",
        "",
    ]
    for row in accepted:
        judged = "yes" if row.get("model_judged") else "no"
        lines.extend([
            "## " + str(row.get("item_id") or ""),
            "",
            "Concept: " + str(row.get("concept_id") or "") + ". Status: " + str(row.get("status") or "")
            + ". Model-judged: " + judged + ".",
            "",
            "Question: " + str(row.get("question") or ""),
            "",
            "Model answer: " + str(row.get("model_answer") or ""),
            "",
            "Blind answer: " + str(row.get("blind_answer") or ""),
            "",
        ])
    return "\n".join(lines)


def write_verified_outputs(directory: Path, records: list[dict], spec: dict) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "raw.jsonl").open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    summary = summarize_verified(records, spec)
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (directory / "summary.md").write_text(render_summary(summary), encoding="utf-8")
    accepted = [row for row in records if row.get("status") in {STATUS_FIRST, STATUS_REPAIR}]
    with (directory / "review.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["item_id", "concept", "question", "model_answer", "blind_answer", "status", "model_judged"])
        for row in accepted:
            writer.writerow([
                row.get("item_id") or "",
                row.get("concept_id") or "",
                row.get("question") or "",
                row.get("model_answer") or "",
                row.get("blind_answer") or "",
                row.get("status") or "",
                "yes" if row.get("model_judged") else "no",
            ])
    (directory / "review.md").write_text(render_review(records, summary), encoding="utf-8")
    return summary


def plain_model_call(args, spec, messages, api_key, job, seed=None) -> dict:
    """One completion with no JSON mode and no schema. ``job`` is recorded by the caller."""
    from experiments.client import chat
    from experiments.settings import transport_for

    del job
    return chat(
        args.base_url,
        spec["model"],
        messages,
        temperature=float(spec.get("temperature") if spec.get("temperature") is not None else 0),
        seed=args.seed if seed is None else seed,
        timeout=float(spec.get("timeout") or args.timeout),
        api_key=api_key or "",
        retries=int(args.retries),
        json_mode=False,
        max_tokens=spec.get("max_tokens"),
        num_ctx=spec.get("num_ctx"),
        thinking=spec.get("thinking"),
        json_schema=None,
        schema_name="reply",
        transport=transport_for(args.base_url, spec.get("api") or getattr(args, "api", "auto")),
    )
