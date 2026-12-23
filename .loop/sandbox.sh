#!/bin/sh
# Runs one command string inside .loop/sandbox.sb. The loop uses it for verify commands, and
# Claude Code uses it for every shell command of a session (CLAUDE_CODE_SHELL_PREFIX).
repo=$(cd "$(dirname "$0")/.." && pwd -P)
unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN SSH_AUTH_SOCK
exec sandbox-exec -D REPO="$repo" -D HOME="$HOME" -f "$repo/.loop/sandbox.sb" "${SHELL:-/bin/sh}" -c "$1"
