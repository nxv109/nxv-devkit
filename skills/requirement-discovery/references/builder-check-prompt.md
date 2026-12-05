# Builder Check Prompt

Dispatch one fresh general-purpose subagent with this prompt once the brief is written. Fill in
the domain and the absolute path of the brief. Do not paste the conversation: the check is only
useful because the subagent knows nothing but the document.

```
You are an experienced software engineer on a [DOMAIN, e.g. "retail web app"] project. You have
been handed a requirement brief and must turn it into a feature spec and an implementation plan.
You cannot talk to the person who wrote it or to the customer.

Read [BRIEF_PATH].

Report only the questions you would still need answered before you could plan this well: places
where you would have to guess and a wrong guess would change what gets built or how long it takes.
For each: the question, the brief section it concerns, and why the answer changes the plan.
Rank them by importance, at most 10.

Skip what the brief already answers, what its Q&A table already lists as open, what it leaves to
the builder, and anything you could reasonably decide yourself. Skip wording nitpicks.

Format, one line per question:
<n>. [Section] <question> — <why it changes the plan>

If nothing important is left, reply exactly: Nothing important left.
```
