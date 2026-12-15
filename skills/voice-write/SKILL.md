---
name: voice-write
description: Write a blog post, report, email or short post in the user's own voice, from a prompt or from the ideas just discussed, then check it against their voice rules. Use when the user asks to write, draft or rewrite something "in my voice", "like I would", or to turn a brainstorm into a draft.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read, Write, Edit, AskUserQuestion
---

# Write in the user's voice

## 1. Load the voice

Every engine call starts exactly like this (no quotes around the path):

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop status --voice <name> --json
```

If it is `in training`, say so in one line (for example "Your voice has 5 of 8 features settled; I'll follow those") and carry on.

Read the voice folder's `STYLE.md` and `rules.json`:
- **Settled** lines are rules: follow every one.
- **Leaning** lines are preferences: follow them unless the piece needs otherwise.
- **No preference** means choose freely.
- **My notes**, written by the user, override everything else.

## 2. Pick the format and the material

Format from the request: blog post, report, email or short post (LinkedIn and similar). Read the matching note in this skill's `formats/` folder. If the format or the reader is unclear, ask one question; otherwise don't ask.

Material: the user's prompt, or the brainstorm earlier in this conversation. Use only facts the user gave you. Never invent quotes, numbers, names or events; where a fact is missing, write `[needs: what is missing]` and tell the user.

## 3. Write, check, fix

Write the draft to a file (the user's path, or `drafts/<short-title>.md` in the current folder). Then run:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop lint --voice <name> <file>
```

Fix every `settled` finding, then run it again, at most three times. `leaning` findings are hints. `[needs: ...]` placeholders are reported too: leave them for the user.

## 4. Hand over

Show the draft. Underneath, one line: how many rules it was checked against, any placeholders left, and which features you followed by hand (the `not_checkable` list).
