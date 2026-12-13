"""Make archived experiment modules importable for this suite.

Python on this image already ships a system ``sitecustomize``, so a repo-root
copy of that file is not loaded. This package init runs before any test module
when ``python -m unittest discover -s tests`` loads ``tests.*``.
"""
import sys
from pathlib import Path

_LEGACY = Path(__file__).resolve().parents[1] / "archive" / "legacy"
if _LEGACY.is_dir():
    entry = str(_LEGACY)
    if entry not in sys.path:
        sys.path.insert(0, entry)
