"""Build summary.json and summary.md from raw JSONL records."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from experiments.metrics import (
    exact_agreement,
    quadratic_weighted_kappa,
    rate,
    verification_counts,
    within_one_agreement,
    ensemble_label,
)


def load_jsonl(path: Path) -> list:
    if not path.is_file():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _round(value):
    if value is None:
        return None
    return round(float(value), 4)


def _models(records, remote_models):
    found = []
    for name in ["baseline", *remote_models]:
        if any(row.get("model") == name for row in records) and name not in found:
            found.append(name)
    for row in records:
        if row.get("model") not in found:
            found.append(row["model"])
    return found


def _scoring_row(records) -> dict:
    json_ok = [row for row in records if row.get("ok")]
    pairs = []
    quote_hits = 0
    quote_total = 0
    for row in json_ok:
        for criterion in row.get("criteria") or []:
            pairs.append((str(criterion.get("gold")), str(criterion.get("level"))))
            quote_total += 1
            if criterion.get("quote_valid"):
                quote_hits += 1
    return {
        "n": len(records),
        "json_validity": _round(rate(len(json_ok), len(records))),
        "quote_validity": _round(rate(quote_hits, quote_total)),
        "exact_agreement": _round(exact_agreement(pairs)),
        "within_one_agreement": _round(within_one_agreement(pairs)),
        "quadratic_weighted_kappa": _round(quadratic_weighted_kappa(pairs)),
    }


def _feedback_row(records) -> dict:
    valid = sum(1 for row in records if row.get("ok"))
    fallback = sum(1 for row in records if row.get("delivered_source") == "fallback")
    return {
        "n": len(records),
        "valid_output_rate": _round(rate(valid, len(records))),
        "fallback_rate": _round(rate(fallback, len(records))),
    }


def _verification_row(records) -> dict:
    counts = verification_counts([(row.get("gold"), row.get("label") or "abstain") for row in records])
    counts["false_accept_rate"] = _round(counts["false_accept_rate"])
    counts["abstention_rate"] = _round(counts["abstention_rate"])
    counts["recall_correct"] = _round(counts["recall_correct"])
    counts["json_validity"] = _round(rate(sum(1 for row in records if row.get("ok")), len(records)))
    return counts


def _loop_row(records) -> dict:
    students = {}
    for row in records:
        students.setdefault(row.get("student_id"), []).append(row)
    mastered = 0
    attempts = []
    escalations = 0
    invalid = 0
    feedback = []
    for events in students.values():
        outcome = next((row for row in events if row.get("outcome") in {"mastered", "escalate"}), None)
        if outcome and outcome["outcome"] == "mastered":
            mastered += 1
            attempts.append(int(outcome.get("attempts_used") or 0))
        elif outcome:
            escalations += 1
        invalid += sum(1 for row in events if row.get("invalid_reached"))
        feedback.extend(row for row in events if row.get("step") == "feedback")
    fallback = sum(1 for row in feedback if row.get("delivered_source") == "fallback")
    return {
        "n": len(students),
        "mastery_rate": _round(rate(mastered, len(students))),
        "mean_attempts_to_mastery": _round(statistics.fmean(attempts)) if attempts else None,
        "escalations": escalations,
        "invalid_feedback_reached": invalid,
        "feedback_fallback_rate": _round(rate(fallback, len(feedback))),
    }


def _latency_row(records) -> dict:
    samples = [int(row["latency_ms"]) for row in records if row.get("model_called") and row.get("latency_ms") is not None]
    if not samples:
        return {"calls": 0, "mean_ms": None, "p50_ms": None}
    ordered = sorted(samples)
    midpoint = ordered[(len(ordered) - 1) // 2]
    return {"calls": len(samples), "mean_ms": int(statistics.fmean(samples)), "p50_ms": int(midpoint)}


def _ensemble(records, judges: list[str]) -> dict | None:
    if len(judges) < 2:
        return None
    by_item = {}
    gold = {}
    for row in records:
        if row.get("model") not in judges:
            continue
        by_item.setdefault(row["item_id"], {})[row["model"]] = row.get("label") or "abstain"
        gold[row["item_id"]] = row.get("gold")
    rows = []
    for item_id, votes_by_model in by_item.items():
        votes = [votes_by_model.get(judge, "abstain") for judge in judges]
        rows.append((gold.get(item_id), ensemble_label(votes)))
    counts = verification_counts(rows)
    counts["false_accept_rate"] = _round(counts["false_accept_rate"])
    counts["abstention_rate"] = _round(counts["abstention_rate"])
    counts["recall_correct"] = _round(counts["recall_correct"])
    counts["judges"] = judges
    counts["rule"] = "Accept correct only when at least 2 judges say correct and none say incorrect."
    return counts


def build_summary(records: list, plan: dict, remote_models: list[str], meta: dict) -> dict:
    judges = [model for model in remote_models if model != "baseline"][:3]
    models = _models(records, remote_models)
    scoring, feedback, verification, loop, latency = [], [], [], [], []
    for model in models:
        mine = [row for row in records if row.get("model") == model]
        scoring_rows = [row for row in mine if row.get("job") == "scoring"]
        feedback_rows = [row for row in mine if row.get("job") == "feedback"]
        verification_rows = [row for row in mine if row.get("job") == "verification"]
        loop_rows = [row for row in mine if row.get("job") == "loop"]
        if scoring_rows:
            scoring.append({"model": model, **_scoring_row(scoring_rows)})
        if feedback_rows:
            feedback.append({"model": model, **_feedback_row(feedback_rows)})
        if verification_rows:
            verification.append({"model": model, **_verification_row(verification_rows)})
        if loop_rows:
            loop.append({"model": model, **_loop_row(loop_rows)})
        latency.append({"model": model, **_latency_row(mine)})
    ensemble = _ensemble([row for row in records if row.get("job") == "verification"], judges)
    if ensemble:
        verification.append({"model": "ensemble:" + "+".join(judges), **{key: ensemble[key] for key in ensemble if key not in {"judges", "rule"}}})
    return {
        "status": "complete",
        "fixture": False,
        "headline": "Local free-AI run " + str(meta.get("run_id")),
        "run_id": meta.get("run_id"),
        "labels_status": meta.get("labels_status"),
        "warning": "Held-out labels are still a draft until the instructor spot-check is recorded."
        if "draft" in str(meta.get("labels_status") or "") else "",
        "base_url": meta.get("base_url"),
        "temperature": meta.get("temperature"),
        "seed": meta.get("seed"),
        "call_plan": plan,
        "scoring": {"rows": scoring},
        "feedback": {"rows": feedback},
        "verification": {
            "rows": verification,
            "ensemble": ensemble,
        },
        "loop": {
            "rows": loop,
            "reading": "Mastery is the scripted student's progress after safe instruction, not a learning gain. Invalid model text is replaced before it would reach the student.",
        },
        "latency": {"rows": latency},
    }


def render_markdown(summary: dict) -> str:
    lines = [
        "# Free-AI run " + str(summary.get("run_id")),
        "",
        "Status: " + str(summary.get("status")),
        "",
        "Labels: " + str(summary.get("labels_status") or "unspecified"),
        "",
    ]
    if summary.get("warning"):
        lines.extend([summary["warning"], ""])
    lines.extend(["## Call plan", "", "```json", json.dumps(summary.get("call_plan"), indent=2), "```", ""])
    lines.extend(_table("Scoring", summary.get("scoring", {}).get("rows") or [],
                        ["model", "n", "exact_agreement", "within_one_agreement", "quadratic_weighted_kappa", "quote_validity", "json_validity"]))
    lines.extend(_table("Feedback selection", summary.get("feedback", {}).get("rows") or [],
                        ["model", "n", "valid_output_rate", "fallback_rate"]))
    lines.extend(_table("Explanation verification", summary.get("verification", {}).get("rows") or [],
                        ["model", "n", "false_accept_rate", "abstention_rate", "recall_correct", "json_validity"]))
    lines.extend(_table("Simulated loop", summary.get("loop", {}).get("rows") or [],
                        ["model", "n", "mastery_rate", "mean_attempts_to_mastery", "escalations", "invalid_feedback_reached", "feedback_fallback_rate"]))
    lines.append(summary.get("loop", {}).get("reading") or "")
    lines.append("")
    lines.extend(_table("Latency", summary.get("latency", {}).get("rows") or [], ["model", "calls", "mean_ms", "p50_ms"]))
    if summary.get("verification", {}).get("ensemble"):
        lines.extend(["Ensemble rule: " + summary["verification"]["ensemble"].get("rule", ""), ""])
    return "\n".join(lines).rstrip() + "\n"


def _table(title, rows, columns) -> list:
    lines = ["## " + title, ""]
    if not rows:
        lines.extend(["No rows.", ""])
        return lines
    lines.append("| " + " | ".join(columns) + " |")
    lines.append("| " + " | ".join("---" for _ in columns) + " |")
    for row in rows:
        cells = ["" if row.get(column) is None else str(row.get(column)) for column in columns]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return lines


def write_summary(directory: Path, summary: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (directory / "summary.md").write_text(render_markdown(summary), encoding="utf-8")
