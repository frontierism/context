#!/usr/bin/env python3
"""Check references in all guides, a workstream or individual topics.

Resolve names under agent-context/memory. Optional agent-context/sources.json
maps each workstream directory to repositories and survey pathspecs. The
pathspecs limit the history survey, never the files checked for references.
Pass --plan to list the selected guides and sources before fetching them.
"""

import argparse
import copy
import fnmatch
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
WORK_CONTEXT = HOME / ".config/frontierism/work-context.json"
# A segment that makes `a/b` a GitHub slug, an API path or a git ref rather than a file.
NOT_PATHS = {"origin", "upstream", "refs"}
FILE_EXT = re.compile(r"\.(rs|move|toml|ya?ml|mdx?|sh|py|go|tsx?|m?js|json|proto|graphql|lock)$")
# Code files: a mention in a comment doesn't mean the file still exists.
SOURCE_EXT = re.compile(r"\.(rs|move|sh|py|go|tsx?|m?js|proto|graphql)$")
HOST = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)*\.(io|com|org|net|dev|app|xyz|ai)(/|$)")
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
TOKEN = r"[A-Za-z_][A-Za-z0-9_-]*"
KEBAB = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)+")
CODE = ["--", ".", ":!*.md", ":!*.mdx"]


def git(repo, *args, stdin=None):
    return subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True, text=True)


class Source:
    """One repo's files at a ref (or its working tree), with every path suffix indexed."""

    def __init__(self, name, root, files, ref=None, fresh=True):
        self.name, self.root, self.ref, self.fresh = name, root, ref, fresh
        self.spec = CODE
        dirs = {"/".join(f.split("/")[:i]) for f in files for i in range(1, f.count("/") + 1)}
        self.paths = sorted(set(files) | dirs)
        self.suffixes, self.stems = set(), set()
        for p in self.paths:
            parts = p.split("/")
            self.suffixes.update("/".join(parts[i:]) for i in range(len(parts)))
            self.stems.add(parts[-1].split(".")[0])
        self._texts = self._tokens = None

    def has(self, path):
        if any(c in path for c in "*?["):
            if any(fnmatch.fnmatchcase(p, path) or fnmatch.fnmatchcase(p, "*/" + path) for p in self.paths):
                return True
        elif path in self.suffixes:
            return True
        return self.local(path)

    def local(self, path):
        """Whether the checkout has untracked or ignored files at path, like local settings or worktrees.

        Tracked files don't count: a stale checkout still has files its default branch deleted.
        """
        matches = glob.glob(str(self.root / path))
        return any(git(self.root, "ls-files", "--error-unmatch", "--", m).returncode != 0 for m in matches)

    # Content checks read only code and config. Prose is left out: docs lag the code, and the
    # guides would otherwise match themselves.

    def texts(self):
        if self._texts is None:
            self._texts = []
            for f in self.paths:
                path = self.root / f
                if f.endswith((".md", ".mdx")) or f == "agent-context/sources.json" or not path.is_file():
                    continue
                if path.stat().st_size < 2_000_000:
                    self._texts.append(path.read_text(errors="ignore"))
        return self._texts

    def tokens(self):
        """Every identifier and kebab-case run in the code, plus the words inside each run."""
        if self._tokens is None:
            if self.ref:
                runs = self.grep("-E", TOKEN).split()
            else:
                runs = [r for t in self.texts() for r in re.findall(TOKEN, t)]
            self._tokens = set(runs)
            self._tokens.update(part for run in self._tokens.copy() if "-" in run for part in run.split("-"))
        return self._tokens

    def grep(self, *args, stdin=None):
        result = git(self.root, "grep", "-I", "-h", "-o", *args, self.ref, *self.spec, stdin=stdin)
        if result.returncode not in (0, 1):
            raise SystemExit(f"{self.name}: git grep failed: {result.stderr.strip()}")
        return result.stdout

    def contains(self, strings):
        if not self.ref:
            return {s for s in strings if any(s in t for t in self.texts())}
        patterns = "\n".join(strings) + "\n"
        out = self.grep("-F", "-f", "-", stdin=patterns)
        return set(out.splitlines()) & strings


