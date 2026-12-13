import json
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKS = ROOT / "docs/data/rubric_packs"


class RubricPackTest(unittest.TestCase):
    def test_index_matches_files_and_the_browser_schema(self):
        index = json.loads((PACKS / "index.json").read_text())
        self.assertEqual(index["schema_version"], "1.0")
        self.assertGreaterEqual(len(index["packs"]), 4)
        domains = set()
        for row in index["packs"]:
            path = PACKS / row["file"]
            self.assertTrue(path.is_file(), row["file"])
            pack = json.loads(path.read_text())
            self.assertEqual(pack["id"], row["id"])
            self.assertEqual(pack["schema_version"], "1.0")
            self.assertNotEqual(pack["initial_prompt"].strip().lower(), pack["transfer_prompt"].strip().lower())
            self.assertGreaterEqual(len(pack["criteria"]), 1)
            domains.add(pack["domain"])
            for criterion in pack["criteria"]:
                self.assertEqual(set(criterion["levels"]), {"0", "2", "4"})
                self.assertGreaterEqual(len(criterion["required_signals"]), 1)
                self.assertIsInstance(criterion["anti_patterns"], list)
                self.assertTrue(criterion["guiding_question"].endswith("?"))
        self.assertIn("finance", domains)
        script = (
            "const engine=require('./docs/rubric_engine.js');"
            "const index=require('./docs/data/rubric_packs/index.json');"
            "for (const row of index.packs) {"
            "  const pack=require('./docs/data/rubric_packs/' + row.file);"
            "  const result=engine.validatePack(pack);"
            "  if (!result.ok) { console.error(row.id, JSON.stringify(result.errors)); process.exit(1); }"
            "}"
        )
        completed = subprocess.run(["node", "-e", script], cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
