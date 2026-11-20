---
name: configuring-momus
description: Use when setting up momus visual regression testing for a site, writing or editing momus.config.ts, choosing which pages and viewports to compare, capturing pages behind a login or in an interactive state (menu open, form errors), or adding momus to CI.
---

# Configuring momus

## Overview

`momus.config.ts` needs only `dev` and `prod`; everything else has a default.
Start minimal, run once, then add only what the first results show is needed.
Unknown keys are an error (exit 2, with a "did you mean").

Full reference: momus's `docs/config.md`, `docs/cli.md`, `docs/ci.md`.

## Starting point

```bash
docker run --rm -v "$PWD:/work" bjhale/momus init   # scaffolds momus.config.ts
```

```ts
import { defineConfig } from "momus";

export default defineConfig({
  dev: "http://host.docker.internal:3000", // build under test, as the container sees it
  prod: "https://www.example.com",          // baseline AND discovery source
  viewports: [375, 1280],
  discovery: { maxPages: 50 },              // small while tuning; default 500
});
```

## Which pages

Discovery runs against **prod**. Default: prod's `/sitemap.xml`.

| Situation | Use |
| --- | --- |
| No sitemap | `discovery.crawl: true` (same-origin links, depth 3) |
| Known list, or pages behind login | `discovery.urlList: "urls.txt"` (paths, one per line) |
| New page that only exists on dev | Put it in `urlList`; it reports as `added` |
| Skip sections | `discovery.exclude: ["/admin/**", "/tag/**"]` |

## Pages in a state, and logins

```ts
scenarios: [{
  id: "nav-open", path: "/", viewports: [375],
  steps: [{ click: "button[aria-label=Menu]" }, { waitFor: "nav[data-open]" }],
  capture: { element: "nav" },   // optional
}],
setup: {                          // logs in once per side before capture
  steps: [
    { goto: "/login" },
    { fill: ["#email", Bun.env.MOMUS_USER!] },
    { fill: ["#password", Bun.env.MOMUS_PASS!] },
    { click: "button[type=submit]" },
    { waitFor: "[data-user-menu]" },
  ],
},
```

Steps: `click`, `hover`, `fill`, `press`, `select`, `scroll`, `waitFor`, `wait`,
`evaluate` (+ `goto` in setup). Prefer `waitFor` over `wait`.

**Credentials:** only setup `fill` values and `storageState` paths are redacted
from `momus.sqlite`. Read them from env (`Bun.env.X`), pass with
`docker run -e X`. Never put secrets in scenario steps, `evaluate`, or
`requestHeaders` literals.

## Noise and the gate

Don't pre-emptively mask things. Run, look, then add `stabilize.mask` /
`remove` / `clock` for what actually moved — see triaging-momus-diffs.
`diff.failScore` (default 0.01 = 1% of pixels) is the page gate;
`diff.threshold` is per-pixel color sensitivity. Loosen per path with
`diff.overrides: [{ path: "/blog/**", failScore: 0.05 }]`.

## Gated settings

`prod` origin, `browser`, `viewports`, all of `stabilize` (except `verify`),
prod's `setup`, and scenario steps are recorded with the baseline. Changing any
of them makes the next `run` exit 2 until re-captured with `run --snapshot`.
Batch such edits.

## CI

- Pin the image tag (`bjhale/momus:<version>`); bumping it requires re-capturing.
- Carry `momus.sqlite` between jobs (cache, artifact, or commit it with
  `output.keepRuns: 1`). Capture the baseline in CI, not on a laptop: Docker
  renders "pinned" and won't diff against host captures.
- Upload `momus-report.html` (plus `momus-report-images/` with
  `--report-images thumbnails`) with `if: always()`.
- Pass `--commit`, `--branch`, `--pr` for provenance.
- For later CI steps to read, add `--json momus-results.json`. It's a versioned
  document with the verdict, counts, and every comparison.

Working examples for GitHub Actions and GitLab: momus `docs/ci.md`.

## After writing the config

Add `momus.sqlite`, `momus-report.html`, `momus-report-images/`,
`momus-results.json` and `momus-results/` to `.gitignore` unless the project commits the baseline. Then run it —
**REQUIRED:** checking-visual-regressions-with-momus.
