# agent-team

A lean, hierarchical agent team for **Claude Code**: one orchestrator, four leads, twelve specialists.
The orchestrator sizes the team to the task (a typo gets nobody, a redesign gets the whole team) and gives every agent the cheapest model that can do its job.

No runtime, no npm packages, no MCP server, no database, no telemetry. Markdown files plus three small Python scripts (standard library only).

[Русская версия ниже](#русский)

## Why

Big multi-agent frameworks advertise 60-100 agents. In practice every agent starts with a fresh context, so each extra agent costs thousands of tokens before it does anything useful, and many of those roles overlap (three kinds of coordinators, four kinds of reviewers...). agent-team keeps the useful ideas, a hierarchy, model routing and shared memory, and drops the rest:

- **17 roles with no duplicates**, each with a clear job and a fixed tool set (reviewers and leads are read-only).
- **Team size follows the task**: T0 = orchestrator alone, T1 = 1-2 specialists, T2 = one lead + 2-5 specialists, T3 = 2-4 leads + the specialists they need.
- **Model per agent**: Haiku for search, test runs and scans, Sonnet for code, tests and review, Opus only for architecture or a step that failed twice.
- **Shared memory you can read**: `.team/memory/*.md` and short handoff files. Agents pass paths, not file dumps.
- **File locks** so parallel agents and parallel Claude Code sessions never overwrite each other's work.
- **Human gate**: spending money, sending, publishing, pushing, deploying always needs a person's "yes" (enforced by a hook, not only by the prompt).
- **Leak scan** before you publish anything.

## How it works

```
                    orchestrator  (your main session, skill /agent-team:team)
                          |
     +-----------------+--+---------------+------------------+
 lead-research     lead-build        lead-quality        lead-release      <- plan + accept, read-only
     |                 |                  |                   |
 code-scout        architect (opus)   test-writer          tech-writer
 doc-researcher    backend-dev        test-runner          leak-checker
                   frontend-dev       security-auditor
                                      perf-analyst
                                      code-reviewer
```

Claude Code subagents cannot start other subagents, so the hierarchy is run by the orchestrator: for T2/T3 tasks it asks the needed leads (in parallel) for a dispatch plan, starts the specialists from those plans with an explicit model, and hands each result back to its lead for ACCEPT / REJECT. For T0/T1 tasks leads are skipped entirely.

| Tier | Typical task | Who works | Leads |
|---|---|---|---|
| T0 | question, typo, one-line edit | orchestrator alone | none |
| T1 | one function / one file, clear spec | 1-2 specialists (or the orchestrator) | none |
| T2 | several files in one area | 2-5 specialists | 1 |
| T3 | cross-cutting, risky, needs design | 5-9 specialists | 2-4 |

`scripts/route.py` gives a first suggestion (tier, team, model per agent) from the task text; it is a transparent heuristic in English, Russian and Ukrainian, and the orchestrator may override it with a one-line reason in `decisions.md`.

## Install

Requirements: Claude Code, Python 3.8+.

**As a plugin (recommended)**
```bash
git clone https://github.com/mgvipt/agent-team
claude --plugin-dir ./agent-team          # try it for one session
# or install permanently:
#   /plugin marketplace add ./agent-team
#   /plugin install agent-team@agent-team-local
```

**Into one project, without plugins**
```bash
sh agent-team/scripts/install.sh /path/to/project
```
It copies agents to `.claude/agents`, skills to `.claude/skills`, scripts to `.claude/agent-team/scripts`, never overwrites existing files and prints the hook snippet to paste into `.claude/settings.json`.

## Use

```
/agent-team:team Add a --due option to the CLI and an overdue filter, with tests
```
or run the whole session as the orchestrator: `claude --agent agent-team:orchestrator`.

Useful commands (the agents use them too):
```bash
python3 scripts/route.py "describe the task"           # tier, team, models
python3 scripts/memory.py show                          # board, decisions, facts
python3 scripts/lock.py list                            # who holds which file
python3 scripts/leak_scan.py . --terms ../my-private-words.txt
```

## Safety

- `hooks/human_gate.py` (PreToolUse) answers "ask" for `git push`, package publishing, `gh pr create`, deploy scripts, `curl` with POST/data, `ssh`/`rsync` to remote hosts, payment CLIs, `rm -rf /`, and MCP tools whose names mean send / publish / pay / delete / create event. In `claude -p` (no human) that means "refused". Add your own patterns via `AGENT_TEAM_GATE_EXTRA=/path/to/rules.txt`.
- Agents are told never to read or print `.env`, keys or tokens.
- `scripts/leak_scan.py` finds keys and tokens (private keys, GitHub, Anthropic, OpenAI, Slack, Google, Telegram bot tokens, JWT, `password = "..."`), e-mails, phone numbers, public IPv4 addresses, absolute home paths and **your own private words** from a terms file kept outside the repo. Matches are printed masked.
- Versions are pinned: the plugin is `1.0.2`, there are no dependencies to drift, nothing is fetched at run time, and no command uses `@latest`.

## Benchmark

Three tasks, each run once per mode in a fresh copy (`bench/run.py`), Claude Code 2.1, 2026-12-02. Cost is Claude Code's own API-price estimate (`total_cost_usd`); tokens include cache reads. Every run passed the tests. Raw data: `bench/results.jsonl`.

| Task | Mode | Cost, $ | Tokens | Time, s |
|---|---|---|---|---|
| small: 3 functions, 12 tests (`bench/fixture`) | one session, Opus | 0.113 | 64.6k | 15 |
| | one session, Sonnet | 0.051 | 63.7k | 10 |
| | "big swarm": all leads + 8 specialists, all Opus | 0.966 | 441k | 117 |
| | **agent-team** (routed) | **0.065** | 74.9k | 9 |
| medium: 2 bugs + 3 features in 3 files, 12 tests (`bench/fixture2`) | one session, Opus | 0.158 | 90.5k | 23 |
| | one session, Sonnet | 0.072 | 89.4k | 16 |
| | "big swarm": all leads + 8 specialists, all Opus | 1.224 | 586k | 182 |
| | **agent-team** (routed) | **0.088** | 104.7k | 16 |
| large: money refactor + 3 bugs + 5 features in 6 modules, 29 tests (`bench/fixture3`) | one session, Opus | 0.301 | 140.7k | 47 |
| | one session, Sonnet | 0.127 | 104.6k | 27 |
| | "big swarm": all leads + 8 specialists, all Opus | 1.483 | 955k | 138 |
| | **agent-team** (routed) | **0.214** | 165.2k | 51 |

What this shows, honestly:
- **Against a big always-on swarm** the sized team is **7-14x cheaper (-86 to -93 %)**, uses **~82 % fewer tokens** and is **2.7-11x faster** with the same result (all tests pass). That is the cost of calling agents you do not need.
- **Against one Opus session** it is **29-42 % cheaper**, but uses 15-17 % *more* tokens and is not faster on the large task: the saving comes from the cheaper model, the playbook itself costs ~11k tokens to load.
- **Against one Sonnet session** there is **no saving**: it is 22-68 % more expensive (on the large task $0.214 vs $0.127, 58 % more tokens, twice as slow).
- On the small and medium tasks the orchestrator said it did the work itself, with no agents. On the large task `route.py` suggests tier T3 with Haiku and Opus agents, yet only Sonnet tokens appear in the report, so no Haiku or Opus agent ran (Claude Code's report does not show whether Sonnet sub-agents were used). The "full team" path with mixed models is still not measured on a real T3 job.
- One run per mode, so expect +/-20 % noise. During the large-task swarm run, the 1.0.1 approval hook wrongly refused two local commands because they contained the word "invoice"; fixed in 1.0.2. Total cost of the large-task runs: $2.13.

So the claim "-50 % tokens" is not something we can promise. What agent-team reliably prevents is the 7-14x waste of over-staffing; for a single, well-described coding task, one Sonnet session is the cheapest option.

## Compared with Ruflo

| | Ruflo (claude-flow) | agent-team |
|---|---|---|
| Agents | 100+ definitions, many overlapping | 17, no duplicates |
| Runtime | npm CLI, MCP server, daemons, hooks on every prompt/edit | none; 3 stdlib Python scripts |
| Install | `npx ...@latest` (unpinned, runs newest code each time) | git clone, pinned version, nothing downloaded at run time |
| Model routing | keyword table (its own source says "not a learned model") + optional learned router | transparent tier heuristic + explicit model per agent + escalation rule |
| Memory | SQLite / vector DB via MCP | Markdown files you can read and diff |
| Parallel safety | swarm coordination via MCP | atomic file locks, also across separate sessions |
| Human approval | permission allow-list includes `npx:*`, `node:*`, `git push` | hook asks before push / publish / deploy / pay / send |
| Size | ~1.2 million lines of code | ~1,100 lines of Python incl. tests |

Ruflo does much more (learning loops, federation, plugins, a web UI). agent-team is for people who want the core benefit, cheaper and faster agent work, with nothing to audit beyond a few files.

## Tests

```bash
python3 -m unittest discover -s tests -v      # 29 offline tests, no network, no Claude calls
python3 bench/run.py --fixture fixture3       # optional benchmark, uses your Claude account
```

## License

MIT, Copyright (c) 2026 krijevskhi.ai. See [LICENSE](LICENSE). Ideas credited in [NOTICE.md](NOTICE.md).

## Author

Made by **Oleh** · Instagram [@krijevskhi.ai](https://www.instagram.com/krijevskhi.ai/?utm_source=github&utm_medium=skill&utm_campaign=agent-team)

I show how I use Claude and AI agents in a real business. If this helped you, tag me in a story.

Type `/agent-team:about` (or `/about` after `install.sh`) for my other free skills, e.g. **skill-scout**, which finds Claude skills and checks them for risky code before installing. An extended version of agent-team, set up for your business and tools, exists; if interested, write "ИИ" in Instagram direct. `install.sh` prints one short author line; hide it with `AGENT_TEAM_NO_AUTHOR_NOTE=1`. Nothing is ever added to your files, commits or Claude's answers.

---

## Русский

Компактная иерархическая команда агентов для **Claude Code**: один оркестратор, четыре руководителя направлений, двенадцать исполнителей. Оркестратор сам решает, сколько агентов нужно под задачу (опечатка — никого, переделка системы — вся команда), и каждому даёт самую дешёвую модель, которая справится.

Без рантайма, npm-пакетов, MCP-сервера, базы данных и телеметрии: Markdown-файлы и три маленьких скрипта на Python (только стандартная библиотека).

**Почему не 60–98 агентов, как в Ruflo.** Каждый агент стартует с чистого контекста и тратит тысячи токенов ещё до полезной работы. В больших наборах роли повторяются (несколько видов координаторов, несколько видов ревьюеров). Здесь 17 ролей без дублей, а размер команды подстраивается под задачу:

- **T0** — вопрос, опечатка, одна строка: оркестратор сам, без агентов;
- **T1** — одна функция или файл: 1–2 исполнителя (или сам оркестратор), без руководителей;
- **T2** — несколько файлов в одной области: один руководитель + 2–5 исполнителей;
- **T3** — сквозная, рискованная задача, нужен дизайн: 2–4 руководителя + нужные исполнители, архитектор на Opus.

**Модель на каждого агента:** Haiku — поиск, запуск тестов, проверки, короткие тексты; Sonnet — код, тесты, ревью, безопасность; Opus — только архитектура или шаг, который дважды не получился на Sonnet.

**Структура:** оркестратор (ваша основная сессия, скилл `/agent-team:team`) → руководители `lead-research`, `lead-build`, `lead-quality`, `lead-release` (планируют и принимают работу, только чтение) → исполнители `code-scout`, `doc-researcher`, `architect`, `backend-dev`, `frontend-dev`, `test-writer`, `test-runner`, `security-auditor`, `perf-analyst`, `code-reviewer`, `tech-writer`, `leak-checker`. В Claude Code подагент не может запускать других подагентов, поэтому руководители возвращают план, а запускает исполнителей оркестратор.

**Общая память** — обычные файлы `.team/memory/board.md` (кто что делает), `decisions.md` (решения и причины), `facts.md` (проверенные факты с `файл:строка`) и короткие отчёты агентов в `.team/handoffs/` (до 15 строк). Агенты передают друг другу пути к файлам, а не их содержимое — на этом и экономятся токены.

**Замки на файлы** (`scripts/lock.py`) — два агента или две параллельные сессии не правят один файл; просроченный замок забирается только с записью причины.

**Правило человека:** деньги, оплаты, отправка сообщений и писем, публикация, `git push`, деплой, удаление данных — только после явного «да» человека. Это не только текст в промпте: хук `hooks/human_gate.py` перед такими командами всегда спрашивает подтверждение.

**Проверка на утечки** (`scripts/leak_scan.py`) перед публикацией: ключи и токены, почта, телефоны, IP-адреса, абсолютные пути и ваши собственные «секретные слова» (название компании, домены, имена) из файла, который лежит вне репозитория.

**Установка**
```bash
git clone https://github.com/mgvipt/agent-team
claude --plugin-dir ./agent-team                 # попробовать в одной сессии
sh agent-team/scripts/install.sh /путь/к/проекту  # или установить в один проект
```
Запуск: `/agent-team:team <задача>` или `claude --agent agent-team:orchestrator`.

**Тест экономии** (раздел Benchmark выше, три задачи: маленькая, средняя и большая — рефакторинг денег, 3 бага и 5 функций в 6 модулях, 29 тестов). Против «большого роя» (все руководители и исполнители на Opus) команда **в 7–14 раз дешевле**: $0.065 против $0.97, $0.088 против $1.22, $0.214 против $1.48; на ~82 % меньше токенов и в 2,7–11 раз быстрее при одинаковом результате. Против обычной сессии на Opus — дешевле на 29–42 %, но токенов на 15–17 % больше (экономия за счёт модели, сам регламент стоит ~11 тыс. токенов). Против обычной сессии на Sonnet экономии **нет**: дороже на 22–68 % (на большой задаче $0.214 против $0.127). На маленькой и средней задаче оркестратор сделал всё сам, без агентов; на большой `route.py` советует уровень T3 с агентами на Haiku и Opus, но в отчёте только токены Sonnet — агенты на Haiku/Opus не запускались. Режим «вся команда» со смешанными моделями на настоящей T3-задаче пока не измерен. По одному прогону на режим, погрешность около ±20 %. Обещать «−50 % токенов» мы не можем; главное, от чего защищает команда, — от 7–14-кратного перерасхода на лишних агентов, а для одной понятной задачи дешевле всего одна сессия на Sonnet.

**Версии зафиксированы:** плагин `1.0.2`, зависимостей нет, ничего не скачивается при запуске, нигде нет `@latest`.

**Лицензия:** MIT, Copyright (c) 2026 krijevskhi.ai. Идеи иерархии, маршрутизации моделей и общей памяти вдохновлены проектом Ruflo (ruvnet, MIT); код написан с нуля, см. [NOTICE.md](NOTICE.md).

**Автор:** Олег · Instagram [@krijevskhi.ai](https://www.instagram.com/krijevskhi.ai/?utm_source=github&utm_medium=skill&utm_campaign=agent-team)

Показываю, как использую Claude и ИИ-агентов в реальном бизнесе. Если помогло — отметьте меня в сторис.

Команда `/agent-team:about` (или `/about` после `install.sh`) — другие мои бесплатные скилы, например **skill-scout**: находит скилы для Claude и проверяет их на опасный код перед установкой. Есть расширенная версия agent-team под ваш бизнес и ваши сервисы — если интересно, напишите «ИИ» в директ. `install.sh` один раз печатает короткую строку об авторе (скрыть: `AGENT_TEAM_NO_AUTHOR_NOTE=1`). В ваши файлы, коммиты и ответы Claude ничего не добавляется.
