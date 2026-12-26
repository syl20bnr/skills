<p align="center">
  <img src="assets/hero.png" alt="An amber rocky planet, a violet ringed gas giant and a cyan ice planet represent coding, committing and checking work along a shared orbital path" width="960">
</p>

<h1 align="center">long-running-loop</h1>

<p align="center">
  Days-long work with Codex, Claude Code or Antigravity, one fresh round at a time.<br>
  Save progress in files, steer through an inbox and watch the work live.
</p>

---

Runs days-long work with Codex, Claude Code or Antigravity as a **loop of fresh, bounded rounds**. Each round is a
new agent session that reads the plan and the state from files, does one batch of
work, commits, records what it did and ends with a status line. `loop.sh` then starts the
next round.

Why: a single interactive session can't carry a refactor across a codebase or a port that
takes days. Its context grows to hundreds of thousands of tokens, replies get slow and
expensive, and a crash or a usage limit loses the thread. With rounds, every session starts
from about 15k tokens of files, the work survives crashes and limits, and you steer it by
writing to an inbox.

[`SKILL.md`](SKILL.md) covers how to set up a loop for a new topic, the round
protocol, the lessons it is built on and troubleshooting. This page is the quick tour.

## Requirements

bash 3.2+ (macOS's is fine), git, [jq](https://jqlang.github.io/jq/) and your selected CLI;
tmux for the `tmux` view. On macOS the loop sends notifications and keeps the machine awake
while it runs.

On Windows, use `loop.ps1` instead: PowerShell 7+, git and your selected CLI, nothing else
(no bash, jq or tmux). It takes the same commands and reads the same loop directory, keeps
the machine awake while it runs, sends notifications when the BurntToast module is
installed, and `panes` opens the three views in a Windows Terminal tab.

## Providers

Run one of these from the work tree in PowerShell 7. With Bash, substitute
`./loop.sh` for `.\loop.ps1`. Use the script path inside the installed skill.

```powershell
.\loop.ps1 init codex   # GPT through codex exec
.\loop.ps1 init agy     # Google Antigravity
.\loop.ps1 init claude  # Claude Code, also the default for bare init
```

Choose just one. Existing files are preserved. To switch an existing loop,
stop it, edit `PROVIDER` in `.loop/loop.conf`, remove incompatible model names
and flags, then check `config`. Environment variables take precedence.
Use a trusted loop directory. Bash sources its configuration as shell code.

- **Codex** uses `codex exec --sandbox workspace-write`. Interactive approvals
  are unavailable. To have Codex automatically review requests such as git
  commits, set `CODEX_AUTO_REVIEW=1` on a CLI supporting `--approve-for-me`.
  This retains workspace-write sandboxing. The final message in `round-NNN.txt`
  controls the round. The JSONL event stream feeds watch and follow.
- **Antigravity** uses the unmodified `agy --print` CLI for the complete task,
  with the CLI's own sign-in, tools and permissions. Watch and follow show
  loop summaries. The CLI returns JSON when the session ends. Use your own
  account, respect quotas and keep credentials inside Agy. Never expose it as
  a model proxy or share individual entitlements. See
  [Google's terms, section 6](https://antigravity.google/terms/) and
  [headless mode](https://antigravity.google/docs/cli/headless/).
- **Claude Code** retains its named sessions, transcript views and dollar totals.

For Codex and Agy, omit `MODEL` to use the CLI's configured model, or set
it to a supported model ID. Cleanup inherits it unless `CLEANUP_MODEL` is set.
Both report tokens. Use `MAX_ROUNDS` to limit batches. These CLIs have no
equivalent dollar cap, so the runner rejects `MAX_COST`. Claude's turn limits,
subagent model and permission mode only apply to Claude. All three providers
write `state/logs/round-NNN.json` and separate stderr logs. Treat logs as private.

## Quick start

From the root of the git work tree the rounds will work in:

```sh
L=/path/to/skills/loops/long-running-loop/loop.sh   # or an alias

$L init           # creates .loop/ from the templates
# write .loop/PLAN.md (or ask your agent to, from your brief), the first Now items
# in .loop/PROGRESS.md, and adjust .loop/loop.conf; then commit .loop/
$L prompt 1       # read exactly what the first round will see
$L start          # start in the background (survives the terminal)
$L tmux           # watch it
```

On Windows, the same from PowerShell:

```powershell
Set-Alias loop C:\path\to\skills\loops\long-running-loop\loop.ps1   # or in $PROFILE

loop init; loop prompt 1; loop detach
loop panes        # watch, follow and commits in a Windows Terminal tab
```

With the skill installed, asking your agent "set up a long-running loop for …" walks through
the brief, the plan and the settings.

## The loop directory

| File | Holds |
|---|---|
| `MEMORY.md` | The few fundamental concepts no round may ever forget; every round reads it first. Strictly reserved for fundamentals, written by you only. |
| `PLAN.md` | What to do: goal, context, rules, gates, tracks of checklist items with IDs, decisions, the final report. |
| `PROGRESS.md` | What happened and what's next: status, the ordered **Now** list, questions, blockers, one log line per round. |
| `PROMPT.md` | The generic prompt every round starts with; `loop.sh` fills its `{{PLACEHOLDERS}}`. |
| `INBOX.md` | Your new instructions. The next round folds them into PLAN or PROGRESS and empties it. |
| `.read` | Optional, git-ignored flag: while it exists, the running round reads the inbox at its next step, then deletes it. |
| `CLEANUP.md` | Optional. The prompt of a short cleanup session the driver runs after each round (see below). |
| `loop.conf` | Settings: model, effort, git author, scratch directory, limits. The environment overrides them. |
| `state/` | Logs, lock, stop file, scratch. Git-ignored. |

The templates for all of them are in [`templates/`](templates).

## Commands

| Command | What it does |
|---|---|
| `init` | Create the loop directory from the templates (keeps existing files). |
| `run` / `start` | Run the loop in this terminal, or in the background. |
| `stop [--now]` | Stop after the current round, or kill the loop and its round now. |
| `status` | Running or not, the last rounds, cost. |
| `inbox [--now] [TEXT]` | Append a dated instruction to `INBOX.md` (no text: open `$EDITOR`); `--now` also creates `.read` so the running round reads it right away. |
| `follow` / `watch` | Live views: the loop log with the round's last events, or the round's full transcript in colour. |
| `commits` | The work tree's commits grouped by round. |
| `tmux` | `watch`, `follow` and `commits` in three panes. |
| `cleanup` | Run the cleanup session now, for the last round (not while the loop runs). |
| `prompt [N]` / `config` | Print round N's prompt, or the effective settings. |

`-d DIR` picks the loop directory (default `./.loop`). The views only read: closing them
never touches the loop. `loop.sh --help` prints the full usage.

## Cleanup after each round

Rounds leave things behind: servers and test runners they started, temp files, stale build
outputs that fill the disk over days. When the loop directory has a `CLEANUP.md`, the
driver runs a short session after every round that ended with its status line, with
`CLEANUP.md` as its prompt, on the cleanup model (`CLEANUP_MODEL`, Sonnet for Claude, otherwise the round model). The
round itself spends nothing on cleanup, and a round that died keeps its leftovers for a
look.

`CLEANUP.md` lists what never to touch and what to clean; the template is a starting point
with the usual suspects. The session ends with one line, which the loop log shows:

```
[10-07 18:57] Round 45 ended: exit 0, 242 turns, $23.65 (total $23.65), 5 commit(s), ROUND: CONTINUE.
[10-07 18:57] Round 45 cleanup: CLEANUP: freed 26 GB, stopped 0 process(es).
```

Its transcript is in `state/logs/cleanup-NNN.json` and Claude costs count toward the total.
`CLEANUP_ENABLED=0` turns it off; `CLEANUP_TURNS` caps Claude turns.

## How a run ends

Each round ends with `ROUND: CONTINUE`, `CHECKPOINT`, `BLOCKED <reason>` or `DONE`. The
driver starts the next round on `CONTINUE` and stops (with a notification) on the others.
It also stops on `MAX_ROUNDS`, Claude’s `MAX_COST` or repeated failures, and
it waits out usage limits and API hiccups instead of counting them as failures.
