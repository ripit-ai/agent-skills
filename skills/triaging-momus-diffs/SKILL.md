---
name: triaging-momus-diffs
description: Use when a momus run exits 1 or reports FAIL, error, added, removed, or unstable pages, when deciding whether a visual diff is a real regression or noise, or when tempted to raise failScore, add a mask, or re-snapshot to make a momus run pass.
---

# Triaging momus diffs

## Overview

A failing page is evidence. Your job is to decide what it's evidence *of*, then
fix the right thing: the code (regression), the capture (noise), or nothing
(intended change, reported as such).

**Core rule: never make a run pass by hiding a change you haven't looked at.**
Loosening `failScore`, adding a `mask`/`remove`, or re-snapshotting prod all
make the gate go green without making dev any better.

## Process

1. Get the results document with its images as files. The commands are in
   checking-visual-regressions-with-momus under "Reading the result":
   `--json` plus `--report-images link`, on `run`, or on `report` for a run
   that already happened.
2. For each comparison whose `outcome` isn't `pass`, **open the diff and both
   screenshots** (`diff.image.file`, `dev.image.file`, `prod.image.file`), and
   find the `regions` it lists.
3. Classify it with the table below.
4. Act on the class. Re-run. Repeat until every remaining failure is one you can
   name and justify to the user.

## Classify

| What you see | Class | Action |
| --- | --- | --- |
| Change in code your change touched, looks as intended | **Intended** | Report it to the user as expected. Don't mask it. See "Intended changes" below. |
| Change you didn't intend (shifted layout, wrong color, missing element, overflow at one width) | **Regression** | Fix the code. Re-run. |
| `error` row | **Capture failure** | Read the message: timeout, step/selector failed, `capture.element` matched nothing, or the page 500s on dev. Fix the cause. |
| Same region differs on unrelated pages: carousel, ad, timestamp, live counter, random avatar | **Dynamic content** | `stabilize.mask` (keeps layout) with a *narrow* selector. |
| Cookie banner, chat widget, toast overlaying content | **Overlay** | `stabilize.remove`. |
| "N minutes ago", dates, copyright year | **Clock** | `stabilize.clock: "<ISO instant>"`. |
| Content differs because dev's data differs (CMS, seed data) | **Data drift** | Tell the user; it's not a UI regression. Don't mask whole content areas. |
| Whole page shifted down by N px | **Upstream cause** | Find the first changed region from the top; that's usually the real change. |
| `dev.height` ≠ `prod.height`, magenta band | **Height change** | Something above grew. Treat like a shift. |
| `added` / `removed` | **Page set changed** | Intended (new/deleted route)? `--allow-added` / `--allow-removed`. Otherwise a broken route. |
| `unstable` | **Prod itself moves** | Doesn't fail the gate, but a real change in that region would be tolerated too. Mask the moving element. |

Prefer fixing noise at the source: `mask` one element, not a container; a
per-path `diff.overrides` entry, not the global `failScore`.

**Reading scores:** `diffScore` and `failScore` are fractions, the same unit
the config uses (`0.0106` = 1.06%). The HTML report shows percentages. A score is changed pixels ÷ *all* pixels, so the
same change scores lower on a wider or taller page: "barely over" at 375px can
be a large visual change, and passing at 1280px doesn't make it small. Judge by
the images, not the margin.

## Intended changes

The baseline is a frozen prod snapshot, so an intended change fails until prod
has it. It does **not** clear on its own when dev ships: the baseline stays
frozen until re-captured. Offer the user these, and let them choose:

1. **Accept the red run** for this change, with the report as the record of
   what changed and that it was reviewed.
2. **Temporary per-path override**, only with the user's OK, removed after the
   re-capture: `diff: { overrides: [{ path: "/about", failScore: 0.05 }] }`
   (first match wins; matches scenario paths too).
3. **New or deleted routes:** `--allow-added` / `--allow-removed`.

Once prod is deployed with the change: `momus snapshot` (or `run --snapshot`)
re-captures the baseline, and the override comes out.

**Every stabilize change is gated:** after editing `mask`, `remove`, `clock`,
etc., the baseline must be re-captured (`run --snapshot`). Make the noise fixes
together, then re-capture once.

## Red flags — stop and look at the images

- "The score is only 1.06%, just bump failScore to 0.02."
- "Mask `main` / `.content` so it passes."
- "Re-snapshot prod and run again" — when dev's failure isn't understood yet.
- "It's probably flaky" — without having opened the diff. Prove it: if it's
  flaky, `retries: 2` or `stabilize.verify: true` will show it.
- Reporting "all pages pass" after any of the above without telling the user.

Any change to the gate or masks is a decision the user should see: say what you
changed and why.

**When the user asks you to "just make it pass":** look at the images first
(it takes a minute), tell them in one line what actually changed, and ask
whether it's intended. Then offer the options under "Intended changes" or fix
the regression. A change they've seen and accepted is their call.

## Report to the user

For each page that failed: page @ width, class, what changed (one line), what
you did. Then the final exit code. Link `momus-report.html`.
