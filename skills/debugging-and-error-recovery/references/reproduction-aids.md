# Reproduction Aids

Part of the `debugging-and-error-recovery` skill. Belongs to Step 1 (Reproduce): read when the bug does not reproduce on demand, or for test-runner commands that isolate a failing test.

**When a bug is non-reproducible:**

```
Cannot reproduce on demand:
├── Timing-dependent?
│   ├── Add timestamps to logs around the suspected area
│   ├── Try with artificial delays (setTimeout, sleep) to widen race windows
│   └── Run under load or concurrency to increase collision probability
├── Environment-dependent?
│   ├── Compare Node/browser versions, OS, environment variables
│   ├── Check for differences in data (empty vs populated database)
│   └── Try reproducing in CI where the environment is clean
├── State-dependent?
│   ├── Check for leaked state between tests or requests
│   ├── Look for global variables, singletons, or shared caches
│   └── Run the failing scenario in isolation vs after other operations
└── Truly random?
    ├── Add defensive logging at the suspected location
    ├── Set up an alert for the specific error signature
    └── Still no loop → stop and ask the user, as above; do not fix on a theory
```

For test failures:
```bash
# Run the specific failing test
pnpm test -- -t "test name"

# Run with verbose output
pnpm test -- --reporter=verbose

# Run in isolation (rules out test pollution)
pnpm test specific-file --no-file-parallelism
```
