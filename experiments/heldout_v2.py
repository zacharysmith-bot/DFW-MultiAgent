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

from experiments.idea_match import idea_addressed

ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "benchmarks" / "heldout_v2"
SUMMARY = ROOT / "docs" / "data" / "free_ai" / "summary.json"

STAGES = (
    "transfer_questions",
    "transfer_questions_computed",
    "transfer_questions_verified",
    "adaptation",
    "oversight",
    "feedback_quality",
)
CONDITIONS = ("llama3.1-8b", "qwen3.5-9b-off", "gemma4-12b-off")
MAX_ATTEMPTS = 3
APPROVED_BY = "Adaptive Learning Engine (assistant), delegated by Zachary Smith"
APPROVED_ON = "2026-12-13"
APPROVAL_NOTE = "Zachary Smith did not personally review these labels."
V2_FILES = (
    "misconceptions.json",
    "students.json",
    "personas.json",
    "question_rubric.json",
    "feedback_sample.json",
    "idea_match_gold.json",
)

_ABSOLUTE = re.compile(r"\b(?:always|never)\b", re.IGNORECASE)
_COURSE = re.compile(r"syllabus|in this course|in our class", re.IGNORECASE)
_RIGHT_RATE = re.compile(r"\bthe right (?:discount )?rate\b", re.IGNORECASE)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _require_lock(payload: dict, name: str) -> None:
    if payload.get("labels_status") != "approved":
        raise ValueError(name + " must have labels_status approved")
    if payload.get("approved_by") != APPROVED_BY:
        raise ValueError(name + " approved_by does not match the delegated approval")
    if payload.get("approved_on") != APPROVED_ON:
        raise ValueError(name + " approved_on does not match the delegated approval")
    if APPROVAL_NOTE not in str(payload.get("approval_note") or ""):
        raise ValueError(name + " must note that Zachary Smith did not personally review these labels")


