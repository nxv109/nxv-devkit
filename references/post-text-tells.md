# Post-text tells

What makes a ticket note, PR body, PR comment or release note read as unfinished or machine-written.
Fix them while writing. One tell proves little; clusters and repetition are the signal. Before posting,
run the checker, which counts the ones that can be counted:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <file> [--no-code] [--ban "w1,w2"]
```

Last line `POST TEXT: PASS (<n> warn)` or `POST TEXT: FAIL <n> (<m> warn)`; exit 0 / 1, and 2 when
the file could not be read (never a clean result). Fix every FAIL. When a FAIL is a false alarm (the
client's own wording, a real `$` variable name the reader needs), keep it and tell the user which line
and why when you ask before posting. Reword a WARN, or keep it when the plain fact really is that word.

## FAIL: never posted

- **Template leftovers** [placeholder, leftover-comment]: a frame's `<root cause>`, `<PR link>`,
  `<owner>/<repo>`; `[Company Name]`, `[NEED]`, `[TODO]`; `{{token}}`, `${var}`; a release template's
  `$changes`; `<!-- check what changed -->`; lorem ipsum. Real HTML tags (`<details>`, `<br>`,
  `<img src=…>`), autolinks (`<https://…>`), task boxes (`[x]`) and markdown links pass.
- **Unfinished markers** [unfinished]: `TODO`, `FIXME`, `TBD` outside code.
- **Chat residue** [chat-residue]: the conversation pasted into the post. "Certainly!", "I hope this
  helps", "Feel free to…", "Let me know if you…", "As an AI"; Vietnamese "Chắc chắn rồi", "Hy vọng
  thông tin này…", "Nếu bạn cần thêm…"; Japanese "お役に立てれば…". The strongest single tell.
- **Local paths** [local-path]: `/Users/…`, `/home/…`, `/tmp/…`, `C:\Users\…` reveal the machine and
  mean nothing to the reader.
- **Banned words** [banned-word]: what the caller passes with `--ban`, such as the tooling names a
  PR check comment must not show.
- **Code, for readers who do not read code** [code-ref, with `--no-code`]: a file path, a call
  `name()`, a camelCase or snake_case identifier, inline code or a code block. Say the screen, the
  action and the result instead.

## WARN: reword unless it is the plain fact

- **Lead-in** [lead-in]: a first line that announces the content ("Here is the fix report:",
  "Dưới đây là…", "以下は…"). Start with the content.
- **Slop words** [slop-word]: seamless, robust, comprehensive, crucial, pivotal, leverage, streamline,
  elevate, empower, cutting-edge, state-of-the-art, holistic, delve, realm, myriad, plethora, … Each
  stands in for a fact: "robust" for the failure case it survives, "seamless" for the steps it saves.
- **-ing rider** [ing-rider]: ", ensuring a smooth start" tacked onto a fact. Give the effect its own
  sentence, or drop it.
- **Exclamation marks** [exclamation] in a report.
- **Email addresses** [email]: a test account or a person's address; post it only when it is meant
  to be public.

## Not counted, still check by eye

- **Invented specifics**: a figure, time or count the diff, ticket or test run did not give. Without
  the source, write the plainer line.
- **"Tested OK"** for something that was not run.
- **The same promise twice** in one post, in different words.

Adapted from taste-skill's copy tells (see NOTICE): the residue, slop-word, rider and lead-in ideas,
narrowed to posts about code changes.
