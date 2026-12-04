# Wide Refactor Sequencing

Part of the `planning-and-task-breakdown` skill. Belongs to Step 3 (Slice Vertically): read when one mechanical change fans across the codebase.

**Wide refactors are the exception: expand → migrate → contract.** A wide refactor is one mechanical change (rename a column, retype a shared symbol) whose blast radius fans across the codebase, so a single edit breaks every call site at once and no vertical slice can land green. Sequence it instead:

```
Task 1: Expand   — add the new form beside the old; nothing breaks
Task 2: Migrate  — move call sites in batch A (one package / directory)   Blocked by: 1
Task 3: Migrate  — move call sites in batch B                            Blocked by: 1
Task 4: Contract — delete the old form once no caller remains            Blocked by: 2, 3
```

Size each migrate batch by blast radius so CI stays green batch to batch (the old form still exists). When even a batch cannot stay green alone, keep the sequence on one integration branch and add a final integrate-and-verify task blocked by every batch — green is promised only there.
