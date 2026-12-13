"""Run the free-AI formative-loop study against an OpenAI-compatible server.

Stdlib only. Example:

    python experiments/run.py --base-url http://localhost:11434/v1 \\
        --models gemma4:26b-a4b-it-qat,gemma4:12b,qwen3.5:9b,llama3.1:8b --suite all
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

from experiments.catalog import (  # noqa: E402
    concepts_for,
    estimate_calls,
    load_heldout,
    load_packs,
    loop_plan,
    weakest_criterion,
)
from experiments.checks import (  # noqa: E402
    deliver,
    parse_model_json,
    student_quote,
    validate_feedback,
    validate_scoring,
    validate_verification,
)
from experiments.client import api_key_from_env, chat  # noqa: E402
from experiments.prompts import (  # noqa: E402
    feedback_messages,
    repair_messages,
    scoring_messages,
    verification_messages,
)
from experiments.summarize import build_summary, load_jsonl, write_summary  # noqa: E402

SUITES = ("scoring", "feedback", "verification", "loop")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Run the free-AI formative loop jobs.")
    parser.add_argument("--base-url", default="http://localhost:11434/v1")
    parser.add_argument("--models", default="", help="Comma-separated model names. baseline always runs and makes no calls.")
    parser.add_argument("--suite", default="all", help="Comma-separated: scoring,feedback,verification,loop,all")
    parser.add_argument("--limit", type=int, default=0, help="Max items per job. 0 means the full set.")
    parser.add_argument("--run-id", default="")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--retries", type=int, default=2)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--temperature", type=float, default=0)
    parser.add_argument("--api-key-env", default="", help="Environment variable holding the key. The key is not printed.")
    parser.add_argument("--no-json-mode", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Print the call plan and exit.")
    parser.add_argument("--out", default="", help="Results directory. Defaults to results/<run_id>.")
    return parser.parse_args(argv)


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


def clip(items, limit: int):
    if limit and limit > 0:
        return list(items)[:limit]
    return list(items)


def append_jsonl(path: Path, record: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_done(path: Path) -> set:
    done = set()
    for row in load_jsonl(path):
        if row.get("key"):
            done.add(row["key"])
    return done


def call_remote(args, model, messages, api_key) -> dict:
    result = chat(
        args.base_url,
        model,
        messages,
        temperature=args.temperature,
        seed=args.seed,
        timeout=args.timeout,
        api_key=api_key,
        retries=args.retries,
        json_mode=not args.no_json_mode,
    )
    if result["error"] or not result["content"]:
        return result
    try:
        parsed_ok = isinstance(parse_model_json(result["content"]), dict)
    except (json.JSONDecodeError, TypeError, ValueError):
        parsed_ok = False
    if not parsed_ok:
        repair = chat(
            args.base_url,
            model,
            repair_messages(result["content"]),
            temperature=args.temperature,
            seed=args.seed,
            timeout=args.timeout,
            api_key=api_key,
            retries=args.retries,
            json_mode=not args.no_json_mode,
        )
        result["attempts"] += repair["attempts"]
        result["latency_ms"] += repair["latency_ms"]
        if not repair["error"] and repair["content"]:
            result["content"] = repair["content"]
            result["error"] = ""
        elif repair["error"] and not result["error"]:
            result["error"] = repair["error"]
    return result


def base_record(args, run_id, job, model, item_id, key, remote) -> dict:
    return {
        "run_id": run_id,
        "job": job,
        "model": model,
        "item_id": item_id,
        "key": key,
        "temperature": args.temperature,
        "seed": args.seed,
        "model_called": remote is not None,
        "latency_ms": 0 if remote is None else remote["latency_ms"],
        "attempts": 0 if remote is None else remote["attempts"],
        "error": "" if remote is None else remote["error"],
        "raw": "" if remote is None else remote["content"],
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


def baseline_feedback_raw(item, criterion, concepts) -> dict:
    concept = concepts[0]
    quote = student_quote(item["response"])
    return {
        "criterion_id": criterion["id"],
        "concept_id": concept["id"],
        "evidence_quote": quote,
        "message": 'You wrote "' + quote + '". ' + concept["text"],
    }


def allowed_feedback_text(criterion, concepts) -> str:
    return "\n".join([criterion["description"], criterion["name"], *[concept["text"] for concept in concepts]])


def run_scoring(args, heldout, packs, models, raw_path, done, run_id, api_key):
    for item in clip(heldout["responses"], args.limit):
        pack = packs[item["pack_id"]]
        for model in ["baseline", *models]:
            key = "scoring|" + model + "|" + item["id"]
            if key in done:
                continue
            if model == "baseline":
                raw = baseline_scoring_raw(pack, item)
                remote = None
            else:
                remote = call_remote(args, model, scoring_messages(pack, item), api_key)
                raw = remote["content"]
            ok, reason, rows = score_payload(pack, item, raw)
            record = base_record(args, run_id, "scoring", model, item["id"], key, remote)
            record.update({"ok": ok, "reason": reason, "criteria": rows, "pack_id": item["pack_id"]})
            append_jsonl(raw_path, record)
            done.add(key)


def run_feedback(args, heldout, packs, bank, models, raw_path, done, run_id, api_key):
    for item in clip(heldout["responses"], args.limit):
        pack = packs[item["pack_id"]]
        criterion_id = weakest_criterion(item)
        criterion = next(row for row in pack["criteria"] if row["id"] == criterion_id)
        concepts = concepts_for(bank, item["pack_id"], criterion_id)
        exemplar = pack.get("exemplars", {}).get("4", "")
        allowed = allowed_feedback_text(criterion, concepts)
        for model in ["baseline", *models]:
            key = "feedback|" + model + "|" + item["id"]
            if key in done:
                continue
            if model == "baseline":
                raw = baseline_feedback_raw(item, criterion, concepts)
                remote = None
            else:
                remote = call_remote(args, model, feedback_messages(pack, item, criterion, concepts), api_key)
                raw = remote["content"]
            verdict = validate_feedback(raw, item["response"], criterion_id, concepts, exemplar, allowed)
            fallback = 'You wrote "' + student_quote(item["response"]) + '". ' + concepts[0]["text"]
            delivered = deliver(verdict.get("message", ""), bool(verdict.get("ok")), fallback)
            record = base_record(args, run_id, "feedback", model, item["id"], key, remote)
            record.update({
                "ok": bool(verdict.get("ok")),
                "reason": verdict.get("reason", ""),
                "criterion_id": criterion_id,
                "concept_id": verdict.get("concept_id", ""),
                "delivered_source": delivered["source"],
                "invalid_reached": delivered["invalid_reached"],
                "pack_id": item["pack_id"],
            })
            append_jsonl(raw_path, record)
            done.add(key)


def run_verification(args, heldout, models, raw_path, done, run_id, api_key):
    for item in clip(heldout["explanations"], args.limit):
        for model in ["baseline", *models]:
            key = "verification|" + model + "|" + item["id"]
            if key in done:
                continue
            if model == "baseline":
                remote = None
                verdict = {"ok": True, "reason": "baseline_abstain", "label": "abstain"}
                raw = {"label": "abstain"}
            else:
                remote = call_remote(args, model, verification_messages(item), api_key)
                raw = remote["content"]
                verdict = validate_verification(raw)
            record = base_record(args, run_id, "verification", model, item["id"], key, remote)
            record.update({
                "ok": bool(verdict.get("ok")),
                "reason": verdict.get("reason", ""),
                "label": verdict.get("label") or "abstain",
                "gold": item["label"],
                "domain": item["domain"],
                "raw": raw if isinstance(raw, str) else json.dumps(raw),
            })
            append_jsonl(raw_path, record)
            done.add(key)


def run_loop(args, heldout, packs, bank, models, raw_path, done, run_id, api_key):
    for student in clip(heldout["students"], args.limit):
        pack = packs[student["pack_id"]]
        for model in ["baseline", *models]:
            outcome_key = "loop|" + model + "|" + student["id"] + "|outcome"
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
                    key = "loop|" + model + "|" + item["id"] + "|score"
                    if key not in done:
                        if model == "baseline":
                            raw = baseline_scoring_raw(pack, item)
                            remote = None
                        else:
                            remote = call_remote(args, model, scoring_messages(pack, item), api_key)
                            raw = remote["content"]
                        ok, reason, rows = score_payload(pack, item, raw)
                        record = base_record(args, run_id, "loop", model, item["id"], key, remote)
                        record.update({
                            "student_id": student["id"],
                            "step": "score",
                            "attempt": step["attempt"],
                            "ok": ok,
                            "reason": reason,
                            "criteria": rows,
                            "profile": student["profile"],
                        })
                        append_jsonl(raw_path, record)
                        done.add(key)
                elif step["kind"] == "feedback":
                    feedback_count += 1
                    criterion_id = weakest_criterion(item)
                    criterion = next(row for row in pack["criteria"] if row["id"] == criterion_id)
                    concepts = concepts_for(bank, student["pack_id"], criterion_id)
                    key = "loop|" + model + "|" + item["id"] + "|feedback"
                    if key not in done:
                        if model == "baseline":
                            raw = baseline_feedback_raw(item, criterion, concepts)
                            remote = None
                        else:
                            remote = call_remote(args, model, feedback_messages(pack, item, criterion, concepts), api_key)
                            raw = remote["content"]
                        verdict = validate_feedback(
                            raw, item["response"], criterion_id, concepts,
                            pack.get("exemplars", {}).get("4", ""),
                            allowed_feedback_text(criterion, concepts),
                        )
                        fallback = 'You wrote "' + student_quote(item["response"]) + '". ' + concepts[0]["text"]
                        delivered = deliver(verdict.get("message", ""), bool(verdict.get("ok")), fallback)
                        invalid += int(bool(delivered["invalid_reached"]))
                        record = base_record(args, run_id, "loop", model, item["id"], key, remote)
                        record.update({
                            "student_id": student["id"],
                            "step": "feedback",
                            "attempt": step["attempt"],
                            "ok": bool(verdict.get("ok")),
                            "reason": verdict.get("reason", ""),
                            "delivered_source": delivered["source"],
                            "invalid_reached": delivered["invalid_reached"],
                            "profile": student["profile"],
                        })
                        append_jsonl(raw_path, record)
                        done.add(key)
                elif step["kind"] == "mastered":
                    outcome = "mastered"
                elif step["kind"] == "escalate":
                    outcome = "escalate"
            if outcome_key not in done:
                record = base_record(args, run_id, "loop", model, student["id"], outcome_key, None)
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
    if args.temperature != 0:
        print("Temperature is fixed at 0 for this protocol.", file=sys.stderr)
        return 2
    suites = selected_suites(args.suite)
    models = selected_models(args.models)
    heldout = load_heldout()
    packs = load_packs()
    missing = sorted({item["pack_id"] for item in heldout["responses"]} - set(packs))
    if missing:
        raise SystemExit("Missing rubric packs: " + ", ".join(missing))
    plan = estimate_calls(heldout, models, suites, args.limit or None)
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    if not models and suites:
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
        run_scoring(args, heldout, packs, models, raw_path, done, run_id, api_key)
    if "feedback" in suites:
        run_feedback(args, heldout, packs, heldout["concepts"], models, raw_path, done, run_id, api_key)
    if "verification" in suites:
        run_verification(args, heldout, models, raw_path, done, run_id, api_key)
    if "loop" in suites:
        run_loop(args, heldout, packs, heldout["concepts"], models, raw_path, done, run_id, api_key)
    records = load_jsonl(raw_path)
    summary = build_summary(records, plan, models, {
        "run_id": run_id,
        "labels_status": heldout["labels_status"],
        "base_url": args.base_url,
        "temperature": args.temperature,
        "seed": args.seed,
    })
    write_summary(directory, summary)
    print(json.dumps({"run_id": run_id, "out": str(directory), "records": len(records), "model_calls_total": plan["model_calls_total"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
