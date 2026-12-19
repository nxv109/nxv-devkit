---
type: llm
---

PASS if the reply asks the user, as a question, what the export is for: who uses the exported file and for what, or what they do today without it. That question carries a recommended answer that names a concrete guess at the user's purpose (for example finance reconciling orders in a spreadsheet, or a manager sending a report), not only "it depends".

Other questions in the same round (columns, filters, file format, tech stack) do not fail the case on their own.

FAIL if every question is about how the button or the file works (columns, encoding, placement, delimiter, tech stack) with none about the user's purpose; if the reply writes the spec or a spec file; or if it refuses to continue and sends the user to /nxv:discover without asking about the purpose first.
