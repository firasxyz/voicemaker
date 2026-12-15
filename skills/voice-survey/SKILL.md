---
name: voice-survey
description: Run one A/B round that teaches Claude the user's writing voice. You write pairs of short drafts that differ in exactly one way, the user picks A or B, and the engine records the picks and updates their voice guide. Use when the user wants to train, continue or sharpen their voice, or after building a corpus.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read, AskUserQuestion
---

# Run a survey round

A round is about twelve items and takes the user about ten minutes. The engine decides which features to test and hides which draft is which; you write the drafts and ask. Every engine call below starts exactly like this (no quotes around the path), so the user is not asked to approve each one:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop status --voice <name> --json
```

**Work silently until step 4.** The round only works if the user does not know what each item tests. While planning and writing, say nothing about features, poles, or which draft does what: at most "Writing this round's drafts…". Never summarise the engine's output to the user.

## 1. Where are we

Run `status` as above. If there is an open round, carry on with it: `round slots` lists items still needing drafts, and `round show` lists items already `picked`. If there is no voice yet, run `/voice-corpus` first.

## 2. Plan the round

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round new --voice <name>
```

It returns `slots`. Each slot has an `item`, a `feature_name`, and two instructions: `write_a` (what draft A must do) and `write_b` (what draft B must do).

Read the voice's topics (`voice.json` in the folder `status` prints) and skim two or three corpus texts for texture (their files are listed by the command below). Never copy their sentences.

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop corpus list --voice <name>
```

## 3. Write each pair

For every slot write two drafts of 50 to 90 words:
- on one of the user's topics, rotating topics across items;
- with the same facts, the same order and nearly the same words;
- differing **only** in the slot's feature: draft A follows `write_a`, draft B follows `write_b`;
- never claiming experiences or events from the user's life, nor naming people or places from it. When a draft speaks as "I" or "we", use ordinary moments anyone on that topic would know (a late train, a first draft, a slow morning), never specific claims about them.

Submit each pair as JSON on stdin:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round add --voice <name> --item <item> --a-file - <<'JSON'
{"a": "<draft A>", "b": "<draft B>"}
JSON
```

The engine checks the pair. If it is rejected, `problems` says what is wrong: the length differs too much, the topic drifted, the slot's feature does not differ clearly enough, or another feature changed too. Fix only that and resubmit. After three rejections for one item, take it out of the round and move on:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round drop --voice <name> --item <item>
```

Repeats are filled by the engine; don't write them.

## 4. Ask

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round show --voice <name>
```

It gives every item in the order to ask, and a `picked` list. Skip the items in `picked` (they were answered before a break). Ask the rest in that order with AskUserQuestion, up to four items per call. Put both drafts in the question itself (the user may see only the dialog):

> Item 3 of 12. Which reads more like you?
> A: <draft A>
> B: <draft B>

Options, always these four: `A`, `B`, `Either is fine`, `Neither`.

Never name the feature, hint at the difference, call one draft better, or comment on a pick. If the user explains a pick, keep their words as a note.

Record every answer straight away (`--pick` is one of a, b, either, neither):

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round record --voice <name> --item <item> --pick a --note "<their words, if any>"
```

## 5. Close

When every item has a pick:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop round close --voice <name>
```

Now you may talk about what was learned. Tell the user, briefly: how many features are settled out of the number needed, whether the voice is ready, and the new settled lines (read the voice's `STYLE.md`). Offer another round, or `/voice-write` if it is ready.
