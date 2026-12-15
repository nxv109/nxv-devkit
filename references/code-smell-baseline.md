# Code Smell Baseline

A fixed set of Fowler code smells (*Refactoring*, ch. 3) that every review matches against the
diff, even in a repo that documents no standards. Used by the `code-review-and-quality` skill and
the `code-reviewer` agent.

Two rules bind it:

- **The project overrides.** A documented project standard (CLAUDE.md, CONTRIBUTING, a coding
  standards doc, a linter rule) always wins; where it endorses something listed here, drop the smell.
- **Always a judgement call.** Report a smell as `Optional: possible <smell>` with the quoted hunk,
  never as a hard violation. Skip anything the project's tooling already enforces.

Each smell reads *what it is* → *how to fix*:

- **Mysterious Name** — a function, variable or type whose name does not say what it does or
  holds. → Rename it; if no honest name comes, the design is murky.
- **Duplicated Code** — the same logic shape in more than one hunk or file of the change. →
  Extract the shared shape and call it from both.
- **Feature Envy** — a method that reaches into another object's data more than its own. → Move
  the method onto the data it envies.
- **Data Clumps** — the same few fields or parameters keep travelling together. → Bundle them
  into one type and pass that.
- **Primitive Obsession** — a primitive or string standing in for a domain concept. → Give the
  concept its own small type.
- **Repeated Switches** — the same `switch` / `if` cascade on the same value recurs across the
  change. → One map or one polymorphic call that every site shares.
- **Shotgun Surgery** — one logical change forces scattered edits across many files. → Gather
  what changes together into one module.
- **Divergent Change** — one file or module edited for several unrelated reasons. → Split it so
  each module changes for one reason.
- **Speculative Generality** — abstractions, parameters or hooks for needs the spec does not
  have. → Delete them; inline until a real need shows.
- **Message Chains** — long `a.b().c().d()` navigation the caller should not depend on. → Hide
  the walk behind one method on the first object.
- **Middle Man** — a class or function that mostly delegates onward. → Remove it and call the real
  target directly.
- **Comments** — a comment that restates the line below it, narrates the change ("updated to fix
  the bug", "added new validation") or praises the code ("robust, seamless handling"). → Delete
  it, or replace it with the *why* the code cannot show; a narrating comment is wrong after the
  next change.
- **Refused Bequest** — a subclass or implementer that ignores or overrides most of what it
  inherits. → Drop the inheritance and use composition.
