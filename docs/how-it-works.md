# How Voicemaker works

## The parts

| Part | What it is |
|---|---|
| Five skills (`skills/`) | Instructions Claude follows: `voice-corpus`, `voice-survey`, `voice-status`, `voice-write`, `voice-check` |
| The engine (`bin/abloop`, `src/abloop/`) | Standard-library Python 3.9+. Plans rounds, checks pairs, stores picks, applies the evidence rule, writes the voice pack, lints drafts. No model calls. |
| Features (`features/starter.json`) | Fourteen ways writing can differ, each with two poles, a guide line per pole and, where it can be counted, a lint rule |
| Your data (`~/.voicemaker/`, or `$ABLOOP_HOME`) | One folder per voice. Plain JSON, JSONL and Markdown. |

The skills only call the engine; the engine never calls a model. Everything Claude learns is in files you can read.

## The corpus

`abloop corpus add` takes Substack or blog home pages (it reads the public archive), single posts or pages, a file of links, and folders of `.md`, `.txt` or `.html`. For each web page it:

- fetches only `http` and `https`, only from public addresses (no loopback, private or link-local), with no proxy from the environment, and dials the address it checked;
- reads robots.txt first: a 200 is obeyed, a 401 or 403 or 5xx or no answer means stay out, any other 4xx means no rules, redirects are followed up to five times;
- follows page redirects by hand, re-checking each hop;
- keeps only the free part of a paywalled post, marked `partial`;
- strips navigation, headers and footers, prefers the `<article>`, and drops texts under 100 words;
- drops duplicates by link and by text.

One bad source is reported (`refused` or `skipped`, with the reason) and never stops the others. Texts are stored in `corpus/<id>.md` with their title, author, date and link. The corpus gives Claude topics and texture for the pairs; it is not copied into drafts, and your picks decide the voice.

## How a pair is checked

Each survey item is two drafts that should differ in one feature only. `abloop round add` measures both drafts and rejects the pair when:

- **length**: the drafts differ by more than 20% in words;
- **topic**: they share too few content words (Jaccard under 0.25);
- **the feature**: the measured feature does not move in the stated direction (for example, the longer-sentence draft must average at least 1.4 times the words per sentence of the other; the "no dashes" draft has none and the other has at least one);
- **anything else**: another measured feature moved too (sentence length by more than 25%; first person, hedging or contractions by more than one; dashes, questions or list lines at all).

Seven features are measured: sentence length, dashes, first person, questions, hedging, contractions and lists. The other seven (openings, endings, analogies, plain words, references, humour, paragraph length) are checked for length, topic and the measured features staying put.

## The evidence rule

A round tests five features with two items each, plus two hidden repeats with the sides swapped. Item numbers follow the order shown, so they reveal nothing.

For each feature and round, the round **leans** to a pole when every non-repeat item for that feature was picked toward it (at least two items). Otherwise the round is **mixed**. Then, across closed rounds:

| Status | When |
|---|---|
| settled | leans to one pole outnumber leans to the other by 2 or more |
| no preference | no leans at all and at least 2 mixed rounds |
| leaning | leans point one way, margin under 2 |
| unsure | leans both ways, margin under 2 |
| open | tested once, mixed |
| untested | never asked |

A voice is **ready** at 8 settled features (`ready_at` in `settings.json`). The next round tests unsure features first, then leaning, then open, then untested. Repeat consistency (how often the swapped repeat got the same pole) is reported, not used to settle.

## The voice pack

Each voice folder holds:

- `answers.jsonl`: every pick, append-only. A changed pick is a new line that names the one it corrects.
- `rounds/<n>/items.json`: each round's items, drafts, order and whether it is closed.
- `evidence.json`: per feature, its status and per-round picks.
- `rules.json`: lint rules for settled and leaning poles that can be counted, plus the features that cannot.
- `STYLE.md`: the guide. A generated block (Settled, Leaning, No preference) between two markers, and your own sections, such as "My notes", which are never touched.

The formats are fixed in [ADR 001](adr/001-voice-pack.md).

## What Claude does and what the engine does

| Claude | The engine |
|---|---|
| Finds a writer's pages, asks you which to keep | Fetches, cleans, dedupes and stores them |
| Writes each A/B pair | Chooses the features and sides, checks the pair, hides which is which |
| Asks you each item | Records the pick, keeps corrections |
| Tells you what was learned | Applies the evidence rule, writes the voice pack |
| Writes the draft in your voice | Lints it against your rules |
| Reads for openings, endings and analogies | Lists those as not checkable |

## Limits

- The unmeasured features rely on Claude writing the pair honestly; the engine cannot tell a scene opening from a point-first one.
- A feature settles on your picks, which can be close calls. More rounds help; nothing else does.
- A site can serve different text to this tool than to a browser.
- One user, one machine. Two Claude sessions writing to the same voice at once are kept apart by a lock file, not merged.
