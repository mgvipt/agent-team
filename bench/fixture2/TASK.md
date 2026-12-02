# Task

1. Bug: after removing a task, the next added task can get an id that already exists. Ids must be unique forever.
2. Bug: `done` and `rm` with an unknown id silently do nothing. They must print `no task <id>` and return exit code 1.
3. Feature: optional due date. `todo add "title" --due 2026-01-31` (ISO date). Old files without `due` must still load.
4. Feature: `todo list --overdue --today 2026-02-01` shows only not-done tasks with a due date before "today"
   (`--today` defaults to the real date). `list` prints the due date as ` (due 2026-01-31)` after the title.
5. Feature: `todo list --tag X` filters by tag.

All tests in tests/ must pass: `python3 -m unittest discover -s tests`. Do not change the tests.
