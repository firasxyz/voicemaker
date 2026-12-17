# Voicemaker — Design
Date: 2026-12-15 · Tier: Personal · Shape: Claude Code plugin (Markdown skills) over a small command-line engine and plain files


## Context
A Claude Code plugin that learns how a person wants to write, and ships nine ready-made profiles of well-known writers to write in or start from. The user builds a corpus of writing they like, answers short A/B questions where two drafts differ in one named way, and gets a voice pack: a plain `STYLE.md` with the evidence for every line, plus rules a linter can check. Claude then writes blog posts, reports and emails from the pack. Single sentence of value: **your own picks become a written voice that Claude follows, and you can see why each rule is there.**

Users: people who already use Claude Code, one per machine. Nothing is hosted.

## Containers
There is no server. Three pieces run on the user's machine:

```
Claude Code session
  └─ plugin skills (Markdown)  ── run ──►  bin/abloop <cmd>  (Python, stdlib)
        Claude: finds essays,                 engine: fetch, clean, check pairs,
        writes drafts and pairs,              log picks, tally, write the pack, lint
        asks the user, writes                        │
                                                     ▼
                                        ~/.voicemaker/voices/<name>/   (plain files)
```

- **Skills** hold the judgement work: searching for a writer's essays, choosing a topic, writing two drafts, asking, writing the final piece. They talk to the engine only through `bin/abloop` subcommands, with JSON on stdout.
- **Engine** holds everything that must be exact and repeatable. It never calls a model and never reads the conversation.
- **Data folder** holds the user's corpus, answers and voice pack.

Why this split: Claude Code's model is already in the loop and paid for by the user, so generating text in the engine would add keys, cost and a provider layer for nothing. Keeping the engine deterministic makes every acceptance test offline and exact.

## Factor decisions
| Factor | Decision | Why |
|---|---|---|
| Codebase | One repo: plugin manifest, skills, engine, tests, docs. The repo is also its own marketplace | They ship together; one install command |
| Dependencies | Runtime: Python 3.9+ standard library only. Dev: `uv` with a lockfile, `pytest` | Nothing to install for most users; macOS developer tools ship 3.9 |
| Config | `settings.json` in the voice folder (`ready_at`, features and items per round, fetch delay); `ABLOOP_HOME` overrides the data folder | No secrets exist; settings travel with the voice |
| Backing services | Only the public web, for corpus fetches, behind one injectable opener | Tests swap in a fake opener; no network in tests |
| Build/release | Git tags; users install from the marketplace at a tag. `plugin.json` carries the version | The plugin system installs from git; no package registry needed |
| Logs | Engine prints to stdout (JSON for skills) and stderr (messages). No log files | Claude reads the output; nothing to clean up |
| Reproducibility | Seeds for side placement and repeats; the persona replays end to end (`abloop demo`) | A clean clone proves the whole flow with one command |
| Data/storage | Plain files: Markdown, JSON, JSON Lines. Formats versioned (ADR 001) | The user can read, edit, back up and move them |
| Cost | No model calls in the engine. A survey round costs the user's normal Claude Code usage | Nothing to meter |
| Testing | Tests first; sockets blocked in tests; CI on ubuntu and macos with Python 3.9 and 3.13; plugin validation and a throwaway install in `tools/release-check.sh` | The parts Claude does are covered by the engine's checks plus a live run in Claude Code before each release |
| Inert for this shape | Processes, port binding, concurrency, disposability, dev/prod parity, telemetry, auth | Nothing long-running, nothing networked inbound, one user |

Isolation note: no container. A container would make a plugin harder to install, and the engine has no dependencies to isolate. Portability comes from standard-library Python and CI on two operating systems.

## Data
- **Must be kept safe (the user's):** `answers.jsonl` (every pick; append-only), `STYLE.md` including any sections the user wrote, `rules.json`, `evidence.json`. Backup story: it is a folder of text files; the README suggests keeping it in git or a synced folder. Nothing deletes it; uninstalling the plugin leaves it.
- **Can be regenerated:** the corpus (re-fetch from `corpus/sources.json`), the pack (re-run `abloop learn` from the answer log), status.
- **In the repo:** the made-up persona, made-up fetch fixtures, and the profiles. The six classic profiles ship public-domain excerpts; the three modern ones ship no text (see `NOTICE.md`).
- **Migrations:** every file carries `"schema": 1`. A later version that changes a format ships a reader for version 1 and upgrades in place, keeping a copy.

## One-way doors
| Decision | Record |
|---|---|
| Voice pack and answer log formats, and the data folder layout | `docs/adr/001-voice-pack.md` |
| Plugin name (`voicemaker`) and the `abloop` command name | Decided before the first code; skills, docs and installed copies all depend on them. Recorded here, no ADR |
| Engine makes no model calls | Two-way: an optional provider could be added later without changing any format. Recorded here, no ADR |
