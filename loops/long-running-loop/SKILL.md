---
name: long-running-loop
description: Set up, run, monitor, steer or troubleshoot multi-session work in fresh, bounded rounds with Codex (GPT), Claude Code or Antigravity (agy). Use for long-running loops with a persistent plan, progress log, inbox and checkpoints, including progress images.
---

# Long-running loop

Some work takes days: a refactor across a codebase, porting an application, a
performance programme with gates. A single interactive session can't carry it: its
context grows to hundreds of thousands of tokens, each answer gets slower and more
expensive, older details blur, and a crash or a usage limit loses the thread.

This skill runs the work as a **loop of rounds**. Each round is a fresh, non-interactive
agent session. It reads the plan and the state from files, does one bounded batch of
work, commits, records what it did and ends with a status line. The driver, `loop.sh`,
then starts the next round. Context stays small (each round starts from about 15k tokens of
files), the work survives crashes and limits, and you steer it by writing to an inbox.

## Choose the runner and agent

Use the driver next to this file. On Windows use PowerShell 7 and `loop.ps1`,
with `detach` for background runs and `panes` for Windows Terminal. On Unix use
`loop.sh` with Bash, git and jq. Follow the user's choice of agent. Otherwise
use the current agent for new loops. Run `init codex` for GPT via Codex CLI,
`init agy` for Google Antigravity, or `init claude` for Claude Code. Bare
`init` and older loops default to Claude. Re-running init keeps existing files.
Check `config` before starting and preserve the existing loop's provider.

