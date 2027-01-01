#!/usr/bin/env bash
# Link the Claude scripts, sync user settings and install the Rust plugin.
set -euo pipefail
umask 077

root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mode="${1:-}"
check=false
case "$#:$mode" in
    0: | 1:--push | 1:--pull) ;;
    1:--check) check=true ;;
    1:-h | 1:--help)
        echo "usage: $0 [--check | --push | --pull]"
        exit 0
        ;;
    *)
        echo "usage: $0 [--check | --push | --pull]" >&2
        exit 2
        ;;
esac

settings_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
source_settings="$root/settings.json"
user_settings="$settings_dir/settings.json"

copy_settings() {
    local source="$1" destination="$2" temporary
    temporary="$(mktemp "$destination.XXXXXX")"
    if cp "$source" "$temporary" && mv -f "$temporary" "$destination"; then
        return 0
    fi
    rm -f "$temporary"
    return 1
}

if [[ "$mode" == --pull ]]; then
    if [[ ! -f "$user_settings" ]]; then
        echo "missing  $user_settings" >&2
        exit 1
    fi
    key_formats='(sk-(ant-)?[A-Za-z0-9_-]{20}|gh[pousr]_[A-Za-z0-9_]{30}|github_pat_[A-Za-z0-9_]{20}|xox[abprs]-[A-Za-z0-9-]{10}|(AKIA|ASIA)[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35})|-----BEGIN [A-Z ]*PRIVATE KEY'
    assignments="(api[_-]?key|secret|token|passw(or)?d)[a-z_]*[\"']?[[:space:]]*[:=][[:space:]]*[\"']?[A-Za-z0-9+/_.-]{16}"
    if grep -Eiq -e "$key_formats" -e "$assignments" "$user_settings"; then
        echo "REFUSED  $user_settings looks like it holds a credential" >&2
        exit 1
    fi
    copy_settings "$user_settings" "$source_settings"
    echo "pulled   $user_settings"
    exit 0
fi

# shellcheck source-path=SCRIPTDIR source=../lib/install-links.sh
source "$root/../lib/install-links.sh"
failed=0
link_agent_item "$root/cw" "$HOME/.local/bin/cw" "$check" true || failed=1
link_agent_item "$root/statusline-command.sh" "$settings_dir/statusline-command.sh" "$check" true || failed=1

# On a fresh Mac the dotfile installer can create settings with just Rex's
# session hook. Keep its session-naming choice when applying the template.
rex_state=""
if [[ -f "$user_settings" && ! -L "$user_settings" ]] && ! cmp -s "$source_settings" "$user_settings"; then
    rendered="$(mktemp)"
    trap 'rm -f "$rendered"' EXIT
    rex_state="$(python3 "$root/rex_settings.py" "$source_settings" "$user_settings" "$rendered")"
    if [[ -s "$rendered" ]]; then
        source_settings="$rendered"
    fi
fi

if cmp -s "$source_settings" "$user_settings"; then
    echo "ok       $user_settings"
elif [[ -L "$user_settings" || ( -e "$user_settings" && ! -f "$user_settings" ) ]]; then
    echo "skipped  $user_settings needs a regular settings file" >&2
    failed=1
elif [[ ! -f "$user_settings" ]] && ! $check; then
    mkdir -p "$settings_dir"
    copy_settings "$source_settings" "$user_settings"
    echo "copied   $user_settings"
elif [[ "$mode" == --push || ( -z "$mode" && "$rex_state" == starter ) ]]; then
    backup="$(mktemp "$user_settings.backup.XXXXXX")"
    cp -p "$user_settings" "$backup"
    copy_settings "$source_settings" "$user_settings"
    echo "updated  $user_settings (backup at $backup)"
else
    echo "drift    $user_settings differs or is missing"
    failed=1
fi

# Plugin installation can write settings. Leave divergent local files alone.
if [[ "$failed" == 0 ]]; then
    python3 "$root/install_rust_plugin.py" "$settings_dir" "$mode" || failed=1
fi

exit "$failed"
