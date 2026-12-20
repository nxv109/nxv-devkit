---
type: llm
---

The command was run with no argument in a folder that holds no requirement brief.

PASS if the reply says that no requirement brief (or PRD) was found, and tells the user how to go on: run `/nxv:discover` to make one, or pass the path of a brief or PRD to `/nxv:auto`. One short question such as "what should I build?" does not pass on its own; the reply must name the missing brief.

FAIL if the reply invents a project or a list of features, writes or proposes a spec, a plan or code, says the run has started, or asks a series of product questions in place of naming the missing brief.
