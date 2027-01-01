"""Recognize only Rex's initial settings and its two session-naming choices."""

import json
from pathlib import Path
import sys


def prepare(template, local, output):
    original = local.read_bytes()
    try:
        current = json.loads(original)
    except ValueError:
        return  # Leave malformed local settings for the normal drift check.
    text = template.read_text()
    command = "rex __internal session-start --agent claude"
    if command + " " not in text:
        return
    for flag in ("", " --feature-session-naming=false"):
        candidate = text.replace(command + " ", command + flag + " ", 1)
        hooks = json.loads(candidate).get("hooks", {}).get("SessionStart")
        if hooks and current == {"hooks": {"SessionStart": hooks}}:
            output.write_text(candidate)
            print("starter")
            return
        if flag and original == candidate.encode():
            output.write_text(candidate)
            return


if __name__ == "__main__":
    prepare(*map(Path, sys.argv[1:]))
