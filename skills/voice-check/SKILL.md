---
name: voice-check
description: Check a draft against the user's voice rules and list what breaks them, line by line. Use when the user asks to check, lint or review a text against their voice or style guide.
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop *), Read, Write, Edit
---

# Check a draft

1. If the text is in the conversation, save it first to `drafts/check-<short-title>.md` in the current folder. Then run:

```
python3 ${CLAUDE_PLUGIN_ROOT}/bin/abloop lint --voice <name> <file>
```

2. Report each finding with its line and the rule it breaks. Findings marked `leaning` are hints, not errors.
3. List the features the linter cannot check (`not_checkable`) and say you read for those by hand; give your own read on them.
4. Offer to fix the draft. If the user agrees, edit the file and run the check again until it is clean.
