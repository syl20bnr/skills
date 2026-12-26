"""Offline integration tests. Run python tests/loop.py with pwsh, Bash, jq and Git on PATH."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / "loops" / "long-running-loop"


def fake_agent(provider, *args):
    def option(name):
        return args[args.index(name) + 1]

    if provider == "codex":
        assert args[0] == "exec" and "--json" in args and "-" in args
        assert option("--sandbox") == "workspace-write"
        assert option("-c") == "model_reasoning_effort=high"
        prompt = sys.stdin.read()
    elif provider == "agy":
        assert option("--output-format") == "json" and "--permission-mode" not in args
        prompt = option("--print")
    else:
        assert "-p" in args and option("--permission-mode") == "auto"
        prompt = sys.stdin.read() if args[1].startswith("--") else args[1]
    cleanup = prompt.startswith("cleanup ")
    assert option("--model") == ("clean" if cleanup else "main")
    assert prompt.strip().split()[0] in ("work", "cleanup")
    n = int(prompt.strip().split()[1])
    result = "CLEANUP: ok" if cleanup else ("ROUND: CONTINUE" if n == 1 else "ROUND: DONE")
    failed = os.environ.get("FAIL_ROUND") == "1"
    usage = {"input_tokens": 42, "output_tokens": 7}
    if provider == "codex":
        print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "ROUND: BLOCKED"}}))
        Path(option("-o")).write_text(result, encoding="utf-8")
        print(json.dumps({"type": "turn.failed" if failed else "turn.completed",
                          "error": {"message": "failed"}, "usage": usage}))
    elif provider == "agy":
        print(json.dumps({"response": result, "status": "ERROR" if failed else "SUCCESS", "usage": usage}))
    else:
        print(json.dumps({"result": result, "total_cost_usd": 0.25, "num_turns": 2, "is_error": failed}))


class Loop(unittest.TestCase):
    def test_rounds_cleanup_and_failure_recovery(self):
        for shell in ("ps1", "sh"):
            for provider in ("claude", "codex", "agy"):
                with self.subTest(shell=shell, provider=provider), tempfile.TemporaryDirectory(prefix="loop test ") as tmp:
                    self.exercise(Path(tmp), shell, provider)

    def exercise(self, cwd, shell, provider):
        ps = shell == "ps1"
        runner = ["pwsh", "-NoProfile", "-File"] if ps else [os.getenv("BASH_BIN", "bash")]
        runner.append((ROOT / ("loop." + shell)).as_posix())
        env = os.environ.copy()
        for name in ("PROVIDER", "MODEL", "CLEANUP_MODEL", "LOOP_DIR", "WORKDIR", "STATE_DIR",
                     "SCRATCH", "MAX_COST", "FAIL_ROUND", "EXPORT_ENV", "EXTRA_ARGS"):
            env.pop(name, None)
        env.update(MAX_ROUNDS="3", MAX_FAILURES="1", KEEP_AWAKE="0", NOTIFY="0",
                   ROUND_IDLE_LIMIT="0", CODEX_AUTO_REVIEW="0", EFFORT="high", CLEANUP_ENABLED="1")
        script = Path(__file__).resolve().as_posix()
        for name in ("claude", "codex", "agy"):
            stub = cwd / (name + (".ps1" if ps else ".sh"))
            interpreter = Path(sys.executable).as_posix()
            stub.write_text((f'$input | & "{interpreter}" "{script}" fake {name} @args\nexit $LASTEXITCODE\n' if ps
                             else f'#!/usr/bin/env bash\nexec "{interpreter}" "{script}" fake {name} "$@"\n'),
                            encoding="utf-8", newline="\n")
            stub.chmod(0o755)
            env[name.upper() + "_BIN"] = "./" + stub.name
        subprocess.run(["git", "init", "-q"], cwd=cwd, check=True)
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "commit", "-qm", "init", "--allow-empty"], cwd=cwd, check=True)

        def run(*args, code=0):
            proc = subprocess.run([*runner, *args], cwd=cwd, env=env, capture_output=True,
                                  text=True, encoding="utf-8", timeout=45)
            self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
            return proc.stdout

        run("init", *([] if provider == "claude" else [provider]))
        loop = cwd / ".loop"
        (loop / "PROMPT.md").write_text("work {{ROUND}}")
        (loop / "CLEANUP.md").write_text("cleanup {{ROUND}}")
        with (loop / "loop.conf").open("a") as conf:
            conf.write("\nMODEL=main\nCLEANUP_MODEL=clean\n")
        output = run("run")
        self.assertIn("Done: the plan is complete", output)
        self.assertEqual(output.count("CLEANUP: ok"), 2, output)
        self.assertIn("total $0.75" if provider == "claude" else "42 input / 7 output tokens", output)
        env["FAIL_ROUND"] = "1"
        self.assertIn("Round 3 ended", run("run", code=4))
        self.assertFalse((loop / "state/logs/cleanup-003.json").exists())
        self.assertFalse((loop / "state/loop.lock").exists())
        if provider != "claude":
            env["MAX_COST"] = "5"
            run("run", code=1)


if __name__ == "__main__":
    if sys.argv[1:2] == ["fake"]:
        fake_agent(*sys.argv[2:])
    else:
        unittest.main()
