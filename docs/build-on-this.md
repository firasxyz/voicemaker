# Build on this

## Add a feature

Features live in `features/starter.json`. Each has an `id`, a `name`, an optional `measure`, a `high_pole` and two `poles`:

```json
{
  "id": "exclamations",
  "name": "Exclamations",
  "measure": null,
  "high_pole": "used",
  "poles": [
    {"id": "none", "label": "No exclamations", "guide": "No exclamation marks.",
     "rule": {"check": "max_count", "params": {"pattern": "!", "max": 0}, "message": "Exclamation mark"}},
    {"id": "used", "label": "Exclamations", "guide": "Use an exclamation mark where the feeling calls for one."}
  ]
}
```

- `guide` is what Claude is told to write, and the line that goes into `STYLE.md` once the pole settles.
- `rule` is optional; without one the feature is listed as not checkable.
- `measure` names a function in `src/abloop/pairs.py` (`MEASURES`). With one, pairs are rejected unless the measure moves; add the thresholds to `moved()` and `stable()`. Without one, pairs are checked for length, topic and the other measures staying put.

## Add a lint check

Lint checks are the `check` names in rules, handled in `src/abloop/lint.py` (`check()`): `max_count`, `banned_phrases`, `max_sentence_words`, `max_paragraph_sentences`, `requires_first_person`, `forbids_first_person`. Add a branch there, give it a test in `tests/`, and use the name in a pole's `rule`.

## Add a format

Formats are notes in `skills/voice-write/formats/<name>.md`: length, structure and the few rules the format adds. Add the file and name it in `skills/voice-write/SKILL.md`.

## Use the pack in other tools

`STYLE.md` is plain Markdown: paste it into any assistant's instructions, a project's style guide, or a CLAUDE.md. `rules.json` is an object `{schema, rules, not_checkable}`; each rule is `{id, feature, check, params, status, message}`, which any linter can read; `abloop lint` is one implementation. The formats are fixed in [ADR 001](adr/001-voice-pack.md); a change to them gets a new `schema` number.
