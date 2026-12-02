# Publishing checklist (agent-team)

1. `python3 -m unittest discover -s tests -v` is green.
2. `python3 scripts/leak_scan.py . --terms <private-words-file-outside-the-repo>` prints 0 findings,
   and the same for history: `git log -p --all | python3 scripts/leak_scan.py /dev/stdin`.
3. Replace `<you>` in README install commands with the real GitHub account.
4. Push and create a release tag `v1.0.2` (pinned installs point at tags or commits).

## Author links per channel

The same Instagram link is used everywhere, only `utm_source` changes:

- GitHub (README, /about, plugin.json): `https://www.instagram.com/krijevskhi.ai/?utm_source=github&utm_medium=skill&utm_campaign=agent-team`
- Agensi listing text: `https://www.instagram.com/krijevskhi.ai/?utm_source=agensi&utm_medium=skill&utm_campaign=agent-team`

For an Agensi upload, replace `utm_source=github` with `utm_source=agensi` in `skills/about/SKILL.md` of the uploaded copy.
