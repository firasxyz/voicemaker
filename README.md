# Voicemaker

Imitate any writing style, or build your own.

Voicemaker is a Claude Code plugin. Ask for a draft "like Shakespeare" or "like Paul Graham" and Claude writes it from a profile built out of that writer's own work: measured, read closely, and turned into rules each draft is checked against. Or build your own voice: point it at writing you like, answer short A/B rounds ("which reads more like you?"), and it writes a plain-text guide from your picks. Start from a profile and your picks override it, feature by feature.

## Quickstart

In Claude Code:

```
/plugin marketplace add firasxyz/voicemaker
/plugin install voicemaker@voicemaker
```

(From a local clone, give the folder path instead of `firasxyz/voicemaker`.)

Then start with `/voice-corpus` and name a writer, a Substack, some links or a folder of your own texts. After that:

| Skill | What it does |
|---|---|
| `/voice-corpus` | Builds the corpus: writing you like, fetched from public pages or read from a folder |
| `/voice-survey` | One round of about twelve A/B items, ten minutes |
| `/voice-status` | How many features are settled, whether the voice is ready |
| `/voice-write` | A blog post, report, email or short post in your voice or a profile's, from a prompt or a brainstorm |
| `/voice-check` | Checks any draft against your voice's rules |

Needs Python 3.9 or newer (`python3`). No other installs, no API keys: the engine makes no model calls.

### Try it without answering anything

`abloop demo` replays a made-up writer's four rounds and checks two drafts against the voice it learned. From a clone:

```console
$ python3 bin/abloop demo
Demo: a made-up baker, Mara Fenn, teaches Claude her voice.
(Everything runs in a throwaway folder; your own voices are not touched.)

Corpus: 4 texts from examples/persona/corpus (The kitchen scale, The ledger on the kitchen table, What the rain does to a market, On walking to work)
Round 1: 12 items on questions to the reader, hedging, first person, dashes, sentence length -> in training (0 features settled, 8 needed)
Round 2: 12 items on first person, questions to the reader, dashes, hedging, sentence length -> in training (4 features settled, 8 needed)
Round 3: 12 items on first person, openings, endings, analogies, contractions -> in training (4 features settled, 8 needed)
Round 4: 12 items on endings, contractions, first person, analogies, openings -> ready (9 features settled, 8 needed)

The voice pack matches the recorded voice (examples/persona/expected).

Settled in STYLE.md:
- Keep sentences short: most under 15 words. (rounds 1, 2: 4 of 4 picks)
- No dashes. Use commas, colons or full stops. (rounds 1, 2: 4 of 4 picks)
- Write as I or we, from your own experience. (rounds 1, 2, 3, 4: 6 of 8 picks)
- Say it plainly: no maybe, perhaps or arguably. (rounds 1, 2: 4 of 4 picks)
- Use contractions: don't, it's, we're. (rounds 3, 4: 4 of 4 picks)
- Open with a concrete moment or scene. (rounds 3, 4: 4 of 4 picks)
- Draw analogies from your own life and work. (rounds 3, 4: 4 of 4 picks)

Check breaks-rules.md: fails (dashes-none, first_person-personal, hedging-direct)
Check clean.md: passes
```

## Profiles

Nine ready-made voices, each built from the writer's own work: measured with `abloop stats`, read closely, and written up as patterns, signature moves, vocabulary, structure, what they never do, and rules every draft is checked against. Ask for one by name in `/voice-write` ("a short post on starting a hard task, like Marcus Aurelius"), or start your own voice from one.

| | Profile | Voice | Built from |
|---|---|---|---|
| <img src="profiles/shakespeare/icon.svg" width="32" alt=""> | [William Shakespeare](profiles/shakespeare/STYLE.md) | Blank verse soliloquy: thou, O, images heaped, a closing couplet | 39,581 words of the works |
| <img src="profiles/marcus-aurelius/icon.svg" width="32" alt=""> | [Marcus Aurelius](profiles/marcus-aurelius/STYLE.md) | Stern private counsel to oneself: thou, nature, opinion, death. | 34,103 words of the works; tr. George Long |
| <img src="profiles/dostoevsky/icon.svg" width="32" alt=""> | [Fyodor Dostoevsky](profiles/dostoevsky/STYLE.md) | Feverish confession that argues with itself and with you | 36,199 words of the works; tr. Constance Garnett |
| <img src="profiles/nietzsche/icon.svg" width="32" alt=""> | [Friedrich Nietzsche](profiles/nietzsche/STYLE.md) | Hammer-blow aphorisms and prophetic thunder, in the old English translations | 38,449 words of the works; tr. Helen Zimmern, Thomas Common |
| <img src="profiles/montaigne/icon.svg" width="32" alt=""> | [Michel de Montaigne](profiles/montaigne/STYLE.md) | Digressive, candid essays that weigh the self against the ancients | 34,874 words of the works; tr. Charles Cotton (ed. William Carew Hazlitt) |
| <img src="profiles/tolstoy/icon.svg" width="32" alt=""> | [Leo Tolstoy](profiles/tolstoy/STYLE.md) | Patient, concrete, morally piercing prose that names how life really goes | 32,724 words of the works; tr. Aylmer Maude, Louise and Aylmer Maude |
| <img src="profiles/elon-musk/icon.svg" width="32" alt=""> | [Elon Musk](profiles/elon-musk/STYLE.md) | A founder's voice: first-principles memos and terse, joking posts | 21,655 words of public writing, 13 sources (none shipped) |
| <img src="profiles/paul-graham/icon.svg" width="32" alt=""> | [Paul Graham](profiles/paul-graham/STYLE.md) | Plain-spoken essayist who thinks aloud and finds the surprising point | 42,440 words of public writing, 14 sources (none shipped) |
| <img src="profiles/warren-buffett/icon.svg" width="32" alt=""> | [Warren Buffett](profiles/warren-buffett/STYLE.md) | The folksy, candid chairman's letter: plain numbers, homespun wit | 109,919 words of public writing, 11 sources (none shipped) |

