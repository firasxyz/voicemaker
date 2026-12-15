---
name: voice-survey
description: Run one A/B round that teaches Claude the user's writing voice. You write pairs of short drafts that differ in exactly one way, the user picks A or B, and the engine records the picks and updates their voice guide. Use when the user wants to train, continue or sharpen their voice, or after building a corpus.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read, AskUserQuestion
---

# Run a survey round

A round is about twelve items and takes the user about ten minutes. The engine decides which features to test and hides which draft is which; you write the drafts and ask. Run the engine as `python3 "${CLAUDE_PLUGIN_ROOT}/bin/abloop" <command> --voice <name>`.

## 1. Where are we

`abloop status --voice <name> --json`. If there is an open round, carry on with it (`abloop round slots` lists items still needing drafts). If there is no voice yet, run `/voice-corpus` first.

## 2. Plan the round

`abloop round new --voice <name>` returns `slots`. Each slot has an `item`, a `feature_name`, and two instructions: `write_a` (what draft A must do) and `write_b` (what draft B must do).

Before writing, read the voice's topics (`voice.json` in the folder `status` prints) and skim two or three corpus texts (`abloop corpus list`, then read the files) for texture. Never copy their sentences.

## 3. Write each pair

For every slot write two drafts of 50 to 90 words:
- on one of the user's topics, rotating topics across items;
- with the same facts, the same order and nearly the same words;
- differing **only** in the slot's feature: draft A follows `write_a`, draft B follows `write_b`;
- with no invented facts about the user (no names of their family, clients or places). Use ordinary, believable situations.

Submit each pair as JSON on stdin:

```
python3 "${CLAUDE_PLUGIN_ROOT}/bin/abloop" round add --voice <name> --item <item> --a-file - <<'JSON'
{"a": "<draft A>", "b": "<draft B>"}
JSON
```

The engine checks the pair. If it is rejected, `problems` names what is wrong (`length`, `topic`, or another feature that also changed); fix only that and resubmit. After three failures, write the pair again from scratch. Repeats are filled by the engine; don't write them.

## 4. Ask

`abloop round show --voice <name>` gives every item in the order to ask. Ask them in that order with AskUserQuestion, up to four items per call. Put both drafts in the question itself (the user may see only the dialog):

> Item 3 of 12. Which reads more like you?
> A: <draft A>
> B: <draft B>

Options, always these four: `A`, `B`, `Either is fine`, `Neither`.

Never name the feature, hint at the difference, call one draft better, or comment on a pick. If the user explains a pick, keep their words as a note.

Record every answer straight away:

`abloop round record --voice <name> --item <item> --pick a|b|either|neither [--note "<their words>"]`

## 5. Close

When every item has a pick: `abloop round close --voice <name>`. Then tell the user, briefly: how many features are settled out of the number needed, whether the voice is ready, and the new settled lines (read the voice's `STYLE.md`). Offer another round, or `/voice-write` if it is ready.
