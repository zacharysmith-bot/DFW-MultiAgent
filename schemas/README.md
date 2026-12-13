# JSON contracts

These schemas are the slice of Canvas the lab will speak later. They are modeled on the [Canvas REST API](https://canvas.instructure.com/doc/api/) shapes for courses, assignments, rubrics, and submissions. Extra Canvas fields are allowed on the inbound objects. The outbound assessment schema is strict.

| File | Canvas source |
| --- | --- |
| `canvas/course.schema.json` | `GET /api/v1/courses/:id` |
| `canvas/assignment.schema.json` | `GET /api/v1/courses/:course_id/assignments/:id` |
| `canvas/rubric.schema.json` | The `rubric` array on that assignment |
| `canvas/rubric_settings.schema.json` | The `rubric_settings` object beside it |
| `canvas/submission.schema.json` | `GET .../submissions/:user_id` (`body`, `attachments`) |
| `canvas/rubric_assessment.schema.json` | Draft `PUT` body: `rubric_assessment` plus `comment[text_comment]`, with `submission_comments` echoing the comment |

`adapters/canvas/convert.py` turns a Canvas rubric into a Rubric Pack and back. Imported packs pass the lab schema. Their keyword signals and exemplars are placeholders (`legacy.canvas.signals_authored` is false) until an instructor authors them in the Builder.

Nothing in `adapters/canvas/` opens a network connection.
