#!/usr/bin/env bash
# Install shared skills, Claude Code additions, and workspace guidance.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mode="${1:-}"
check=false
case "$#:$mode" in
    0:) ;;
    1:--check) check=true ;;
    1:-h | 1:--help)
        echo "usage: $0 [--check]"
        exit 0
        ;;
    *)
        echo "usage: $0 [--check]" >&2
        exit 2
        ;;
esac

failed=0
for component in skills mods claude; do
    printf '\n%s\n' "$component"
    "$root/$component/install.sh" ${mode:+"$mode"} || failed=1
done

if [[ "$root" == "$HOME/Developer/frontierism/context" ]]; then
    printf '\n%s\n' "workspace instructions"
    workspace="$(dirname "$root")"
    if [[ -e "$workspace/.git" ]]; then
        echo "skipped  $workspace is a Git checkout"
        exit 1
    fi
    # shellcheck source-path=SCRIPTDIR source=lib/install-links.sh
    source "$root/lib/install-links.sh"
    for document in AGENTS.md CLAUDE.md; do
        link_agent_item "$root/instructions/$document" "$workspace/$document" "$check" true || failed=1
    done
    marker="$workspace/.codex-root"
    if [[ -f "$marker" ]]; then
        echo "ok       $marker"
    elif [[ -e "$marker" || -L "$marker" ]]; then
        echo "skipped  $marker needs a regular marker file"
        failed=1
    elif $check; then
        echo "missing  $marker"
        failed=1
    elif touch "$marker"; then
        echo "created  $marker"
    else
        failed=1
    fi
fi

exit "$failed"