Codex and Agy use each CLI's configured model unless MODEL is set. Omit Claude-only
settings such as MAX_COST, MAX_TURNS, CLEANUP_TURNS, SUBAGENT_MODEL and PERMISSION_MODE.
Set MAX_ROUNDS and a clear checkpoint. Check the selected CLI is signed in.
Use the official CLI with its own permissions and credentials. On Windows,
if the user authorizes automatic review for Codex, set `CODEX_AUTO_REVIEW=1`
in loop.conf before starting. If approvals block
commits, report the blocker. See [provider settings](README.md#providers) for
Codex automatic review, logs, and Agy usage restrictions.

## The files

A loop is a directory (default `.loop/` at the root of the work tree) holding:

| File | Holds | Who writes it |
|---|---|---|
| `MEMORY.md` | The few fundamental concepts no round may ever forget (where code belongs, what must never happen, how the work is judged). Every round reads it first and follows it over everything else. Strictly reserved for fundamentals: no tasks, steps, findings or paths; a handful of short entries at most. | You only (directly, or an inbox item that says "remember"); rounds never edit it on their own. |
| `PLAN.md` | The plan only: goal, context, rules, gates, tracks of checklist items with IDs, decisions, the final report's contents. | You (or the agent, from your brief) at setup; rounds when the plan changes (an inbox instruction, a decision) and to tick items. |
| `PROGRESS.md` | The state: Status, the ordered **Now** list, uncommitted work to preserve, open questions, blockers, one Log line per round. | Rounds, every round. |
| `PROMPT.md` | The prompt every round starts with. Generic: it tells the round how to read, work and end. `{{PLACEHOLDERS}}` are filled in by `loop.sh`. | Rarely changed. Project rules go in PLAN.md, not here. |
| `INBOX.md` | Your new instructions, as dated bullets. The next round folds them into PLAN or PROGRESS and empties it. | You, any time, even mid-round (`loop.sh inbox "..."`). |
| `.read` | Optional, empty, git-ignored. While it exists, the running round reads the inbox at its next step (after a commit, a subagent's result, a long run) instead of next round, folds it in, then deletes `.read`. Every round also deletes it after its usual inbox read. | You (`loop.sh inbox --now "..."`, or `touch .loop/.read`); the round removes it. |
| `CLEANUP.md` | Optional. The prompt of a short session (`CLEANUP_MODEL`, Sonnet on Claude, otherwise the round model) the driver runs after every round that ended with its status line: it stops processes the round left, empties TMPDIR, prunes stale build outputs, and ends with `CLEANUP: freed <N> GB, stopped <M> process(es)`, which the loop log shows as `Round N cleanup: …`. Absent: no cleanup. | You, at setup or any time. |
| `loop.conf` | Settings (shell assignments); the environment overrides them. | You. |
| `state/` | Logs (`loop.log`, `round-NNN.json`), lock, stop file, default scratch. Git-ignored. | `loop.sh`. |

Keep the separation strict: MEMORY is what must never be forgotten, PLAN is what to do, PROGRESS is what happened and what's
next. A plan that accumulates logs becomes unreadable for the next round, and a progress
file that restates the plan drifts from it.

## Setting up a loop for a new topic

When the user asks for a loop on some work:

1. **Gather the brief** (their goal, constraints, references, how success is measured).
   Ask what you can't infer: the gates and the definition of done matter most.
2. **Create the loop:** `loop.sh -d <work tree>/.loop init <provider>` copies the templates.
3. **Write PLAN.md** from the brief, replacing every `<placeholder>`:
   - **Goal** and out-of-scope, in a few sentences.
   - **Context:** the repository, branch, documents to read (with sections), references to
     match.
   - **Rules:** commit style and author, test commands (fast pass, slow pass), delegation
     (subagent model, at most N at once), scratch and build directories, the "nevers".
   - **Gates:** each with a command or procedure and a budget, and the **checkpoint** (which
     gates must pass together; it makes a round end with `ROUND: CHECKPOINT`).
   - **Work:** tracks of checklist items with IDs (`A1`, `B3`), each a clear outcome,
     ordered. Two tracks work well: one for the hard core (the coordinator does it), one
     for parallel breadth work (delegated to subagents).
   - **Decisions:** what is settled, dated.
   - **Final report:** what the last round writes before `ROUND: DONE`.
   Put in **MEMORY.md** only what is fundamental to every round (a principle the user
   insists on, a line never to cross); most loops start with it empty. Don't abuse it: a
   memory that grows into a second plan stops being read as fundamental.
4. **Write PROGRESS.md's first Now items** (the first batch), and leave the rest empty.
   **Write CLEANUP.md** from the template: what to clean (processes, temp files, stale
   build outputs) and what never to touch. Delete it if rounds leave nothing behind.
5. **Adjust `loop.conf`:** model, effort, `GIT_NAME`/`GIT_EMAIL`, `SCRATCH` on a disk with
   room for builds, `ADD_DIRS` for other directories the rounds need, `EXPORT_ENV` (for
   example `CARGO_BUILD_JOBS=4` so parallel builds don't overheat the machine),
   `MAX_ROUNDS`, and for Claude, `MAX_COST`.
6. **Commit the loop directory** on the branch the rounds will work on.
7. **Start and watch:** `loop.sh -d … start`, then `loop.sh -d … tmux`.

Before starting, read the rendered prompt once (`loop.sh prompt 1`): it is exactly what the
first round will see.

## Running and watching

```sh
L=/path/to/skills/loops/long-running-loop/loop.sh   # or an alias
$L -d .loop start             # start in the background (survives the terminal)
$L -d .loop tmux              # watch: transcript | loop log / commits by round
$L -d .loop tmux --kill       # close that tmux session (the loop keeps running)
$L -d .loop status            # running or not, last rounds, cost
$L -d .loop inbox "From now on, ..."   # steer the next round
$L -d .loop stop              # stop after the current round (clean)
$L -d .loop stop --now        # stop now, killing the round (its files stay on disk)
```

`-d` defaults to `./.loop`, so from the work tree's root `loop.sh start` is enough.

**On Windows, use `loop.ps1`** (PowerShell 7+, next to `loop.sh`) with the same arguments:
`loop.ps1 -d .loop detach`. It needs only git and the selected CLI. `detach` starts the loop
in a hidden window of its own, so closing the terminal doesn't stop it, and `panes` (alias
`tmux`) opens `watch`, `follow` and `commits` as panes of a Windows Terminal tab. Paths in
`loop.conf` can be Windows paths; the file keeps its shell syntax. Output is coloured in a
terminal unless `NO_COLOR` is set, which some hosts (Claude Code's terminal) do for every
shell: `COLOR=always` in `loop.conf` or the environment forces colours, `COLOR=never` turns
them off.

| Command | What it does |
|---|---|
| `init` | Creates the loop directory from the templates (keeps existing files). |
| `run` | Runs the loop in this terminal. Ctrl-C kills the current round too. |
| `start` | Starts the loop in the background with `nohup`; refuses to start a second one. |
| `stop [--now]` | Stops after the current round; `--now` kills the loop and its round at once (the whole process tree, SIGKILL if SIGTERM isn't enough) and clears the lock. |
| `status` | Running or not, stop requested, the last 15 log lines in colour. |
| `follow` | Live view: the loop log in colour and, under the running round, its last events (`FOLLOW_LINES=0` for the log only). |
| `watch` | Streams the loop log's new lines (bold magenta) and the running round's transcript: thinking (grey), messages (green), tool calls (yellow, input in cyan, `(bg)` when backgrounded), results with their duration and first lines (dim, errors in red), subagents marked `[sub]`. Switches to each new round's session by itself, skipping other Claude sessions in the same folder. `WATCH_LINES` sets the history shown at start, `WATCH_THINKING=0` hides thinking. |
| `commits [-r N] [-n N] [--once]` | The work tree's commits grouped by round (from the loop log), oldest first, one per line: `<sha> 2h ago (<files>f/+<added>/-<removed>) <message>`. |
| `tmux` | A tmux session: `watch` on the left, `follow` (log only) top right, `commits -r 3` bottom right. Reattaches if it exists. `tmux --kill` (or `-k`) closes the session. Only displays: it never starts or stops the loop. |
| `inbox [--now] [TEXT]` | Appends a dated bullet to INBOX.md, or opens it in `$EDITOR`. `--now` also creates `.read`, so the running round reads the inbox at its next step. |
| `cleanup` | Runs CLEANUP.md now, for the last round (refuses while the loop runs). |
| `prompt [N]` | Prints the prompt round N gets. |
| `config` | Prints every setting with its effective value. |

The views only read: Ctrl-C in a view, or closing the tmux session, never touches the loop.

## Steering

- **Write to the inbox, not to PLAN or PROGRESS,** while a round runs: rounds rewrite those
  files at their end and would overwrite or trip over your edit. The next round reads the
  inbox first, folds each item where it belongs (a rule or decision into PLAN, an action
  into PROGRESS's Now at the stated priority) and empties it.
- **Make something unforgettable** with an inbox item that says to remember it in MEMORY.md,
  or edit MEMORY.md between rounds. Reserve it for fundamental concepts only.
- **Interrupt the current round's plan** with `inbox --now "..."` when an item can't wait
  (a wrong direction, an urgent fix): `.read` makes the round take the inbox in at its next
  step and adjust what is left of the round. Without `--now`, items wait for the next round.
- **Give priorities explicitly** in the inbox ("top priority, before anything else", "next
  Track B batch").
- **Answer questions** the rounds leave under "Questions" in PROGRESS through the inbox; a
  round never waits for an answer and continues with independent work.
- **Change settings** in `loop.conf`, then restart (`stop`, wait for "Stopped on request",
  `start`). A running loop keeps the code and settings it started with.

## Showing progress

When the user asks where a loop stands ("show me the progress", "where are we?"), draw it:
a vertical timeline of the PLAN items with their state and rounds, the checkpoints, the
cost so far, and the current item in a card with what is done and what is left. Follow
[progress-image.md](progress-image.md) (where each fact comes from, the rows, the layout,
light and dark colours) and start from
[assets/progress-example.svg](assets/progress-example.svg).

## The round protocol

Every round ends with exactly one status line, the last line of its output:

| Status | Meaning | The driver |
|---|---|---|
| `ROUND: CONTINUE` | More work remains. | Starts the next round. |
| `ROUND: CHECKPOINT` | A checkpoint from PLAN is reached, evidence recorded. | Stops and notifies: review, then restart. |
| `ROUND: BLOCKED <reason>` | Nothing useful can proceed without the user. | Stops and notifies. |
| `ROUND: DONE` | The plan is complete, the final report written. | Stops and notifies. |

After a round that printed its status line, the driver runs the CLEANUP.md session and logs
its `CLEANUP:` line; a round without one keeps its leftovers for a look.

The driver also stops on: the stop file, `MAX_ROUNDS` rounds in this run, `MAX_FAILURES` failed sessions
in a row, or `MAX_COST` on Claude. Rounds without a commit never stop it: a round may only measure or probe.

On Bash a watchdog kills a hung round: one that writes nothing (its transcript, a subagent's, its
logs) for `ROUND_IDLE_LIMIT` seconds, by default the longest allowed Bash command
(`BASH_MAX_TIMEOUT_MS`) plus 15 minutes. The killed round counts as a failed one and the next
round starts; without the watchdog, a stalled session (a dropped connection, a wedged tool)
kept a loop waiting for a day.

It waits and retries, without counting a round, when the session reports a usage limit
(until the reset time when the CLI gives one, else `LIMIT_WAIT`), when auto mode's
server-side safety check is unavailable (`CLASSIFIER_WAIT`), and on an overloaded or 5xx API
error before any work (`TRANSIENT_WAIT`). A round interrupted for any reason leaves its
files on disk; the next round finds them through `git status` and finishes or shelves them.

## Lessons this loop is built on

These came from running it for days on a large codebase; the templates and the script
already encode them.

- **One interactive session for days doesn't work.** At 600k tokens of context each reply
  is slow and expensive. Fresh rounds of one batch each cost a fraction and lose nothing,
  because the state is in files.
- **A non-interactive round ends when its turn ends.** A round that starts the test suite in
  the background and says "I'll review once it finishes" ends right there and loses the
  run. The prompt forbids ending the turn while anything runs.
- **Rounds must end themselves.** Without "one batch, then end", a round keeps going and its
  context grows again. A stray "don't stop after a round" in PROGRESS undoes the loop.
- **Bookkeeping is a budget.** A previous agent spent most of 60 rounds on diagnostics,
  provenance and dense paragraphs while the gates stayed red. "Every round ends with a
  committed fix or a reverted experiment", and a short PROGRESS with links to evidence
  files, keep the work moving.
- **Builds can melt the machine.** Each subagent with its own cold build directory meant
  240 GB of build output, an overheated Mac (`kernel_task` throttling) and random test
  processes killed at startup. Reuse a fixed set of build directories, cap parallel jobs
  (`EXPORT_ENV="CARGO_BUILD_JOBS=4"`), keep scratch out of Spotlight and backups.
- **Start the loop detached from the terminal.** A frozen or closed terminal, or Ctrl-C, kills the
  round with the loop. `start` runs it under `nohup`; the views are separate commands.
- **Gates must cover what users touch.** The representative flow scrolled with a mouse
  wheel; a trackpad gesture took another path and lagged. A slow page outside the flow went
  unnoticed until a sweep of every page was added to the gates. Put every interaction kind
  and every page in the gates, and add a gate whenever the user reports something the
  gates missed.
- **Verify what the user sees.** Numeric checks passed while hover jittered by a pixel and
  text went soft; a frame-by-frame look at a screen recording found it. Ask for recordings
  and captures, and compare them, for visual work.
- **Server-side hiccups happen.** Overloaded APIs and an unavailable auto-mode classifier
  ended rounds; the driver now waits and retries instead of counting failures.
- **macOS ships bash 3.2.** `case` patterns inside `$( … )` don't parse there; keep such
  logic in functions. Test scripts with `/bin/bash` on macOS.

## Troubleshooting

- **"`follow` doesn't start the loop":** it doesn't; only `run` and `start` do.
- **Nothing happens after a checkpoint:** by design. Review PROGRESS, then `start` again.
- **"The loop is already running" but nothing moves:** `status` shows the pid; `stop --now`
  kills the whole tree (a plain `stop` waits for a round that may never end), then `start`.
  The watchdog (`ROUND_IDLE_LIMIT`) does this by itself after a silent spell. A stale lock
  (dead pid) is ignored automatically, and `stop --now` removes it.
- **A round ended with "no status line":** read its `state/logs/round-NNN.json` (`.result`,
  `.errors`, `.subtype`). The next round recovers its uncommitted work.
- **Claude views show no events:** transcripts live in `~/.claude/projects/<work tree path with
  every non-alphanumeric character as "-">/`; `config` prints the path (`PROJECT_DIR`).
- **Rounds are too expensive:** lower `EFFORT`, set `MAX_ROUNDS`, make batches smaller in
  PLAN's rules, check that rounds don't read whole large files.
