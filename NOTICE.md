# Notice

Voicemaker contains no third-party code. It uses only the Python standard library at run time; the tests use pytest.

**Public-domain texts.** The six classic profiles ship excerpts in `profiles/<id>/corpus/`: Shakespeare's plays and sonnets, and English translations old enough to be in the public domain (Marcus Aurelius tr. George Long; Dostoevsky tr. Constance Garnett; Nietzsche tr. Thomas Common, Helen Zimmern and others named in each file; Montaigne tr. Charles Cotton, ed. William Carew Hazlitt; Tolstoy tr. Louise and Aylmer Maude). Each file names its work, translator and source; most come from Project Gutenberg, with its header and licence text removed as its terms allow for public-domain works, and two of the Tolstoy texts come from Wikisource. Check the copyright rules of your own country before reusing any of them.

**Modern profiles.** The Elon Musk, Paul Graham and Warren Buffett profiles ship none of their text. They are style studies built from public writing listed in each `profile.json`, are not endorsed by those writers, and must not be used to present text as written by them. Names are used only to say whose style is studied.

**Everything else.** Every writer, essay, draft and pick under `examples/` and `tests/fixtures/` is made up for this project. The web addresses in the tests use reserved example domains.

The corpus you build with Voicemaker stays on your machine; respect the rights of the writers whose work you add.
