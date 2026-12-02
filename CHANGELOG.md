# Changelog

## 1.0.1 - 2026-12-02
- `/about` command (author, other free skills, links); shown only when called.
- `install.sh` prints one author line at the end; `AGENT_TEAM_NO_AUTHOR_NOTE=1` hides it.
- 4 new tests (29 total).
- Author links carry UTM tags (`utm_source=github&utm_medium=skill&utm_campaign=agent-team`).

## 1.0.0 - 2026-12-02
- First release: orchestrator skill and agent, 4 leads, 12 specialists.
- `route.py` tier/team/model suggestion (EN/RU/UK keywords).
- Shared Markdown memory (`memory.py`), file locks (`lock.py`), human approval hook (`human_gate.py`), leak scan (`leak_scan.py`).
- Offline test suite (25 tests) and a benchmark with two fixture tasks.
