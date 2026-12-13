"""Canvas-shaped contracts and a connection stub.

Nothing in this package opens a connection, reads a token, or calls Canvas.
"""
from adapters.canvas.convert import (
    build_draft_assessment,
    canvas_to_pack,
    pack_to_canvas_rubric,
    submission_text,
)
from adapters.canvas.interface import CanvasAdapter, CanvasNotConnected

__all__ = [
    "CanvasAdapter",
    "CanvasNotConnected",
    "build_draft_assessment",
    "canvas_to_pack",
    "pack_to_canvas_rubric",
    "submission_text",
]
