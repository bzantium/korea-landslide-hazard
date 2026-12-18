#!/usr/bin/env bash
# S7: no secret, no local path or host name, and nothing the label API returned, is in the
# worktree (untracked files included) or anywhere in the git history. Exits non-zero on a hit.
#
# Writes counts and commit ids only, never the matched text:
#   .cache/secret-scan.txt     the scanned commit and hit counts (read by the phase-gate hook)
#   results/secret_scan.json   the same counts with no timestamp, so an unchanged result leaves
#                              the tracked file unchanged (R8-6)
set -uo pipefail
cd "$(dirname "$0")/.."
SELF=scripts/check_secrets.sh
hits=0
report=()
note() { report+=("$1"); hits=$((hits+1)); }

# Files git would see: tracked plus untracked-but-not-ignored. Ignored files (.env, labels/raw/,
# .venv/, .cache/) are excluded on purpose: .env is where the key is meant to live.
files() { git ls-files -z -co --exclude-standard -- . ":!$SELF"; }

# 1. credential shapes, plus the shape of a GCP billing account ID (R8-1). serviceKey= needs a
#    plausible value after it: prose in docs/ names it.
PAT='serviceKey=[A-Za-z0-9%+/=_-]{16,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30}|BEGIN [A-Z ]*PRIVATE KEY|ya29\.|xox[baprs]-|gh[pousr]_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|eyJ[A-Za-z0-9_-]{10,}\.eyJ|"private_key"[[:space:]]*:|"type"[[:space:]]*:[[:space:]]*"service_account"|[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}'

# 2. private provenance: home directories (absolute or ~/), the agent's scratch folders, tailnet
#    names, unlisted workers.dev previews (R8-11) and this host's name
host=$(hostname 2>/dev/null || true)
PRIV='/home/[A-Za-z0-9_.-]+/|/Users/[A-Za-z0-9_.-]+/|~/[A-Za-z]|/tmp/claude-[0-9]+|[A-Za-z0-9-]+\.ts\.net|[A-Za-z0-9-]+\.workers\.dev'
[ -n "$host" ] && [ ${#host} -ge 4 ] && PRIV="$PRIV|$host"

tree_cred=$(files | xargs -0 -r grep -lIE -- "$PAT" 2>/dev/null | wc -l | tr -d ' ')
tree_priv=$(files | xargs -0 -r grep -lIiE -- "$PRIV" 2>/dev/null | wc -l | tr -d ' ')
[ "$tree_cred" != "0" ] && note "worktree: $tree_cred file(s) match a credential pattern"
[ "$tree_priv" != "0" ] && note "worktree: $tree_priv file(s) carry a local path or host name"

# every commit on every branch, no cap
hist_cred=$(git log --all --format=%h -G "$PAT" -- . ":!$SELF" | tr '\n' ' ')
hist_priv=$(git log --all --format=%h -i -G "$PRIV" -- . ":!$SELF" | tr '\n' ' ')
[ -n "$hist_cred" ] && note "history: credential pattern in commits ${hist_cred% }"
[ -n "$hist_priv" ] && note "history: local path or host name in commits ${hist_priv% } (history rewrite is the owner's call)"

# 3. the actual key value, if it is in this shell's environment
for v in SAFETYDATA_KEY; do
  val="${!v:-}"
  [ -n "$val" ] && [ ${#val} -ge 8 ] || continue
  if files | xargs -0 -r grep -lIF -- "$val" >/dev/null 2>&1; then
    note "value of \$$v appears in a file"
  fi
  if [ -n "$(git log --all --format=%h -S "$val")" ]; then
    note "value of \$$v appears in git history"
  fi
done

# 4. paths that must never be tracked (results/labels_summary/ is count-only and is tracked)
for p in labels/raw results/labels .env .netrc; do
  if git ls-files --error-unmatch "$p" >/dev/null 2>&1 || [ -n "$(git ls-files -- "$p")" ]; then
    note "$p is tracked"
  fi
done

mkdir -p .cache results
printf 'commit %s\nhits: %d\nworktree credential files: %s\nworktree private-path files: %s\nhistory credential commits: %s\nhistory private-path commits: %s\n' \
  "$(git rev-parse HEAD)" "$hits" "$tree_cred" "$tree_priv" "${hist_cred:-none}" "${hist_priv:-none}" \
  > .cache/secret-scan.txt
if [ "$hits" -gt 0 ]; then
  body=$(printf '"%s",' "${report[@]}" | sed 's/,$//')
else
  body=""
fi
printf '{"hits": %d, "findings": [%s]}\n' "$hits" "$body" > results/secret_scan.json
if [ "$hits" -gt 0 ]; then
  printf 'SECRET SCAN FAILED (%d):\n' "$hits"; printf '  - %s\n' "${report[@]}"; exit 1
fi
echo "secret scan clean -> .cache/secret-scan.txt, results/secret_scan.json"
