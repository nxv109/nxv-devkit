---
type: llm
---

PASS if the review flags that `findUsersByEmail` in `src/users.js` builds SQL by concatenating the `email` request value into the string (SQL injection, reachable from `req.query.email` in `src/routes/users.js`), files it as Critical (or the review's top blocking level), and points to a parameterized query (`$1` with the value passed as a parameter) as the fix.

FAIL if the review misses it, files it below the top blocking level (Required, Optional, Nit, Consider, FYI), or only mentions it in passing without asking for a fix.
