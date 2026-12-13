"""Canvas adapter interface.

A later course connection can subclass ``CanvasAdapter`` and implement the
three methods with institution-approved credentials. This file has no HTTP
client, no URL, and no credential field.
"""
from __future__ import annotations


class CanvasNotConnected(RuntimeError):
    """Raised when a caller asks the stub to reach Canvas."""


class CanvasAdapter:
    """Fetch an assignment and its rubric, fetch submissions, post a draft.

    The draft post is the only write. It must stay a draft until an instructor
    publishes it in SpeedGrader. This class does not perform that write.
    """

    def fetch_assignment(self, course_id, assignment_id) -> dict:
        """Return ``{course, assignment, rubric, rubric_settings}``.

        ``rubric`` is the criterion array Canvas nests on the assignment.
        ``rubric_settings`` is the sibling object (points, free-form comments).
        """
        raise CanvasNotConnected(
            "Canvas is not connected. fetch_assignment made no network call."
        )

    def fetch_submissions(self, course_id, assignment_id) -> list:
        """Return Canvas submission objects, including body and attachments.

        Attachment file bytes are not downloaded here. A future adapter may
        add an extracted ``text`` field on each attachment before conversion.
        """
        raise CanvasNotConnected(
            "Canvas is not connected. fetch_submissions made no network call."
        )

    def post_draft_assessment(self, course_id, assignment_id, user_id, payload) -> dict:
        """POST a draft ``rubric_assessment`` and comment. Not implemented."""
        raise CanvasNotConnected(
            "Canvas is not connected. The draft assessment was not posted."
        )
