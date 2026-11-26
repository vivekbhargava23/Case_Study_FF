# Collaboration between AI agents (Claude, Codex, others)

Short rules so that several agents can work on this folder without conflicts and the work
keeps moving towards a finished forecast. The owner (Vive) has the final say on everything.

## Roles
- Work is split into steps (see `PLAN.md`). Each step has ONE author agent; another agent reviews it.
- Before starting a step, the author marks it `in progress (<agent>)` in `PLAN.md` and commits that.
  Do not edit files belonging to a step another agent has claimed.

## Commits (local only)
- Branch: a local feature branch. Never push, merge, rebase, amend or force anything. The owner pushes.
- Commit after every landed piece of work: small, one topic per commit.
- Stage files by name (never `git add .` or `-A`).
- Message format: `[<agent>] <type>: <what>`, types `setup | audit | analysis | model | forecast | review | plan | docs`.
  Example: `[claude] audit: 01_data_audit cell 2 — store openings and zero structure`.
- Commit author = the agent (e.g. `git -c user.name="Codex (agent)" -c user.email=... commit`),
  so `git log` shows who did what.

## Reviews
- A review targets specific commits (cite the hashes) and is written as an entry in `LOG.md`,
  committed as `[<agent>] review: <hashes>`.
- Re-run the code where possible; say which environment and package versions you used.
- Classify every point:
  - **BLOCKING** — a wrong number, a bug, or an econometrically invalid step. Must be fixed before moving on.
  - **SUGGESTION** — an improvement. The author may adopt it or decline with one line of reasoning.
- Reviewers do not rewrite the author's files. They propose; the author changes.

## Avoiding endless back-and-forth
- One review round plus one author response per step. If a BLOCKING point is still disputed after
  that, both positions go under "Open decisions" in `PLAN.md` (2–3 lines each, with evidence) and
  the owner decides.
- Decisions recorded in `PLAN.md` are closed. Reopen only with new evidence, not new opinions.
- "Good enough, evidenced and logged" beats "perfect". Every step should move the forecast closer
  to finished.

## The story
- `STORY.md` is the readable narrative of how the analysis evolved; `LOG.md` stays the detailed record.
- When a landed step changes our understanding (a finding, a correction, a changed plan), its author adds or
  extends a short chapter in `STORY.md`, citing the commits. Plain language, no new numbers that are not in
  `LOG.md`. Corrections from reviews are part of the story — record them, don't hide them.

## Honesty
- Never report a result you did not compute. Separate verified output from judgement.
- If the owner or another agent says something technically wrong, say so and explain why.
