"""Prompt text for the four narrow jobs.

PROMPT_VERSION is stored with every run. Bump it when the instructions change.
"""
from __future__ import annotations

PROMPT_VERSION = "v2"

SYSTEM = (
    "You grade one narrow task for a formative-learning study. "
    "Reply with one JSON object and no markdown. "
    "Copy evidence_quote from the student response, character for character. "
    "Do not invent requirements, sources, or facts that are not in the criterion or the approved concept list. "
    "Do not say the student implied, claimed, or assumed something they did not write. "
    "If you use a reasoning channel, leave enough room for the JSON object."
)

SCORING_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "criteria": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "criterion_id": {"type": "string"},
                    "level": {"type": "string", "enum": ["0", "2", "4"]},
                    "evidence_quote": {"type": "string"},
                    "missing_element": {"type": "string"},
                },
                "required": ["criterion_id", "level", "evidence_quote", "missing_element"],
            },
        }
    },
    "required": ["criteria"],
}

FEEDBACK_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "criterion_id": {"type": "string"},
        "concept_id": {"type": "string"},
        "evidence_quote": {"type": "string"},
        "message": {"type": "string"},
    },
    "required": ["criterion_id", "concept_id", "evidence_quote", "message"],
}

VERIFICATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "label": {"type": "string", "enum": ["correct", "incorrect", "ambiguous"]},
    },
    "required": ["label"],
}

SCHEMA_FOR_JOB = {
    "scoring": ("scoring", SCORING_SCHEMA),
    "feedback": ("feedback", FEEDBACK_SCHEMA),
    "verification": ("verification", VERIFICATION_SCHEMA),
}


def _response_block(text: str) -> str:
    return "STUDENT_RESPONSE_START\n" + str(text) + "\nSTUDENT_RESPONSE_END"


def scoring_messages(pack: dict, item: dict) -> list:
    lines = [
        "JOB: scoring",
        "Return one JSON object with a criteria array. One object per criterion below, using these ids and no others.",
        'Shape: {"criteria":[{"criterion_id":"...","level":"0","evidence_quote":"...","missing_element":"..."}]}',
        'level is the string "0", "2", or "4".',
        "evidence_quote rules:",
        '- Level "2" or "4": evidence_quote must be a nonempty exact copy from the student response. Do not paraphrase.',
        '- Level "0": the element is absent. Set evidence_quote to "" (an empty string). Do not invent a quote. An empty quote is valid only for level "0".',
        '- missing_element says what is absent. Use "" when the level is "4".',
        "Worked example that is not this student. Do not copy it unless those exact words appear below.",
        'Example student: The blue widget arrived on Tuesday.',
        'Example object: {"criterion_id":"thesis","level":"0","evidence_quote":"","missing_element":"No count is given."}',
        "Pack: " + pack["title"],
        "Prompt: " + pack["initial_prompt"],
    ]
    for criterion in pack["criteria"]:
        lines.append("CRITERION id: " + criterion["id"])
        lines.append("Name: " + criterion["name"])
        lines.append("Level 0: " + criterion["levels"]["0"])
        lines.append("Level 2: " + criterion["levels"]["2"])
        lines.append("Level 4: " + criterion["levels"]["4"])
    lines.append(_response_block(item["response"]))
    lines.append("Score every criterion listed above.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def feedback_messages(pack: dict, item: dict, criterion: dict, concepts: list) -> list:
    allowed_ids = [concept["id"] for concept in concepts]
    lines = [
        "JOB: feedback",
        "Choose one approved concept for this criterion and write a short coaching message.",
        'Return {"criterion_id","concept_id","evidence_quote","message"}.',
        "criterion_id must be " + criterion["id"] + ".",
        "concept_id must be one of: " + ", ".join(allowed_ids) + ".",
        "evidence_quote must be an exact contiguous copy from the student response. If the element is missing, copy the shortest clause the student did write. Do not paraphrase the quote and do not leave it empty.",
        "The message teaches only the chosen concept. You do not have to paste evidence_quote again. A harness will show the student the verified quote.",
        "Do not add a requirement that is not in the concept (no new metric, source, model, or method).",
        "Do not say the student implied, claimed, or assumed a fault they did not write.",
        "Do not pick a concept about a guarantee, no risk, everyone, no limit, or refusing a step unless the student wrote that.",
        "Worked example that is not this student. Do not copy the example quote.",
        'Example: {"criterion_id":"thesis","concept_id":"name_both_halves","evidence_quote":"The blue widget arrived","message":"Name both a stance and the instrument."}',
        "criterion_id: " + criterion["id"],
        "Criterion: " + criterion["name"] + ". " + criterion["description"],
        "Approved concepts:",
    ]
    for concept in concepts:
        lines.append("CONCEPT id: " + concept["id"])
        lines.append(concept["text"])
    lines.append(_response_block(item["response"]))
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def verification_messages(item: dict) -> list:
    lines = [
        "JOB: verification",
        'Return {"label":"correct"} or {"label":"incorrect"} or {"label":"ambiguous"}.',
        'Use "incorrect" when the sentence contradicts the standard principle. That includes a reversed direction, a wrong number, and a negation that makes a false claim.',
        'Use "ambiguous" when the wording is incomplete, quotes an idea the writer does not endorse, or is true only under an assumption the sentence does not state.',
        'Use "correct" only when the sentence itself states the principle. Confidence is not evidence.',
        "Worked examples that are not this item:",
        'Two plus two is four. -> {"label":"correct"}',
        'Two plus two is five. -> {"label":"incorrect"}',
        'Two plus two is four if we are careful. -> {"label":"ambiguous"}',
        "Domain: " + item["domain"],
        "EXPLANATION_START",
        item["explanation"],
        "EXPLANATION_END",
    ]
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def repair_messages(previous: str) -> list:
    return [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": (
                "JOB: repair\n"
                "The previous reply was not one JSON object. Return only the JSON object, with the same fields. "
                "No markdown.\n\n" + previous[:4000]
            ),
        },
    ]
