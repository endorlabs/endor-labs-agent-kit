# AURI from Endor Labs

A Claude Code mod that turns the Endor Labs Agent Kit into one pane you can
actually work out of. It draws beside the conversation and answers four
questions without you leaving the chat: which Endor agents can I dispatch,
what is running right now, what have they found, and what should I do next.

## What it shows

- **Agents** — all eleven Agent Kit workflow agents, grouped as Investigate,
  Remediate, Respond, Posture and Repair. A filled diamond means the agent has
  already run in this session, a hollow one means the engine has offered it to
  the model, a dot means the catalog knows it but this session cannot dispatch
  it. Pressing a row loads that agent's prompt into the composer; the
  remediation agents' prompts carry an explicit no-changes-without-approval
  clause, so a stray press cannot start an edit or a pull request. Every
  prompt also states the Endor-write boundary itself — nothing dismissed, no
  policy or exception written — because Agent Kit 2.2.4 took that clause out
  of the agents' own prompts, and a dispatch that had been inheriting it would
  otherwise now carry nothing in its place.
- **Runs** — every Endor agent dispatch in the session, live: elapsed time,
  how many tool calls it has made, and the `endorctl` lookup it is on right
  now. Finished runs keep the opening line of their answer.
- **Findings** — vulnerabilities, malware, secrets, SAST, license and
  dependency-recommendation signals, ordered severity first and reachability
  second, with the reachability glyph beside every severity tag: ◉ reachable,
  ◐ potentially reachable, ○ unreachable, · unknown. `Potentially Reachable` is
  never reported as reachable, because the two mean different things in triage.

  **A row is a disclosure.** Pressing one opens it in place — severity and
  reachability in words, the package and whether it is direct or transitive,
  the category, which run harvested it and how long ago, and the raw evidence
  line the finding was read from. One is open at a time. Dispatching is a
  separate action inside the open row (`▶ ask <agent>`), routed by kind, so a
  stray press discloses rather than overwriting whatever is in your composer.
  Two readers feed the tab: a prose reader for CVE and GHSA ids in agent
  answers, and a table reader that handles both shapes a finding table arrives
  in — `endorctl`'s own, whose records are fenced by `+---+` rules and wrapped
  over several lines, and the markdown an agent writes back, whose columns are
  the agent's to name. It needs a severity column and one other column that
  says something about the finding; it takes severity from its own column and
  reads the rest as evidence. That is where the findings carrying no CVE come
  from (license risk, unpinned versions) and where reachability and
  direct-or-transitive come from first hand instead of by guessing at prose. A recommendation is keyed by the package it is *about* — the
  dependency in `X depends on Y, but the version is not pinned` is Y — so a
  re-scan folds into the same row instead of piling up. Pressing a finding
  routes it to the agent that can answer for it: a CVE to the vulnerability
  explainer, a malware hit to the malware responder, a dependency
  recommendation to the dependency reviewer — reachable from the action inside
  an opened finding.
- **Next Steps** — proposals derived from what the session actually gathered,
  each carrying the evidence that produced it: malware signals route to the
  malware responder, critical-reachable findings to remediation planning, a
  failed run to troubleshooting, an empty ledger to the findings browser and a
  coverage check. Nothing is proposed as filler. CI/CD posture, for instance,
  is offered only when a finding names a workflow, action, pipeline or runner
  — it used to appear whenever there was room, which made it decoration rather
  than a recommendation.

The status line carries a one-line summary while anything is running or
anything has been found, and a toast fires when an agent finishes.

## The look

Taken from the AURI vision slide, which is not one green on black but **three
semantic layers over true black**, each with its own hue:

| Layer | Hue | In the pane |
|---|---|---|
| Multi-agent workspace | purple | Fleet, Runs, Next — agents and the work they propose |
| Code context graph | blue | packages, dependency type, the lookup an agent is on |
| Threat intelligence | green | the brand accent, the healthy state |

