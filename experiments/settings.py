"""Named generation conditions from the CLI and an optional JSON file."""
from __future__ import annotations

import json
from pathlib import Path


def parse_thinking(value):
    if value is None or value == "" or value == "unset":
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "on", "yes"}:
        return True
    if text in {"0", "false", "off", "none", "no"}:
        return False
    raise SystemExit("thinking must be on, off, or unset")


def looks_like_ollama(base_url: str) -> bool:
    url = (base_url or "").lower()
    return ":11434" in url or "ollama" in url


def transport_for(base_url: str, api: str) -> str:
    choice = (api or "auto").strip().lower()
    if choice == "ollama":
        return "ollama"
    if choice == "openai":
        return "openai"
    if choice != "auto":
        raise SystemExit("api must be auto, openai, or ollama")
    if looks_like_ollama(base_url):
        return "ollama"
    return "openai"


def _apply(defaults: dict, entry: dict) -> dict:
    spec = dict(defaults)
    spec["name"] = str(entry["name"]).strip()
    spec["model"] = str(entry["model"]).strip()
    for key in ("temperature", "num_ctx", "max_tokens", "structured", "samples", "consistency", "timeout", "api"):
        if key in entry and entry[key] is not None:
            spec[key] = entry[key]
    if "thinking" in entry:
        spec["thinking"] = parse_thinking(entry["thinking"])
    if "truncation_fallback" in entry and entry["truncation_fallback"]:
        spec["truncation_fallback"] = str(entry["truncation_fallback"])
    return spec


def _check(spec: dict) -> dict:
    if not spec["name"] or not spec["model"]:
        raise SystemExit("Each condition needs a name and a model")
    if "|" in spec["name"] or "|" in spec["model"]:
        raise SystemExit("Condition names and model ids cannot contain |")
    spec["samples"] = int(spec.get("samples") or 1)
    if spec["samples"] < 1:
        raise SystemExit("samples must be at least 1")
    spec["consistency"] = str(spec.get("consistency") or "majority")
    if spec["consistency"] not in {"majority", "unanimous"}:
        raise SystemExit("consistency must be majority or unanimous")
    spec["truncation_fallback"] = str(spec.get("truncation_fallback") or "thinking_off")
    if spec["truncation_fallback"] not in {"thinking_off", "none"}:
        raise SystemExit("truncation_fallback must be thinking_off or none")
    if spec.get("num_ctx"):
        spec["num_ctx"] = int(spec["num_ctx"])
    else:
        spec["num_ctx"] = None
    if spec.get("max_tokens"):
        spec["max_tokens"] = int(spec["max_tokens"])
    else:
        spec["max_tokens"] = None
    spec["structured"] = bool(spec.get("structured"))
    spec["temperature"] = float(spec.get("temperature") if spec.get("temperature") is not None else 0)
    spec["thinking"] = parse_thinking(spec.get("thinking"))
    spec["api"] = str(spec.get("api") or "auto")
    if spec.get("timeout"):
        spec["timeout"] = float(spec["timeout"])
    else:
        spec["timeout"] = None
    return spec


def resolve_conditions(args, models: list[str]) -> list[dict]:
    """CLI values fill gaps. Keys set in the config file win."""
    defaults = {
        "temperature": args.temperature,
        "num_ctx": args.num_ctx or None,
        "max_tokens": args.max_tokens or None,
        "thinking": parse_thinking(args.thinking),
        "structured": bool(args.structured),
        "samples": args.samples,
        "consistency": args.consistency,
        "timeout": None,
        "api": args.api,
        "truncation_fallback": args.truncation_fallback,
    }
    if args.config:
        data = json.loads(Path(args.config).read_text(encoding="utf-8"))
        raw = data["conditions"] if isinstance(data, dict) else data
        if not isinstance(raw, list) or not raw:
            raise SystemExit("Config needs a non-empty conditions list")
        specs = [_check(_apply(defaults, entry)) for entry in raw]
    else:
        specs = []
        for model in models:
            if args.condition and len(models) == 1:
                name = args.condition
            elif args.condition:
                name = args.condition + "__" + model.replace(":", "-").replace("/", "-")
            else:
                name = model
            specs.append(_check(_apply(defaults, {"name": name, "model": model})))
    wanted = [part.strip() for part in (args.conditions or "").split(",") if part.strip()]
    if wanted:
        by_name = {spec["name"]: spec for spec in specs}
        missing = [name for name in wanted if name not in by_name]
        if missing:
            raise SystemExit("Unknown condition: " + ", ".join(missing))
        specs = [by_name[name] for name in wanted]
    seen = set()
    for spec in specs:
        if spec["name"] in seen:
            raise SystemExit("Duplicate condition name: " + spec["name"])
        seen.add(spec["name"])
    return specs


def public_spec(spec: dict, base_url: str) -> dict:
    """Settings recorded in the summary. No secrets."""
    transport = transport_for(base_url, spec.get("api") or "auto")
    return {
        "name": spec["name"],
        "model": spec["model"],
        "temperature": spec["temperature"],
        "num_ctx": spec.get("num_ctx"),
        "max_tokens": spec.get("max_tokens"),
        "thinking": spec.get("thinking"),
        "structured": bool(spec.get("structured")),
        "samples": spec.get("samples") or 1,
        "consistency": spec.get("consistency") or "majority",
        "api": spec.get("api") or "auto",
        "transport": transport,
        "timeout": spec.get("timeout"),
        "truncation_fallback": spec.get("truncation_fallback") or "thinking_off",
        "num_ctx_honored": transport == "ollama" and bool(spec.get("num_ctx")),
    }
