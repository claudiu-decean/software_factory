"""pin_actions.py: upgrade keeps branch-tracking pins, and one bad ref doesn't abort other files (offline)."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/ship-ci-cd-pipeline/scripts"))
import pin_actions  # noqa: E402

OLD, NEW, BR = "a" * 40, "b" * 40, "c" * 40
TAGS = {"actions/checkout": {"v5.1.0": OLD, "v7.0.1": NEW}, "dtolnay/rust-toolchain": {"v1": OLD},
        "broken/action": {}}


def fake_run(cmd, **kw):
    out = mock.Mock(returncode=0, stderr="")
    out.stdout = f"{BR}\trefs/heads/stable\n" if cmd[-1] == "refs/heads/stable" else ""
    return out


class PinActionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        pin_actions.tags.cache_clear()
        self.patches = [mock.patch.object(pin_actions, "tags", side_effect=lambda r: TAGS[r]),
                        mock.patch.object(pin_actions.subprocess, "run", side_effect=fake_run)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def wf(self, name, body):
        p = self.dir / name
        p.write_text(body)
        return p

    def run_main(self, *args):
        argv = ["pin_actions.py", *map(str, args)]
        with mock.patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()) as err:
            code = pin_actions.main()
        return code, err.getvalue()

    def test_upgrade_keeps_branch_tracking_pin(self):
        f = self.wf("ci.yml", f"      - uses: dtolnay/rust-toolchain@{OLD} # stable\n"
                              f"      - uses: actions/checkout@{OLD} # v5.1.0\n")
        code, err = self.run_main("--upgrade", f)
        self.assertEqual(code, 0, err)
        text = f.read_text()
        self.assertIn(f"dtolnay/rust-toolchain@{BR} # stable", text)     # still tracks the branch
        self.assertIn(f"actions/checkout@{NEW} # v7.0.1", text)

    def test_one_bad_ref_does_not_abort_other_files(self):
        bad = self.wf("a.yml", f"      - uses: actions/checkout@{OLD} # v5.1.0\n"
                               "      - uses: broken/action@v9\n")
        good = self.wf("b.yml", f"      - uses: actions/checkout@{OLD} # v5.1.0\n")
        code, err = self.run_main("--upgrade", bad, good)
        self.assertEqual(code, 2)
        self.assertIn("broken/action", err)
        self.assertIn(f"@{NEW} # v7.0.1", good.read_text())                 # later file still processed
        self.assertIn(f"@{NEW} # v7.0.1", bad.read_text())                  # good lines in the bad file kept


if __name__ == "__main__":
    unittest.main()
