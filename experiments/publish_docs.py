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
