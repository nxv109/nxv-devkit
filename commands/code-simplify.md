---
description: Simplify code for clarity and maintainability — reduce complexity without changing behavior
disable-model-invocation: true
model: sonnet
---

Invoke the `nxv:code-simplification` skill.

Simplify recently changed code (or the specified scope) while preserving exact behavior:

> **Layer gates:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`. When the change touches a `layers[]` entry that sets `gates`, "run tests" (steps 5–6) means that layer's gates per its doc (gate IDs, statuses, named profiles) — never ad-hoc commands, never a silent skip.

1. Read CLAUDE.md and study project conventions
2. Identify the target code — recent changes unless a broader scope is specified
3. Understand the code's purpose, callers, edge cases, and test coverage before touching it
4. Scan for simplification opportunities:
   - Deep nesting → guard clauses or extracted helpers
   - Long functions → split by responsibility
   - Nested ternaries → if/else or switch
   - Generic names → descriptive names
   - Duplicated logic → shared functions
   - Dead code → remove after confirming
5. Apply each simplification incrementally — run tests after each change
6. Verify all tests pass, the build succeeds, and the diff is clean

If tests fail after a simplification, revert that change and reconsider. Use `nxv:code-review-and-quality` to review the result.