Each tab is drawn in its layer's hue — tab chip, rail, card border and footer
— so you can tell where you are from the corner of your eye. **Findings is the
exception**: green reads as "clear", which is wrong above a list of findings,
so that tab takes the colour of the worst severity it holds and keeps the
intelligence green only when the surface really is clear.

**The selected tab is its label in its own colour, bold, on a dark wash.** The
colour is on the word, never a filled box behind it — a filled chip in a pale
severity becomes a white block, which is what a medium-only Findings tab was.

There is no per-tab rail, and there cannot be one: the engine draws each
Button's hotkey chip ahead of the label, at a width this module neither sets
nor can measure, so a rail sized from the label alone can never line up with
the chip above it. The card's own top border, in the active tab's colour, is
the strip's baseline instead, and it aligns by construction.

**Findings wears the worst severity it holds** — green only when the surface
really is clear, then climbing the ramp as worse findings arrive. The tab tells
you the state of the thing it opens, rather than reading "clear" above a list
that is anything but.

The tab *ids* are `fleet`, `runs`, `findings` and `next` — they key stored
state and element keys, so they do not follow a rename. Only the labels are on
screen, and `/auri` accepts either.

**Severity is a ramp, and nothing in the layer palette competes with it:**
yellow for low, orange for medium, red-orange for high, deep red for critical.
Each step is measurably redder than the last, so severity reads as a position
on a scale rather than four colours to memorise — a test walks the ramp and
asserts the progression, and that no layer colour is warm enough to join it.
`unknown` sits outside the ramp in neutral, because it is an absence of
information rather than a low score. Every colour lives in `AURI` and the two
severity maps in `hooks/look.ts`, so retuning is one file.

**The threat surface meter** is one proportional bar across the whole finding
set, worst on the left. Every non-zero severity gets at least one cell, so a
lone critical among two hundred lows stays visible. Severity is encoded twice,
as hue and as density — `█` for critical and high, `▓` for medium, `▒` for low
— so the bar still reads when printed, dimmed, or seen by someone who cannot
separate red from amber.

**The banner is the slide's own stack, alive.** Three bands — AGENTS, CODE
CONTEXT, THREAT INTEL — each lit in proportion to what this session has
actually established. A dark band is information: no reachability evidence
means the context band stays dark, which says more than a line in a data-gaps
list. The banner carries no fixed height: a 1000x184 viewBox under
`preserveAspectRatio="xMidYMid meet"` scales to the pane's width and keeps its
aspect. An earlier version fixed the height and used `slice`, which cropped the
third band off the bottom on any pane wider than the viewBox. The radar sweeps
over 7 seconds while an agent works, 16 when idle, and is faint on purpose — a radar that hurries reads as an alarm, and this one is
on all day. It is SMIL inside the surface's own sandboxed frame, so it
animates without the pane redrawing for it.

**The wordmark is drawn, not typeset.** The slide's A has no crossbar and no
font the surface can be relied on to have carries that glyph, so AURI is five
stroked paths — thin, widely tracked, white — drawn at any size from one
`scale` factor. The terminal, which cannot draw paths, uses a Greek capital
lambda: `ΛURI`.

The banner is given room deliberately: margins around the lockup, 30 units
between bands and 20 of clearance below the last one. It costs roughly a
third of a docked pane, which is affordable because it is not decoration —
those three bands are the only place the session's coverage is visible at a
glance.

**Rows are given room.** Every list carries a blank line between entries and
a double break before a new fleet group, the card is padded on both axes, and
the header block spaces its pills, meter and legend. Density is cheap to add
back and expensive to read.

**Counts are metric pills** in the slide's solid-badge style — filled, oversized
numeral, small caption — and each tab's body sits in a rounded card bordered in
its layer's hue, as the slide's sections do. The terminal, which has no `Svg`, gets a
text lockup with the same information. The surfaces are named outright rather
than feature-detected, because the terminal's element table answers to
`'Svg' in table` and then draws nothing.

