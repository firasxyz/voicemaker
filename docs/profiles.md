# Profiles

A profile is a ready-made voice built from a writer's own work. Use one with `/voice-write` ("write a short post like Marcus Aurelius would"), or start your own voice from one with `abloop profile use <id> --as <name>` and let your survey picks override it.

## How a profile is built

1. **Gather the work.** Classics: public-domain texts, mostly from Project Gutenberg, in the named old translation; excerpts ship in `profiles/<id>/corpus/`. Modern writers: their own public writing (essays, letters, posts), fetched for analysis only; nothing ships, and every source is linked in `profile.json`.
2. **Measure it** with `abloop stats`: sentence length (mean, median, 90th percentile, share of very short and very long), paragraph length, word length, commas per sentence, dashes, semicolons and colons per 1,000 words, questions and exclamations per 100 sentences, first and second person, contractions, hedges. For the classics the numbers in `profile.json` are checked against the shipped corpus by the tests.
3. **Read it closely** for what cannot be counted: openings, endings, how an argument moves, imagery, vocabulary, the moves that make the writer unmistakable, and what they never do.
4. **Write the pack**: `STYLE.md` (In one line, Measured, Patterns, Signature moves, Vocabulary, Structure, Never, and an original Example), `rules.json` (the counted habits as lint rules) and a pictogram `icon.svg`.

The tests check every profile: each section is there and deep enough, the Example passes its own rules, each profile's rules reject at least two other profiles' Examples, icons are plain SVG, and modern profiles ship no text and no long quotes.

## Limits

- Translations: a classic profile captures the named English translation, not the original language.
- A profile is a guide Claude follows, not a trained model. It gets the counted habits right by checking; the rest depends on Claude following the patterns.
- Modern profiles are style studies, not endorsed by the writers. Drafts are never presented as written by them.

## Make a profile of your own

Gather the writer's work in a folder, run `abloop stats <folder>`, and write the same files in `profiles/<id>/`. Run the tests; open a pull request if you want to share it (see CONTRIBUTING.md).
