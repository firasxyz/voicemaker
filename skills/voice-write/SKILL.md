---
name: voice-write
description: Write a blog post, report, email or short post in the user's own voice or in a ready-made profile (Shakespeare, Marcus Aurelius, Dostoevsky, Nietzsche, Montaigne, Tolstoy, Elon Musk, Paul Graham, Warren Buffett), from a prompt or from the ideas just discussed, then check it against the voice's rules. Use when the user asks to write "in my voice", "like I would", "like Shakespeare" or in another writer's style, or to turn a brainstorm into a draft.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read, Write, Edit, AskUserQuestion
---

# Write in the user's voice

## 1. Load the voice

If the user asks for a writer's style ("write like Shakespeare", "as Paul Graham would"), use the matching profile. List them, then make a voice from one (skip this if a voice for it already exists in `voice list`):

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop profile list
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop profile use <profile-id>
```

The new voice has the profile's id as its name. If no profile matches the writer, say so and offer `/voice-corpus` to build one from their work.

**Never present a draft as written by the real person.** It is "in the style of": no signature with their name, no "posted by", no invented quotes or claims attributed to them, no fake posts made to pass as theirs. If asked for that, write it as a clearly labelled pastiche instead.


Every engine call starts exactly like this (no quotes around the path):

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop status --voice <name> --json
```

If it is `in training`, say so in one line (for example "Your voice has 5 of 8 features settled; I'll follow those") and carry on.

Read the voice folder's `STYLE.md` and `rules.json`:
- **Settled** lines are rules: follow every one.
- **Leaning** lines are preferences: follow them unless the piece needs otherwise.
- **No preference** means choose freely.
- **Profile sections** (In one line, Measured, Patterns, Signature moves, Vocabulary, Structure, Never), when the voice came from a profile: follow all of them; the Example shows the target. The user's own Settled lines override the profile where they differ.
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
