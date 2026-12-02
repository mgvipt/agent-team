"""Offline tests for agent-team. Run: python3 -m unittest discover -s tests -v"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "hooks"))

import route  # noqa: E402
import leak_scan  # noqa: E402
import human_gate  # noqa: E402

PY = sys.executable


def run(script, *args, env=None, stdin=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run([PY, os.path.join(ROOT, script), *args], capture_output=True, text=True, env=e, input=stdin)


class RouteTests(unittest.TestCase):
    def test_trivial(self):
        r = route.route("fix a typo in README")
        self.assertEqual(r["tier"], "T0")
        self.assertLessEqual(r["agents_total"], 1)

    def test_small_function_is_t1_without_leads(self):
        r = route.route("Implement slugify() in utils.py so the tests pass")
        self.assertEqual(r["tier"], "T1")
        self.assertEqual(r["leads"], [])
        self.assertLessEqual(r["agents_total"], 3)
        self.assertNotIn("opus", r["models"].values())

    def test_large_risky_task_gets_leads_and_opus_architect(self):
        r = route.route("Redesign the authentication system across the backend API and the React frontend, "
                        "migrate the database, add tests and update the README before release", files=12)
        self.assertEqual(r["tier"], "T3")
        self.assertIn("architect", r["specialists"])
        self.assertEqual(r["models"]["architect"], "opus")
        self.assertIn("security-auditor", r["specialists"])
        self.assertGreaterEqual(len(r["leads"]), 3)

    def test_medium_has_one_lead(self):
        r = route.route("Refactor the parser module and add tests for the new edge cases", files=4)
        self.assertEqual(r["tier"], "T2")
        self.assertEqual(len(r["leads"]), 1)

    def test_cyrillic(self):
        r = route.route("Почему медленно работает сервер? Оптимизируй запросы к базе")
        self.assertIn("perf-analyst", r["specialists"])

    def test_models_are_valid_and_all_agents_exist(self):
        names = {f[:-3] for f in os.listdir(os.path.join(ROOT, "agents"))}
        for name, model in route.DEFAULT_MODEL.items():
            self.assertIn(model, {"haiku", "sonnet", "opus"})
            self.assertIn(name, names)

    def test_cli_json(self):
        out = run("scripts/route.py", "add a button", "--json")
        self.assertEqual(out.returncode, 0)
        self.assertIn("tier", json.loads(out.stdout))


class AgentFileTests(unittest.TestCase):
    def test_frontmatter(self):
        files = sorted(os.listdir(os.path.join(ROOT, "agents")))
        self.assertEqual(len(files), 17)
        leads = [f for f in files if f.startswith("lead-")]
        self.assertEqual(len(leads), 4)
        for f in files:
            text = open(os.path.join(ROOT, "agents", f), encoding="utf-8").read()
            m = re.match(r"---\nname: ([\w-]+)\ndescription: (.+)\ntools: (.+)\nmodel: (\w+)\n---\n", text)
            self.assertTrue(m, f)
            self.assertEqual(m.group(1) + ".md", f)
            self.assertIn(m.group(4), {"haiku", "sonnet", "opus"})
            if f.startswith("lead-") or f in ("code-scout.md", "code-reviewer.md", "security-auditor.md",
                                              "test-runner.md", "leak-checker.md", "architect.md"):
                self.assertNotIn("Edit", m.group(3), f + " must be read-only")

    def test_plugin_manifest_version_pinned(self):
        p = json.load(open(os.path.join(ROOT, ".claude-plugin", "plugin.json")))
        self.assertRegex(p["version"], r"^\d+\.\d+\.\d+$")

    def test_no_latest_or_npx(self):
        # Code and agent/skill prompts must never pull unpinned code (docs may mention it).
        for sub in ("scripts", "hooks", "agents", "skills", ".claude-plugin"):
          for dirpath, dirs, files in os.walk(os.path.join(ROOT, sub)):
            for fn in files:
                text = open(os.path.join(dirpath, fn), encoding="utf-8", errors="replace").read()
                self.assertNotIn("@" + "latest", text, fn)


class LockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = {"AGENT_TEAM_DIR": os.path.join(self.tmp.name, ".team")}

    def tearDown(self):
        self.tmp.cleanup()

    def lock(self, *a):
        return run("scripts/lock.py", *a, env=self.env)

    def test_acquire_busy_release(self):
        self.assertEqual(self.lock("acquire", "src/a.py", "alice").returncode, 0)
        busy = self.lock("acquire", "src/a.py", "bob")
        self.assertEqual(busy.returncode, 3)
        self.assertIn("alice", busy.stdout)
        self.assertEqual(self.lock("release", "src/a.py", "bob").returncode, 4)
        self.assertEqual(self.lock("release", "src/a.py", "alice").returncode, 0)
        self.assertEqual(self.lock("acquire", "./src/a.py", "bob").returncode, 0)

    def test_renew_by_owner(self):
        self.lock("acquire", "x", "alice")
        self.assertIn("renewed", self.lock("acquire", "x", "alice").stdout)

    def test_takeover_only_when_expired(self):
        self.lock("acquire", "f", "alice", "--ttl", "3600")
        self.assertEqual(self.lock("takeover", "f", "bob", "--reason", "x").returncode, 3)
        self.lock("acquire", "g", "alice", "--ttl", "-1")
        self.assertEqual(self.lock("takeover", "g", "bob", "--reason", "alice gone").returncode, 0)
        with open(os.path.join(self.env["AGENT_TEAM_DIR"], "memory", "board.md")) as f:
            board = f.read()
        self.assertIn("takeover", board)

    def test_parallel_acquire_has_one_winner(self):
        procs = [subprocess.Popen([PY, os.path.join(ROOT, "scripts/lock.py"), "acquire", "hot.py", "w%d" % i],
                                  env=dict(os.environ, **self.env), stdout=subprocess.PIPE) for i in range(8)]
        codes = [p.wait() for p in procs]
        for p in procs:
            p.stdout.close()
        self.assertEqual(codes.count(0), 1)
        self.assertEqual(codes.count(3), 7)


class MemoryTests(unittest.TestCase):
    def test_add_show_search_handoff(self):
        with tempfile.TemporaryDirectory() as d:
            env = {"AGENT_TEAM_DIR": os.path.join(d, ".team")}
            self.assertEqual(run("scripts/memory.py", "add", "facts", "scout", "parser lives in src/p.py:10",
                                 env=env).returncode, 0)
            self.assertIn("src/p.py:10", run("scripts/memory.py", "show", "facts", env=env).stdout)
            self.assertIn("facts.md", run("scripts/memory.py", "search", "PARSER", env=env).stdout)
            body = "\n".join("line %d" % i for i in range(40))
            out = run("scripts/memory.py", "handoff", "dev-1", "backend-dev", env=env, stdin=body)
            with open(out.stdout.strip()) as f:
                text = f.read()
            self.assertIn("line 14", text)
            self.assertNotIn("line 15", text)
            self.assertIn("trimmed", text)

    def test_parallel_appends_do_not_interleave(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, AGENT_TEAM_DIR=os.path.join(d, ".team"))
            procs = [subprocess.Popen([PY, os.path.join(ROOT, "scripts/memory.py"), "add", "board", "a%d" % i,
                                       "task number %d" % i], env=env, stdout=subprocess.DEVNULL) for i in range(10)]
            self.assertEqual([p.wait() for p in procs], [0] * 10)
            with open(os.path.join(d, ".team", "memory", "board.md")) as f:
                lines = [l for l in f if l.startswith("- ")]
            self.assertEqual(len(lines), 10)


class GateTests(unittest.TestCase):
    def ask(self, tool, **inp):
        return human_gate.decide({"tool_name": tool, "tool_input": inp})

    def test_dangerous_bash_asks(self):
        for cmd in ["git push origin main", "npm publish", "gh pr create -t x", "./deploy.sh web",
                    "curl -X POST https://api.example.com/v1", "curl -d a=1 https://example.com",
                    "docker push img", "terraform apply", "rsync -a . user" + "@host:/srv",
                    "stripe payouts create --amount 100", "curl https://api.stripe.com/v1/charges -u key:"]:
            self.assertIsNotNone(self.ask("Bash", command=cmd), cmd)

    def test_safe_bash_passes(self):
        for cmd in ["git status", "git commit -m x", "pytest -q", "ls -la", "curl -s https://example.com",
                    "python3 deploy_notes.py",
                    "python3 -c 'from invoicer.models import Invoice; print(Invoice)'",
                    "grep -rn payment_status src/", "python3 -m unittest tests/test_pricing.py"]:
            self.assertIsNone(self.ask("Bash", command=cmd), cmd)

    def test_mcp_tools(self):
        self.assertIsNotNone(self.ask("mcp__mail__send_message"))
        self.assertIsNotNone(self.ask("mcp__calendar__create_event"))
        self.assertIsNone(self.ask("mcp__mail__search_threads"))
        self.assertIsNone(self.ask("mcp__docs__get_page"))

    def test_hook_output_is_ask(self):
        out = run("hooks/human_gate.py", stdin=json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"}}))
        d = json.loads(out.stdout)["hookSpecificOutput"]
        self.assertEqual(d["permissionDecision"], "ask")
        self.assertEqual(run("hooks/human_gate.py", stdin=json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": "ls"}})).stdout, "")


class LeakScanTests(unittest.TestCase):
    def kinds(self, text, terms=()):
        return [k for _, k, _ in leak_scan.scan_text(text, terms)]

    def test_detects(self):
        samples = [
            ("github-token", "x = 'ghp_" + "A1b2" * 9 + "'"),
            ("anthropic-key", "sk-" + "ant-" + "abcDEF123456789012345678"),
            ("private-key", "-----BEGIN RSA " + "PRIV" + "ATE KEY-----"),
            ("telegram-bot-token", "123456789:" + "AAH" + "x" * 32),
            ("email", "write to " + "jane.doe" + "@" + "mail.net"),
            ("ipv4", "server " + ".".join(["93", "184", "216", "34"])),
            ("home-path", "cd /" + "home/jane/project"),
            ("phone", "call +38" + "0 67 123 45 67"),
            ("chat-id", "chat" + "_id = -1001234567"),
            ("assigned-secret", "api" + "_key = '" + "s3cr3tVALUE99'"),
        ]
        for kind, text in samples:
            self.assertIn(kind, self.kinds(text), kind)

    def test_safe_values(self):
        for text in ["contact: someone" + "@" + "example.com", "localhost 127.0.0.1", "version 1.2.3.4000",
                     "token budget is 50%", "api" + "_key = os.environ['API_KEY']",
                     "Co-Authored-By: x <noreply" + "@" + "anthropic.com>", "x = 1  # leak-" + "scan: allow ghp_x"]:
            self.assertEqual(self.kinds(text), [], text)

    def test_private_terms(self):
        self.assertEqual(self.kinds("Deploy to ACME-Internal now", ["acme-internal"]), ["private-term"])

    def test_values_are_masked(self):
        secret = "ghp_" + "Z9" * 20
        out = list(leak_scan.scan_text(secret))
        self.assertNotIn(secret, out[0][2])

    def test_repo_itself_is_clean(self):
        findings = leak_scan.scan_paths([ROOT], all_files=True)
        self.assertEqual(findings, [], findings[:5])


class AuthorTests(unittest.TestCase):
    UTM = "utm_source=github&utm_medium=skill&utm_campaign=agent-team"

    def read(self, *p):
        with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
            return f.read()

    def test_about_only_on_request(self):
        text = self.read("skills", "about", "SKILL.md")
        self.assertIn("disable-model-invocation: true", text.split("---")[1])
        self.assertIn("@krijevskhi.ai", text)

    def test_author_links_have_utm(self):
        for p in (("README.md",), ("skills", "about", "SKILL.md"), (".claude-plugin", "plugin.json")):
            links = re.findall(r"https://www\.instagram\.com/krijevskhi\.ai/[^\s)\"]*", self.read(*p))
            self.assertTrue(links, p)
            for link in links:
                self.assertIn(self.UTM, link, p)

    def test_no_promo_inside_agents_or_team_playbook(self):
        for d in ("agents",):
            for n in os.listdir(os.path.join(ROOT, d)):
                self.assertNotIn("krijevskhi", self.read(d, n), n)
        self.assertNotIn("krijevskhi", self.read("skills", "team", "SKILL.md"))

    def test_install_note_once_and_opt_out(self):
        script = os.path.join(ROOT, "scripts", "install.sh")
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run(["sh", script, d], capture_output=True, text=True, check=True).stdout
            self.assertEqual(out.count("@krijevskhi.ai"), 1)
            self.assertTrue(os.path.exists(os.path.join(d, ".claude", "skills", "about", "SKILL.md")))
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run(["sh", script, d], capture_output=True, text=True, check=True,
                                 env=dict(os.environ, AGENT_TEAM_NO_AUTHOR_NOTE="1")).stdout
            self.assertNotIn("@krijevskhi.ai", out)


if __name__ == "__main__":
    unittest.main()
