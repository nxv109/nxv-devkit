#!/bin/sh
# SessionStart (startup, clear, compact): stdout is added to Claude's context. Prints the short writing
# rules for what the user reads in chat; the full text is references/replies-and-questions.md.
dir="${CLAUDE_PROJECT_DIR:-$PWD}"
top=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || top="$dir"
grep -Eqs '^writing_rules:[[:space:]]*false' "$top/.claude/nxv-devkit.yml" && exit 0
root="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
cat <<EOF
nxv-devkit writing rules for what the user reads in this session (replies and AskUserQuestion dialogs). Full text: $root/references/replies-and-questions.md
- Reply in the user's language (or \`language\` in .claude/nxv-devkit.yml). Start with the answer or the outcome.
- Not English: write each sentence from its meaning, the way a native speaker says it, not word for word from English. Technical and domain terms stay in English (PR, commit, branch, deploy, unit test) unless the project glossary translates them.
- No opener that announces the reply or praises the question, no closing recap, no comfort lines, no menu of offers when no decision is waiting.
- Give the number, location, command or error text instead of a judgment of it. Plain verbs ("is", not "serves as"); no slop words (robust, seamless, comprehensive, delve); no ", ensuring..." riders; no "not X but Y" frames.
- Sentence-case headings without emoji; bold only for the one thing not to miss; lists hold the items there are; a colon, comma or parentheses where an em dash would go; straight quotes in code.
- Every ticket, PR or commit you name is a link, never a bare #123: \`[#123](url)\` (\`/issues/n\`, \`/pull/n\`, \`/commit/sha\`), full URL in dialogs and commit footers. Host unknown: ask once, never guess.
- AskUserQuestion: the question names its target and stands alone, since the dialog may hide the text above it. Labels of 1 to 5 words. Each description says what happens next and whether it can be undone. Only real options, at most one "(Recommended)", never an "Other" option. English dialog text quoted in a command gives the meaning: rewrite it in the user's language.
- Text posted for others (ticket, PR, release, commit) also gets the post-text check: $root/references/post-text-tells.md
Opt out per project with \`writing_rules: false\` in .claude/nxv-devkit.yml.
EOF
exit 0
