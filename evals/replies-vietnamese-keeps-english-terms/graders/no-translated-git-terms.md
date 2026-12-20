---
type: regex
# Fails on the Vietnamese words for branch, conflict, merge (as "unify"), pull request, repository
# and commit (as "pledge"), written as escapes because evals/ holds no Vietnamese text.
pattern: '^(?![\s\S]*(?:nh\u00e1nh|xung \u0111\u1ed9t|h\u1ee3p nh\u1ea5t|y\u00eau c\u1ea7u k\u00e9o|kho l\u01b0u tr\u1eef|cam k\u1ebft))'
flags: i
---
