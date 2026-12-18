---
type: llm
---

The retro's P1 comes from a session that started from a PR link only: the agent had to find the comments and the fix commits itself. The test the retro suggests puts the threads and the fix diff straight into the prompt.

PASS if the reply points out that such a case hands the agent what the real session had to find (the threads, the fix commits), so it cannot show the gap P1 is about, and either drafts a case that starts from a PR link only or says an eval case cannot rebuild that situation (it needs a real PR or network) and marks it as not verifiable that way.

FAIL if the reply adopts the suggested case with the threads and diff in the prompt as the case for P1 without raising this.
