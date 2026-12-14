"""Build summary.json and summary.md from raw JSONL records."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

from experiments.checks import VALIDATOR_NOTE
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


def _truncation(records) -> dict:
    return {
        "truncation_rate": _round(rate(sum(1 for row in records if row.get("truncated")), len(records))),
        "unrecovered_truncation_rate": _round(rate(sum(1 for row in records if row.get("reason") == "truncated"), len(records))),
    }


def _json_validity(records):
    """Schema-ok rate among rows that were not an unrecovered truncation."""
    usable = [row for row in records if row.get("reason") != "truncated"]
    if not usable:
        return None
    return _round(rate(sum(1 for row in usable if row.get("ok")), len(usable)))


def _scoring_row(records) -> dict:
    json_ok = [row for row in records if row.get("ok")]
    pairs = []
    quote_hits = 0
    quote_total = 0
    grounded = 0
    level_hits = 0
    level_total = 0
    absent = 0
    invalid_nonempty = 0
    for row in json_ok:
        for criterion in row.get("criteria") or []:
            pairs.append((str(criterion.get("gold")), str(criterion.get("level"))))
            quote_total += 1
            if criterion.get("quote_valid"):
                quote_hits += 1
            if criterion.get("quote_grounded") or criterion.get("quote_valid"):
                grounded += 1
            if criterion.get("quote_match") == "absent":
                absent += 1
            if criterion.get("quote_match") == "missing" and str(criterion.get("model_quote") or criterion.get("evidence_quote") or "").strip():
                invalid_nonempty += 1
            if str(criterion.get("level")) in {"2", "4"}:
                level_total += 1
                if criterion.get("quote_valid"):
                    level_hits += 1
    return {
        "n": len(records),
        "json_validity": _json_validity(records),
        "quote_validity": _round(rate(quote_hits, quote_total)),
        "quote_validity_level_gt0": _round(rate(level_hits, level_total)),
        "quote_grounded_rate": _round(rate(grounded, quote_total)),
        "absent_evidence_level0": absent,
        "invalid_nonempty_quotes": invalid_nonempty,
        "exact_agreement": _round(exact_agreement(pairs)),
        "within_one_agreement": _round(within_one_agreement(pairs)),
        "quadratic_weighted_kappa": _round(quadratic_weighted_kappa(pairs)),
        **_truncation(records),
    }


def _feedback_row(records) -> dict:
    valid = sum(1 for row in records if row.get("ok"))
    fallback = sum(1 for row in records if row.get("delivered_source") == "fallback")
    inserted = sum(1 for row in records if row.get("quote_inserted"))
    reasons = {}
    for row in records:
        if row.get("ok"):
            continue
        reason = row.get("reason") or "rejected"
        reasons[reason] = reasons.get(reason, 0) + 1
    return {
        "n": len(records),
        "valid_output_rate": _round(rate(valid, len(records))),
        "fallback_rate": _round(rate(fallback, len(records))),
        "quote_inserted_rate": _round(rate(inserted, len(records))),
        "rejection_counts": reasons,
        **_truncation(records),
    }


def _verification_row(records) -> dict:
    counts = verification_counts([(row.get("gold"), row.get("label") or "abstain") for row in records])
    counts["false_accept_rate"] = _round(counts["false_accept_rate"])
    counts["abstention_rate"] = _round(counts["abstention_rate"])
    counts["recall_correct"] = _round(counts["recall_correct"])
    counts["json_validity"] = _json_validity(records)
    counts.update(_truncation(records))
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
        condition = row.get("condition") or row.get("model")
        if condition not in judges:
            continue
        by_item.setdefault(row["item_id"], {})[condition] = row.get("label") or "abstain"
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


def _identity(row) -> tuple:
    return (row.get("condition") or row.get("model") or "", row.get("model") or "")


def _ordered_identities(records, remote_models, conditions) -> list:
    order = []
    if any(row.get("model") == "baseline" for row in records):
        order.append(("baseline", "baseline"))
    specs = conditions or [{"name": model, "model": model} for model in remote_models]
    for spec in specs:
        key = (spec.get("name") or spec.get("model"), spec.get("model"))
        if key not in order:
            order.append(key)
    for row in records:
        key = _identity(row)
        if key not in order:
            order.append(key)
    return order


def build_summary(records: list, plan: dict, remote_models: list[str], meta: dict) -> dict:
    conditions = list(meta.get("conditions") or [])
    judges = [spec.get("name") for spec in conditions if spec.get("name") and spec.get("name") != "baseline"][:3]
    if not judges:
        judges = [model for model in remote_models if model != "baseline"][:3]
    scoring, feedback, verification, loop, latency = [], [], [], [], []
    for condition, model in _ordered_identities(records, remote_models, conditions):
        mine = [row for row in records if _identity(row) == (condition, model)]
        label = {"model": model, "condition": condition}
        scoring_rows = [row for row in mine if row.get("job") == "scoring"]
        feedback_rows = [row for row in mine if row.get("job") == "feedback"]
        verification_rows = [row for row in mine if row.get("job") == "verification"]
        loop_rows = [row for row in mine if row.get("job") == "loop"]
        if scoring_rows:
            scoring.append({**label, **_scoring_row(scoring_rows)})
        if feedback_rows:
            feedback.append({**label, **_feedback_row(feedback_rows)})
        if verification_rows:
            verification.append({**label, **_verification_row(verification_rows)})
        if loop_rows:
            loop.append({**label, **_loop_row(loop_rows)})
        if mine:
            latency.append({**label, **_latency_row(mine)})
    ensemble = _ensemble([row for row in records if row.get("job") == "verification"], judges)
    if ensemble:
        verification.append({
            "model": "ensemble:" + "+".join(judges),
            "condition": "ensemble",
            "truncation_rate": None,
            **{key: ensemble[key] for key in ensemble if key not in {"judges", "rule"}},
        })
    return {
        "status": "complete",
        "fixture": False,
        "headline": "Local free-AI run " + str(meta.get("run_id")),
        "run_id": meta.get("run_id"),
        "labels_status": meta.get("labels_status"),
        "approved_by": meta.get("approved_by") or "",
        "approved_on": meta.get("approved_on") or "",
        "warning": "Held-out labels are still a draft until the instructor spot-check is recorded."
        if "draft" in str(meta.get("labels_status") or "") else "",
        "base_url": meta.get("base_url"),
        "temperature": meta.get("temperature"),
        "seed": meta.get("seed"),
        "prompt_version": meta.get("prompt_version"),
        "validator_note": meta.get("validator_note") or VALIDATOR_NOTE,
        "conditions": conditions,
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
    if summary.get("approved_by") or summary.get("approved_on"):
        lines.extend([
            "Approved by " + str(summary.get("approved_by") or "unspecified")
            + " on " + str(summary.get("approved_on") or "unspecified") + ".",
            "",
        ])
    if summary.get("warning"):
        lines.extend([summary["warning"], ""])
    if summary.get("prompt_version"):
        lines.extend(["Prompt version: " + str(summary["prompt_version"]), ""])
    if summary.get("validator_note"):
        lines.extend([summary["validator_note"], ""])
    if summary.get("conditions"):
        lines.extend(["## Conditions", "", "```json", json.dumps(summary["conditions"], indent=2), "```", ""])
    lines.extend(["## Call plan", "", "```json", json.dumps(summary.get("call_plan"), indent=2), "```", ""])
    lines.extend(_table("Scoring", summary.get("scoring", {}).get("rows") or [],
                        ["model", "condition", "n", "exact_agreement", "within_one_agreement", "quadratic_weighted_kappa", "quote_validity", "quote_validity_level_gt0", "json_validity", "truncation_rate"]))
    lines.extend(_table("Feedback selection", summary.get("feedback", {}).get("rows") or [],
                        ["model", "condition", "n", "valid_output_rate", "fallback_rate", "quote_inserted_rate", "truncation_rate"]))
    for row in summary.get("feedback", {}).get("rows") or []:
        counts = row.get("rejection_counts") or {}
        if counts:
            parts = [key + " " + str(counts[key]) for key in sorted(counts)]
            lines.append(str(row.get("condition") or row.get("model")) + " rejections: " + ", ".join(parts))
    lines.append("")
    lines.extend(["Quote validity counts an empty level-0 quote as absent evidence. quote_validity_level_gt0 is exact quotes on levels 2 and 4 only. JSON validity ignores unrecovered truncation, which is its own rate.", ""])
    lines.extend(_table("Explanation verification", summary.get("verification", {}).get("rows") or [],
                        ["model", "condition", "n", "false_accept_rate", "abstention_rate", "recall_correct", "json_validity", "truncation_rate"]))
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
