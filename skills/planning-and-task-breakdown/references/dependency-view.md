# Dependency view for a plan

Show dependencies as a **table with waves**, not as an ASCII graph. A box-and-arrow drawing in a
terminal breaks as soon as a plan has more than a handful of tasks: arrows cross, task names wrap
mid-line, and nobody can say what may start now.

## Build it

1. List every task once, one row each. Never wrap a task name across lines.
2. `Blocked by` holds only edges that genuinely gate the task (same rule as the task's own
   "Blocked by"). Use `-` for none.
3. `Wave` = 0 when nothing blocks the task; otherwise 1 + the highest wave among its blockers.
   Tasks in the same wave with no shared files can run in parallel.
4. Put a final acceptance task in its own last row, blocked by every task it covers (write
   "all" rather than listing them).
5. Under the table, one line: `Critical path: T1 → T4 → T5 → T9 → T14 → T18` — the longest chain
   by wave. It is what sets the finish time.

```markdown
| Wave | Task | Blocked by | Parallel with |
|------|------|------------|---------------|
| 0 | T1 Model | - | T3 |
| 0 | T3 Schema v8 | - | T1 |
| 1 | T2 Cash flow, cost basis | T1 | T4 |
| 1 | T4 Repository | T1, T3 | T2 |
| 2 | T5 Record | T2, T4 | - |
| 3 | T18 Acceptance | all | - |

Critical path: T1 → T4 → T5 → T18
```

## Optional Mermaid

Add a diagram only when the plan has more than ~8 tasks **and** the table stays beside it (a
terminal shows only the code). Group each wave in a `subgraph`, direction `LR`, one edge per
`Blocked by` entry, node text = task id and short title:

````markdown
```mermaid
flowchart LR
  subgraph W0[Wave 0]
    T1[T1 Model]
    T3[T3 Schema v8]
  end
  subgraph W1[Wave 1]
    T2[T2 Cash flow]
    T4[T4 Repository]
  end
  T1 --> T2
  T1 --> T4
  T3 --> T4
  T2 --> T5[T5 Record]
  T4 --> T5
```
````

To mark the critical path, add a class and always set `color` with `fill`: without it the text
follows the viewer's theme and goes unreadable on a light fill in a dark theme.

```
classDef crit fill:#fde68a,stroke:#b45309,color:#1f2937,stroke-width:2px
class T1,T4,T5,T18 crit
```

The table is the source of truth; if the two disagree, fix the diagram.
