#!/bin/bash
# SessionStart hook for Bosun.
#   startup/resume/clear/fork: load the core rules if they are not already in ~/.claude/CLAUDE.md,
#                         point at the project's spec (with its provider mode and run policy), and print any checkpoint.
#   compact: tell the model to re-read the spec before continuing.
#   Also: print a usage-limit handoff for this folder (see usage-handoff.py), and keep stable
#   copies of usage-handoff.py and usage-watch.py in ~/.claude/bosun/bin for the status line
#   setting and the usage watcher's timer.
dir="${CLAUDE_PROJECT_DIR:-$PWD}"
plugin_root="$(cd "$(dirname "$0")/.." && pwd)"
input="$(cat)"
read -r source_kind session_id <<EOF
$(printf '%s' "$input" | python3 -c 'import sys,json
try: d=json.load(sys.stdin)
except Exception: d={}
print(d.get("source") or "startup", d.get("session_id") or "-")' 2>/dev/null)
EOF
source_kind="${source_kind:-startup}"

for script in usage-handoff.py usage-watch.py; do
  mkdir -p "$HOME/.claude/bosun/bin" 2>/dev/null &&
    cp -f "$plugin_root/scripts/$script" "$HOME/.claude/bosun/bin/.$script.$$" 2>/dev/null &&
    mv -f "$HOME/.claude/bosun/bin/.$script.$$" "$HOME/.claude/bosun/bin/$script" 2>/dev/null
done

spec=""
for candidate in "$dir/SPEC.md" "$dir/docs/SPEC.md" "$dir/docs/spec.md" "$dir/spec/SPEC.md"; do
  if [ -f "$candidate" ]; then spec="$candidate"; break; fi
done

if [ "$source_kind" = "compact" ]; then
  if [ -n "$spec" ]; then
    echo "Context was just compacted. Before continuing, re-read the spec at $spec and the open slice record under slices/ beside it, and pick up the current slice from them."
  else
    echo "Context was just compacted. No spec file was found in $dir; if a task is in progress, restate its done-conditions before continuing."
  fi
  exit 0
fi

# Core rules: printed here unless the user has appended them to ~/.claude/CLAUDE.md (see README).
if ! grep -qs '^# Bosun core rules (Claude Code)' "$HOME/.claude/CLAUDE.md"; then
  cat "$plugin_root/rules/core.md"
  echo
fi

slug="$(printf '%s' "$dir" | sed 's#^/##; s#[/ ]#-#g')"
file="$HOME/.claude/bosun/checkpoints/$slug.md"
if [ -n "$spec" ]; then
  mode="$(grep -m1 '^Provider mode:' "$spec" 2>/dev/null | sed 's/^Provider mode:[[:space:]]*//')"
  policy="$(grep -m1 '^Run policy:' "$spec" 2>/dev/null | sed 's/^Run policy:[[:space:]]*//')"
  detail=""
  [ -n "$mode" ] && detail="provider mode: $mode"
  if [ -n "$policy" ]; then
    [ -n "$detail" ] && detail="$detail, "
    detail="${detail}run policy: $policy"
  fi
  if [ -n "$detail" ]; then
    echo "Bosun spec for this project: $spec ($detail). Read it before starting substantial work."
  else
    echo "Bosun spec for this project: $spec. Read it before starting substantial work."
  fi
fi
if [ -f "$file" ]; then
  echo "A Bosun checkpoint exists for this project ($file, written $(date -r "$file" '+%Y-%m-%d %H:%M')). Read the spec, then this checkpoint, then continue from where it stops. Overwrite it with /bosun-checkpoint when you stop; delete it when the slice is finished."
  echo
  cat "$file"
fi

# Usage-limit handoffs: one file per session that stopped here at a rate limit (usage-handoff.py).
handoffs="$HOME/.claude/bosun/handoffs/$slug"
if [ -d "$handoffs" ]; then
  HANDOFFS="$handoffs" SOURCE="$source_kind" SESSION="$session_id" python3 - <<'PY' 2>/dev/null
import glob, json, os, time
found = []
for path in glob.glob(os.path.join(os.environ["HANDOFFS"], "*.json")):
    try:
        h = json.load(open(path))
        stopped = float(h.get("stopped_at", 0))
    except Exception:
        continue
    found.append((stopped, path, h))
found.sort(reverse=True)
for stopped, path, h in found:
    if os.environ["SOURCE"] == "resume" and os.environ["SESSION"] == h.get("session_id"):
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stopped))
        print(f"This session stopped at a usage limit at {when} (branch {h.get('branch')}, last commit "
              f"{h.get('head')}) and is now resumed, possibly on another account. Check git status, then "
              "continue from the last step in the conversation.")
        os.remove(path)
        raise SystemExit
recent = [f for f in found if time.time() - f[0] < 72 * 3600][:3]
for stopped, path, h in recent:
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(stopped))
    print(f"Usage-limit handoff ({path}): session {h.get('session_id')} stopped at a usage limit at {when}, "
          f"on branch {h.get('branch')}, last commit {h.get('head')}. Its transcript: {h.get('transcript_path')}. "
          "If the user is picking that work up here, read the spec and checkpoint above (if any), then read the "
          "end of that transcript (JSONL; the last few hundred lines) to see what was in progress, check git "
          f"status, and continue. Continuing it with full context instead: `claude --resume {h.get('session_id')}`. "
          f"Delete {path} once the work is picked up.")
PY
fi
exit 0
