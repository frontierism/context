"""Exercise the audit CLI with synthetic private guides and no network access."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCANNER = Path(__file__).resolve().parents[1] / "skills/audit-memory/stale-refs.py"


class GuideScopes(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.memory = self.root / "agent-context/memory"
        for name in ("AGENTS", "git", "alpha/README", "alpha/ops", "alpha/test",
                     "beta/README", "beta/ops"):
            path = self.memory / (name + ".md")
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("# Guide\n")
        (self.memory / "legacy.md").symlink_to("alpha/test.md")
        self.config = self.root / "config.json"
        self.config.write_text(json.dumps({
            "guide_repo": str(self.root),
            "repos": {"api": "local-api", "infra": "local-infra"},
            "survey_paths": {"infra": ["common"]},
        }))
        self.map = self.memory.parent / "sources.json"
        self.map.write_text(json.dumps({
            "alpha": {"api": [], "infra": ["apps/a"]},
            "beta": {"infra": ["apps/b"]},
        }))

    def plan(self, *selectors, error=None):
        result = subprocess.run(
            [sys.executable, str(SCANNER), "--config", str(self.config), "--plan", *selectors],
            cwd=self.root, capture_output=True, text=True,
        )
        if error:
            self.assertEqual(result.returncode, 2)
            self.assertIn(error, result.stderr)
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_all_includes_indexes_and_deduplicates_symlinks(self):
        plan = self.plan()
        self.assertEqual(plan["."]["guides"], ["AGENTS.md", "git.md"])
        self.assertEqual(plan["."]["repos"]["infra"], ["common"])
        self.assertEqual(sum(len(group["guides"]) for group in plan.values()), 7)
        self.assertEqual(self.plan("alpha", "test", "legacy.md"), {"alpha": plan["alpha"]})

    def test_shared_repo_uses_separate_survey_paths(self):
        plan = self.plan("alpha/ops", "beta/ops.md")
        self.assertEqual(plan["alpha"]["repos"]["infra"], ["apps/a"])
        self.assertEqual(plan["beta"], {"guides": ["beta/ops.md"], "repos": {"infra": ["apps/b"]}})

    def test_relative_absolute_and_bare_paths(self):
        expected = self.plan("test")
        self.assertEqual(expected["alpha"]["guides"], ["alpha/test.md"])
        self.assertEqual(self.plan(str(self.memory / "alpha/test.md")), expected)
        self.assertEqual(self.plan("agent-context/memory/alpha/test.md"), expected)
        self.assertEqual(self.plan("legacy"), expected)

    def test_unknown_and_ambiguous_names_do_not_widen_scope(self):
        self.plan("ops", error="alpha/ops.md, beta/ops.md")
        self.plan("gamma", error="no such guide")
        self.plan("../", error="no such guide")
        outside = self.root / "private.md"
        outside.write_text("outside")
        (self.memory / "outside.md").symlink_to(outside)
        self.plan("outside", error="no such guide")

    def test_missing_map_uses_legacy_defaults(self):
        self.map.unlink()
        self.assertEqual(self.plan("beta")["beta"]["repos"], {"api": [], "infra": ["common"]})

    def test_bad_source_map_fails_before_scanning(self):
        self.map.write_text('{"alpha": {"unknown": []}}')
        self.plan("alpha", error="unknown repo")
        self.plan("beta", error="declare sources")
        self.map.write_text('{"alpha": {"infra": "apps/a"}}')
        self.plan("alpha", error="pathspecs")

    def test_a_hit_in_another_workstream_does_not_hide_a_missing_name(self):
        for project in ("alpha", "beta"):
            (self.memory / project / "ops.md").write_text("Check `getBalance`.")
        spec = importlib.util.spec_from_file_location("stale_refs", SCANNER)
        scanner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scanner)
        loaded = []

        def load_source(name, root):
            loaded.append(name)
            files = ["client.py"] if name == "api" else []
            return scanner.Source(name, root, files), name

        config = json.loads(self.config.read_text())
        config["repos"] = {name: str(self.root / name) for name in config["repos"]}
        for folder in config["repos"].values():
            (Path(folder) / ".git").mkdir(parents=True)
        self.config.write_text(json.dumps(config))
        (self.root / "api/client.py").write_text("getBalance()")
        output = io.StringIO()
        argv = [str(SCANNER), "--config", str(self.config), "alpha", "beta"]
        guides = scanner.Source("guides", self.root, [])
        with (
            patch.object(sys, "argv", argv),
            patch.object(scanner, "load_git", load_source),
            patch.object(scanner, "load_guide_repo", return_value=(guides, "guides")),
            redirect_stdout(output),
        ):
            scanner.main()
        self.assertEqual(loaded, ["api", "infra"])
        self.assertIn("beta/ops.md:1  name  getBalance", output.getvalue())
        self.assertNotIn("alpha/ops.md:1", output.getvalue())
