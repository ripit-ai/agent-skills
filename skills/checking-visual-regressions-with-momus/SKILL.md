---
name: checking-visual-regressions-with-momus
description: Use when verifying that a website change didn't visually break pages, comparing a dev/preview/staging deployment against production, or when a project has a momus.config.ts, momus.sqlite, or momus-report.html. Also use when a momus run exits 1 or 2.
---

# Checking visual regressions with momus

## Overview

momus screenshots every page of two deployments (**dev** = the build under test,
**prod** = the baseline) at several widths, diffs them pixel by pixel, and gates
on a per-page score. Use it to *see* whether a change altered pages it shouldn't
have, and that it altered the ones it should have, in the way intended.

No config yet? **REQUIRED:** use configuring-momus first.

## Running it

momus ships as a Docker image. Run from the directory holding `momus.config.ts`:

```bash
docker run --rm -v "$PWD:/work" bjhale/momus run
docker run --rm -v "$PWD:/work" bjhale/momus run --dev http://host.docker.internal:3000
```

- A local dev server isn't `localhost` inside the container: use
  `--network host` (Linux) or `host.docker.internal` in the URL.
- Pin the tag the project already uses (`bjhale/momus:1.0.0`, check CI). A
  different image version can change the browser and trigger a baseline conflict.
- The **first** run captures prod into `momus.sqlite` and freezes it; later runs
  capture dev only and diff against that frozen baseline.
- Runs take minutes on big sites. While iterating, narrow with
  `--max-pages 20`, or a `discovery.urlList` of the pages your change touches.

## Reading the result

| Exit | Meaning | Next step |
| --- | --- | --- |
| `0` | Every page passed | Done. Still spot-check pages you meant to change (see below). |
| `1` | A page failed, errored, or was added/removed | Triage. **REQUIRED:** use triaging-momus-diffs. |
| `2` | Nothing was compared | Read the message; see table below. |

The HTML report is for humans. To read results yourself, use the bundled script
(read-only; Python stdlib):

```bash
python3 <this-skill-dir>/scripts/momus_results.py momus.sqlite --extract momus-results
```

It lists each failing/errored/added/removed row worst first, with score, gate,
changed regions (`WxH at (x,y)` in page pixels), and height differences, and
writes `<page>@<width>.{dev,prod,diff}.png`. The DB argument defaults to
`./momus.sqlite`; pass `output.db` if the config changes it. **Open the PNGs and look** — a score
says how much changed, not whether it was intended. `--all` includes passing
rows; `--run ID` picks an older run.

Point the user at `momus-report.html` too: it's the review surface for them.

## Exit 2: common causes

| Message mentions | Cause | Fix |
| --- | --- | --- |
| baseline conflict | Baseline captured with other viewports, stabilize settings, browser (version), prod origin, setup, or rendering environment | If the change was deliberate: `run --snapshot` to re-capture prod. Otherwise revert the setting. |
| unknown key / unknown flag | Typo, or a flag on the wrong command | The message names the right key or command. |
| every prod capture failed | Prod unreachable from the container | Check networking / URL. |
| setup (dev\|prod) step N | Login failed | Fix the selector or credentials env vars. |
| browser not installed | Running from source, not Docker | Use the Docker image (or `momus install-browser`). |

**Rendering environment:** a baseline captured in Docker won't diff against a
capture made outside it, and vice versa. Pick one and stay there.

## Common mistakes

- Treating exit 0 as "my change looks right." momus compares against prod; it
  doesn't know what you intended. Look at the pages you changed.
- Re-running `--snapshot` to clear a failure. That replaces the baseline with
  prod, it doesn't fix dev — and on a frozen baseline it erases the evidence.
- Changing `viewports`/`stabilize` mid-investigation, then hitting a conflict.
  Those settings are recorded with the baseline.
