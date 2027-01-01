"""Stack skills: validator rules for stack-* metadata, required content, and hooks."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import validate  # noqa: E402
from factory_lib import read_md  # noqa: E402

LANGS = ["python", "typescript-node", "go", "java-kotlin", "dotnet", "rust"]
GOOD = {"phase": "stack", "version": "1.0.0", "stack": "python", "verified": "2026-12-30",
        "sources": "https://docs.python.org/3/"}


class StackMetaTest(unittest.TestCase):
    # TC2
    def test_stack_meta_requires_stack_sources_verified(self):
        errs = validate.stack_meta_errors("stack-python", {"phase": "stack", "version": "1.0.0"})
        joined = " ".join(errs)
        for field in ("metadata.stack", "metadata.sources", "metadata.verified"):
            self.assertIn(field, joined)

    # TC3
    def test_stack_meta_rejects_non_https_source_and_bad_date(self):
        errs = validate.stack_meta_errors("stack-python", dict(GOOD, sources="http://x.org", verified="Dec 2026"))
        joined = " ".join(errs)
        self.assertIn("https", joined)
        self.assertIn("YYYY-MM-DD", joined)

    # TC4
    def test_framework_skill_requires_framework_and_matching_name(self):
        self.assertTrue(any("metadata.framework" in e
                            for e in validate.stack_meta_errors("stack-python-fastapi", GOOD)))
        errs = validate.stack_meta_errors("stack-python-flask", dict(GOOD, framework="fastapi"))
        self.assertTrue(any("stack-python-fastapi" in e for e in errs))

    # TC5
    def test_valid_language_and_framework_meta_pass(self):
        self.assertEqual(validate.stack_meta_errors("stack-python", GOOD), [])
        self.assertEqual(validate.stack_meta_errors("stack-typescript-node",
                                                    dict(GOOD, stack="typescript-node")), [])
        self.assertEqual(validate.stack_meta_errors("stack-python-pytorch", dict(GOOD, framework="pytorch")), [])


class StackContentTest(unittest.TestCase):
    def body(self, name):
        return read_md(ROOT / "skills" / name / "SKILL.md")

    # TC1
    def test_repo_has_all_six_language_skills_with_required_sections(self):
        for lang in LANGS:
            fm, body = self.body(f"stack-{lang}")
            self.assertEqual(fm["metadata"]["stack"], lang)
            for section in validate.STACK_SECTIONS:
                self.assertIn(f"## {section}", body, f"stack-{lang} lacks '## {section}'")
            self.assertGreaterEqual(body.count("\n"), 120, f"stack-{lang} is not detailed")

    # TC19
    def test_pytorch_framework_skill_exists_and_is_detailed(self):
        fm, body = self.body("stack-python-pytorch")
        self.assertEqual((fm["metadata"]["stack"], fm["metadata"]["framework"]), ("python", "pytorch"))
        low = body.lower()
        for topic in ("cuda", "mps", "seed", "deterministic", "dataloader", "autocast", "checkpoint",
                      "overfit", "torch.compile", "profiler", "distributeddataparallel", "weights_only",
                      "torch.export", "onnx"):
            self.assertIn(topic, low, f"stack-python-pytorch does not cover {topic}")
        self.assertGreaterEqual(body.count("\n"), 150)

    # researcher spec 2, AC6
    def test_pytorch_patterns_cover_the_training_checks(self):
        ref = (ROOT / "skills/stack-python-pytorch/references/testing-patterns.md").read_text()
        for test in ("test_loss_at_init_is_chance", "test_samples_do_not_mix", "test_overfits_one_batch"):
            self.assertIn(f"def {test}(", ref)
        self.assertIn("dropout=0.0", ref)
        self.assertIn("lr=3e-2, weight_decay=0.0", ref)   # at 1e-2 a correct model fails on 10 of 50 seeds
        self.assertIn("model(x)[1, 0].backward()", ref)   # a sum is constant after softmax or LayerNorm
        self.assertIn("assert x.grad[[0, 2, 3]].abs().sum() == 0", ref)
        self.assertIn("- math.log(3)) < 0.3", ref)
        self.assertIn("MultiheadAttention", ref)
        testing = self.body("stack-python-pytorch")[1].split("## Testing")[1].split("\n## ")[0]
        for topic in ("every loss term", "dropout", "Loss at init", "do not mix"):
            self.assertIn(topic, testing)
        done = self.body("stack-python-pytorch")[1].split("## Definition of done")[1].lower()
        for topic in ("loss at init", "do not mix"):
            self.assertIn(topic, done)

    # TC6
    def test_validator_requires_skill_per_scaffold_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "factory"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            shutil.rmtree(copy / "skills/stack-go")
            res = subprocess.run([sys.executable, str(copy / "scripts/validate.py")], capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("skills/stack-go", res.stdout + res.stderr)

    # TC7
    def test_new_project_points_to_stack_skills_not_old_guides(self):
        self.assertFalse((ROOT / "skills/factory-new-project/references/stacks").exists())
        _, body = self.body("factory-new-project")
        self.assertIn("stack-<stack>", body)
        self.assertNotIn("references/stacks/", body)

    # TC16
    def test_new_project_and_bootstrap_run_coverage_check(self):
        for name in ("factory-new-project", "factory-bootstrap"):
            _, body = self.body(name)
            self.assertIn("stack_coverage.py", body, name)
            self.assertIn("meta-stack-skill", body, name)
        _, wf = self.body("factory-workflow")
        self.assertIn("meta-stack-skill", wf)

    # TC17
    def test_meta_stack_skill_procedure_covers_flow(self):
        _, body = self.body("meta-stack-skill")
        for step in ("stack_coverage.py", "gh_flow.py issue", "--worktree", "sources", "evals/",
                     "gh_flow.py pr", "draft", "pull --ff-only", "install.sh", "gh_flow.py cleanup"):
            self.assertIn(step, body, f"meta-stack-skill procedure lacks {step!r}")


if __name__ == "__main__":
    unittest.main()
