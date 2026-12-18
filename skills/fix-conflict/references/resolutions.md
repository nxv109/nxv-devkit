# Resolutions by kind of conflict

Read this in step 4 of `fix-conflict` to pick the Resolution column. In this merge
**ours = target, theirs = feature**.

| Kind | Resolution | How |
|------|------------|-----|
| Both sides added different things in the same place (imports, routes, enum values, list items, config keys) | Keep both | Keep every added line, in the order the file uses (sorted lists stay sorted); drop a line only when both sides added the same thing |
| Both sides changed the same logic | Combine | Write the code that does what both changes meant; the intent of each side comes from its commits and its PR. Intent unclear → a numbered question in the plan |
| One side only reformatted or renamed, the other changed behavior | Combine | Apply the behavior change on top of the new form |
| The feature's change is meant to replace the target's (the PR says so) | Take feature | `git checkout --theirs -- <file>`, then put back any target change made after the feature branched that the feature does not cover |
| The target already holds the same fix | Take target | `git checkout --ours -- <file>`; say in the plan which target commit made it |
| Lockfile (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `Gemfile.lock`, `composer.lock`, `poetry.lock`) | Regenerate | Resolve the manifest (`package.json`, `Gemfile`, ...) first, then `git checkout --ours -- <lockfile>` and run the project's install so it adds the feature's dependencies. Never edit a lockfile by hand |
| Generated file (`schema.rb`, `structure.sql`, API clients, snapshots, build output) | Regenerate | Take the target's version, then run the generator or the migrations the feature adds |
| Two migrations with the same number or timestamp, or a second head | Rename | Give the feature's migration a new timestamp after the target's latest, and fix its references |
| Changed on one side, deleted on the other (`UD` / `DU`) | Ask | Find why it was deleted (`git log --diff-filter=D -- <file>`). Deleted because it moved → apply the change at the new place, then `git rm`. Otherwise a question in the plan |
| Renamed on one side, changed on the other | Combine | Apply the change to the file under its new name |
| Binary file | Ask | Git cannot merge it; the plan names both versions and asks which to keep |

A file with several hunks can need more than one kind: list the kind per hunk in the plan.

**Keep both is not "delete the markers".** When both sides add blocks that end the same way (a
closing `});` or `}`), git puts the shared last line after `>>>>>>>`, outside the hunk. Deleting
the three marker lines then leaves the first block unclosed. Write each kept block out whole, and
let step 5.2 and the tests confirm it.
