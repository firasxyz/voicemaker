# Contributing

Issues and pull requests are welcome.

- **Run the tests** before you open a pull request: `uv run pytest`. They block the network; nothing may need it.
- **Keep the engine standard-library only** and working on Python 3.9.
- **Tests first** for any behaviour change. A change to the evidence rule or the pack formats needs a test that shows the new behaviour, an update to `docs/adr/001-voice-pack.md`, and a new `schema` number if old files would read differently.
- **No real people's text** in examples or tests. Make it up, or use public-domain work and say where it comes from.
- **Features, lint checks and formats** are the easiest places to start: see `docs/build-on-this.md`.
