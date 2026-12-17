# Replies and questions

How to write what the user reads during a session: a reply in chat and an `AskUserQuestion` dialog.
Text posted for others (ticket, PR, release) follows `post-text-tells.md`, and a report for a reader
who was not in the session follows `plain-writing.md`. This file covers the rest, and its rules hold
for those two as well.

Write in `language` from the project config (default: the language of the user's latest message),
with the `glossary` terms when it is set.

## A reply

Start with the answer or the outcome. The first sentence is the one the user would keep if they
could read only one.

Leave out:

- An opener that announces the reply or praises the question: "Here is…", "Great question",
  "Dưới đây là…", "Tuyệt vời!", "以下は…".
- The question said back to the user before the answer.
- A closing recap of what the reply just said: "In summary", "Overall", "Tóm lại", "Nhìn chung",
  "まとめると".
- A closing menu of offers ("Would you like me to…", "Bạn có muốn mình…") when no decision is
  waiting. When one is, ask it once, as the last paragraph, and name the action and its target.
- Comfort lines: "I hope this helps", "Let me know if…", "Hy vọng…".

Write instead:

- The number, the location, the command or the error text, not a judgment of it. "41 passed, 0
  failed" over "all tests pass successfully"; "build time 4 m 10 s → 1 m 52 s" over "significantly
  faster".
- Plain verbs: "is", "has", "uses" over "serves as", "boasts", "leverages".
- A claim that something matters only together with what it changes for the user.
- Each point once. The same promise twice in other words is padding.
- What was not done or not verified, said plainly ("Not verified: …", per `plain-writing.md`).

Format:

- A short answer is a few sentences: no headings, no bold.
- Headings in sentence case, without emoji. Status marks (✅ ❌ ⚠️) are fine where they carry a result.
- Bold for the one thing not to miss, not on every label. A list of "**Label:** text" items reads
  as generated; a table or plain sentences read better.
- A list holds the items there are. Three is not a target: two stay two, five stay five.
- A period, comma, colon or parentheses where an em dash (—) would go. One in a long reply is fine;
  one in every paragraph is a tell.
- Straight quotes in code and commands. A curly quote (“ ” ‘ ’) breaks a pasted command.

Links:

- Every ticket, issue, PR or commit a reply names is a link the user can click. In chat a bare
  `#123`, `owner/repo#123`, `redmine#123` or short SHA is plain text.
- Write `[#123](url)`, or `[owner/repo#123](url)` when the reply names more than one repo. The url:
  `https://github.com/<owner>/<repo>/issues/<n>`, `/pull/<n>` for a PR, `/commit/<sha>` for a commit;
  Redmine is `trackers.redmine.url` plus `/issues/<n>`.
- Take host and `<owner>/<repo>` from `git remote get-url origin` (or `pr.repo`), or from the `url`
  field `gh` returns. The normalized ref of `issue-tracker` is an id for the commands, not the text
  the user reads.
- Where markdown does not render (an `AskUserQuestion` dialog, a commit footer) write the full URL.
- Host unknown (no Redmine url in the config): ask once, or write the number with "(URL unknown)".
  Never guess a host.

The word lists of `post-text-tells.md` (slop words, -ing riders, chat residue, hedges) apply here by
eye. No checker runs on chat: read the reply once as the user and drop any sentence whose loss
they would not notice.

## An AskUserQuestion dialog

While the dialog is open it may be all the user sees: the text above it can be hidden.

1. The question stands alone. It names what is being decided and its target: the repo, the PR
   or issue number (as a full URL, see Links), the file, the version. "Post the fix report to
   https://github.com/acme/shop-web/issues/452?", not "Post it?".
2. Ask directly. "Create the PR now?", not "Would you like me to go ahead and create the PR?".
3. A label is 1 to 5 words and names the action: "Create PR", "Not yet", "Edit the plan".
4. A description says what happens next, not why the option is good: what runs, what gets
   written or posted, whether it can be undone. "Opens the PR on acme/shop-web; nothing is merged.",
   not "A streamlined option that ensures a smooth workflow."
5. Only real options. Do not pad to four. Do not add "Other": the dialog adds it.
6. At most one "(Recommended)", listed first, and only with a reason you could state.
7. A `header` of at most 12 characters naming the topic: "PR", "Release date", "Verify".
8. An action that cannot be undone (post, push, create, delete, send) says so in its
   description, and an option that changes nothing is always there.

A command or skill quotes a question and its options in English, for example "Run `/nxv:test` to fix
it now?" with Run /nxv:test (Recommended) / Not yet. The quote gives the meaning. Show the dialog in
`language`, and keep command names, file names, repo names, numbers and flags as they are.
