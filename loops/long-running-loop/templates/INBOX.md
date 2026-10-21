# Inbox

Your instructions for the next round, one dated bullet each (`loop.sh inbox "..."` adds
one). The next round folds them into PLAN.md or PROGRESS.md and empties this list (keeping
this header). Write here instead of editing PLAN or PROGRESS while a round runs: the round
rewrites those files at its end. For an item that can't wait for the next round, add it
with `loop.sh inbox --now "..."` (or create `.read` next to this file): the running round
reads the inbox at its next step and removes `.read`.
