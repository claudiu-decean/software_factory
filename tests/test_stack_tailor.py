"""Stack tailoring (issue #22): detection table, stack_tailor.py, and the skill text that uses it."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402

MARKERS = ROOT / "skills/meta-stack-skill/references/stack-markers.json"


class MarkersTableTest(unittest.TestCase):
    TABLE = {"stack-python": {"files": ["pyproject.toml"]},
             "stack-python-pytorch": {"requires": "stack-python", "dependency": "torch",
                                      "dependency_files": ["pyproject.toml"]}}

    # TC1
    def test_stack_skill_without_marker_entry_is_rejected(self):
        errs = validate.marker_errors({"stack-python", "stack-python-pytorch", "stack-go"}, self.TABLE)
        self.assertTrue(any("stack-go" in e and "no entry" in e for e in errs), errs)
        self.assertEqual(validate.marker_errors({"stack-python", "stack-python-pytorch"}, self.TABLE), [])

    # TC2
    def test_marker_entry_without_skill_or_bad_requires_is_rejected(self):
        table = dict(self.TABLE, **{"stack-elixir": {"files": ["mix.exs"]},
                                    "stack-go": {"requires": "stack-golang", "files": ["go.mod"]},
                                    "stack-rust": {}})
        errs = validate.marker_errors({"stack-python", "stack-python-pytorch", "stack-go", "stack-rust"}, table)
        self.assertTrue(any("stack-elixir" in e and "no skill" in e for e in errs), errs)
        self.assertTrue(any("stack-golang" in e for e in errs), errs)
        self.assertTrue(any("stack-rust" in e and "files" in e for e in errs), errs)

    def test_repo_table_matches_stack_skills(self):
        names = {d.name for d in (ROOT / "skills").iterdir() if d.name.startswith("stack-")}
        self.assertEqual(validate.marker_errors(names, json.loads(MARKERS.read_text())), [])


if __name__ == "__main__":
    unittest.main()