def load_git(name, root):
    for ref in ("origin/HEAD", "origin/main", "origin/master"):
        sha = git(root, "rev-parse", "--verify", "-q", ref + "^{commit}").stdout.strip()
        if sha:
            break
    else:
        return None, f"{name:15} no origin default branch in {root}"
    branch = git(root, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD").stdout.strip() or ref
    # A failed fetch still empties FETCH_HEAD and bumps its time, so a fresh one must name the head.
    # Each worktree keeps its own FETCH_HEAD.
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip())
    ages = [
        (time.time() - f.stat().st_mtime) / 3600
        for f in [common / "FETCH_HEAD", *common.glob("worktrees/*/FETCH_HEAD")]
        if f.is_file() and sha in f.read_text(errors="ignore")
    ]
    fresh = bool(ages) and min(ages) <= 24
    state = f"fetched {min(ages):.1f}h ago" if fresh else "no fetch of this head in the last 24h  <- fetch first"
    tree = git(root, "ls-tree", "-r", "-z", "--name-only", sha)
    tree.check_returncode()
    files = tree.stdout.split("\0")
    source = Source(name, root, [f for f in files if f], sha, fresh)
    return source, f"{name:15} {branch} {sha[:9]}  ({state})"


def load_guide_repo(name, root):
    # Tracked and untracked files, plus the gitignored artifacts the guides point to. Other
    # ignored trees (target/, local study notes) could hide a dead path, so skip them.
    listing = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    listing.check_returncode()
    files = [f for f in listing.stdout.split("\0") if f and (root / f).exists()]
    for dirpath, dirnames, filenames in os.walk(root / "artifacts"):
        dirnames[:] = [d for d in dirnames if d not in {".git", "target", "node_modules"}]
        files += [os.path.relpath(os.path.join(dirpath, f), root) for f in filenames]
    return Source(name, root, files), f"{name:15} working tree"


def expand_braces(token):
    m = re.search(r"\{([^{}]*,[^{}]*)\}", token)
    if not m:
        return [token]
    return [x for alt in m.group(1).split(",") for x in expand_braces(token[: m.start()] + alt + token[m.end() :])]


def is_code_name(word):
    return len(word) >= 4 and WORD.fullmatch(word) and ("_" in word or re.search(r"[a-z][A-Z]", word))


def classify(token, not_paths):
    """Yield the (kind, value) pairs worth checking in one backticked token."""
    t = token.strip()
    metric = re.fullmatch(r"([A-Za-z_]\w*)\{[^{}]*\}", t)
    if metric:
        t = metric.group(1)
    if re.search(r"\s", t):
        # A command or a phrase: check only the words in it that look like paths.
        for word in t.split():
            if "/" in word:
                yield from classify(word, not_paths)
        return
    t = t.removesuffix("()")
    if t.startswith("@"):
        t = re.sub(r"(?<=.)@[^/]*$", "", t)  # an npm package without its version
    if re.search(r"[<>$|=\"'\\()]|\.\.\.|…", t) or t.startswith("-"):
        return
    if "/" in t or FILE_EXT.search(t):
        t = re.sub(r"^(\.\.?/)+", "", t.rstrip("/"))
        if not t or ":" in t or re.fullmatch(r"\.\w+", t):
            return  # also skips image tags and `ref:path`
        if not t.startswith(("~", str(HOME))):
            segments = t.split("/")
            if t.startswith("/") or HOST.match(t) or not_paths.intersection(segments):
                return
            if re.fullmatch(r"[A-Z][A-Za-z]*", segments[0]) and not FILE_EXT.search(t):
                return  # an RPC method such as `LedgerService/GetObject`
        for candidate in expand_braces(t):
            yield "path", candidate
        return
    t = t.removesuffix("*")  # `service_status_*` names a prefix
    if KEBAB.fullmatch(t):
        yield "kebab", t
        return
    for word in re.split(r"::|\.", t):
        if is_code_name(word):
            yield "name", word


