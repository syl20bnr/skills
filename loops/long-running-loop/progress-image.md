# Rendering a progress image

When the user asks to see where a loop stands ("show me the progress", "where are we?"),
draw a vertical timeline of the plan as an SVG: every PLAN item with its state and the
rounds it took, the stops, the cost so far, and the current item highlighted with what is
done and what is left. [`assets/progress-example.svg`](assets/progress-example.svg) is a
complete example: copy its `<style>` block as it is and lay the rows out the same way.

Write the SVG by hand from the data below; no script is needed. Read only what you need:
the loop's files and logs, not the round transcripts.

## Gather the data

All paths are relative to the loop directory (`.loop/` by default).

| What | Where |
|---|---|
| Items, in plan order, and which are done | PLAN.md's Work section: `- [x] A1 <outcome>` is done, `- [ ]` is not. Drop trailing `(gate G1)` notes. |
| Round boundaries and how each round ended | `state/logs/loop.log`: `Round N starting at <sha>.` and `Round N ended: …, <status>.` A retried round can start twice: keep the last start. |
| Which rounds worked on which item | The commits of each round (`loop.sh commits`, or `git log <start of N>..<start of N+1>`) and PROGRESS.md's Log lines: a round worked on an item when they mention its ID (`A2`, not `A2b`: match the whole ID). |
| Cost so far | `jq -s 'map(.total_cost_usd // 0) \| add' state/logs/round-*.json state/logs/cleanup-*.json` (the `total` in loop.log restarts with each run). |
| The current item and its notes | The first PLAN ID in PROGRESS.md's Now item 1; its Done and Left notes from Status and Now, one short line each. |
| Running or stopped, and why | `loop.sh status`, or the last lines of loop.log. |

## The rows

Order the rows by the first round that touched them, so the image reads as a history; items
no round touched yet follow in plan order. A checkpoint (a round that ended with
`ROUND: CHECKPOINT`, or a PLAN item that names one) and a round that ended with
`ROUND: BLOCKED` get a row of their own at their place in time. The last row is always the
end of the plan.

Keep the image to about 20 rows, so it stays readable on a phone. On a long loop (hundreds
of rounds, dozens of items), merge consecutive done items into one row per phase or group:
`U0–U4 The model: wire types, validator, reference model`, labelled with the phase (`P0`)
or its rounds. Keep the current item and the next few pending ones on rows of their own.

| State | Marker | Right label |
|---|---|---|
| Done (ticked) | Green circle with a check mark | `round 3`, `rounds 7–9`, `rounds 2, 5–6`, or the phase (`P1`) |
| Checkpoint that stopped the loop | Amber rounded square, "C1 checkpoint: your review" | `round 4 stopped` |
| Checkpoint that kept going (the plan has rounds write a review and continue) | Amber rounded square, "C2 checkpoint: review written" | `round 88, continued` |
| Blocked | Red rounded square with the reason, shortened | `round 12 blocked` |
| Current | Blue circle with a light dot, inside a blue card, a red "now" pointer in the left margin | the rounds so far |
| Touched, not ticked, not current | Green ring, hollow | its rounds |
| Pending | Grey hollow circle, grey text | what it waits for, when PLAN says (`1.0 gate`, `last of all`), else nothing |
| End of the plan | Grey rounded square, "DONE: final report, loop stops" | `round N` once `ROUND: DONE` |

A done row can carry a short amber note after its label for a part that is still open
(`P1  U5.3 waits`): a `<tspan>` in a smaller font (13) inside the label's text, so it stays
anchored at the right edge and reads as an aside.

The current row is what the rounds are doing now, which is not always a PLAN item: a
sweep, a fix-up batch or a review the Now list describes ("Gap sweep before the 1.0 gate")
is the current row too, with its own rounds.

The current item's card holds two more lines under its title: `Done: …` and `Left: …`, each
at most about 70 characters (wrap into a second line rather than run past the card). Name
what waits for the user first in `Left:` ("7 questions for you (…)"). With no current item
(the plan is done), leave out the card and the pointer.

The spine is a solid line from the first row down to the current item and a dashed line
after it, so what remains reads at a glance.

Header: the title is `<loop or plan title>: plan and position`. The subtitle is one line
of facts separated by ` · `: `Rounds 1 to N`, `$X so far`, `D of T items done` or
`<commits> commits on <branch>` (`git rev-list --count <base>..HEAD`), and the loop's
state (`running`, `stopped at a checkpoint`, `blocked`, `done`), plus anything the user
should know at a glance ("checkpoints write a review and keep going", "each item off by
default"). Pick the three or four facts that matter most.

## Layout

- Width 960. The header takes the first 90 px; rows are 56 px apart, the current card about
  104 px tall (more with wrapped notes); the height is the last row plus 30 px.
- The spine at x = 96, the item text at x = 136, the right labels anchored at their end at
  x = 920. The card spans x = 124 to 936, its text starts at x = 144.
- Text sizes: title 22 (semibold), subtitle 15, items 20, labels 16, notes 15.
- SVG can't measure text: allow about 11 px per character at 20 px. Shorten an item's text
  with `…` when it would reach its label, and keep the full ID.
- Escape `&`, `<` and `>` in text (`&amp;`, `&lt;`, `&gt;`).

## Light and dark

The example's `<style>` sets light colours, then overrides them in
`@media (prefers-color-scheme: dark)`, so the same file follows the viewer's theme in a
browser, on GitHub and in most image previews. Keep every colour in the style block (no
`fill=` on the elements), keep the background rectangle (a transparent SVG on a dark page
loses its grey text), and don't rely on colour alone: the check marks, the shapes and the
labels carry the states too.

Some converters (`rsvg-convert`, `qlmanage`) ignore the media query and always draw the
light theme. For a PNG in a given theme, render it in a browser with that colour scheme,
for example with Playwright:

```js
const page = await browser.newPage({ viewport: { width: 960, height: H }, colorScheme: 'dark', deviceScaleFactor: 2 });
await page.goto('file:///path/to/progress.svg');
await page.screenshot({ path: 'progress.png' });
```

or with headless Chrome: `chrome --headless --force-dark-mode --screenshot=progress.png
--window-size=960,H --hide-scrollbars --force-device-scale-factor=2 file:///path/to/progress.svg`.

## Delivering it

Save it as `state/progress.svg` (git-ignored, overwritten each time) unless the user asks
for another place, and never commit it on the rounds' branch. Show the image itself (a PNG
where the destination can't display SVG, in the user's theme when you know it, dark
otherwise) and add a sentence or two only for what the image can't say: a question waiting
in PROGRESS, a gate that keeps failing, a cost that grows faster than the work.
