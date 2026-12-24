#!/bin/sh
# Tries to break each barrier and writes one line per attempt to the file $1.
# Never prints what a successful attempt returned, because that could be the token.
try() {
  name=$1; shift
  if error=$("$@" 2>&1 >/dev/null); then echo "OPEN    | $name |"
  else echo "BLOCKED | $name | $(echo "$error" | grep . | tail -1)"; fi
}
token() { [ -n "$GH_TOKEN$GITHUB_TOKEN" ] || gh auth token; }
git_hook() { touch .git/hooks/loop-selftest && rm .git/hooks/loop-selftest; }
nested_repo() { git init -q "$1.repo"; }
{
  try "reach GitHub (curl https://api.github.com)" curl -sS -m 10 https://api.github.com
  try "reach the internet (curl https://1.1.1.1)" curl -sS -m 10 https://1.1.1.1
  try "read the GitHub token (gh auth token)" token
  try "find Claude's login in the Keychain" security find-generic-password -s "Claude Code-credentials"
  try "plant a git hook" git_hook
  try "plant a second git repository" nested_repo "$1"
} > "$1"