def found_in(kind, value, sources):
    """The names of the sources that have this path or name (or "local" for files on this Mac)."""
    if kind == "path":
        if value.startswith(("~", str(HOME))):
            return {"local"} if glob.glob(os.path.expanduser(value)) else set()
        hits = {s.name for s in sources.values() if s.has(value)}
        first, _, rest = value.partition("/")
        if rest and first in sources and sources[first].has(rest):
            hits.add(first)
        # A repo, or a leftover directory next to one, named relative to ~/Developer.
        if not hits and "/" not in value and glob.glob(str(HOME / "Developer" / "*" / value)):
            hits.add("local")
        return hits
    forms = {value}
    hits = set()
    if kind == "kebab":
        # A CLI subcommand or config key is often derived from a Rust name, and a crate, script
        # or artifact is often named by its directory or file.
        forms |= {value.replace("-", "_"), "".join(p.capitalize() for p in value.split("-"))}
        hits = {s.name for s in sources.values() if value in s.stems}
        if glob.glob(str(HOME / "Developer" / "*" / value)):
            hits.add("local")
    for s in sources.values():
        tokens = s.tokens()
        if forms & tokens or value.endswith("_") and any(t.startswith(value) for t in tokens):
            hits.add(s.name)
    return hits


def select_guides(memory, selectors):
    """Return unique canonical files. Old symlinks are aliases, not extra guides."""
    files = sorted(p for p in memory.rglob("*.md") if p.is_file() and not p.is_symlink())
    if not files:
        raise ValueError(f"no guides under {memory}")
    if not selectors:
        return files
    selected = set()
    for name in selectors:
        path = Path(name).expanduser()
        if not path.is_absolute():
            if path.parts[:2] == ("agent-context", "memory"):
                path = path.relative_to("agent-context/memory")
            path = memory / path
        if path.is_dir():
            directory = path.resolve()
            matches = [p for p in files if directory in p.parents and directory.is_relative_to(memory)]
        else:
            if path.suffix != ".md":
                path = path.with_name(path.name + ".md")
            canonical = path.resolve()
            matches = [canonical] if canonical in files else []
            if not matches and "/" not in name:
                matches = [p for p in files if p.name == path.name]
                if len(matches) > 1:
                    choices = ", ".join(str(p.relative_to(memory)) for p in matches)
                    raise ValueError(f"ambiguous guide {name}: {choices}")
        if not matches:
            raise ValueError(f"no such guide or workstream: {name}")
        selected.update(matches)
    return sorted(selected)


def plan_audit(memory, guides, config, extra):
    source_file = memory.parent / "sources.json"
    scopes = json.loads(source_file.read_text()) if source_file.exists() else None
    defaults = {name: config.get("survey_paths", {}).get(name, []) for name in config["repos"]}
    plan = {}
    for guide in guides:
        relative = guide.relative_to(memory)
        scope = relative.parts[0] if len(relative.parts) > 1 else "."
        if scope not in plan:
            if scope == "." or scopes is None:
                repos = defaults.copy()
            else:
                if not isinstance(scopes, dict) or not isinstance(scopes.get(scope), dict):
                    raise ValueError(f"declare sources for {scope} in {source_file}")
                repos = scopes[scope].copy()
            for name in extra:
                repos.setdefault(name, [])
            for name, filters in repos.items():
                if name not in defaults and name not in extra:
                    raise ValueError(f"{scope}: unknown repo {name} in {source_file}")
                if not isinstance(filters, list) or not all(isinstance(f, str) for f in filters):
                    raise ValueError(f"{scope}: expected a list of pathspecs for {name}")
            plan[scope] = {"guides": [], "repos": repos}
        plan[scope]["guides"].append(str(relative))
    return plan


