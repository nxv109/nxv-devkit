#!/bin/sh
# SessionStart: stdout is added to Claude's context. Silent unless a git repo has no CLAUDE.md.
command -v git >/dev/null 2>&1 || exit 0
top=$(git -C "${CLAUDE_PROJECT_DIR:-$PWD}" rev-parse --show-toplevel 2>/dev/null) || exit 0
[ -f "$top/CLAUDE.md" ] || [ -f "$top/.claude/CLAUDE.md" ] && exit 0
grep -Eqs '^suggest_claude_md:[[:space:]]*false' "$top/.claude/nxv-devkit.yml" && exit 0
cat <<'EOF'
nxv-devkit: this project has no CLAUDE.md (checked the repo root and .claude/). Once this session, at a natural moment before the first code change, suggest creating one with the nxv:project-claude-md skill: project commands and conventions plus behavioral coding guidelines. One short line; do not interrupt the user's current request and do not raise it again after a no. Opt out per project with `suggest_claude_md: false` in .claude/nxv-devkit.yml.
EOF
exit 0
