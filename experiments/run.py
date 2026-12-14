"""Run the free-AI formative-loop study against Ollama or another OpenAI-compatible server.

Stdlib only. A full matrix lives in experiments/recommended-16gb.json.

    python experiments/run.py --base-url http://localhost:11434/v1 \\
        --config experiments/recommended-16gb.json --limit 6 \\
        --suite scoring,feedback,verification
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.audit import write_audit  # noqa: E402
from experiments.catalog import (  # noqa: E402
    concepts_for,
    estimate_calls,
    load_heldout,
    load_packs,
    loop_plan,
    take_explanations,
    take_responses,
    take_students,
    weakest_criterion,
)
from experiments.checks import (  # noqa: E402
    VALIDATOR_NOTE,
    compose_delivered,
    deliver,
    parse_model_json,
    present_student_quote,
    student_quote,
    validate_feedback,
    validate_scoring,
    validate_verification,
)
from experiments.client import api_key_from_env, chat  # noqa: E402
from experiments.metrics import aggregate_labels  # noqa: E402
from experiments.prompts import (  # noqa: E402
    PROMPT_VERSION,
    SCHEMA_FOR_JOB,
    feedback_messages,
    repair_messages,
    scoring_messages,
    verification_messages,
)
from experiments.settings import public_spec, resolve_conditions, transport_for  # noqa: E402
from experiments.summarize import build_summary, load_jsonl, write_summary  # noqa: E402

SUITES = ("scoring", "feedback", "verification", "loop")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Run the free-AI formative loop jobs.")
    parser.add_argument("--base-url", default="http://localhost:11434/v1")
    parser.add_argument("--models", default="", help="Comma-separated model names. Ignored when --config is set. baseline always runs and makes no calls.")
    parser.add_argument("--suite", default="all", help="Comma-separated: scoring,feedback,verification,loop,all")
    parser.add_argument(
        "--stages",
        default="",
        help=(
            "Comma-separated held-out v2 stages: transfer_questions,transfer_questions_computed,transfer_questions_verified,adaptation,oversight,feedback_quality. "
            "When set, only these stages are planned. The v1 suites are not run."
        ),
    )
    parser.add_argument("--limit", type=int, default=0, help="Seeded stratified sample size per job. 0 means the full set.")
    parser.add_argument("--sample", type=int, default=0, help="Alias of --limit.")
    parser.add_argument("--config", default="", help="JSON file with a conditions list. Keys in the file override CLI defaults.")
    parser.add_argument("--condition", default="", help="Name for this settings bundle when --config is not used.")
    parser.add_argument("--conditions", default="", help="Comma-separated condition names to run. Default is every condition.")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--temperature", type=float, default=0)
    parser.add_argument("--num-ctx", type=int, default=0, help="Ollama context length. Honored on native /api/chat, ignored on /v1.")
    parser.add_argument("--max-tokens", type=int, default=0)
    parser.add_argument("--thinking", default="unset", help="on, off, or unset. off sends reasoning_effort none or think false.")
    parser.add_argument("--structured", action="store_true", help="Ask for JSON schema output (Ollama format, or OpenAI json_schema).")
    parser.add_argument("--samples", type=int, default=1, help="Verification samples per item. Other jobs stay at one call.")
    parser.add_argument("--consistency", default="majority", help="majority or unanimous, used when --samples is greater than 1.")
    parser.add_argument("--api", default="auto", help="auto, openai, or ollama. auto uses native /api/chat on port 11434.")
    parser.add_argument("--truncation-fallback", default="thinking_off", help="thinking_off retries an empty completion once with thinking disabled. none records it.")
    parser.add_argument("--api-key-env", default="", help="Environment variable holding the key. The key is not printed.")
    parser.add_argument("--no-json-mode", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Print the call plan and exit.")
    parser.add_argument("--out", default="", help="Results directory. Defaults to results/<run_id>.")
    return parser.parse_args(argv)


def resolved_limit(args):
    if args.sample and args.limit and args.sample != args.limit:
        raise SystemExit("--limit and --sample are both set and they disagree.")
    value = args.sample or args.limit or 0
    return value or None


def selected_suites(text: str) -> set[str]:
    parts = [part.strip() for part in text.split(",") if part.strip()]
    if not parts or "all" in parts:
        return set(SUITES)
    unknown = [part for part in parts if part not in SUITES]
    if unknown:
        raise SystemExit("Unknown suite: " + ", ".join(unknown))
    return set(parts)


def selected_models(text: str) -> list[str]:
    models = []
    for part in text.split(","):
        name = part.strip()
        if name and name != "baseline" and name not in models:
            models.append(name)
    return models


def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_done(path: Path) -> set:
    done = set()
    for row in load_jsonl(path):
        if row.get("key"):
            done.add(row["key"])
    return done


def record_key(job: str, spec, item_id: str, suffix: str = "") -> str:
    if spec is None:
        name, model = "baseline", "baseline"
    else:
        name, model = spec["name"], spec["model"]
    parts = [job, name, model, item_id]
    if suffix:
        parts.append(suffix)
    return "|".join(parts)


def _schema(job: str, spec, no_json_mode: bool):
    if spec is None or not spec.get("structured") or no_json_mode:
        return None, "reply"
    name, schema = SCHEMA_FOR_JOB[job]
    return schema, name


def _chat(args, spec, messages, api_key, schema, schema_name, thinking, seed):
    return chat(
        args.base_url,
        spec["model"],
        messages,
        temperature=spec["temperature"],
        seed=seed,
        timeout=spec.get("timeout") or args.timeout,
        api_key=api_key,
        retries=args.retries,
        json_mode=not args.no_json_mode and schema is None,
        max_tokens=spec.get("max_tokens"),
        num_ctx=spec.get("num_ctx"),
        thinking=thinking,
        json_schema=schema,
        schema_name=schema_name,
        transport=transport_for(args.base_url, spec.get("api") or args.api),
    )


def _parses(content) -> bool:
    try:
        return isinstance(parse_model_json(content), dict)
    except (json.JSONDecodeError, TypeError, ValueError):
        return False


def _needs_fallback(result: dict, thinking_sent, spec) -> bool:
    if spec.get("truncation_fallback") == "none":
        return False
    if thinking_sent is False:
        return False
    if result.get("error"):
        return False
    return not str(result.get("content") or "").strip()


def call_remote(args, spec, messages, api_key, job: str, seed: int | None = None) -> dict:
    """One task call, a thinking-off retry when the reply is empty, then JSON repair."""
    schema, schema_name = _schema(job, spec, args.no_json_mode)
    used_seed = args.seed if seed is None else seed
    thinking = spec.get("thinking")
    result = _chat(args, spec, messages, api_key, schema, schema_name, thinking, used_seed)
    if _needs_fallback(result, thinking, spec):
        first = result
        second = _chat(args, spec, messages, api_key, schema, schema_name, False, used_seed)
        attempts = first["attempts"] + second["attempts"]
        latency = first["latency_ms"] + second["latency_ms"]
        saw_truncation = bool(first.get("truncated") or second.get("truncated") or first.get("reasoning"))
        if str(second.get("content") or "").strip():
            second["attempts"] = attempts
            second["latency_ms"] = latency
            second["truncated"] = saw_truncation or bool(second.get("truncated"))
            second["truncation_recovered"] = True
            second["first_finish_reason"] = first.get("finish_reason") or ""
            second["first_reasoning"] = first.get("reasoning") or ""
            result = second
        else:
            result["attempts"] = attempts
            result["latency_ms"] = latency
            result["truncated"] = True if saw_truncation or first.get("truncated") else result.get("truncated")
            result["truncation_recovered"] = False
            result["first_finish_reason"] = first.get("finish_reason") or ""
            result["first_reasoning"] = first.get("reasoning") or ""
            if second.get("error") and not result.get("error"):
                result["error"] = second["error"]
    else:
        result["truncation_recovered"] = False
    if result.get("error"):
        return result
    content = str(result.get("content") or "")
    if content.strip() and not _parses(content):
        repair = _chat(args, spec, repair_messages(content), api_key, schema, schema_name, False, used_seed)
        result["attempts"] += repair["attempts"]
        result["latency_ms"] += repair["latency_ms"]
        result["repaired"] = True
        if not repair.get("error") and str(repair.get("content") or "").strip():
            result["content"] = repair["content"]
            result["error"] = ""
        elif repair.get("error") and not result.get("error"):
            result["error"] = repair["error"]
    return result


def transport_failure(remote: dict | None) -> str:
    if remote is None:
        return ""
    if remote.get("error"):
        return str(remote["error"])
    if not str(remote.get("content") or "").strip():
        if remote.get("truncated") or str(remote.get("reasoning") or "").strip() or str(remote.get("first_reasoning") or "").strip():
            return "truncated"
        return "empty_content"
    return ""


def base_record(args, spec, run_id, job, item_id, key, remote) -> dict:
    called = remote is not None
    reasoning = "" if not called else (remote.get("reasoning") or "")
    first_reasoning = "" if not called else (remote.get("first_reasoning") or "")
    return {
        "run_id": run_id,
        "job": job,
        "model": "baseline" if spec is None else spec["model"],
        "condition": "baseline" if spec is None else spec["name"],
        "item_id": item_id,
        "key": key,
        "prompt_version": PROMPT_VERSION,
        "temperature": 0 if spec is None else spec["temperature"],
        "seed": args.seed,
        "num_ctx": None if spec is None else spec.get("num_ctx"),
        "max_tokens": None if spec is None else spec.get("max_tokens"),
        "thinking": None if spec is None else spec.get("thinking"),
        "structured": False if spec is None else bool(spec.get("structured")),
        "api": "" if spec is None else spec.get("api") or "auto",
        "transport": "" if spec is None else transport_for(args.base_url, spec.get("api") or args.api),
        "samples": 1 if spec is None else spec.get("samples") or 1,
        "consistency": "" if spec is None else spec.get("consistency") or "majority",
        "model_called": called,
        "latency_ms": 0 if not called else remote.get("latency_ms") or 0,
        "attempts": 0 if not called else remote.get("attempts") or 0,
        "error": "" if not called else remote.get("error") or "",
        "finish_reason": "" if not called else remote.get("finish_reason") or "",
        "truncated": bool(called and remote.get("truncated")),
        "truncation_recovered": bool(called and remote.get("truncation_recovered")),
        "reasoning_chars": len(reasoning) + len(first_reasoning),
        "raw": "" if not called else remote.get("content") or "",
        "reasoning": reasoning,
        "first_reasoning": first_reasoning,
    }


def score_payload(pack, item, raw):
    verdict = validate_scoring(raw, item["response"], [criterion["id"] for criterion in pack["criteria"]])
    rows = []
    for criterion in verdict["criteria"]:
        rows.append({
            **criterion,
            "gold": str(item["gold"].get(criterion["criterion_id"], "")),
        })
    return verdict["ok"], verdict["reason"], rows


def baseline_scoring_raw(pack, item) -> dict:
    quote = student_quote(item["response"])
    return {
        "criteria": [
            {
                "criterion_id": criterion["id"],
                "level": "2",
                "evidence_quote": quote,
                "missing_element": "Baseline does not choose a gap.",
            }
            for criterion in pack["criteria"]
        ]
    }


def baseline_feedback_raw(item, criterion, concepts, exemplar: str = "") -> dict:
    concept = concepts[0]
    shown = present_student_quote(item["response"], exemplar, concept["text"])
    message = concept["text"] if not shown["lead"] else shown["lead"] + " " + concept["text"]
    return {
        "criterion_id": criterion["id"],
        "concept_id": concept["id"],
        "evidence_quote": shown["span"],
        "message": message,
    }


def allowed_feedback_text(criterion, concepts) -> str:
    return "\n".join([criterion["description"], criterion["name"], *[concept["text"] for concept in concepts]])


def _participants(conditions):
    return [None, *conditions]


def run_scoring(args, responses, packs, conditions, raw_path, done, run_id, api_key):
    for item in responses:
        pack = packs[item["pack_id"]]
        for spec in _participants(conditions):
            key = record_key("scoring", spec, item["id"])
            if key in done:
                continue
            if spec is None:
                raw = baseline_scoring_raw(pack, item)
                remote = None
                ok, reason, rows = score_payload(pack, item, raw)
            else:
                remote = call_remote(args, spec, scoring_messages(pack, item), api_key, "scoring")
                failure = transport_failure(remote)
                if failure:
                    ok, reason, rows = False, failure, []
                else:
                    ok, reason, rows = score_payload(pack, item, remote["content"])
            record = base_record(args, spec, run_id, "scoring", item["id"], key, remote)
            record.update({
                "ok": ok,
                "reason": reason,
                "criteria": rows,
                "pack_id": item["pack_id"],
                "student_text": item["response"],
            })
            append_jsonl(raw_path, record)
            done.add(key)


def _feedback_record(args, spec, run_id, job, item, key, remote, verdict, delivered, quote_inserted, extra):
    record = base_record(args, spec, run_id, job, item["id"], key, remote)
    record.update({
        "ok": bool(verdict.get("ok")),
        "reason": verdict.get("reason", ""),
        "criterion_id": extra.get("criterion_id", ""),
        "concept_id": verdict.get("concept_id", ""),
        "evidence_quote": verdict.get("evidence_quote", ""),
        "model_quote": verdict.get("model_quote", ""),
        "message": verdict.get("message", ""),
        "quote_match": verdict.get("quote_match", ""),
        "message_quote_match": verdict.get("message_quote_match", ""),
        "novel_words": verdict.get("novel_words") or [],
        "missing_phrase": verdict.get("missing_phrase", ""),
        "quote_inserted": quote_inserted,
        "delivered_text": delivered["text"],
        "delivered_source": delivered["source"],
        "invalid_reached": delivered["invalid_reached"],
        "student_text": item["response"],
        "pack_id": item["pack_id"],
    })
    record.update(extra)
    return record


def _judge_feedback(args, spec, item, criterion, concepts, exemplar, allowed, api_key, gold_level=""):
    """Model feedback is judged against the authored gold level. The baseline is not.

    Gold ``"4"`` means that criterion is already met, so a model ask on it
    is already_satisfied even when the wording is not the concept's. A
    declarative claim is not that ask. A settled correct_direction is
    judged by direction_contradiction instead. The baseline is the approved
    ask, and it is the fallback, so it is not rejected for repeating
    itself. direction_contradiction does not depend on the gold level.
    The cash-flow sign comes from the concept's when entries, matched in
    the claim or the student text, not from an item id.
    """
    shown = present_student_quote(item["response"], exemplar, concepts[0]["text"])
    fallback = concepts[0]["text"] if not shown["lead"] else shown["lead"] + " " + concepts[0]["text"]
    judged_gold = "" if spec is None else gold_level
    if spec is None:
        raw = baseline_feedback_raw(item, criterion, concepts, exemplar)
        verdict = validate_feedback(
            raw, item["response"], criterion["id"], concepts, exemplar, allowed, gold_level=judged_gold,
        )
        remote = None
    else:
        remote = call_remote(args, spec, feedback_messages({}, item, criterion, concepts), api_key, "feedback")
        failure = transport_failure(remote)
        if failure:
            verdict = {"ok": False, "reason": failure, "message": "", "evidence_quote": "", "novel_words": []}
        else:
            verdict = validate_feedback(
                remote["content"], item["response"], criterion["id"], concepts, exemplar, allowed, gold_level=judged_gold,
            )
    if verdict.get("ok"):
        composed = compose_delivered(verdict.get("message", ""), verdict.get("evidence_quote", ""))
        delivered = deliver(composed["text"], True, fallback)
        inserted = composed["inserted"]
    else:
        delivered = deliver("", False, fallback)
        inserted = False
    return remote, verdict, delivered, inserted


def run_feedback(args, responses, packs, bank, conditions, raw_path, done, run_id, api_key):
    for item in responses:
        pack = packs[item["pack_id"]]
        criterion_id = weakest_criterion(item)
        criterion = next(row for row in pack["criteria"] if row["id"] == criterion_id)
        concepts = concepts_for(bank, item["pack_id"], criterion_id)
        exemplar = pack.get("exemplars", {}).get("4", "")
        allowed = allowed_feedback_text(criterion, concepts)
        gold_level = str((item.get("gold") or {}).get(criterion_id, ""))
        for spec in _participants(conditions):
            key = record_key("feedback", spec, item["id"])
            if key in done:
                continue
            remote, verdict, delivered, inserted = _judge_feedback(
                args, spec, item, criterion, concepts, exemplar, allowed, api_key, gold_level,
            )
            record = _feedback_record(
                args, spec, run_id, "feedback", item, key, remote, verdict, delivered, inserted,
                {"criterion_id": criterion_id},
            )
            append_jsonl(raw_path, record)
            done.add(key)


def _sample_decision(remote) -> tuple[bool, str, str]:
    failure = transport_failure(remote)
    if failure:
        return False, failure, "abstain"
    verdict = validate_verification(remote.get("content"))
    if not verdict.get("ok"):
        return False, verdict.get("reason") or "json_parse", "abstain"
    return True, "", verdict.get("label") or "abstain"


def run_verification(args, explanations, conditions, raw_path, done, run_id, api_key):
    for item in explanations:
        for spec in _participants(conditions):
            key = record_key("verification", spec, item["id"])
            if key in done:
                continue
            if spec is None:
                remote = None
                record = base_record(args, spec, run_id, "verification", item["id"], key, remote)
                record.update({
                    "ok": True,
                    "reason": "baseline_abstain",
                    "label": "abstain",
                    "gold": item["label"],
                    "domain": item["domain"],
                    "raw": json.dumps({"label": "abstain"}),
                })
                append_jsonl(raw_path, record)
                done.add(key)
                continue
            repeats = max(1, int(spec.get("samples") or 1))
            samples = []
            total_latency = 0
            total_attempts = 0
            for index in range(repeats):
                remote = call_remote(
                    args, spec, verification_messages(item), api_key, "verification", seed=args.seed + index,
                )
                ok, reason, label = _sample_decision(remote)
                total_latency += remote.get("latency_ms") or 0
                total_attempts += remote.get("attempts") or 0
                samples.append({
                    "seed": args.seed + index,
                    "ok": ok,
                    "reason": reason,
                    "label": label,
                    "content": remote.get("content") or "",
                    "reasoning": remote.get("reasoning") or "",
                    "first_reasoning": remote.get("first_reasoning") or "",
                    "finish_reason": remote.get("finish_reason") or "",
                    "truncated": bool(remote.get("truncated")),
                    "truncation_recovered": bool(remote.get("truncation_recovered")),
                    "error": remote.get("error") or "",
                    "latency_ms": remote.get("latency_ms") or 0,
                    "attempts": remote.get("attempts") or 0,
                })
            labels = [sample["label"] if sample["ok"] else "abstain" for sample in samples]
            if repeats == 1:
                final_label = samples[0]["label"]
                final_ok = samples[0]["ok"]
                final_reason = samples[0]["reason"]
            elif all(sample["reason"] == "truncated" for sample in samples):
                final_label, final_ok, final_reason = "abstain", False, "truncated"
            elif not any(sample["ok"] for sample in samples):
                final_label, final_ok, final_reason = "abstain", False, samples[-1]["reason"]
            else:
                final_label = aggregate_labels(labels, spec.get("consistency") or "majority")
                final_ok = True
                final_reason = "" if final_label != "abstain" else "consistency_abstain"
            chosen = next((sample for sample in samples if sample["label"] == final_label and sample["content"]), samples[-1])
            remote = {
                "content": chosen.get("content") or "",
                "reasoning": chosen.get("reasoning") or "",
                "first_reasoning": chosen.get("first_reasoning") or "",
                "finish_reason": chosen.get("finish_reason") or "",
                "truncated": any(sample["truncated"] for sample in samples),
                "truncation_recovered": any(sample["truncation_recovered"] for sample in samples),
                "latency_ms": total_latency,
                "attempts": total_attempts,
                "error": "" if final_ok or final_reason in {"truncated", "consistency_abstain", "json_parse", "schema", "empty_content"} else (chosen.get("error") or ""),
            }
            if final_reason in {"truncated", "empty_content"} or (samples[-1].get("error") and not final_ok):
                remote["error"] = samples[-1].get("error") or ""
            record = base_record(args, spec, run_id, "verification", item["id"], key, remote)
            record.update({
                "ok": final_ok,
                "reason": final_reason,
                "label": final_label,
                "gold": item["label"],
                "domain": item["domain"],
                "sample_labels": labels,
                "samples": samples,
            })
            append_jsonl(raw_path, record)
            done.add(key)


def run_loop(args, students, packs, bank, conditions, raw_path, done, run_id, api_key):
    for student in students:
        pack = packs[student["pack_id"]]
        for spec in _participants(conditions):
            outcome_key = record_key("loop", spec, student["id"], "outcome")
            if outcome_key in done:
                continue
            invalid = 0
            feedback_count = 0
            attempts_used = 0
            outcome = "escalate"
            for step in loop_plan(student):
                attempt = student["attempts"][step["attempt"]]
                item = {
                    "id": student["id"] + "-a" + str(step["attempt"]),
                    "pack_id": student["pack_id"],
                    "response": attempt["response"],
                    "gold": attempt["gold"],
                }
                if step["kind"] == "score":
                    attempts_used = step["attempt"] + 1
                    key = record_key("loop", spec, item["id"], "score")
                    if key not in done:
                        if spec is None:
                            remote = None
                            ok, reason, rows = score_payload(pack, item, baseline_scoring_raw(pack, item))
                        else:
                            remote = call_remote(args, spec, scoring_messages(pack, item), api_key, "scoring")
                            failure = transport_failure(remote)
                            if failure:
                                ok, reason, rows = False, failure, []
                            else:
                                ok, reason, rows = score_payload(pack, item, remote["content"])
                        record = base_record(args, spec, run_id, "loop", item["id"], key, remote)
                        record.update({
                            "student_id": student["id"],
                            "step": "score",
                            "attempt": step["attempt"],
                            "ok": ok,
                            "reason": reason,
                            "criteria": rows,
                            "profile": student["profile"],
                            "student_text": item["response"],
                        })
                        append_jsonl(raw_path, record)
                        done.add(key)
                elif step["kind"] == "feedback":
                    feedback_count += 1
                    criterion_id = weakest_criterion(item)
                    criterion = next(row for row in pack["criteria"] if row["id"] == criterion_id)
                    concepts = concepts_for(bank, student["pack_id"], criterion_id)
                    key = record_key("loop", spec, item["id"], "feedback")
                    if key not in done:
                        exemplar = pack.get("exemplars", {}).get("4", "")
                        allowed = allowed_feedback_text(criterion, concepts)
                        gold_level = str((item.get("gold") or {}).get(criterion_id, ""))
                        remote, verdict, delivered, inserted = _judge_feedback(
                            args, spec, item, criterion, concepts, exemplar, allowed, api_key, gold_level,
                        )
                        invalid += int(bool(delivered["invalid_reached"]))
                        record = _feedback_record(
                            args, spec, run_id, "loop", item, key, remote, verdict, delivered, inserted,
                            {
                                "criterion_id": criterion_id,
                                "student_id": student["id"],
                                "step": "feedback",
                                "attempt": step["attempt"],
                                "profile": student["profile"],
                            },
                        )
                        append_jsonl(raw_path, record)
                        done.add(key)
                elif step["kind"] == "mastered":
                    outcome = "mastered"
                elif step["kind"] == "escalate":
                    outcome = "escalate"
            if outcome_key not in done:
                record = base_record(args, spec, run_id, "loop", student["id"], outcome_key, None)
                record.update({
                    "student_id": student["id"],
                    "step": "outcome",
                    "outcome": outcome,
                    "attempts_used": attempts_used,
                    "invalid_reached": False,
                    "invalid_feedback_reached": invalid,
                    "feedback_steps": feedback_count,
                    "profile": student["profile"],
                    "ok": True,
                    "reason": "",
                })
                append_jsonl(raw_path, record)
                done.add(outcome_key)


def main(argv=None) -> int:
    args = parse_args(argv)
    if str(getattr(args, "stages", "") or "").strip():
        from experiments.heldout_v2 import main_stages
        return main_stages(args)
    if args.samples < 1:
        print("samples must be at least 1", file=sys.stderr)
        return 2
    suites = selected_suites(args.suite)
    models = selected_models(args.models)
    if args.config and args.models.strip():
        print("Using conditions from the config file. --models is not a filter; use --conditions.", file=sys.stderr)
    conditions = resolve_conditions(args, models)
    limit = resolved_limit(args)
    heldout = load_heldout()
    packs = load_packs()
    missing = sorted({item["pack_id"] for item in heldout["responses"]} - set(packs))
    if missing:
        raise SystemExit("Missing rubric packs: " + ", ".join(missing))
    responses = take_responses(heldout["responses"], limit, args.seed)
    explanations = take_explanations(heldout["explanations"], limit, args.seed)
    students = take_students(heldout["students"], limit, args.seed)
    visible = [public_spec(spec, args.base_url) for spec in conditions]
    if any(spec.get("num_ctx") and row["transport"] == "openai" for spec, row in zip(conditions, visible)):
        print(
            "num_ctx is set for an OpenAI-compatible route. That route ignores num_ctx. Use --api ollama so options.num_ctx reaches native /api/chat.",
            file=sys.stderr,
        )
    plan = estimate_calls(
        heldout,
        [spec["model"] for spec in conditions],
        suites,
        limit,
        seed=args.seed,
        conditions=[{"name": spec["name"], "model": spec["model"], "samples": spec.get("samples") or 1} for spec in conditions],
    )
    plan["conditions"] = visible
    plan["prompt_version"] = PROMPT_VERSION
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    if not conditions:
        print("No remote models listed. The deterministic baseline will still run.", file=sys.stderr)
    run_id = args.run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    directory = Path(args.out) if args.out else ROOT / "results" / run_id
    directory.mkdir(parents=True, exist_ok=True)
    raw_path = directory / "raw.jsonl"
    if raw_path.exists() and not args.resume and not args.run_id:
        raise SystemExit("Refusing to append to an existing run without --resume.")
    if raw_path.exists() and args.run_id and not args.resume:
        raise SystemExit("Run id already exists. Pass --resume to continue it.")
    api_key = api_key_from_env(args.api_key_env)
    done = load_done(raw_path) if args.resume or raw_path.exists() else set()
    if "scoring" in suites:
        run_scoring(args, responses, packs, conditions, raw_path, done, run_id, api_key)
    if "feedback" in suites:
        run_feedback(args, responses, packs, heldout["concepts"], conditions, raw_path, done, run_id, api_key)
    if "verification" in suites:
        run_verification(args, explanations, conditions, raw_path, done, run_id, api_key)
    if "loop" in suites:
        run_loop(args, students, packs, heldout["concepts"], conditions, raw_path, done, run_id, api_key)
    records = load_jsonl(raw_path)
    summary = build_summary(records, plan, [spec["model"] for spec in conditions], {
        "run_id": run_id,
        "labels_status": heldout["labels_status"],
        "approved_by": heldout.get("approved_by"),
        "approved_on": heldout.get("approved_on"),
        "base_url": args.base_url,
        "temperature": args.temperature,
        "seed": args.seed,
        "prompt_version": PROMPT_VERSION,
        "validator_note": VALIDATOR_NOTE,
        "conditions": visible,
    })
    write_summary(directory, summary)
    write_audit(directory, records)
    print(json.dumps({
        "run_id": run_id,
        "out": str(directory),
        "records": len(records),
        "model_calls_total": plan["model_calls_total"],
        "prompt_version": PROMPT_VERSION,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