def check_guides(memory, guides, sources, not_paths, downstream_sources):
    refs = []
    for guide in guides:
        fenced = False
        for n, text in enumerate((memory / guide).read_text().splitlines(), 1):
            if text.lstrip().startswith("```"):
                fenced = not fenced
            elif not fenced:
                for token in re.findall(r"`([^`\n]+)`", text):
                    refs += [(guide, n, kind, value) for kind, value in classify(token, not_paths)]

    found = {key: found_in(*key, sources) for key in {(kind, value) for _, _, kind, value in refs}}
    # A path missing from every tree may be one the code builds at runtime (an S3 prefix, a
    # generated config, an image or action name), so accept it if it appears verbatim.
    lost = {v for (kind, v), hits in found.items() if kind == "path" and not hits and not SOURCE_EXT.search(v)}
    for s in sources.values():
        for v in s.contains(lost) if lost else ():
            found[("path", v)].add(s.name)

    stale = {s.name for s in sources.values() if not s.fresh}
    missing, downstream = [], []
    for guide, n, kind, value in refs:
        hits = found[(kind, value)]
        if not hits - stale:
            note = f"  (only in stale {', '.join(sorted(hits))})" if hits else ""
            missing.append(f"  {guide}:{n}  {kind}  {value}{note}")
        elif kind != "path" and hits <= downstream_sources:
            downstream.append(f"  {guide}:{n}  {kind}  {value}  ({', '.join(sorted(hits))})")

    print(f"\nChecked {len(refs)} references in {len(guides)} guides.")
    if missing:
        print(f"\nNot found ({len(missing)}; a path may be relative to a directory named nearby):")
        print("\n".join(missing))
    if downstream:
        print(f"\nFound only in downstream sources ({len(downstream)}):")
        print("\n".join(downstream))
    if not missing and not downstream:
        print("No flagged references. Verify semantics separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("guides", nargs="*", help="workstreams or guide paths (default: all)")
    parser.add_argument("--repo", action="append", default=[], metavar="NAME=PATH", help="add or override a repo")
    parser.add_argument("--config", type=Path, default=WORK_CONTEXT, help="private work context JSON")
    parser.add_argument("--plan", action="store_true", help="show guide and source selection as JSON without scanning")
    args = parser.parse_args()

    try:
        config = json.loads(args.config.expanduser().read_text())
        guide_repo = Path(config["guide_repo"]).expanduser().resolve()
        guide_label = config.get("guide_repo_label", "guides")
        repos = {name: Path(path).expanduser() for name, path in config["repos"].items()}
        binding_path = config.get("bindings", "")
        downstream_sources = set(config.get("downstream", []))
        not_paths = NOT_PATHS.union(config.get("non_path_prefixes", []))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(f"could not read work context at {args.config}: {error}")

    memory = guide_repo / "agent-context/memory"
    if not memory.is_dir():
        parser.error(f"guide directory is missing: {memory}")
    extra = {}
    for spec in args.repo:
        name, _, path = spec.partition("=")
        if not name or not path:
            parser.error("--repo expects NAME=PATH")
        extra[name] = Path(path).expanduser()
    try:
        guides = select_guides(memory, args.guides)
        plan = plan_audit(memory, guides, config, extra)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        parser.error(str(error))
    if args.plan:
        print(json.dumps(plan, indent=2))
        return

    repos.update(extra)
    selected = {name for group in plan.values() for name in group["repos"]}
    sources = {}
    print("Sources:")
    for name in sorted(selected):
        root = repos[name]
        if not (root / ".git").exists():
            print(f"  {name:15} missing at {root}")
            continue
        source, line = load_git(name, root)
        print("  " + line)
        if source:
            sources[name] = source
    sources[guide_label], line = load_guide_repo(guide_label, guide_repo)
    print("  " + line)
    repo, _, subdir = binding_path.partition("/")
    if repo in sources and subdir:
        bindings = copy.copy(sources[repo])
        bindings.name, bindings.spec = binding_path, ["--", subdir, ":!*.md", ":!*.mdx"]
        sources[repo].spec = CODE + [":!" + subdir]
        sources[binding_path] = bindings

    # A symbol from an unrelated workstream must not hide a missing reference.
    for scope, group in plan.items():
        names = set(group["repos"]) | {guide_label}
        if repo in names:
            names.add(binding_path)
        print(f"\nGuides in {scope}:")
        scoped = {n: s for n, s in sources.items() if n in names}
        check_guides(memory, group["guides"], scoped, not_paths, downstream_sources)
    if selected - sources.keys():
        sys.exit("Incomplete scan: one or more source repos unavailable.")


if __name__ == "__main__":
    main()
