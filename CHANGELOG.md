# Changelog

## 0.1.0 (2026-12-17)

First public version.

- Claude Code plugin with five skills: `voice-corpus`, `voice-survey`, `voice-status`, `voice-write` (blog post, report, email, short post), `voice-check`.
- `abloop` engine, standard-library Python 3.9+: voices, rounds with hidden repeats, the one-change pair check, the evidence rule, the voice pack (`STYLE.md`, `rules.json`, `evidence.json`), the corpus fetcher, the linter, and `abloop demo`.
- Nine ready-made profiles built from the writers' own work: Shakespeare, Marcus Aurelius, Dostoevsky, Nietzsche, Montaigne, Tolstoy (public-domain excerpts shipped), Elon Musk, Paul Graham, Warren Buffett (no text shipped). `abloop profile list`, `abloop profile use`, `abloop stats`.
- Fourteen starter features.
- Plain one-line errors (exit 2) for missing files and malformed JSON input, instead of a traceback.
- A made-up persona with four recorded rounds, used by the demo and the tests.
