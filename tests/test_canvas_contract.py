"""Canvas schemas, pack conversion, and the no-network adapter stub."""
import json
import pathlib
import subprocess
import unittest

from adapters.canvas.convert import (
    build_draft_assessment,
    canvas_to_pack,
    pack_to_canvas_rubric,
    submission_text,
)
from adapters.canvas.interface import CanvasAdapter, CanvasNotConnected
from lil.json_schema import validate

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "adapters" / "canvas" / "samples"
SCHEMAS = ROOT / "schemas" / "canvas"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class CanvasContractTest(unittest.TestCase):
    def test_samples_match_schemas(self):
        pairs = [
            ("course.json", "course.schema.json"),
            ("assignment.json", "assignment.schema.json"),
            ("submission.json", "submission.schema.json"),
            ("rubric_assessment.json", "rubric_assessment.schema.json"),
        ]
        for sample_name, schema_name in pairs:
            errors = validate(load(SAMPLES / sample_name), load(SCHEMAS / schema_name))
            self.assertEqual(errors, [], sample_name + " " + "; ".join(errors))
        assignment = load(SAMPLES / "assignment.json")
        rubric_errors = validate(assignment["rubric"], load(SCHEMAS / "rubric.schema.json"))
        settings_errors = validate(assignment["rubric_settings"], load(SCHEMAS / "rubric_settings.schema.json"))
        self.assertEqual(rubric_errors, [])
        self.assertEqual(settings_errors, [])

    def test_converter_round_trip_keeps_ratings_and_passes_the_lab_schema(self):
        assignment = load(SAMPLES / "assignment.json")
        course = load(SAMPLES / "course.json")
        pack = canvas_to_pack(assignment, course=course)
        completed = subprocess.run(
            ["node", "-e", "const e=require('./docs/rubric_engine.js'); const p=JSON.parse(require('fs').readFileSync(0,'utf8')); const r=e.validatePack(p); if(!r.ok){console.log(JSON.stringify(r.errors)); process.exit(1)}"],
            cwd=ROOT,
            input=json.dumps(pack),
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertFalse(pack["legacy"]["canvas"]["signals_authored"])
        self.assertTrue(pack["legacy"]["canvas"]["exemplars_are_placeholders"])
        self.assertEqual(pack["legacy"]["canvas"]["criterion_ids"]["recommendation"], "_4421")
        canvas = pack_to_canvas_rubric(pack)
        self.assertEqual(canvas["rubric"][0]["id"], "_4421")
        self.assertEqual([rating["points"] for rating in canvas["rubric"][0]["ratings"]], [0, 2, 4])
        self.assertEqual(canvas["rubric"][0]["ratings"][2]["description"], pack["criteria"][0]["levels"]["4"])
        self.assertEqual(canvas["rubric_settings"]["points_possible"], 8)
        self.assertTrue(canvas["rubric_settings"]["free_form_criterion_comments"])

    def test_submission_text_uses_body_and_local_attachment_text_only(self):
        text = submission_text(load(SAMPLES / "submission.json"))
        self.assertIn("I recommend holding the equity index fund.", text)
        self.assertIn("notes.txt", text)
        self.assertIn("Checked the fact sheet headline only.", text)
        self.assertNotIn("<p>", text)

    def test_draft_assessment_matches_the_outbound_schema(self):
        payload = build_draft_assessment(
            [
                {"criterion_id": "_4421", "points": 4, "rating_id": "_4421_4", "comments": "Stance and fund are both named."},
                {"criterion_id": "_4422", "points": 2, "comments": "No unit yet."},
            ],
            "Draft for instructor review. This comment has not been posted to Canvas.",
        )
        errors = validate(payload, load(SCHEMAS / "rubric_assessment.schema.json"))
        self.assertEqual(errors, [])
        self.assertEqual(payload["rubric_assessment"]["_4421"]["points"], 4)
        self.assertFalse(payload["submission_comments"][0]["group_comment"])
        self.assertEqual(payload["comment"]["text_comment"], payload["submission_comments"][0]["comment"])

    def test_adapter_stub_does_not_call_the_network(self):
        adapter = CanvasAdapter()
        with self.assertRaises(CanvasNotConnected):
            adapter.fetch_assignment(1, 2)
        with self.assertRaises(CanvasNotConnected):
            adapter.fetch_submissions(1, 2)
        with self.assertRaises(CanvasNotConnected):
            adapter.post_draft_assessment(1, 2, 3, {})
        for name in ("interface.py", "convert.py", "__init__.py"):
            source = (ROOT / "adapters" / "canvas" / name).read_text(encoding="utf-8")
            self.assertNotIn("urllib", source, name)
            self.assertNotIn("socket", source, name)
            self.assertNotIn("requests", source, name)


if __name__ == "__main__":
    unittest.main()
