"""Copy a finished run summary into docs/data/free_ai for the public site.

Refuses fixture files. Does not invent numbers.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs" / "data" / "free_ai"


def _require(summary: dict) -> None:
    """A published page has to show the protocol, not a bare score."""
    if "conditions" not in summary or "prompt_version" not in summary:
        raise SystemExit("Refusing to publish a summary that does not record conditions and the prompt version")
    for row in (summary.get("scoring") or {}).get("rows") or []:
        for key in ("truncation_rate", "quote_validity_level_gt0"):
            if key not in row:
                raise SystemExit("Refusing to publish scoring without " + key)
    for row in (summary.get("feedback") or {}).get("rows") or []:
        if "truncation_rate" not in row:
            raise SystemExit("Refusing to publish feedback without truncation_rate")
    for row in (summary.get("verification") or {}).get("rows") or []:
        needed = ["false_accept_rate", "abstention_rate"]
        ensemble = str(row.get("condition")) == "ensemble" or str(row.get("model") or "").startswith("ensemble:")
        if not ensemble:
            needed.append("truncation_rate")
        for key in needed:
            if key not in row:
                raise SystemExit("Refusing to publish verification without " + key)


def publish(run_dir: Path, dest: Path = DEST) -> Path:
    summary_path = run_dir / "summary.json"
    markdown_path = run_dir / "summary.md"
    if not summary_path.is_file() or not markdown_path.is_file():
        raise SystemExit("Run directory needs summary.json and summary.md")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("fixture") or summary.get("status") == "fixture":
        raise SystemExit("Refusing to publish a test fixture as a real result")
    if summary.get("status") != "complete":
        raise SystemExit("Refusing to publish a summary whose status is not complete")
    _require(summary)
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(summary_path, dest / "summary.json")
    shutil.copyfile(markdown_path, dest / "summary.md")
    return dest / "summary.json"


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 1:
        print("Usage: python experiments/publish_docs.py results/<run_id>", file=sys.stderr)
        return 2
    path = publish(Path(args[0]))
    print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
