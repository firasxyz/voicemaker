# Security

Voicemaker runs on your own machine, makes no model calls and needs no keys. The one part that reaches out is the corpus fetcher (`src/abloop/corpus.py`): it fetches only `http` and `https` pages from public addresses, obeys robots.txt, ignores proxies from the environment and dials the address it checked.

If you find a way around any of that, or any other security problem, please do not open a public issue. Use GitHub's private reporting instead: on this repository, open the **Security** tab and choose **Report a vulnerability**. Say what you did, what happened and what you expected.

Only the latest release is supported.
