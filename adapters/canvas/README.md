# Canvas adapter (stub)

This package is the place a future Canvas LMS connection will plug in. It does not call Canvas, store a token, or open a socket.

## Interface

`CanvasAdapter` in `interface.py` defines three operations:

1. `fetch_assignment(course_id, assignment_id)` — course context, the assignment, the `rubric` criterion array, and `rubric_settings`.
2. `fetch_submissions(course_id, assignment_id)` — submission objects with `body` and `attachments`.
3. `post_draft_assessment(...)` — a draft SpeedGrader comment and `rubric_assessment`. An instructor would still publish it. The stub raises `CanvasNotConnected` and posts nothing.

## Conversion

`convert.py` maps Canvas ratings onto Rubric Pack levels `"0"`, `"2"`, and `"4"`. Exact point values 0, 2, and 4 are kept. Other scales use the lowest, middle, and highest ratings and set `legacy.canvas.levels_synthesized`.

`submission_text()` reads `body` and any `text` already attached to an attachment. It does not download files.

`build_draft_assessment()` returns the outbound JSON documented in `schemas/canvas/rubric_assessment.schema.json`.

Sample payloads live in `samples/`.
