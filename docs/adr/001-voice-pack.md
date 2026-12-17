# ADR 001: Voice pack, answer log and data folder

Date: 2026-12-15 · Status: accepted

## Context
The voice pack is what users keep, edit, copy into other tools, and what later versions must still read. The answer log is the only record of the user's picks; everything else is rebuilt from it. Both formats are hard to change once people have voices built, so they are fixed here before any code.

## Decision

### Data folder
`$ABLOOP_HOME` (default `~/.voicemaker`), then `voices/<voice-name>/`:

```
voice.json          {"schema": 1, "name": "...", "created": "<ISO date>", "topics": ["..."]}
                    (a voice made from a profile also has "profile": "<profile id>")
settings.json       {"schema": 1, "ready_at": 8, "features_per_round": 5, "items_per_feature": 2,
                     "repeats_per_round": 2, "fetch_delay_s": 1.0}
corpus/
  sources.json      {"schema": 1, "sources": [{"id", "url", "kind": "substack|html|file", "title", "author", "date",
                     "partial": bool, "status": "ok", "hash": "<sha256 of the normalised text>", "words": int}]}
                    (only stored texts are listed; skipped and refused sources are reported by `corpus add`, not kept)
  <id>.md           cleaned text, with a short header (title, author, date, source URL)
rounds/<n>/
  items.json        {"schema": 1, "round": n, "seed": int, "closed": bool, "order": [item ids as shown],
                     "items": [{"id", "feature", "a_pole", "b_pole", "a", "b", "repeat_of": null|id}]}
answers.jsonl       one record per line (below)
STYLE.md            the voice guide (below)
rules.json          checkable rules (below)
evidence.json       per-feature evidence (below)
profile_rules.json  only in a voice made from a profile: the profile's rules, same shape as rules.json.
                    The voice's own picked rules override them feature by feature.
```

The feature and poles live only in `items.json`. `abloop round show` prints the text Claude may show the user, which carries neither.

### Answer log record (`answers.jsonl`)
```json
{"schema": 1, "id": "<uuid>", "ts": "<ISO time>", "round": 3, "item": "r3-07",
 "pick": "a|b|either|neither", "note": "optional free text", "corrects": null}
```
- Lines are only ever appended. A changed answer is a new record with `"corrects": "<id of the earlier record>"`; the latest one counts.
- Every record is validated before it is written; an invalid record is refused with the field named.

### `evidence.json`
Picks are counted per pole, never per side: the side a pole sits on changes from item to item.
```json
{"schema": 1, "voice": "...", "rounds": [1,2,3],
 "features": {"<feature-id>": {
   "status": "settled|no-preference|leaning|unsure|open|untested",
   "pole": "<pole id or null>",
   "per_round": [{"round": 1, "toward": "<pole or null>", "mixed": 0, "picks_<pole>": 2, "picks_<other pole>": 0}],
   "check": "<rule id or null>"}}}
```

### `rules.json`
```json
{"schema": 1,
 "rules": [{"id": "no-dashes", "feature": "dashes", "check": "max_count", "params": {"pattern": "—|--", "max": 0},
            "status": "settled", "message": "No dashes"}],
 "not_checkable": ["analogies", "openings"]}
```
Only closed rounds count as evidence. Only settled features become rules that fail a draft. Leaning features appear with `"status": "leaning"` and are reported, never failed. Check kinds in v0.1: `max_count`, `banned_phrases`, `max_sentence_words`, `max_paragraph_sentences`, `requires_first_person`, `forbids_first_person`.

### `STYLE.md`
```markdown
# Voice: <name>
Status: ready (9 of 8 features settled) · Rounds: 1 to 5

<!-- abloop:generated:start -->
## Settled
- Open with a concrete scene, not a claim. (rounds 2, 4: 4 of 4 picks)
## No preference
- Sentence length: either is fine. (rounds 1, 3: mixed)
## Leaning
- ...
## Unsure
- ...
<!-- abloop:generated:end -->

## My notes
(Anything you write outside the generated block is kept as it is.)
```
`abloop learn` rewrites only the text between the two markers. If the markers are missing, it refuses and says so instead of overwriting.

## Consequences
- Users can read and edit everything; the pack pastes into any tool's custom instructions.
- The answer log is the source of truth: deleting the pack loses nothing.
- Any format change after v0.1 needs `schema: 2` plus a reader for version 1 and an in-place upgrade that keeps a copy.
- Hidden feature and side in `items.json` are visible to anyone who opens the file. That is accepted: the user is the only reader, and the point of hiding is to keep Claude's question text neutral, not to stop the user looking.
