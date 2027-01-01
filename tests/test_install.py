"""Installer safety checks using temporary homes; never install apps or change this Mac."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "rust-analyzer-lsp@claude-plugins-official"


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        # Both paths deliberately contain spaces.
        self.repo = self.directory / "test repo"
        self.home = self.directory / "test home"
        self.home.mkdir()
        for name in ("install.sh", "lib/install-links.sh", "skills/install.sh", "mods/install.sh",
                     "claude/install.sh", "claude/install_rust_plugin.py", "claude/rex_settings.py",
                     "claude/cw", "claude/statusline-command.sh", "claude/settings.json",
                     "instructions/AGENTS.md", "instructions/CLAUDE.md"):
            destination = self.repo / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, destination)
        self.claude = self.home / ".claude/skills"
        self.codex = self.home / ".agents/skills"
        self.env = {**os.environ, "HOME": str(self.home), "PATH": f"{self.directory}:/usr/bin:/bin",
                    "CLAUDE_CONFIG_DIR": str(self.home / ".claude")}
        self.env.pop("CLAUDE_CODE_PLUGIN_CACHE_DIR", None)
        self.plugins = self.home / ".claude/plugins"
        self.cli = self.directory / "claude"
        self.cli.write_text("""#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

plugins = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "plugins"
plugins.mkdir(exist_ok=True)
with (plugins / "calls").open("a") as calls:
    print(*sys.argv[1:], file=calls)
