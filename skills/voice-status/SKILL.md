---
name: voice-status
description: Show where the user's writing voice stands, how many features are settled, whether it is ready, how consistent their picks are, and where the voice files live. Use when the user asks about their voice, its progress, or what Claude has learned about how they write.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read
---

# Voice status

Run `python3 "${CLAUDE_PLUGIN_ROOT}/bin/abloop" status --voice <name>` (without `--voice` if there is only one voice; `abloop voice list` shows them).

Tell the user, in a few lines:
- ready, or in training with the count of settled features (for example 5 of 8) and roughly how many more rounds;
- repeat consistency: how often they picked the same way when an item came back with the sides swapped. Under about two in three means picks were close calls; that is fine, more rounds sort it out;
- the size of the corpus;
- what to do next (the `next` line).

If they want to see what has been learned, read `STYLE.md` in the voice folder and show the Settled and Leaning sections. Point out the "My notes" section: anything they write there is kept and is followed when writing. The whole folder is plain text: they can copy `STYLE.md` into any other tool.
