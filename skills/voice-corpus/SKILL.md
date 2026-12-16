---
name: voice-corpus
description: Build the corpus of writing the user likes, the first step of teaching Claude their voice. Takes a writer's name, a Substack or blog, links, a file of links, or a folder of their own texts. Use when the user wants to start a voice, add writers or essays they admire, or says "add this to my corpus".
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), WebSearch, Read, Write, AskUserQuestion
---

# Build the corpus

The corpus is writing the user likes. It suggests what to ask about and gives texture for the drafts; the user's own A/B picks decide the voice. The engine does the fetching and storing; you find sources and explain the result.

Every engine call starts exactly like this (no quotes around the path), and prints JSON:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop voice list
```

## 1. Pick or create the voice

Run `voice list` (above). If there is no voice, ask for a short name (lower case, dashes allowed, for example `my-voice`) and what they usually write about (two to four topics), then run:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop voice new <name> --topics "<topic one>; <topic two>"
```

If there are several voices and the user hasn't said which, ask. Pass `--voice <name>` on every later call.

### Or start from a profile

Nine ready-made voices are built in (Shakespeare, Marcus Aurelius, Dostoevsky, Nietzsche, Montaigne, Tolstoy, Elon Musk, Paul Graham, Warren Buffett). If the user wants to start from one and make it their own, list them and make a voice from it; survey rounds then override the profile feature by feature:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop profile list
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop profile use <profile-id> --as <name>
```

## 2. Turn what the user gave you into sources

- **A writer's name**: search the web for their own site, blog or Substack. If it is a Substack or blog, pass its home page (the engine reads the archive). Otherwise list up to ten essays from the search results (title and link), prefer the writer's own pages over reposts, and ask the user which to keep. Never guess links.
- **A Substack or blog home page** (for example `https://name.substack.com`): pass the home page; the engine reads the public archive (up to `--limit`, default 20).
- **Single posts or pages**: pass the links.
- **A file of links**: pass it with `--list <file>`. For many links from a search, write them one per line to `voice-links.txt` and pass that.
- **A folder** of `.md`, `.txt` or `.html` files (their own writing, or saved pages): pass the folder path.

## 3. Add them

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop corpus add --voice <name> <sources...>
```

Read the JSON and tell the user, in plain words:
- how many texts were added and the total now in the corpus;
- `partial`: paywalled posts, only the free preview was kept;
- `skipped`: duplicates, too short, or pages that failed (give the reason);
- `refused`: pages whose site asks tools not to fetch them (robots.txt), non-web links, or private network addresses.

Three to ten texts is plenty to start. Then suggest `/voice-survey`.

## Rules

- Public pages only. Never log in, never ask for a password or cookie, and never paste text the user copied from behind a paywall.
- The corpus stays on the user's machine. Do not quote more than a sentence or two of it back.
- To remove a text, find its id with the first command, then remove it:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop corpus list --voice <name>
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop corpus remove --voice <name> <id>
```
