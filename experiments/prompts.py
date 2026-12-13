"""Prompt text for the four narrow jobs."""
from __future__ import annotations

SYSTEM = (
    "You are a careful grader in a formative learning study. "
    "Return one JSON object and no other text. "
    "Do not invent requirements that are not in the criterion or the approved concept. "
    "Quotes must be copied exactly from the student response, including capitalization."
)


def _response_block(text: str) -> str:
    return "STUDENT_RESPONSE_START\n" + str(text) + "\nSTUDENT_RESPONSE_END"


def scoring_messages(pack: dict, item: dict) -> list:
    lines = [
        "JOB: scoring",
        "Score every criterion. level must be \"0\", \"2\", or \"4\".",
        "evidence_quote must be an exact substring of the student response.",
        "missing_element states what is absent. Use an empty string when the level is \"4\".",
        "Return {\"criteria\": [{\"criterion_id\", \"level\", \"evidence_quote\", \"missing_element\"}]}.",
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
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def feedback_messages(pack: dict, item: dict, criterion: dict, concepts: list) -> list:
    lines = [
        "JOB: feedback",
        "Choose one approved concept for this criterion and write a short coaching message.",
        "The message must include evidence_quote exactly, must not reveal a full answer, and must not add a new requirement.",
        "Return {\"criterion_id\", \"concept_id\", \"evidence_quote\", \"message\"}.",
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
        "Classify the explanation of this finance or economics idea.",
        "label must be \"correct\", \"incorrect\", or \"ambiguous\".",
        "Use ambiguous when the wording is incomplete, quoted without endorsement, or true only under an unstated assumption.",
        "Use incorrect when the claim contradicts the standard principle, including a negated true claim.",
        "Do not accept a claim just because it sounds confident.",
        "Return {\"label\": \"correct\" | \"incorrect\" | \"ambiguous\"}.",
        "Domain: " + item["domain"],
        "EXPLANATION_START",
        item["explanation"],
        "EXPLANATION_END",
    ]
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "\n".join(lines)}]


def repair_messages(previous: str) -> list:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "JOB: repair\nThe previous reply was not valid JSON. Return only the JSON object, with the same fields.\n\n" + previous[:4000]},
    ]
