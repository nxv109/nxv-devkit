# Plain Writing for Readers Who Were Not There

How to write a report that QA, a bridge engineer, a client or a teammate reads later: a bug analysis, a fix
report, a review, a ship decision. The reader did not see the session, does not know which files
were opened, and may read it in a second language. Write so they can act on it without asking.

## Open with "In short"

Three to six sentences, before any detail:

1. What happened, with the concrete values (the screen, the input, the wrong output).
2. What was found or done.
3. What it means for the reader (who is affected, what changes for them).
4. What is still open, and who has to decide it.

A reader who stops here should know the outcome. Everything below is support.

## Five rules for the body

1. **Example before rule.** Show the case ("an order whose total is 0 is rejected"), then the general
   statement ("zero is treated as missing").
2. **What happened before what it means.** Facts first, then the conclusion drawn from them, so
   the reader can check the step between them.
3. **A reference points; it does not explain.** `cart/total.ts:42` tells the reader where to look,
   not what is wrong there. Say what is wrong in a sentence, then give the location.
4. **Define a term once, before its first use.** A project term, an acronym or a code name gets a
   short gloss the first time. Use the project's `glossary` when it has one.
5. **Keep problem, change and decision apart.** One part for what is wrong, one for what was
   changed, one for what someone still has to decide. Do not let a fix description argue for a
   decision that has not been made.

## When short is not enough

Short is the default: one line per item, fragments are fine. Switch to full sentences (even inside a
format that asks for one line or a word limit) when a fragment could be misread:

1. **Security.** Data exposure, an auth bypass, a leaked secret: say what can happen and to whom.
2. **Something that cannot be undone.** Deleted or migrated data, a one-way deploy, a sent message:
   say what is lost and what to do first.
3. **Order matters.** Retest steps, rollback steps, a migration run: numbered, one action per step.
4. **A question or a choice for the reader.** Name the options and what each leads to, so the
   answer comes back right the first time.
5. **The reader already asked once.** A repeated question means the short version failed.

After that item, go back to short. Whatever the length, never drop *not*, *never*, *no*, *only* or
*except*, and keep every number, unit and error text exact.

## No filler

What reads as machine-written makes the reader trust the facts less. Leave out an opener that
announces the report, a closing summary of what was just said, significance claims ("plays a key
role"), unnamed sources ("experts agree") and slop words; the full list, with a checker for posted
text, is in `post-text-tells.md`. Replies and questions in the session: `replies-and-questions.md`.

## Evidence stays exact

- Quote error messages, test names, log lines and spec lines word for word, in code formatting.
- Do not soften a finding to sound polite, and do not inflate one to sound thorough.
- What was not checked is written as "Not verified: <what>", never left out.

## Diagrams

A diagram helps when it shows a flow or a structure that prose would need a paragraph for. It is
never the only place a fact is stated: the text says it too. In Mermaid, quote labels that contain
punctuation, use `<br/>` for line breaks, and lay long chains out top to bottom.