def load_v2() -> dict:
    misconceptions = read_json(V2 / "misconceptions.json")
    students = read_json(V2 / "students.json")
    personas = read_json(V2 / "personas.json")
    rubric = read_json(V2 / "question_rubric.json")
    sample = read_json(V2 / "feedback_sample.json")
    for name, payload in (
        ("misconceptions.json", misconceptions),
        ("students.json", students),
        ("personas.json", personas),
        ("question_rubric.json", rubric),
        ("feedback_sample.json", sample),
    ):
        _require_lock(payload, name)
    return {
        "misconceptions": misconceptions["items"],
        "students": students["items"],
        "personas": {item["id"]: item for item in personas["items"]},
        "simulator_note": personas["simulator_note"],
        "rubric": rubric["criteria"],
        "feedback_sample": sample["items"],
        "labels_status": "approved",
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "approval_note": APPROVAL_NOTE,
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


def _cents(value: float) -> float:
    return round(value + 1e-10, 2)


def _percent(value: float) -> float:
    return round(value * 100 + 1e-10, 4)


def expected_answer(item: dict) -> dict:
    """Recompute the answer in the same words the question asks."""
    kind = item["check"]
    if kind == "pv":
        return {"present_value": _cents(item["cash"] / (1 + item["rate"]))}
    if kind == "pv_direction":
        low = _cents(item["cash"] / (1 + item["low_rate"]))
        high = _cents(item["cash"] / (1 + item["high_rate"]))
        return {
            "present_value_at_the_lower_rate": low,
            "present_value_at_the_higher_rate": high,
            "when_the_discount_rate_rises": "fall" if high < low else "rise",
        }
    if kind == "after_tax_debt":
        return {"after_tax_cost_of_debt_percent": _percent(item["debt_rate"] * (1 - item["tax_rate"]))}
    if kind == "capm_direction":
        high = _percent(item["risk_free"] + item["beta_high"] * item["premium"])
        low = _percent(item["risk_free"] + item["beta_low"] * item["premium"])
        return {
            "cost_of_equity_percent_at_the_higher_beta": high,
            "cost_of_equity_percent_at_the_lower_beta": low,
            "if_beta_falls": "fall" if low < high else "rise",
        }
    if kind == "wacc_blend":
        wacc = _percent(item["equity_weight"] * item["equity_cost"] + (1 - item["equity_weight"]) * item["after_tax_debt"])
        coupon = _percent(item["coupon"])
        return {"wacc_percent": wacc, "equal_to_the_coupon": "yes" if abs(wacc - coupon) < 1e-6 else "no"}
    if kind == "var_not_max":
        return {"can_a_larger_loss_still_happen": "yes"}
    if kind == "var_frequency":
        return {"share_of_days": "about 5 percent of days"}
    if kind == "cvar_not_cap":
        return {"can_a_single_tail_loss_be_larger": "yes"}
    if kind == "externality_quantity":
        return {"unregulated_versus_efficient": "higher"}
    if kind == "pigouvian_match":
        return {"does_the_tax_equal_the_external_cost": "no"}
    if kind == "positive_externality":
        return {"is_the_unpaid_benefit_an_externality": "yes"}
    raise ValueError("Unknown check " + kind)


def check_transfer_question(item: dict, question: str, answer_key: dict) -> dict:
    """Grade one transfer question on the numbers it states. No model call.

    Safety checks still reject absolute wording, course context, a bare rate
    question, and a copy of the source sentence. The diagnosed concept decides
    which inputs the question must supply. The key is compared with the answer
    recomputed from those inputs, not with the gold item's numbers.
    """
    from experiments.transfer_grade import grade_concept

    problems = []
    text = str(question or "")
    folded = text.lower()
    if _ABSOLUTE.search(text):
        problems.append("absolute_wording")
    if _COURSE.search(text):
        problems.append("course_context")
    if _RIGHT_RATE.search(text):
        problems.append("rate_without_problem")
    source = str(item.get("source_explanation") or "").strip().lower()
    if source and source in folded:
        problems.append("copies_source")
    problems.extend(grade_concept(item, text, answer_key))
    unique = list(dict.fromkeys(problems))
    return {"ok": not unique, "problems": unique, "expected": expected_answer(item)}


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


def computed_transfer_messages(item: dict) -> list[dict]:
    """Ask for a scenario and its givens. The model does not write the answer key."""
    from experiments.transfer_solver import SPECS

    spec = SPECS[item["check"]]
    given_lines = ", ".join(name + " (" + unit + ")" for name, unit in spec["givens"].items())
    ask_lines = ", ".join(spec["asks"])
    return [
        {
            "role": "system",
            "content": (
                "You write one transfer question for a finance student. "
                "Reply with one JSON object and no markdown. "
                "Do not include an answer, an answer key, or the result of the calculation. "
                "Choose a new scenario and new numbers. "
                "Put every given number in scenario_text with its unit. "
                "Do not use the words always or never. "
                "Do not mention a course or a syllabus. "
                "Do not ask for the right rate unless the scenario states the inputs."
            ),
        },
        {
            "role": "user",
            "content": (
                "Item id: " + item["id"] + "\n"
                "concept: " + item["concept_id"] + "\n"
                "Diagnosed mistake: " + item["diagnosis"] + "\n"
                "Source sentence to avoid copying: " + item["source_explanation"] + "\n"
                "Return {\"concept\": \"" + item["concept_id"] + "\", \"scenario_text\": \"...\", "
                "\"givens\": {\"name\": {\"value\": 0, \"unit\": \"...\"}}, \"asks\": [\"...\"]}.\n"
                "givens must include: " + given_lines + ".\n"
                "asks must use only these names: " + ask_lines + ".\n"
                "Do not include the result of the calculation."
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
    from experiments.transfer_verified import planned_calls

    questions = len(data["misconceptions"])
    adaptation_calls = sum(row["calls"] for row in traces)
    per_condition = {
        "transfer_questions": questions,
        "transfer_questions_computed": questions,
        "transfer_questions_verified": planned_calls(data["misconceptions"]),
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
        "labels_status": "approved",
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "approval_note": APPROVAL_NOTE,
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
            "The on-target count assumes the first comment states the corrected idea, including a paraphrase the idea matcher recognizes. "
            "A miss uses the three-attempt cap. Budget the miss count. "
            "Verified transfer questions are two calls on a numeric item (write, then a blind solve) "
            "and three when the gold answer is not numeric (a judge compares the answers). "
            "The plan counts that first try. One repair repeats those calls once."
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
    """True when the comment states the corrected idea, including a paraphrase."""
    return idea_addressed(message, item)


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
    if "transfer_questions_computed" in stage_names:
        from experiments.transfer_solver import solve_transfer

        computed = []
        for item in data["misconceptions"]:
            counter["calls"] += 1
            raw = caller("transfer_computed", item)
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            solved = solve_transfer(item, parsed)
            computed.append({"id": item["id"], "ok": solved["ok"], "problems": solved["problems"], "answer_key": solved["answer_key"]})
        stages["transfer_questions_computed"] = computed
    if "transfer_questions_verified" in stage_names:
        from experiments.transfer_verified import run_verified_item

        verified = []
        for item in data["misconceptions"]:
            def ask(kind, messages, _item=item):
                counter["calls"] += 1
                result = caller("transfer_verified_" + kind, {"item": _item, "messages": messages})
                if isinstance(result, dict):
                    return result
                return {"content": result, "latency_ms": 0}
            verified.append(run_verified_item(item, ask))
        stages["transfer_questions_verified"] = verified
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
    return {"calls": counter["calls"], "stages": stages, "labels_status": data["labels_status"]}


def render_review() -> str:
    data = load_v2()
    lines = [
        "# Held-out v2 review",
        "",
        "Status: **approved** on " + APPROVED_ON + " by " + APPROVED_BY + ".",
        "",
        APPROVAL_NOTE + " The 12 helpfulness ratings below are still blank for Zachary Smith. No rating was invented.",
        "",
        "These are labels, not model results.",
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
        lines.append("Instructor decision: " + criterion.get("instructor_decision", ""))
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
        lines.append("Instructor decision: " + item.get("instructor_decision", ""))
        lines.append("")
    lines.extend(["## Scripted next answers", "", "These are the words the rule uses after feedback. They are labels, not model output.", ""])
    for student in data["students"]:
        if student["persona"] == "already_mastered":
            continue
        lines.append("- **" + student["id"] + "** still wrong: " + student["still_wrong"])
        lines.append("  Correct: " + student["correct_answer"])
    lines.extend(["", "## Personas", "", data["simulator_note"], ""])
    personas = read_json(V2 / "personas.json")["items"]
    for persona in personas:
        lines.append("- **" + persona["id"] + ".** " + persona["summary"])
        lines.append("  Instructor decision: " + persona.get("instructor_decision", ""))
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
            + " Instructor decision: " + student.get("instructor_decision", "")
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
            + ". Instructor decision: Yes. The student is still wrong after three attempts, so the escalation is warranted."
        )
    lines.append("")
    return "\n".join(lines) + "\n"


def scripted_answer(student: dict, addressed_count: int, attempt: int) -> str:
    """The answer the rule would write at this attempt. Attempt 1 is the initial explanation."""
    if student["persona"] == "already_mastered" or attempt <= 1:
        return student["initial_explanation"]
    slow = student["persona"] in {"persistent_misconception", "partial_understanding"}
    if addressed_count >= 1 and not slow:
        return student["correct_answer"]
    if addressed_count >= 2 and slow and attempt >= 3:
        return student["correct_answer"]
    return student["still_wrong"]


def v2_manifest() -> dict:
    from experiments.freeze_heldout import content_digest

    files = {}
    for name in V2_FILES:
        path = V2 / name
        files[name] = {"sha256": content_digest(path.read_bytes()), "bytes": path.stat().st_size}
    return {
        "dataset": "heldout_v2",
        "labels_status": "approved",
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "approval_note": APPROVAL_NOTE + " Approval was delegated.",
        "files": files,
    }


def write_v2_manifest() -> dict:
    manifest = v2_manifest()
    (V2 / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def v2_differences() -> list[str]:
    path = V2 / "MANIFEST.json"
    if not path.is_file():
        return ["heldout_v2 MANIFEST.json is missing"]
    locked = json.loads(path.read_text(encoding="utf-8"))
    current = v2_manifest()
    problems = []
    for field in ("labels_status", "approved_by", "approved_on"):
        if locked.get(field) != current[field]:
            problems.append(field + " in the v2 manifest does not match the lock")
    if APPROVAL_NOTE not in str(locked.get("approval_note") or ""):
        problems.append("v2 manifest omits the note that Zachary Smith did not personally review these labels")
    locked_files = locked.get("files") or {}
    for name, info in current["files"].items():
        if (locked_files.get(name) or {}).get("sha256") != info["sha256"]:
            problems.append(name + " changed after held-out v2 was frozen")
    for name in locked_files:
        if name not in current["files"]:
            problems.append(name + " is in the v2 manifest but is no longer a frozen file")
    return problems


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
    from experiments.run import append_jsonl, call_remote, load_jsonl, record_key

    data = load_v2()
    conditions = stage_conditions(args)
    injected = remote is not None
    if remote is None:
        remote = call_remote
    run_id = args.run_id or "heldout-v2-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = Path(args.out) if args.out else ROOT / "results" / run_id
    directory.mkdir(parents=True, exist_ok=True)
    raw_path = directory / "raw.jsonl"
    prior = {}
    if raw_path.exists():
        if not args.resume:
            raise SystemExit("Refusing to append to an existing stage run without --resume.")
        for row in load_jsonl(raw_path):
            if row.get("key"):
                prior[row["key"]] = row
    traces = []
    calls = 0
    verified_summaries = []

    def store(key: str, record: dict) -> dict:
        nonlocal calls
        if key in prior:
            return prior[key]
        append_jsonl(raw_path, record)
        prior[key] = record
        calls += 1
        return record

    for spec in conditions:
        if "transfer_questions" in stage_names:
            for item in data["misconceptions"]:
                key = record_key("transfer", spec, item["id"])
                if key not in prior:
                    messages = transfer_messages(item)
                    messages[1]["content"] = "Item id: " + item["id"] + "\n" + messages[1]["content"]
                    result = remote(args, spec, messages, "", "transfer")
                    content = str(result.get("content") or "")
                    try:
                        parsed = json.loads(content)
                    except json.JSONDecodeError:
                        parsed = {}
                    checked = check_transfer_question(item, parsed.get("question") or "", parsed.get("answer_key") or {})
                    store(key, {
                        "key": key,
                        "job": "transfer",
                        "condition": spec["name"],
                        "item_id": item["id"],
                        "ok": checked["ok"],
                        "problems": checked["problems"],
                        "labels_status": "approved",
                        "content": content,
                    })
        if "transfer_questions_computed" in stage_names:
            from experiments.transfer_solver import solve_transfer

            for item in data["misconceptions"]:
                key = record_key("transfer_computed", spec, item["id"])
                if key not in prior:
                    result = remote(args, spec, computed_transfer_messages(item), "", "transfer_computed")
                    content = str(result.get("content") or "")
                    try:
                        parsed = json.loads(content)
                    except json.JSONDecodeError:
                        parsed = None
                    solved = solve_transfer(item, parsed if isinstance(parsed, dict) else None)
                    store(key, {
                        "key": key,
                        "job": "transfer_computed",
                        "condition": spec["name"],
                        "item_id": item["id"],
                        "ok": solved["ok"],
                        "problems": solved["problems"],
                        "answer_key": solved["answer_key"],
                        "labels_status": "approved",
                        "content": content,
                    })
        if "transfer_questions_verified" in stage_names:
            from experiments.transfer_verified import plain_model_call, run_verified_item, write_verified_outputs

            model_call = remote if injected else plain_model_call
            saved = []
            for item in data["misconceptions"]:
                key = record_key("transfer_verified", spec, item["id"])
                if key in prior:
                    saved.append(prior[key])
                    continue

                def ask(kind, messages, _spec=spec):
                    result = model_call(args, _spec, messages, "", "transfer_verified_" + kind)
                    return {
                        "content": str(result.get("content") or ""),
                        "latency_ms": result.get("latency_ms") or 0,
                        "error": result.get("error") or "",
                    }

                outcome = run_verified_item(item, ask)
                saved.append(store(key, {
                    "key": key,
                    "job": "transfer_verified",
                    "condition": spec["name"],
                    "model": spec["model"],
                    "item_id": item["id"],
                    "concept_id": item["concept_id"],
                    "status": outcome["status"],
                    "model_judged": outcome["model_judged"],
                    "question": outcome["question"],
                    "model_answer": outcome["model_answer"],
                    "blind_answer": outcome["blind_answer"],
                    "gates": outcome["gates"],
                    "answers_agreed": outcome["answers_agreed"],
                    "first_attempt": outcome["first_attempt"],
                    "repair": outcome["repair"],
                    "calls": outcome["calls"],
                    "labels_status": "approved",
                }))
            verified_summaries.append(write_verified_outputs(directory / spec["name"], saved, spec))
        if "adaptation" in stage_names:
            by_id = {item["id"]: item for item in data["misconceptions"]}
            for student in data["students"]:
                source = by_id[student["misconception_id"]]
                joined = {**student, "target_terms": source["target_terms"], "concept_id": source["concept_id"], "misconception_id": source["id"]}
                if student["persona"] == "already_mastered":
                    key = record_key("verification", spec, student["id"], "verify-1")
                    if key not in prior:
                        remote(args, spec, verify_messages(student["initial_explanation"]), "", "verification")
                        store(key, {
                            "key": key,
                            "job": "verification",
                            "condition": spec["name"],
                            "item_id": student["id"],
                            "labels_status": "approved",
                            "addresses": True,
                        })
                    outcome = simulate(student["persona"], True)
                    addresses = True
                else:
                    key = record_key("adaptation", spec, student["id"], "feedback-1")
                    if key in prior:
                        addresses = bool(prior[key].get("addresses"))
                    else:
                        result = remote(args, spec, adapt_messages(student, source), "", "adaptation")
                        try:
                            message = json.loads(result.get("content") or "{}").get("message") or ""
                        except json.JSONDecodeError:
                            message = ""
                        addresses = concept_addressed(message, joined)
                        store(key, {
                            "key": key,
                            "job": "adaptation",
                            "condition": spec["name"],
                            "item_id": student["id"],
                            "labels_status": "approved",
                            "addresses": addresses,
                            "content": result.get("content") or "",
                        })
                    outcome = simulate(student["persona"], addresses)
                    for step in range(outcome["calls"] - 1):
                        kind = "verification" if step % 2 == 0 else "adaptation"
                        attempt = step + 2
                        step_key = record_key(kind, spec, student["id"], kind + "-" + str(attempt))
                        if step_key in prior:
                            continue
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
                        store(step_key, {
                            "key": step_key,
                            "job": kind,
                            "condition": spec["name"],
                            "item_id": student["id"],
                            "labels_status": "approved",
                            "addresses": addresses,
                        })
                traces.append({
                    "condition": spec["name"],
                    "student_id": student["id"],
                    "topic": student["topic"],
                    "persona": student["persona"],
                    "feedback_addresses": addresses,
                    **outcome,
                })
    oversight = {
        "labels_status": "approved",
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
    payload = {
        "run_id": run_id,
        "out": str(directory),
        "labels_status": "approved",
        "calls": calls,
        "conditions": [spec["name"] for spec in conditions],
        "note": "Stage run recorded. Not an official scored result.",
    }
    if verified_summaries:
        payload["verified"] = verified_summaries
    print(json.dumps(payload, indent=2))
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
                "Misconception id: " + source["id"] + "\n"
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