path = plugins / "cache" / "rust-analyzer-lsp"
path.mkdir(parents=True, exist_ok=True)
(path / "README.md").touch()
entry = {"scope": sys.argv[5], "installPath": str(path)}
(plugins / "installed_plugins.json").write_text(json.dumps({"plugins": {sys.argv[3]: [entry]}}))
""")
        self.cli.chmod(0o755)
        self.add_item("skills", "example")
        self.add_item("mods", "example-mod")

    def add_item(self, component, name):
        marker = "SKILL.md" if component == "skills" else ".claude-plugin/plugin.json"
        path = self.repo / component / name / marker
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Example\n" if component == "skills" else '{"name":"example"}\n')

    def run_installer(self, *args, component=None, expected=0):
        script = self.repo / (component or "") / "install.sh"
        result = subprocess.run(["/bin/bash", str(script), *args], cwd=self.directory,
                                env=self.env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_links_only_marked_items_to_their_supported_agents(self):
        (self.repo / "skills/support files").mkdir()
        (self.repo / "mods/unfinished").mkdir()
        self.run_installer()
        for destination in (self.claude, self.codex):
            self.assertEqual(os.readlink(destination / "example"), str(self.repo / "skills/example"))
            self.assertFalse((destination / "support files").exists())
            self.assertFalse((destination / "unfinished").exists())
        self.assertEqual(os.readlink(self.claude / "example-mod"), str(self.repo / "mods/example-mod"))
        self.assertFalse((self.codex / "example-mod").exists())

    def test_repeat_leaves_existing_links_untouched(self):
        self.run_installer()
        link = self.claude / "example"
        before = link.lstat().st_mtime_ns
        self.run_installer()
        self.run_installer("--check")
        self.assertEqual(link.lstat().st_mtime_ns, before)

    def test_check_does_not_create_directories(self):
        self.run_installer("--check", expected=1)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_real_files_and_directories_are_preserved(self):
        self.claude.mkdir(parents=True)
        (self.claude / "example").write_text("keep this file")
        (self.claude / "example-mod").mkdir()
        (self.claude / "example-mod/keep").write_text("keep this directory")
        self.run_installer(expected=1)
        self.assertEqual((self.claude / "example").read_text(), "keep this file")
        self.assertEqual((self.claude / "example-mod/keep").read_text(), "keep this directory")

    def test_cleanup_is_scoped_and_check_does_not_remove_links(self):
        self.run_installer()
        targets = {
            "old-skill": self.repo / "skills/deleted",
            "old-mod": self.repo / "mods/deleted",
            "other-checkout": self.directory / "other repo/skills/deleted",
            "other-component": self.repo / "claude/deleted",
        }
        for name, target in targets.items():
            (self.claude / name).symlink_to(target)
        self.run_installer("--check", component="skills", expected=1)
        self.assertTrue(all((self.claude / name).is_symlink() for name in targets))
        self.run_installer(component="skills")
        self.assertFalse((self.claude / "old-skill").is_symlink())
        self.assertTrue((self.claude / "old-mod").is_symlink())
        self.run_installer(component="mods")
        self.assertFalse((self.claude / "old-mod").is_symlink())
        for name in ("other-checkout", "other-component"):
            self.assertTrue((self.claude / name).is_symlink())

    def test_moving_a_checkout_repoints_links_without_changing_the_old_target(self):
        previous = self.directory / "old repo/skills/example"
        previous.mkdir(parents=True)
        (previous / "SKILL.md").write_text("keep old checkout")
        self.claude.mkdir(parents=True)
        (self.claude / "example").symlink_to(previous)
        self.run_installer(component="skills")
        self.assertEqual(os.readlink(self.claude / "example"), str(self.repo / "skills/example"))
        self.assertEqual((previous / "SKILL.md").read_text(), "keep old checkout")

    def test_skill_mod_name_collision_does_not_replace_an_existing_link(self):
        self.add_item("mods", "example")
        self.claude.mkdir(parents=True)
        previous = self.directory / "unrelated"
        (self.claude / "example").symlink_to(previous)
        result = self.run_installer(expected=1)
        self.assertIn("conflict example", result.stdout)
        self.assertEqual(os.readlink(self.claude / "example"), str(previous))
        self.assertFalse((self.codex / "example").is_symlink())

    def test_unwritable_destination_is_reported_as_a_failure(self):
        (self.home / ".claude").write_text("not a directory")
        result = self.run_installer(component="skills", expected=1)
        self.assertIn("FAILED", result.stdout)
        self.assertNotIn(f"linked   {self.claude}", result.stdout)

    def test_workspace_guidance_uses_the_shared_source(self):
        workspace = self.home / "Developer/frontierism"
        workspace.mkdir(parents=True)
        shutil.move(self.repo, workspace / "context")
        self.repo = workspace / "context"
        for name in ("AGENTS.md", "CLAUDE.md"):
            shutil.copyfile(self.repo / "instructions" / name, workspace / name)
        self.run_installer("--check", expected=1)
        self.assertFalse((workspace / ".codex-root").exists())
        self.assertFalse((workspace / "AGENTS.md").is_symlink())
        self.run_installer()
        self.run_installer("--check")
        self.assertTrue((workspace / ".codex-root").is_file())
        for name in ("AGENTS.md", "CLAUDE.md"):
            self.assertEqual((workspace / name).resolve(), (self.repo / "instructions" / name).resolve())

    def test_claude_installs_scripts_and_backs_up_changed_settings(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_text('{"theme": "dark"}')
        self.run_installer(component="claude", expected=1)
        self.assertEqual(settings.read_text(), '{"theme": "dark"}')
        self.assertFalse(self.plugins.exists())
        self.assertEqual((settings.parent / "statusline-command.sh").resolve(),
                         (self.repo / "claude/statusline-command.sh").resolve())
        self.assertEqual((self.home / ".local/bin/cw").resolve(), (self.repo / "claude/cw").resolve())
        self.run_installer("--push", component="claude")
        self.assertFalse(settings.is_symlink())
        self.assertEqual(settings.read_bytes(), (self.repo / "claude/settings.json").read_bytes())
        backups = list(settings.parent.glob("settings.json.backup.*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), '{"theme": "dark"}')
        self.assertTrue((self.plugins / "installed_plugins.json").exists())

    def test_user_plugin_is_installed_once_and_checked_offline(self):
        self.run_installer()
        self.run_installer("--check")
        self.run_installer()
        calls = self.plugins / "calls"
        expected = [f"plugin install {PLUGIN} --scope user"]
        self.assertEqual(calls.read_text().splitlines(), expected)
        shutil.rmtree(self.plugins / "cache")
        result = self.run_installer("--check", component="claude", expected=1)
        self.assertIn(f"missing  {PLUGIN}", result.stderr)
        self.assertEqual(calls.read_text().splitlines(), expected)
        self.assertFalse((self.plugins / "cache").exists())
        self.run_installer(component="claude")
        self.assertEqual(calls.read_text().splitlines(), expected * 2)

    def test_fresh_mac_after_rex_setup_preserves_hook_and_installs_plugin(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        saved = (self.repo / "claude/settings.json").read_text()
        for flag in ("", " --feature-session-naming=false"):
            with self.subTest(flag=flag):
                expected = saved.replace("--agent claude ", f"--agent claude{flag} ")
                hook = json.loads(expected)["hooks"]["SessionStart"]
                starter = json.dumps({"hooks": {"SessionStart": hook}})
                settings.write_text(starter)
                self.run_installer("--check", component="claude", expected=1)
                self.assertEqual(settings.read_text(), starter)
                self.assertFalse(self.plugins.exists())
                self.run_installer()
                self.assertEqual(settings.read_text(), expected)
                backups = list(settings.parent.glob("settings.json.backup.*"))
                self.assertEqual([path.read_text() for path in backups], [starter])
                self.assertTrue((self.plugins / "installed_plugins.json").exists())
                self.run_installer("--check")
                self.run_installer()
                self.assertEqual(list(settings.parent.glob("settings.json.backup.*")), backups)
                backups[0].unlink()
                shutil.rmtree(self.plugins)

    def test_rex_hook_with_other_local_settings_still_requires_review(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        hook = json.loads((self.repo / "claude/settings.json").read_text())["hooks"]["SessionStart"]
        local = json.dumps({"hooks": {"SessionStart": hook}, "theme": "dark"})
        settings.write_text(local)
        self.run_installer(component="claude", expected=1)
        self.assertEqual(settings.read_text(), local)
        self.assertFalse(self.plugins.exists())

    def test_project_plugin_does_not_count_as_user_installation(self):
        self.run_installer(component="claude")
        registry = self.plugins / "installed_plugins.json"
        data = json.loads(registry.read_text())
        data["plugins"][PLUGIN][0]["scope"] = "project"
        registry.write_text(json.dumps(data))
        self.run_installer("--check", component="claude", expected=1)
        self.run_installer(component="claude")
        self.assertEqual(json.loads(registry.read_text())["plugins"][PLUGIN][0]["scope"], "user")

    def test_plugin_install_must_leave_a_real_installation(self):
        self.cli.write_text("#!/bin/sh\nexit 0\n")
        result = self.run_installer(component="claude", expected=1)
        self.assertIn("missing after installation", result.stderr)
        self.assertFalse(self.plugins.exists())

    def test_pull_does_not_try_to_install_plugins(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        shutil.copy2(self.repo / "claude/settings.json", settings)
        self.run_installer("--pull", component="claude")
        self.assertFalse(self.plugins.exists())

    def test_missing_claude_can_be_retried_without_changing_settings(self):
        self.cli.rename(self.home / "saved-cli")
        result = self.run_installer(component="claude", expected=1)
        self.assertIn("missing  Claude Code", result.stderr)
        (self.home / "saved-cli").rename(self.home / ".local/bin/claude")
        self.run_installer(component="claude")
        self.assertEqual((self.home / ".claude/settings.json").read_bytes(),
                         (self.repo / "claude/settings.json").read_bytes())

    def test_invalid_arguments_fail_before_doing_any_work(self):
        for component in (None, "skills", "mods", "claude"):
            with self.subTest(component=component):
                self.run_installer("--check", "--push", component=component, expected=2)
        self.assertEqual(list(self.home.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