Each profile's Example is the same assignment, "On beginning a hard task", written nine ways. The classics ship their public-domain excerpts in `profiles/<id>/corpus/` and their numbers are checked against them by the tests. The modern profiles are style studies built from public writing, not endorsed by the writers; drafts are never presented as written by them. How they were built: [docs/profiles.md](docs/profiles.md).

## How it works

```mermaid
flowchart LR
  C[Corpus<br/>writing you like] --> S[Survey<br/>A/B rounds]
  S --> L[Learn<br/>evidence rule]
  L --> P[Voice pack<br/>STYLE.md, rules.json]
  P --> W[Write<br/>blog, report, email, post]
  W --> K[Check<br/>lint against rules]
  K -->|fix| W
  E[(abloop engine<br/>no model calls, plain files)] -.- S
  E -.- L
  E -.- K
```

- **Claude writes; the engine keeps score.** Claude drafts every A/B pair and every piece of writing. The engine (`abloop`, standard-library Python) plans rounds, checks that each pair differs in one way only, hides which draft is which, stores your picks, and turns them into rules.
- **One change per pair.** Each pair differs in a single feature (sentence length, dashes, first person, hedging, openings and nine more). The engine measures both drafts and rejects a pair that changes anything else.
- **A feature settles only on repeated evidence.** It needs picks pointing the same way across at least two rounds. Hidden repeats, with the sides swapped, measure how consistent you are.
- **Ready at eight settled features** (a feature with no preference counts). The made-up writer in the demo got there in four rounds.
- **Everything is plain files** in `~/.voicemaker/voices/<name>/`. `STYLE.md` is the guide; anything you write under "My notes" is kept and overrides the rest. Copy it into any other tool, and back the folder up like any other: keep it in git or a synced folder.

**What it is not.** No model is trained or fine-tuned: Voicemaker writes a guide that Claude follows. That the guide makes Claude sound like you is not proven yet; a blind test is on the roadmap. Your corpus and picks stay in files on your machine and are never sent anywhere except into your own Claude conversation when a skill reads them. Profiles imitate a style, not to copy anyone's text: the modern ones ship none of it, and drafts are never presented as written by the real person.

More in [docs/how-it-works.md](docs/how-it-works.md), [docs/usage.md](docs/usage.md) and [docs/build-on-this.md](docs/build-on-this.md).

## What the tests prove

These are checked by acceptance tests that run with the network blocked, on Python 3.9 and 3.13 (CI on Linux and macOS):

- **Answers** are appended, never rewritten; a bad line is reported by its line number; a correction keeps the original.
- **Pairs** that change more than one feature, drift off topic or differ too much in length are rejected, with the reason.
- **Rounds** reveal nothing in their item numbers; picks are refused on closed rounds and on items without both drafts.
- **The evidence rule** settles, leans or stays unsure exactly as documented, and the recorded persona's voice pack is rebuilt byte for byte.
- **The corpus** honours robots.txt (including its error answers), refuses non-web links and private network addresses, keeps only the free part of paywalled posts, drops duplicates, and never lets one bad link stop the rest.
- **The plugin**: every engine command its skills mention exists and matches the tools they are allowed. (`tools/release-check.sh` also validates the plugin and installs it into a throwaway Claude Code configuration; that step needs the `claude` command and is not part of `uv run pytest`.)
- **The linter** fails settled rules, only hints at leaning ones, flags unfinished parts like `[needs: ...]`, and skips code blocks.
- **The docs**: every `abloop` command in [docs/usage.md](docs/usage.md) is run by the tests.

Run them with `uv run pytest`.

## Limits and roadmap

- Claude writes the pairs, so a round costs Claude Code usage. The engine checks the measurable features; openings, endings, analogies, humour and a few others are checked for length and topic only.
- The linter checks what can be counted. It cannot tell whether an opening is a scene; the write skill reads for those by hand.
- Fetching is for public pages only: no logins, no paywalled text.
- Single user, local files. No sync, no accounts.

Next: a blind test (can you tell your voice from Claude's default?), more formats, and features you can add yourself (see [docs/build-on-this.md](docs/build-on-this.md)).

## Contributing

Issues and pull requests are welcome: new profiles, features, lint checks and formats are the easiest places to start. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

MIT. See [LICENSE](LICENSE). Every writer, essay and pick in `examples/` is made up.
