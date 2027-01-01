"""Install the user-scoped Rust plugin. Keep --check offline and read-only."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


PLUGIN = "rust-analyzer-lsp@claude-plugins-official"


def installed(plugins_dir):
    # Starting the CLI can initialize Claude state, even for a list command.
    registry = plugins_dir / "installed_plugins.json"
    if not registry.exists():
        return False
    plugins = json.loads(registry.read_text())["plugins"]
    for entry in plugins.get(PLUGIN, []):
        if entry["scope"] == "user" and entry.get("installPath"):
            path = Path(entry["installPath"])
            if path.is_dir() and any(item.name != ".in_use" for item in path.iterdir()):
                return True
    return False


def main(config, check):
    settings = config / "settings.json"
    original = settings.read_bytes()
    if json.loads(original).get("enabledPlugins", {}).get(PLUGIN) is not True:
        return

    plugins = Path(os.environ.get("CLAUDE_CODE_PLUGIN_CACHE_DIR") or config / "plugins")
    claude = shutil.which("claude") or shutil.which("claude", path=str(Path.home() / ".local/bin"))
    if not claude:
        sys.exit("missing  Claude Code. Run the Mac provisioner first.")
    if installed(plugins):
        print(f"ok       {PLUGIN}")
        return
    if check:
        sys.exit(f"missing  {PLUGIN}")

    subprocess.run([claude, "plugin", "install", PLUGIN, "--scope", "user"], check=True)
    if settings.read_bytes() != original:
        sys.exit(f"drift    {settings} changed during plugin installation")
    if not installed(plugins):
        sys.exit(f"FAILED   {PLUGIN} missing after installation")
    print(f"added    {PLUGIN}")


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), sys.argv[2] == "--check")
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        sys.exit(f"FAILED   {PLUGIN}: {error}")
