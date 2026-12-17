# Contributing

Issues and pull requests are welcome. Voicemaker is small on purpose: a few Markdown skills over a standard-library Python engine, so most changes are one file and a test.

## Set up

You need Python 3.9 or newer and [uv](https://docs.astral.sh/uv/). Then, from a clone:

```sh
uv run pytest          # the whole suite, about fifteen seconds, no network
python3 bin/abloop demo   # the whole flow on a made-up writer
```

To try your change inside Claude Code, add your clone as a marketplace: `/plugin marketplace add /path/to/your/clone`, then `/plugin install voicemaker@voicemaker`.

## Where things are

| Folder | What is in it |
|---|---|
| `skills/` | The five skills Claude follows, and the format notes for `/voice-write` |
| `src/abloop/`, `bin/abloop` | The engine: rounds, the pair check, the evidence rule, the corpus fetcher, the linter |
| `features/starter.json` | The fourteen style features a survey can ask about |
| `profiles/<id>/` | The nine ready-made voices |
| `examples/persona/` | A made-up writer with four recorded rounds, used by the demo and the tests |
| `tests/` | One file per topic; `conftest.py` blocks the network and holds the shared fixtures |
| `docs/` | How it works, usage, how to build on it, and the format decision (`adr/`) |
| `tools/` | `make_persona.py` rebuilds the persona's recording; `release-check.sh` is run before a release |

## Good places to start

- **A new profile.** Gather the writer's work, measure it with `abloop stats`, and write the same files as the others. See [docs/profiles.md](docs/profiles.md).
- **A new feature, lint check or format.** See [docs/build-on-this.md](docs/build-on-this.md).
- **Anything under "Limits"** in [docs/how-it-works.md](docs/how-it-works.md), and a blind test above all: can you tell your voice from Claude's default?

## Rules

- **Run the tests** before you open a pull request: `uv run pytest`. They block the network; nothing may need it.
- **Keep the engine standard-library only** and working on Python 3.9. Only `src/abloop/corpus.py` may touch the network.
- **Tests first** for any behaviour change. A change to the evidence rule or the pack formats needs a test that shows the new behaviour, an update to `docs/adr/001-voice-pack.md`, and a new `schema` number if old files would read differently.
- **No real people's text** in examples or tests. Make it up, or use public-domain work and say where it comes from. New profiles of living writers ship no text: only measured numbers, patterns in your own words, and source links.
- **A new profile** goes in `profiles/<id>/` with the same files and sections as the others; the tests check them. Add it to the list in `tests/test_profiles.py`, the README table and the two skills that name the profiles.
- **Profiles describe how someone writes, never what they think,** and no draft is ever presented as written by the real person.
- **Changing the persona's pairs or the starter features** changes its recorded voice: run `python3 tools/make_persona.py` and commit the result.

Found a security problem, for example a way to make the fetcher reach a private address? Please report it privately: see [SECURITY.md](SECURITY.md).
