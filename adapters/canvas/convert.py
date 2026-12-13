"""Convert Canvas rubric JSON to a Rubric Pack and back.

Canvas does not store keyword signals, transfer prompts, or exemplars.
Imported packs are valid against the lab schema, and ``legacy.canvas`` records
that signals and exemplars are placeholders an instructor still has to author.
No network calls.
"""
from __future__ import annotations

import html
import re

LEVELS = ("0", "2", "4")


def strip_html(value) -> str:
    text = str(value or "")
    text = re.sub(r"(?is)<(script|style)\b.*?>.*?</\1>", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def submission_text(submission: dict) -> str:
    """Join Canvas ``body`` with attachment text already on the object.

    Canvas attachment records do not include file contents. ``text`` (or
    ``extracted_text``) is an optional local extension a future adapter can
    fill after an authorized download. This function does not download.
    """
    parts = []
    body = strip_html(submission.get("body"))
    if body:
        parts.append(body)
    for attachment in submission.get("attachments") or []:
        if not isinstance(attachment, dict):
            continue
        extracted = attachment.get("text")
        if not isinstance(extracted, str) or not extracted.strip():
            extracted = attachment.get("extracted_text")
        if isinstance(extracted, str) and extracted.strip():
            name = attachment.get("display_name") or attachment.get("filename") or "attachment"
            parts.append(str(name) + ":\n" + extracted.strip())
    return "\n\n".join(parts)


def _slug(value, used: set, prefix: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "_", str(value or "").lower()).strip("_")
    if not raw or not raw[0].isalpha():
        raw = prefix + "_" + (raw or "item")
    raw = raw[:60]
    base = raw
    number = 2
    while raw in used:
        raw = (base[:54] + "_" + str(number))[:64]
        number += 1
    used.add(raw)
    return raw


def _pack_id(title: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower()).strip("-")
    if not raw or not raw[0].isalnum():
        raw = "pack-" + raw
    if len(raw) < 2:
        raw = (raw + "-pack").strip("-")
    return raw[:64]


def _level_map(ratings: list) -> tuple[dict, dict, bool]:
    """Map Canvas ratings onto levels 0, 2, and 4.

    Exact point values 0, 2, and 4 win. Otherwise the lowest, middle, and
    highest ratings are placed on those anchors and ``synthesized`` is true
    when a slot had to be filled in.
    """
    cleaned = []
    for rating in ratings or []:
        if not isinstance(rating, dict):
            continue
        points = rating.get("points")
        if isinstance(points, bool) or not isinstance(points, (int, float)):
            continue
        cleaned.append(rating)
    by_points = {}
    for rating in cleaned:
        by_points[float(rating["points"])] = rating
    descriptions = {}
    rating_ids = {}
    synthesized = False
    if all(point in by_points for point in (0.0, 2.0, 4.0)):
        for level, point in (("0", 0.0), ("2", 2.0), ("4", 4.0)):
            rating = by_points[point]
            descriptions[level] = strip_html(rating.get("description") or rating.get("long_description")) or ("Level " + level)
            rating_ids[level] = "" if rating.get("id") is None else str(rating.get("id"))
        return descriptions, rating_ids, False
    ordered = sorted(cleaned, key=lambda rating: float(rating["points"]))
    slots = {"0": None, "2": None, "4": None}
    if ordered:
        slots["0"] = ordered[0]
        slots["4"] = ordered[-1]
        slots["2"] = ordered[len(ordered) // 2]
    for level in LEVELS:
        rating = slots[level]
        if rating is None:
            descriptions[level] = "Anchor " + level + " was not in the Canvas rubric."
            rating_ids[level] = ""
            synthesized = True
            continue
        text = strip_html(rating.get("description") or rating.get("long_description"))
        descriptions[level] = text or ("Level " + level)
        rating_ids[level] = "" if rating.get("id") is None else str(rating.get("id"))
        if float(rating["points"]) != float(level):
            synthesized = True
    return descriptions, rating_ids, synthesized


def _keyword(text: str) -> str:
    for token in re.findall(r"[A-Za-z]{4,}", text or ""):
        return token.lower()
    return "stated"


def canvas_to_pack(assignment: dict, rubric=None, rubric_settings=None, course=None) -> dict:
    """Build a Rubric Pack from a Canvas assignment payload.

    ``rubric`` defaults to ``assignment['rubric']``. ``course`` is stored for
    round-trip context and is not required.
    """
    if not isinstance(assignment, dict):
        raise TypeError("assignment must be an object")
    criteria = rubric if rubric is not None else assignment.get("rubric") or []
    if not isinstance(criteria, list) or not criteria:
        raise ValueError("Canvas rubric has no criteria")
    settings = rubric_settings if rubric_settings is not None else assignment.get("rubric_settings") or {}
    title = strip_html(settings.get("title") or assignment.get("name") or "Canvas rubric")
    description = strip_html(assignment.get("description") or settings.get("title") or title)
    if len(description) < 20:
        description = (description + " Imported from a Canvas rubric. Replace this prompt with the assignment students actually see.").strip()
    prompt = description if len(description) >= 20 else description + " Write a response that addresses every criterion."
    transfer = prompt + " Apply the same criteria in a new context the original prompt did not name."
    used_ids = set()
    pack_criteria = []
    id_map = {}
    rating_map = {}
    synthesized = False
    for criterion in criteria:
        if not isinstance(criterion, dict):
            continue
        source_id = "" if criterion.get("id") is None else str(criterion.get("id"))
        name = strip_html(criterion.get("description") or "Criterion")[:80]
        long_description = strip_html(criterion.get("long_description") or criterion.get("description") or name)
        if len(long_description) < 8:
            long_description = (long_description + " See the Canvas ratings.").strip()
        levels, rating_ids, level_synthesized = _level_map(criterion.get("ratings") or [])
        synthesized = synthesized or level_synthesized
        for level in LEVELS:
            if len(levels[level]) < 5:
                levels[level] = (levels[level] + " anchor").strip()
        criterion_id = _slug(name, used_ids, "criterion")
        signal_word = _keyword(levels["4"])
        signal_id = _slug(signal_word, set(), "signal")
        pack_criteria.append({
            "id": criterion_id,
            "name": name[:80] or "Criterion",
            "description": long_description[:400],
            "levels": levels,
            "required_signals": [{
                "id": signal_id,
                "label": "Imported cue",
                "kind": "keyword",
                "pattern": signal_word,
            }],
            "anti_patterns": [],
            "worked_micro_example": "A different setting would still name the missing piece in ordinary words.",
            "guiding_question": "What would a complete response add for this criterion?",
            "revision_nudge": "Add the part this criterion still does not show. Do not paste an answer from another example.",
            "fallback_feedback": "Use the approved criterion description. This import has not authored a coaching line yet.",
        })
        id_map[criterion_id] = source_id
        rating_map[criterion_id] = rating_ids
    if not pack_criteria:
        raise ValueError("Canvas rubric criteria were not objects")
    course_id = None if not isinstance(course, dict) else course.get("id")
    return {
        "schema_version": "1.0",
        "id": _pack_id(title),
        "title": title[:140],
        "domain": "canvas-import",
        "version": "0.1.0",
        "description": ("Imported from Canvas. Signals and exemplars are placeholders, not an instructor-authored pack. " + description)[:800],
        "initial_prompt": prompt[:2000],
        "transfer_prompt": transfer[:2000],
        "criteria": pack_criteria,
        "exemplars": {
            "0": "This weak placeholder does not address the Canvas criteria.",
            "2": "This partial placeholder names part of the task and leaves a gap.",
            "4": "This strong placeholder is not a real exemplar. Replace it before teaching.",
        },
        "legacy": {
            "signals": [],
            "canvas": {
                "course_id": course_id,
                "assignment_id": assignment.get("id"),
                "criterion_ids": id_map,
                "rating_ids": rating_map,
                "signals_authored": False,
                "exemplars_are_placeholders": True,
                "levels_synthesized": synthesized,
                "free_form_criterion_comments": bool(settings.get("free_form_criterion_comments")),
            },
        },
    }


def pack_to_canvas_rubric(pack: dict) -> dict:
    """Build the ``rubric`` array and ``rubric_settings`` Canvas returns."""
    if not isinstance(pack, dict) or not isinstance(pack.get("criteria"), list):
        raise TypeError("pack must include criteria")
    canvas_meta = ((pack.get("legacy") or {}).get("canvas") or {})
    id_map = canvas_meta.get("criterion_ids") or {}
    rating_map = canvas_meta.get("rating_ids") or {}
    criteria = []
    for criterion in pack["criteria"]:
        source_id = id_map.get(criterion["id"]) or criterion["id"]
        ratings = []
        for level, points in (("0", 0), ("2", 2), ("4", 4)):
            rating_id = (rating_map.get(criterion["id"]) or {}).get(level) or (str(source_id) + "_" + level)
            ratings.append({
                "id": rating_id,
                "description": criterion["levels"][level],
                "long_description": "",
                "points": points,
            })
        criteria.append({
            "id": source_id,
            "description": criterion["name"],
            "long_description": criterion["description"],
            "points": 4,
            "criterion_use_range": False,
            "ratings": ratings,
        })
    points_possible = 4 * len(criteria)
    return {
        "rubric": criteria,
        "rubric_settings": {
            "title": pack.get("title") or "Rubric",
            "points_possible": points_possible,
            "free_form_criterion_comments": bool(canvas_meta.get("free_form_criterion_comments", True)),
            "hide_score_total": False,
            "hide_points": False,
        },
    }


def build_draft_assessment(rows: list, comment: str) -> dict:
    """Outbound body for the Submissions API. Nothing is sent.

    Canvas accepts ``rubric_assessment[<criterion_id>][points]`` together with
    ``comment[text_comment]``. ``submission_comments`` repeats that comment in
    the shape SpeedGrader later returns, with ``group_comment`` false.
    """
    if not isinstance(comment, str) or not comment.strip():
        raise ValueError("A draft comment is required")
    assessment = {}
    for row in rows or []:
        if not isinstance(row, dict):
            raise TypeError("Each assessment row must be an object")
        criterion_id = row.get("criterion_id")
        if not isinstance(criterion_id, str) or not criterion_id:
            raise ValueError("criterion_id is required")
        points = row.get("points")
        if isinstance(points, bool) or not isinstance(points, (int, float)):
            raise ValueError("points must be a number")
        entry = {"points": points, "comments": str(row.get("comments") or "")}
        if row.get("rating_id"):
            entry["rating_id"] = str(row["rating_id"])
        assessment[criterion_id] = entry
    text = comment.strip()
    return {
        "rubric_assessment": assessment,
        "comment": {"text_comment": text},
        "submission_comments": [{"comment": text, "group_comment": False}],
    }
