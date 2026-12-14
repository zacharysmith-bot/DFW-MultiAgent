"""Write or check the held-out hash manifest.

The labeled JSON is the frozen set. Review sheets are generated views and are
not part of the hash, so an instructor can mark them up without moving the
labels. After an intentional label edit, run this script again and commit the
new manifest. ``tests/test_heldout_freeze.py`` fails if the JSON changes
without that step.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELDOUT = ROOT / "benchmarks" / "heldout_v1"
FILES = (
    "responses.json",
    "explanations.json",
    "loop_students.json",
    "concept_bank.json",
    "packs/dcf-valuation.json",
)
LABELS_STATUS = "approved"
APPROVED_BY = "Zachary Smith"
APPROVED_ON = "2026-12-13"


def content_digest(data: bytes) -> str:
    """Hash newline-normalized bytes so a Windows checkout with CRLF still matches."""
    normalized = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(normalized).hexdigest()


def file_hash(path: Path) -> str:
    return content_digest(path.read_bytes())


def compute() -> dict:
    files = {}
    for name in FILES:
        path = HELDOUT / name
        files[name] = {"sha256": file_hash(path), "bytes": path.stat().st_size}
    return {
        "dataset": "heldout_v1",
        "labels_status": LABELS_STATUS,
        "approved_by": APPROVED_BY,
        "approved_on": APPROVED_ON,
        "files": files,
    }


def write_manifest() -> dict:
    manifest = compute()
    (HELDOUT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def differences() -> list[str]:
    manifest_path = HELDOUT / "MANIFEST.json"
    if not manifest_path.is_file():
        return ["MANIFEST.json is missing"]
    locked = json.loads(manifest_path.read_text(encoding="utf-8"))
    current = compute()
    problems = []
    if locked.get("labels_status") != current["labels_status"]:
        problems.append("labels_status in the manifest does not match the freeze script")
    if locked.get("approved_by") != current["approved_by"]:
        problems.append("approved_by in the manifest does not match the freeze script")
    if locked.get("approved_on") != current["approved_on"]:
        problems.append("approved_on in the manifest does not match the freeze script")
    locked_files = locked.get("files") or {}
    for name, info in current["files"].items():
        previous = (locked_files.get(name) or {}).get("sha256")
        if previous != info["sha256"]:
            problems.append(name + " changed after the held-out set was frozen")
    for name in locked_files:
        if name not in current["files"]:
            problems.append(name + " is in the manifest but is no longer a frozen file")
    return problems


if __name__ == "__main__":
    written = write_manifest()
    print(json.dumps(written, indent=2))
