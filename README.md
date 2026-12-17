# Voicemaker

## Summary

Imitate any writing style, or build your own.

Voicemaker is a Claude Code plugin. Ask for a draft "like Shakespeare" or "like Paul Graham" and Claude writes it from a profile built out of that writer's own work. Or teach Claude your own voice: point it at writing you like, pick between pairs of short drafts, and it turns your picks into a plain-text style guide that every draft is checked against.

## Quickstart

In Claude Code:

```
/plugin marketplace add firasxyz/voicemaker
/plugin install voicemaker@voicemaker
```

Then ask for something:

```
/voice-write a short post on starting a hard task, like Marcus Aurelius
```

Needs Python 3.9 or newer (`python3`). No other installs and no API keys.

## Profiles

Nine ready-made voices, each built from the writer's own work: measured, read closely, and written up as patterns, signature moves, vocabulary, structure, what they never do, and rules every draft is checked against. Use one by name in `/voice-write`, or start your own voice from one.

| | Profile | Voice |
|---|---|---|
| <img src="profiles/shakespeare/icon.svg" width="56" alt=""> | [William Shakespeare](profiles/shakespeare/STYLE.md) | Blank verse soliloquy: thou, O, images heaped, a closing couplet |
| <img src="profiles/marcus-aurelius/icon.svg" width="56" alt=""> | [Marcus Aurelius](profiles/marcus-aurelius/STYLE.md) | Stern private counsel to oneself: thou, nature, opinion, death |
| <img src="profiles/dostoevsky/icon.svg" width="56" alt=""> | [Fyodor Dostoevsky](profiles/dostoevsky/STYLE.md) | Feverish confession that argues with itself and with you |
| <img src="profiles/nietzsche/icon.svg" width="56" alt=""> | [Friedrich Nietzsche](profiles/nietzsche/STYLE.md) | Hammer-blow aphorisms and prophetic thunder |
| <img src="profiles/montaigne/icon.svg" width="56" alt=""> | [Michel de Montaigne](profiles/montaigne/STYLE.md) | Digressive, candid essays that weigh the self against the ancients |
| <img src="profiles/tolstoy/icon.svg" width="56" alt=""> | [Leo Tolstoy](profiles/tolstoy/STYLE.md) | Patient, concrete, morally piercing prose that names how life really goes |
| <img src="profiles/elon-musk/icon.svg" width="56" alt=""> | [Elon Musk](profiles/elon-musk/STYLE.md) | A founder's voice: first-principles memos and terse, joking posts |
| <img src="profiles/paul-graham/icon.svg" width="56" alt=""> | [Paul Graham](profiles/paul-graham/STYLE.md) | Plain-spoken essayist who thinks aloud and finds the surprising point |
| <img src="profiles/warren-buffett/icon.svg" width="56" alt=""> | [Warren Buffett](profiles/warren-buffett/STYLE.md) | The folksy, candid chairman's letter: plain numbers, homespun wit |

The classics ship public-domain excerpts in English translation. The modern profiles ship none of the writers' text: they are style studies, not endorsed by the writers, and drafts are never presented as written by them. How they were built: [docs/profiles.md](docs/profiles.md).

## Building your own voice

1. **Collect writing you like.** Run `/voice-corpus` and name a writer, a Substack, some links or a folder of your own texts. Or start from a profile: "start my voice from the Paul Graham profile".
2. **Answer A/B rounds.** Run `/voice-survey`. Each round is about twelve pairs of short drafts that differ in one way, such as sentence length, dashes or hedging. Pick A, B, either or neither. About ten minutes a round.
3. **Check progress.** Run `/voice-status`. The voice is ready once eight features are settled, which took the demo's made-up writer four rounds.
4. **Write.** Run `/voice-write` with a prompt, or after a brainstorm: a blog post, report, email or short post in your voice.
5. **Check any draft.** Run `/voice-check` on text you wrote yourself or pasted in.

Your voice lives in `~/.voicemaker/voices/<name>/` as plain files. `STYLE.md` is the guide; anything you write under "My notes" is kept and overrides the rest.

## How it works

```mermaid
flowchart LR
  C[Corpus] --> S[A/B rounds]
  S --> L[Learn]
  L --> P[STYLE.md + rules]
  P --> W[Write]
  W --> K[Check]
  K -->|fix| W
```

- **Claude writes, the engine keeps score.** Claude drafts every pair and every piece of writing. A small engine (`abloop`, standard-library Python, no model calls) checks that each pair differs in one way only, stores your picks and turns them into rules.
- **Rules come from repeated picks.** A feature settles only when your picks point the same way across at least two rounds. Hidden repeats, with the sides swapped, measure how consistent you are.
- **Every draft is checked.** The rules that can be counted, such as sentence length, dashes and hedging, are checked line by line before you see the draft.

No model is trained or fine-tuned: Voicemaker writes a guide that Claude follows, and that the guide makes Claude sound like you is not proven yet. Your corpus and picks stay on your machine and are never sent anywhere except into your own Claude conversation. Profiles imitate a style, not to copy anyone's text.

More in [docs/how-it-works.md](docs/how-it-works.md). MIT licence; contributions welcome, see [CONTRIBUTING.md](CONTRIBUTING.md).