**Motion** is reserved for state that is genuinely moving, and paced to be
noticed only when looked at. While an agent runs,
the pane ticks every 140ms: a braille spinner turns at 160ms a frame, a sweep
crosses the run's track a cell at a time every 300ms, and the live dot pulses
on a 900ms beat. With nothing running the timer fires and
returns immediately — no redraw, no state read, nothing asked of any other
plugin. The sweep carries no progress percentage, because an agent cannot say
how far through it is; it says "working", not "63%".

**Three weights per hue, and only one of them is for text.** Each layer has a
full colour, a `Mute` for secondary text, and a `Dim` for structure — tracks,
hairlines, unlit cells. The first cut used the dim values for text and it was
unreadable on black; `Mute` exists so that can't happen again. Nothing reads
as a label unless it is the hue or its mute.

**Columns are padded with non-breaking spaces.** A desktop surface collapses
runs of ordinary spaces, so trailing-space columns ran together there however
`mono` the text was — agent names and their blurbs were printing as one
sentence. `NBSP` padding survives, and the terminal draws it as a plain space.
Boxes would be the usual answer, but a `Button` takes only strings and `Text`
as children, so a row cannot hold one.

**Every aligned run is `mono`.** The pane's width arrives as `bodyColumns`,
measured in the surface's code font, so a divider or a padded column drawn in
the proportional face does not reach the column it was sized against — which
is exactly what made the first version's lines look ragged. Dividers are a
single helper that always draws `bodyColumns` characters in a mono Text:
heavy under the tab bar, light above the footer. Group headers take a short
two-character accent rather than a full-width rule, so there is no arithmetic
left to get wrong.

**Rows** carry a severity-coloured gutter rail, an inverse-filled severity
chip, and the reachability glyph beside it, never severity alone. Pointing at
a row washes it in dark green. The selected finding's rail thickens from `▌`
to `┃`.

## Using it

The pane opens itself at session start. `/auri` reopens and focuses it, and
takes a tab name: `/auri findings`. `/endor-cc` and `/endor-command-center`
still work. Tabs have hotkeys 1–4 and fleet rows a–k while the pane holds the
keyboard.

The plugin id stays `endor-command-center`: it keys the mod's stored state,
and the name on screen is AURI either way.

## Working on it

The mod is checked in whole except `.claude-plugin/types/`, which the engine
writes for itself — this build's API, the MCP tools connected when the mod last
loaded, and the editor `tsconfig.json` that the mod's own one extends. It
carries a `.gitignore` of its own, so a fresh clone has no types until the mod
has loaded once. Load it by putting this folder on a session's plugin path,
with `--plugin-dir mods/endor-command-center` or `CLAUDE_CODE_PLUGIN_DIRS`, or
by pointing a session's `~/.claude/dev-mods/<session>/` at it. After that,
`tsc -p .`, `claude plugin validate .` and `claude plugin test .` all run from
this folder.

Nothing here is generated from `source/agents/`. The rest of this repository is
source-first — every host directory is compiled from a recipe — but a mod is
hand-written TypeScript with no recipe behind it, which is why it sits in
`mods/` rather than under `plugins/`, where a rebuild would own the path.

## Against the Agent Kit

Checked against Agent Kit 2.2.4. The fleet is the eleven agents the kit ships,
under the slugs it ships them as, and a dispatch is recognized under either
plugin id — `endor-labs-agent-kit`, and `ai-plugins`, which 2.2.4 marks legacy.
Two tests hold the mod to that: one walks every prompt and fails if any of them
leaves the authorization boundary unstated, the other pins the fleet at eleven
and both plugin ids. Run `claude plugin test` after a kit upgrade; a renamed or
added agent surfaces as a row the pane cannot dispatch.

## Provenance

Findings in this pane are parsed from text produced in this session: agent
answers, and the output of Endor tool calls made from the conversation. They
are a reading aid over evidence already in the transcript, not a second source
of truth and not a fresh scan — the pane says so in its footer. Run an agent,
or open the Endor console, for authoritative results.

One real limit: a command you run yourself in the Terminal panel raises no tool
call, so the pane never sees it. `endorctl` has to run through the conversation
— from an agent, or from a command run in the chat — for its output to land.
