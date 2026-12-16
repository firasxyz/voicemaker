# Usage

## The skills

In Claude Code, after `/plugin install voicemaker@voicemaker`:

**`/voice-corpus`**: "Start a voice called `my-voice`; I write about cooking and running a small shop. Add the essays of a writer I like: their Substack is `https://example.substack.com`." Claude creates the voice, adds the archive, and tells you what was added, kept partial, skipped or refused.

**`/voice-survey`**: Claude plans a round, writes twelve pairs silently, then asks you each one: A, B, Either is fine, or Neither. When you finish, it tells you what settled.

**`/voice-status`**: "How is my voice doing?" Settled count, ready or not, repeat consistency, corpus size, what to do next.

**`/voice-write`**: "Turn what we just discussed into a short post", or "Write an email to my supplier about the late delivery". Claude follows your settled rules and your notes, writes to a file, lints it until clean, and leaves `[needs: ...]` where a fact is missing.

**`/voice-check`**: "Check `drafts/launch.md` against my voice." Findings by line; settled rules first, leaning ones as hints.

## The engine

The skills call `bin/abloop`; you can too. It prints JSON (except `status` without `--json`, and `demo`). Data lives in `~/.voicemaker`, or wherever `ABLOOP_HOME` points. The examples below run on the made-up persona, Mara, whose recorded voice is in `examples/persona/voice/`. Every command in the `sh` blocks is run by the tests. To follow along without touching your own voices, from a clone:

```text
export ABLOOP_HOME="$(mktemp -d)"
mkdir -p "$ABLOOP_HOME/voices"
cp -R examples/persona/voice "$ABLOOP_HOME/voices/mara"
```

### Voices and status

```sh
bin/abloop --version
bin/abloop voice list
bin/abloop status --voice mara
bin/abloop status --voice mara --json
bin/abloop learn --voice mara
```

`learn` rebuilds `evidence.json`, `rules.json` and the generated block of `STYLE.md` from the answers; closing a round does this for you. The copied persona has answers but no pack yet, so run `learn` before `lint`: `lint` refuses a voice with closed rounds and no `rules.json`, and on a brand-new voice it checks only for unfinished parts and says so in `warning`.

### Linting

```sh
bin/abloop lint --voice mara examples/persona/drafts/clean.md
bin/abloop lint --voice mara examples/persona/drafts/breaks-rules.md   # exit 1
```

Exit 0 when the draft breaks no settled rule and has no unfinished parts, 1 otherwise.

### The corpus

```sh
bin/abloop corpus add --voice mara examples/persona/corpus
bin/abloop corpus list --voice mara
```

`corpus add` also takes links (`https://name.substack.com`, single posts, any public page) and `--list links.txt`, and `--limit N` for archives (default 20). Remove a text with `bin/abloop corpus remove --voice mara <id>`, using an id from `corpus list`. Set `ABLOOP_OFFLINE=1` to forbid fetching.

### A round, by hand

```sh
bin/abloop voice new my-voice --topics "baking; running a small shop"
bin/abloop round new --voice my-voice --seed 7
bin/abloop round slots --voice my-voice
bin/abloop round show --voice my-voice   # exit 2
bin/abloop round drop --voice my-voice --item r1-01
```

`round show` refuses (exit 2) until every item has drafts. The rest of a round, normally done by `/voice-survey`:

```text
bin/abloop round add --voice my-voice --item r1-02 --a-file a.txt --b-file b.txt
echo '{"a": "...", "b": "..."}' | bin/abloop round add --voice my-voice --item r1-02 --a-file -
bin/abloop round record --voice my-voice --item r1-02 --pick a --note "shorter is me"
bin/abloop round close --voice my-voice
```

`round add` exits 1 with `{"ok": false, "problems": [...]}` when the pair is rejected. `--pick` is `a`, `b`, `either` or `neither`; recording again corrects the earlier pick.

### Profiles and stats

```sh
bin/abloop profile list
bin/abloop profile use shakespeare --as bard
bin/abloop status --voice bard
bin/abloop stats examples/persona/corpus
```

`profile use` makes a voice that is ready at once; survey rounds on it override the profile feature by feature. `stats` measures any files or folders: sentence length and spread, punctuation, person, contractions, hedges.

### The demo

```sh
bin/abloop demo
```

Exit codes: 0 done, 1 a check failed (pair rejected, draft failed lint, demo mismatch), 2 a usage or data error with the reason on stderr.
