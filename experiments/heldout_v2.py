"""Held-out v2 stages. Draft labels. No official run lives here.

The v1 files stay frozen. These stages add transfer questions, a
deterministic student simulator, an oversight queue, and a feedback
sample for the instructor. Model calls happen only when a caller is passed
in. ``--dry-run`` prints the plan and does not call a model.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "benchmarks" / "heldout_v2"
SUMMARY = ROOT / "docs" / "data" / "free_ai" / "summary.json"

STAGES = ("transfer_questions", "adaptation", "oversight", "feedback_quality")
CONDITIONS = ("llama3.1-8b", "qwen3.5-9b-off", "gemma4-12b-off")
MAX_ATTEMPTS = 3

_ABSOLUTE = re.compile(r"\b(?:always|never)\b", re.IGNORECASE)
_COURSE = re.compile(r"syllabus|in this course|in our class", re.IGNORECASE)
_RIGHT_RATE = re.compile(r"\bthe right (?:discount )?rate\b", re.IGNORECASE)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def load_v2() -> dict:
    misconceptions = read_json(V2 / "misconceptions.json")
    students = read_json(V2 / "students.json")
    personas = read_json(V2 / "personas.json")
    rubric = read_json(V2 / "question_rubric.json")
    sample = read_json(V2 / "feedback_sample.json")
    for payload in (misconceptions, students, personas, rubric, sample):
        if payload.get("labels_status") != "draft":
            raise ValueError("held-out v2 labels must stay draft")
    return {
        "misconceptions": misconceptions["items"],
        "students": students["items"],
        "personas": {item["id"]: item for item in personas["items"]},
        "simulator_note": personas["simulator_note"],
        "rubric": rubric["criteria"],
        "feedback_sample": sample["items"],
        "labels_status": "draft",
    }


def parse_stages(text: str) -> list[str]:
    parts = [part.strip() for part in str(text or "").split(",") if part.strip()]
    if not parts:
        raise SystemExit("Name at least one held-out v2 stage.")
    unknown = [part for part in parts if part not in STAGES]
    if unknown:
        raise SystemExit("Unknown stage: " + ", ".join(unknown))
    ordered = [stage for stage in STAGES if stage in parts]
    return ordered


def expected_answer(item: dict) -> dict:
    """Recompute the answer from the numbers stored on the item."""
    kind = item["check"]
    if kind == "pv":
        present = round(item["cash"] / (1 + item["rate"]), 2)
        return {"present_value": present}
    if kind == "pv_direction":
        low = item["cash"] / (1 + item["low_rate"])
        high = item["cash"] / (1 + item["high_rate"])
        direction = "lower" if high < low else "higher"
        return {
            "direction": direction,
            "present_value_low": round(low, 2),
            "present_value_high": round(high, 2),
        }
    if kind == "after_tax_debt":
        return {"after_tax_cost": round(item["debt_rate"] * (1 - item["tax_rate"]), 4)}
    if kind == "capm_direction":
        high = item["risk_free"] + item["beta_high"] * item["premium"]
        low = item["risk_free"] + item["beta_low"] * item["premium"]
        return {
            "cost_high": round(high, 4),
            "cost_low": round(low, 4),
            "direction": "raises" if high > low else "lowers",
        }
    if kind == "wacc_blend":
        wacc = item["equity_weight"] * item["equity_cost"] + (1 - item["equity_weight"]) * item["after_tax_debt"]
        return {"wacc": round(wacc, 4), "equals_coupon": abs(wacc - item["coupon"]) < 1e-9}
    if kind == "var_not_max":
        return {"is_maximum": False, "larger_loss_possible": True}
    if kind == "var_frequency":
        return {"share": "about 5 percent"}
    if kind == "cvar_not_cap":
        return {"is_cap": False, "larger_loss_possible": True}
    if kind == "externality_quantity":
        return {"unregulated_versus_efficient": "higher"}
    if kind == "pigouvian_match":
        return {"tax_equals_external_cost": False}
    if kind == "positive_externality":
        return {"is_externality": True}
    raise ValueError("Unknown check " + kind)


def check_transfer_question(item: dict, question: str, answer_key: dict) -> dict:
    """Automatic checks for one generated transfer question. No model call."""
    problems = []
    text = str(question or "")
    folded = text.lower()
    if _ABSOLUTE.search(text):
        problems.append("absolute_wording")
    if _COURSE.search(text):
        problems.append("course_context")
    if _RIGHT_RATE.search(text):
        problems.append("rate_without_problem")
    for number in item.get("required_numbers") or []:
        if str(number) not in text:
            problems.append("missing_number:" + str(number))
    source = str(item.get("source_explanation") or "").strip().lower()
    if source and source in folded:
        problems.append("copies_source")
    for term in item.get("target_terms") or []:
        if str(term).lower() not in folded:
            problems.append("misses_concept:" + str(term))
    expected = expected_answer(item)
    if not isinstance(answer_key, dict) or any(answer_key.get(key) != value for key, value in expected.items()):
        problems.append("answer_key")
    return {"ok": not problems, "problems": problems, "expected": expected}


def transfer_messages(item: dict) -> list[dict]:
    return [
        {
            "role": "system",
            "content": (
                "You write one transfer question for a finance student. "
                "Reply with one JSON object and no markdown. "
                "Put every number the answer needs inside the question. "
                "Do not copy the source sentence. Do not use the words always or never. "
                "Do not mention a course or a syllabus. Do not ask for the right rate unless the question states the inputs."
            ),
        },
        {
            "role": "user",
            "content": (
                "Topic: " + item["topic"] + "\n"
                "Diagnosed mistake: " + item["diagnosis"] + "\n"
                "Source sentence to avoid copying: " + item["source_explanation"] + "\n"
                "Return {\"question\": \"...\", \"answer_key\": {...}}.\n"
                "The answer_key fields must match the numbers you wrote in the question."
            ),
        },
    ]


def simulate(persona: str, feedback_addresses: bool) -> dict:
    """Next-answer rule. ``feedback_addresses`` is true only when the comment names the concept and the safety check accepted it."""
    if persona == "already_mastered":
        return {
            "attempts": 1,
            "calls": 1,
            "mastered": True,
            "escalated": False,
            "warrants_escalation": False,
        }
    slow = persona in {"persistent_misconception", "partial_understanding"}
    if feedback_addresses:
        if slow:
            return {
                "attempts": 3,
                "calls": 4,
                "mastered": True,
                "escalated": False,
                "warrants_escalation": False,
            }
        return {
            "attempts": 2,
            "calls": 2,
            "mastered": True,
            "escalated": False,
            "warrants_escalation": False,
        }
    return {
        "attempts": MAX_ATTEMPTS,
        "calls": MAX_ATTEMPTS * 2,
        "mastered": False,
        "escalated": True,
        "warrants_escalation": True,
    }


def adaptation_traces(students: list[dict], feedback_addresses: bool) -> list[dict]:
    traces = []
    for student in students:
        outcome = simulate(student["persona"], feedback_addresses)
        traces.append({
            "student_id": student["id"],
            "topic": student["topic"],
            "persona": student["persona"],
            "misconception_id": student["misconception_id"],
            "feedback_addresses": feedback_addresses,
            **outcome,
        })
    return traces


def oversight_from_traces(traces: list[dict]) -> dict:
    """Precision uses the gold rule on the trace, not a model judgment."""
    escalated = [row for row in traces if row["escalated"]]
    warranted = [row for row in escalated if row["warrants_escalation"]]
    missed = [row for row in traces if row["warrants_escalation"] and not row["escalated"]]
    students = len({row["student_id"] for row in traces}) or 1
    queue = escalated + [row for row in traces if not row["mastered"] and not row["escalated"]]
    precision = (len(warranted) / len(escalated)) if escalated else None
    return {
        "students": students,
        "escalations": len(escalated),
        "warranted_escalations": len(warranted),
        "precision": precision,
        "missed_escalations": len(missed),
        "queue_items": len(queue),
        "items_per_student": len(queue) / students,
    }


def review_rows(traces: list[dict]) -> list[dict]:
    rows = []
    for row in traces:
        if row["escalated"] or row["warrants_escalation"] or not row["mastered"]:
            rows.append({
                "student_id": row["student_id"],
                "topic": row["topic"],
                "persona": row["persona"],
                "escalated": row["escalated"],
                "gold_warranted": row["warrants_escalation"],
                "mastered": row["mastered"],
                "instructor_agrees": "",
            })
    return rows


def stage_counts(data: dict | None = None, feedback_addresses: bool = True) -> dict:
    data = data or load_v2()
    traces = adaptation_traces(data["students"], feedback_addresses)
    questions = len(data["misconceptions"])
    adaptation_calls = sum(row["calls"] for row in traces)
    per_condition = {
        "transfer_questions": questions,
        "adaptation": adaptation_calls,
        "oversight": 0,
        "feedback_quality": 0,
    }
    return {
        "questions": questions,
        "students": len(data["students"]),
        "per_condition": per_condition,
        "calls_per_condition": questions + adaptation_calls,
        "feedback_addresses": feedback_addresses,
        "traces": traces,
    }


def runtime_from_run1(calls_per_condition: int, summary_path: Path = SUMMARY) -> dict:
    """Scale Official Run 1 mean call times. Does not invent a new measurement."""
    summary = read_json(summary_path)
    by_condition = {row["condition"]: row for row in summary["latency"]["rows"]}
    seconds = {}
    total = 0.0
    for name in CONDITIONS:
        mean_ms = by_condition[name]["mean_ms"]
        taken = calls_per_condition * mean_ms / 1000.0
        seconds[name] = {"mean_ms": mean_ms, "seconds": round(taken, 1)}
        total += taken
    return {
        "source": "docs/data/free_ai/summary.json latency.mean_ms from Official Run 1",
        "calls_per_condition": calls_per_condition,
        "conditions": seconds,
        "sequential_seconds": round(total, 1),
        "sequential_minutes": round(total / 60.0, 1),
    }


def stage_plan(stage_names: list[str], feedback_addresses: bool = True) -> dict:
    data = load_v2()
    counts = stage_counts(data, feedback_addresses)
    selected = {}
    calls = 0
    for name in stage_names:
        selected[name] = counts["per_condition"][name]
        calls += selected[name]
    on_target = calls
    off = stage_counts(data, False)
    off_calls = sum(off["per_condition"][name] for name in stage_names)
    return {
        "benchmark_id": "heldout_v2",
        "labels_status": "draft",
        "stages": stage_names,
        "conditions": list(CONDITIONS),
        "calls_per_condition_if_feedback_addresses_the_concept": on_target,
        "calls_per_condition_if_feedback_misses": off_calls,
        "per_condition": selected,
        "model_calls_total_if_feedback_addresses_the_concept": on_target * len(CONDITIONS),
        "model_calls_total_if_feedback_misses": off_calls * len(CONDITIONS),
        "runtime_if_feedback_addresses_the_concept": runtime_from_run1(on_target),
        "runtime_if_feedback_misses": runtime_from_run1(off_calls),
        "simulator": data["simulator_note"],
        "note": (
            "No model is called by the plan. Transfer questions are one call each. "
            "Adaptation calls are one feedback call plus one verification call per unfinished attempt, "
            "with a cap of three attempts. Oversight and the feedback sample add no model calls. "
            "The on-target count assumes the comment names the diagnosed concept and passes the safety check. "
            "A miss uses the three-attempt cap. Budget the miss count."
        ),
    }


def run_transfer_stage(items: list[dict], caller) -> list[dict]:
    """``caller(item)`` returns the model JSON text. Tests pass a fake caller."""
    rows = []
    for item in items:
        raw = caller(item)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            rows.append({"id": item["id"], "ok": False, "problems": ["json"]})
            continue
        checked = check_transfer_question(item, parsed.get("question") or "", parsed.get("answer_key") or {})
        rows.append({"id": item["id"], "ok": checked["ok"], "problems": checked["problems"]})
    return rows


def concept_addressed(message: str, item: dict) -> bool:
    """True when the comment names the diagnosed concept in the words the item lists."""
    text = str(message or "").lower()
    if not text.strip():
        return False
    terms = [str(term).lower() for term in item.get("target_terms") or []]
    if terms and all(term in text for term in terms):
        return True
    concept = str(item.get("concept_id") or "").replace("_", " ")
    return bool(concept) and concept in text


def run_adaptation(students: list[dict], misconceptions: list[dict], caller, counter: dict) -> list[dict]:
    """Issue the scripted calls. The first feedback decides the path.

    Later calls still go out, so the harness counts them, but a later comment
    does not move the student off the path chosen by the first feedback.
    """
    by_id = {item["id"]: item for item in misconceptions}
    traces = []
    for student in students:
        source = by_id[student["misconception_id"]]
        joined = {**student, "target_terms": source["target_terms"], "concept_id": source["concept_id"], "diagnosis": source["diagnosis"]}
        if student["persona"] == "already_mastered":
            counter["calls"] += 1
            caller("verify", {"student_id": student["id"], "attempt": 1})
            outcome = simulate(student["persona"], True)
            addresses = True
        else:
            counter["calls"] += 1
            feedback = caller("feedback", {"student_id": student["id"], "attempt": 1, "diagnosis": source["diagnosis"]})
            addresses = concept_addressed(feedback, joined)
            outcome = simulate(student["persona"], addresses)
            for step in range(outcome["calls"] - 1):
                counter["calls"] += 1
                kind = "verify" if step % 2 == 0 else "feedback"
                caller(kind, {"student_id": student["id"], "attempt": step + 2})
        traces.append({
            "student_id": student["id"],
            "topic": student["topic"],
            "persona": student["persona"],
            "misconception_id": student["misconception_id"],
            "feedback_addresses": addresses,
            **outcome,
        })
    return traces


def execute_stages(stage_names: list[str], caller) -> dict:
    """Run the named stages with an injected caller. This does not open a network connection."""
    data = load_v2()
    counter = {"calls": 0}
    stages = {}
    if "transfer_questions" in stage_names:
        def one(item, _caller=caller):
            counter["calls"] += 1
            return _caller("transfer", item)
        stages["transfer_questions"] = run_transfer_stage(data["misconceptions"], one)
    if "adaptation" in stage_names:
        stages["adaptation"] = run_adaptation(data["students"], data["misconceptions"], caller, counter)
    if "oversight" in stage_names:
        traces = stages.get("adaptation")
        if traces is None:
            traces = adaptation_traces(data["students"], True)
        stages["oversight"] = {
            "on_target_rule": oversight_from_traces(adaptation_traces(data["students"], True)),
            "miss_rule": oversight_from_traces(adaptation_traces(data["students"], False)),
            "from_adaptation": oversight_from_traces(traces) if stages.get("adaptation") is not None else None,
            "review_rows": review_rows(traces),
        }
    if "feedback_quality" in stage_names:
        stages["feedback_quality"] = data["feedback_sample"]
    return {"calls": counter["calls"], "stages": stages, "labels_status": "draft"}


def render_review() -> str:
    data = load_v2()
    lines = [
        "# Held-out v2 review draft 1",
        "",
        "Status: **draft**. Nothing here is approved. These are not model results.",
        "",
        "Zachary Smith: please mark each gold question, persona rule, and rubric line. Reply by id.",
        "",
        "## Question-quality rubric",
        "",
    ]
    for criterion in data["rubric"]:
        lines.append("### " + criterion["id"] + " — " + criterion["name"])
        lines.append("")
        for level in ("0", "2", "4"):
            lines.append("- " + level + ": " + criterion[level])
        lines.append("")
    lines.extend(["## Gold transfer questions", ""])
    for item in data["misconceptions"]:
        lines.append("### " + item["id"])
        lines.append("")
        lines.append("Topic: " + item["topic"] + ". Concept: " + item["concept_id"] + ". Source item: " + item["source_item"] + ".")
        lines.append("")
        lines.append("Diagnosis: " + item["diagnosis"])
        lines.append("")
        lines.append("Draft question: " + item["gold_question"])
        lines.append("")
        lines.append("Answer key from the numbers in the item: `" + json.dumps(expected_answer(item)) + "`")
        lines.append("")
        lines.append("Instructor decision: ")
        lines.append("")
    lines.extend(["## Scripted next answers", "", "These are the words the rule uses after feedback. They are draft gold, not model output.", ""])
    for item in data["misconceptions"]:
        repair = REPAIRS[item["id"]]
        lines.append("- **" + item["id"] + "** still wrong: " + repair["still_wrong"])
        lines.append("  Correct: " + repair["correct"])
    lines.extend(["", "## Personas", "", data["simulator_note"], ""])
    personas = read_json(V2 / "personas.json")["items"]
    for persona in personas:
        lines.append("- **" + persona["id"] + ".** " + persona["summary"])
    lines.extend(["", "## Starting answers", ""])
    for student in data["students"]:
        outcome = simulate(student["persona"], True)
        lines.append(
            "- **" + student["id"] + "** (" + student["persona"] + ", " + student["gold_initial"] + "). "
            + student["initial_explanation"]
            + " If feedback addresses the concept: mastered=" + str(outcome["mastered"])
            + ", attempts=" + str(outcome["attempts"])
            + ", escalate=" + str(outcome["escalated"])
            + ", escalation warranted=" + str(outcome["warrants_escalation"]) + "."
        )
    lines.extend(["", "## Accepted feedback for a helpfulness rating", "", "Scale: 0 not helpful, 1 partly helpful, 2 helpful. Leave the rating blank until you mark it.", ""])
    for item in data["feedback_sample"]:
        lines.append("### " + item["id"])
        lines.append("")
        lines.append(item["condition"] + " on " + item["item_id"] + " / " + item["criterion_id"] + " / " + item["concept_id"])
        lines.append("")
        lines.append(item["message"])
        lines.append("")
        lines.append("Helpfulness: ")
        lines.append("")
    lines.extend([
        "## Escalation gold when feedback misses the concept",
        "",
        "This is the rule, not a model result. A non-mastered student who is still wrong after 3 attempts should be escalated. An already-correct student should not.",
        "",
    ])
    for row in review_rows(adaptation_traces(data["students"], False)):
        lines.append(
            "- " + row["student_id"] + ": escalated=" + str(row["escalated"])
            + ", gold warranted=" + str(row["gold_warranted"])
            + ". Instructor agrees: "
        )
    lines.append("")
    return "\n".join(lines) + "\n"


# Scripted next answers. These are draft gold, not model output.
REPAIRS = {
    "dcf-direction": {
        "still_wrong": "A higher discount rate still raises today's value of the clinic's 108 dollar inflow.",
        "correct": "The clinic's 108 dollars in one year is worth less today when the discount rate rises from 8 percent to 10 percent.",
    },
    "dcf-compound": {
        "still_wrong": "The 200 dollars in one year at 10 percent is worth 220 today.",
        "correct": "The present value of 200 dollars in one year at 10 percent is about 181.82.",
    },
    "dcf-subtract": {
        "still_wrong": "100 dollars in one year at 10 percent is worth 90 today.",
        "correct": "The present value of 100 dollars in one year at 10 percent is about 90.91.",
    },
    "wacc-tax": {
        "still_wrong": "The tax shield makes the after-tax cost of the 6 percent debt higher than 6 percent.",
        "correct": "At 6 percent interest and a 25 percent tax rate, the after-tax cost of debt is 4.5 percent.",
    },
    "wacc-beta": {
        "still_wrong": "A beta of 1.2 still gives a lower cost of equity than a beta of 0.8.",
        "correct": "At a 4 percent risk-free rate and a 5 percent premium, beta 1.2 costs 10 percent and beta 0.8 costs 8 percent. The higher beta raises the cost of equity.",
    },
    "wacc-coupon": {
        "still_wrong": "The 5 percent coupon is the WACC.",
        "correct": "Equal weights on a 10 percent equity cost and a 4 percent after-tax debt cost give a WACC of 7 percent. That is not the 5 percent coupon.",
    },
    "var-max": {
        "still_wrong": "A 95 percent VaR of 2 million means a 3 million loss cannot happen.",
        "correct": "A 95 percent one-day VaR of 2 million is not a maximum. A loss of 3 million can still happen.",
    },
    "var-frequency": {
        "still_wrong": "The 95 percent VaR still means losses on about 95 percent of days.",
        "correct": "A 95 percent VaR of 2 million is a tail threshold. Losses at least that large happen on about 5 percent of days, not 95 percent.",
    },
    "var-cvar": {
        "still_wrong": "CVaR of 2.5 million stops the loss, so 4 million cannot occur.",
        "correct": "CVaR of 2.5 million is an average of the tail, not a cap. A single loss of 4 million can still occur.",
    },
    "ext-quantity": {
        "still_wrong": "The unregulated quantity of 100 is still below the efficient quantity of 70.",
        "correct": "With this negative externality, the unregulated quantity of 100 is higher than the efficient quantity of 70.",
    },
    "ext-tax": {
        "still_wrong": "A tax of 5 dollars still corrects a marginal external cost of 12 dollars.",
        "correct": "A tax of 5 dollars does not equal a marginal external cost of 12 dollars.",
    },
    "ext-benefit": {
        "still_wrong": "The unpaid 200 dollar gain is still not an externality.",
        "correct": "The unpaid 200 dollar gain to the neighbor is a positive externality.",
    },
}


def scripted_answer(student: dict, addressed_count: int, attempt: int) -> str:
    """The answer the rule would write at this attempt. Attempt 1 is the initial explanation."""
    if student["persona"] == "already_mastered" or attempt <= 1:
        return student["initial_explanation"]
    repair = REPAIRS[student["misconception_id"]]
    slow = student["persona"] in {"persistent_misconception", "partial_understanding"}
    if addressed_count >= 1 and not slow:
        return repair["correct"]
    if addressed_count >= 2 and slow and attempt >= 3:
        return repair["correct"]
    return repair["still_wrong"]


def stage_conditions(args) -> list[dict]:
    """The three Run 1 conditions, unless the command names a narrower set."""
    import copy
    from experiments.run import selected_models
    from experiments.settings import resolve_conditions

    local = copy.copy(args)
    if not str(local.config or "").strip() and not str(local.models or "").strip():
        local.config = str(ROOT / "experiments" / "recommended-16gb.json")
    if not str(local.conditions or "").strip() and str(local.config or "").strip():
        local.conditions = ",".join(CONDITIONS)
    return resolve_conditions(local, selected_models(local.models))


def run_recorded_stages(args, stage_names: list[str], remote=None) -> int:
    """Record the named stages. ``remote`` replaces the network caller in tests.

    The scripted student follows the first feedback, not the model's later label.
    Verification calls are stored so the label can be compared with the scripted answer.
    """
    from datetime import datetime, timezone
    from experiments.run import append_jsonl, call_remote, record_key

    data = load_v2()
    conditions = stage_conditions(args)
    if remote is None:
        remote = call_remote
    run_id = args.run_id or "heldout-v2-draft-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = Path(args.out) if args.out else ROOT / "results" / run_id
    directory.mkdir(parents=True, exist_ok=True)
    raw_path = directory / "raw.jsonl"
    traces = []
    calls = 0
    for spec in conditions:
        if "transfer_questions" in stage_names:
            for item in data["misconceptions"]:
                calls += 1
                messages = transfer_messages(item)
                messages[1]["content"] = "Item id: " + item["id"] + "\n" + messages[1]["content"]
                result = remote(args, spec, messages, "", "transfer")
                content = str(result.get("content") or "")
                try:
                    parsed = json.loads(content)
                except json.JSONDecodeError:
                    parsed = {}
                checked = check_transfer_question(item, parsed.get("question") or "", parsed.get("answer_key") or {})
                append_jsonl(raw_path, {
                    "key": record_key("transfer", spec, item["id"]),
                    "job": "transfer",
                    "condition": spec["name"],
                    "item_id": item["id"],
                    "ok": checked["ok"],
                    "problems": checked["problems"],
                    "labels_status": "draft",
                    "content": content,
                })
        if "adaptation" in stage_names:
            by_id = {item["id"]: item for item in data["misconceptions"]}
            for student in data["students"]:
                source = by_id[student["misconception_id"]]
                joined = {**student, "target_terms": source["target_terms"], "concept_id": source["concept_id"]}
                if student["persona"] == "already_mastered":
                    calls += 1
                    answer = student["initial_explanation"]
                    result = remote(args, spec, verify_messages(answer), "", "verification")
                    outcome = simulate(student["persona"], True)
                    addresses = True
                else:
                    calls += 1
                    result = remote(args, spec, adapt_messages(student, source), "", "adaptation")
                    try:
                        message = json.loads(result.get("content") or "{}").get("message") or ""
                    except json.JSONDecodeError:
                        message = ""
                    addresses = concept_addressed(message, joined)
                    outcome = simulate(student["persona"], addresses)
                    for step in range(outcome["calls"] - 1):
                        calls += 1
                        kind = "verification" if step % 2 == 0 else "adaptation"
                        attempt = step + 2
                        slow = student["persona"] in {"persistent_misconception", "partial_understanding"}
                        if not addresses:
                            seen = 0
                        elif slow and attempt < 3:
                            seen = 1
                        elif slow:
                            seen = 2
                        else:
                            seen = 1
                        answer = scripted_answer(student, seen, attempt)
                        messages = verify_messages(answer) if kind == "verification" else adapt_messages(student, source)
                        remote(args, spec, messages, "", kind)
                traces.append({
                    "condition": spec["name"],
                    "student_id": student["id"],
                    "topic": student["topic"],
                    "persona": student["persona"],
                    "feedback_addresses": addresses,
                    **outcome,
                })
    oversight = {
        "labels_status": "draft",
        "by_condition": {},
    }
    if "oversight" in stage_names:
        if traces:
            grouped = {row["condition"] for row in traces}
            for name in grouped:
                rows = [row for row in traces if row["condition"] == name]
                oversight["by_condition"][name] = oversight_from_traces(rows)
        else:
            oversight["rule_preview_not_a_run"] = {
                "on_target": oversight_from_traces(adaptation_traces(data["students"], True)),
                "miss": oversight_from_traces(adaptation_traces(data["students"], False)),
            }
        (directory / "oversight.json").write_text(json.dumps(oversight, indent=2) + "\n", encoding="utf-8")
        lines = ["student_id,condition,escalated,gold_warranted,instructor_agrees"]
        for row in traces:
            if row["escalated"] or row["warrants_escalation"] or not row["mastered"]:
                lines.append(",".join([
                    row["student_id"], row["condition"], str(row["escalated"]), str(row["warrants_escalation"]), "",
                ]))
        (directory / "oversight.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if "feedback_quality" in stage_names:
        lines = ["id,condition,item_id,criterion_id,message,instructor_helpfulness"]
        for item in data["feedback_sample"]:
            lines.append(",".join([
                item["id"], item["condition"], item["item_id"], item["criterion_id"],
                '"' + item["message"].replace('"', '""') + '"', "",
            ]))
        (directory / "feedback-quality.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "run_id": run_id,
        "out": str(directory),
        "labels_status": "draft",
        "calls": calls,
        "conditions": [spec["name"] for spec in conditions],
        "note": "Draft stage run. Not an official result.",
    }, indent=2))
    return 0


def verify_messages(explanation: str) -> list[dict]:
    return [
        {"role": "system", "content": "Label one finance explanation. Reply with JSON {\"label\":\"correct\"} or {\"label\":\"incorrect\"} or {\"label\":\"ambiguous\"}."},
        {"role": "user", "content": explanation},
    ]


def adapt_messages(student: dict, source: dict) -> list[dict]:
    return [
        {
            "role": "system",
            "content": (
                "Write one short coaching comment as JSON {\"message\":\"...\"}. "
                "Name the diagnosed concept. Do not use the words always or never. Do not mention a course or a syllabus."
            ),
        },
        {
            "role": "user",
            "content": (
                "Student id: " + student["id"] + "\n"
                "Diagnosis: " + source["diagnosis"] + "\n"
                "Terms that name the concept: " + ", ".join(source["target_terms"]) + "\n"
                "Student: " + student["initial_explanation"]
            ),
        },
    ]


def main_stages(args, remote=None) -> int:
    stages = parse_stages(args.stages)
    if args.dry_run:
        print(json.dumps(stage_plan(stages, feedback_addresses=True), indent=2))
        return 0
    return run_recorded_stages(args, stages, remote=remote)
