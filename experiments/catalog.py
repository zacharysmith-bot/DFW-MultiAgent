"""Load Rubric Packs and the held-out benchmark. Stdlib only."""
from __future__ import annotations

import json
from pathlib import Path

from experiments.sample import stratified_sample

ROOT = Path(__file__).resolve().parents[1]
HELDOUT = ROOT / "benchmarks" / "heldout_v1"
PACK_DIRS = [
    HELDOUT / "packs",
    ROOT / "docs" / "data" / "rubric_packs",
]


def read_json(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_packs() -> dict:
    packs = {}
    for directory in PACK_DIRS:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.json")):
            if path.name in {"index.json", "schema.json"}:
                continue
            pack = read_json(path)
            if isinstance(pack, dict) and pack.get("schema_version") == "1.0" and pack.get("id"):
                packs[pack["id"]] = pack
    return packs


def load_heldout() -> dict:
    responses = read_json(HELDOUT / "responses.json")
    explanations = read_json(HELDOUT / "explanations.json")
    students = read_json(HELDOUT / "loop_students.json")
    bank = read_json(HELDOUT / "concept_bank.json")
    return {
        "responses": responses["items"],
        "explanations": explanations["items"],
        "students": students["items"],
        "concepts": bank["criteria"],
        "labels_status": responses.get("labels_status"),
        "approved_by": responses.get("approved_by"),
        "approved_on": responses.get("approved_on"),
    }


def concepts_for(bank: dict, pack_id: str, criterion_id: str) -> list:
    return list((bank.get(pack_id) or {}).get(criterion_id) or [])


def weakest_level(item: dict) -> str:
    order = {"0": 0, "2": 1, "4": 2}
    levels = [str(value) for value in (item.get("gold") or {}).values()]
    if not levels:
        return "none"
    return min(levels, key=lambda level: order.get(level, 9))


def take_responses(items, limit, seed: int) -> list:
    return stratified_sample(items, limit, weakest_level, seed, ("0", "2", "4"))


def take_explanations(items, limit, seed: int) -> list:
    return stratified_sample(items, limit, lambda item: str(item.get("label") or ""), seed, ("correct", "incorrect", "ambiguous"))


def take_students(items, limit, seed: int) -> list:
    return stratified_sample(items, limit, lambda item: str(item.get("profile") or ""), seed, ("weak", "partial", "strong", "stuck"))


def weakest_criterion(item: dict) -> str:
    order = {"0": 0, "2": 1, "4": 2}
    chosen = None
    chosen_rank = 99
    for criterion_id, level in item["gold"].items():
        rank = order.get(str(level), 99)
        if chosen is None or rank < chosen_rank:
            chosen = criterion_id
            chosen_rank = rank
    return chosen or next(iter(item["gold"]))


def loop_plan(student: dict) -> list:
    """Deterministic attempt plan. Student text is never produced by the model."""
    steps = []
    attempts = list(student.get("attempts") or [])[:3]
    for index, attempt in enumerate(attempts):
        steps.append({"kind": "score", "attempt": index})
        gold = {key: str(value) for key, value in (attempt.get("gold") or {}).items()}
        mastered = bool(gold) and all(level == "4" for level in gold.values())
        if mastered:
            steps.append({"kind": "mastered", "attempt": index})
            break
        has_next = index + 1 < len(attempts)
        if has_next:
            steps.append({"kind": "feedback", "attempt": index})
        else:
            steps.append({"kind": "escalate", "attempt": index})
            break
    return steps


def estimate_calls(heldout: dict, models: list[str], suites: set[str], limit: int | None, seed: int = 7,
                   samples: int = 1, conditions: list | None = None) -> dict:
    if limit is not None and limit <= 0:
        limit = None
    responses = take_responses(heldout["responses"], limit, seed)
    explanations = take_explanations(heldout["explanations"], limit, seed)
    students = take_students(heldout["students"], limit, seed)
    per_model = {"scoring": 0, "feedback": 0, "verification": 0, "loop": 0}
    if "scoring" in suites:
        per_model["scoring"] = len(responses)
    if "feedback" in suites:
        per_model["feedback"] = len(responses)
    if "verification" in suites:
        per_model["verification"] = len(explanations)
    if "loop" in suites:
        per_model["loop"] = sum(
            1 for student in students for step in loop_plan(student) if step["kind"] in {"score", "feedback"}
        )
    model_calls = sum(per_model.values())
    specs = conditions or [{"name": model, "model": model, "samples": samples} for model in models]
    per_condition = []
    total = 0
    other = per_model["scoring"] + per_model["feedback"] + per_model["loop"]
    for spec in specs:
        repeats = max(1, int(spec.get("samples") or 1))
        calls = other + per_model["verification"] * repeats
        total += calls
        per_condition.append({
            "name": spec.get("name") or spec.get("model"),
            "model": spec.get("model"),
            "samples": repeats,
            "calls": calls,
        })
    return {
        "models": list(models) if models else [spec.get("model") for spec in specs],
        "suites": sorted(suites),
        "limit": limit,
        "seed": seed,
        "sampling": "stratified" if limit else "full",
        "per_model": per_model,
        "per_condition": per_condition,
        "model_calls_each": model_calls,
        "model_calls_total": total,
        "baseline_model_calls": 0,
        "ensemble_extra_calls": 0,
        "note": (
            "Scoring and feedback are one call per response. Verification is one call per explanation, "
            "times samples when a condition asks for self-consistency. "
            "A positive limit is a seeded stratified sample, not the first rows: explanations cover "
            "correct, incorrect, and ambiguous, responses cover rubric levels 0, 2, and 4, and students "
            "cover weak, partial, strong, and stuck. "
            "The loop scores each authored attempt and asks for feedback only when the authored gold "
            "level is not yet 4 and another authored attempt exists. The ensemble reuses verification calls. "
            "The deterministic baseline makes no model calls. "
            "Truncation fallback and JSON repair are extra calls and are not in this count. "
            "num_ctx is sent to Ollama native /api/chat. The OpenAI-compatible route ignores it."
        ),
    }
