# skills

Agent skills for visual regression testing with
[momus](https://github.com/bjhale/momus), a CLI that screenshots a dev and a
prod deployment, diffs them page by page, and gates on the result.

| Skill | Use when |
| --- | --- |
| [checking-visual-regressions-with-momus](skills/checking-visual-regressions-with-momus/SKILL.md) | Running momus and reading its results. The entry point. Bundles `scripts/momus_results.py`, which summarizes a run from `momus.sqlite` and extracts the dev/prod/diff PNGs. |
| [configuring-momus](skills/configuring-momus/SKILL.md) | Writing `momus.config.ts`: pages, viewports, scenarios, logins, CI. |
| [triaging-momus-diffs](skills/triaging-momus-diffs/SKILL.md) | A run failed: telling a regression from noise, and fixing the right thing. |

Written against momus 1.0.0.

## Install

Each directory under `skills/` is a standard [Agent Skills](https://agentskills.io)
`SKILL.md` skill.

**Claude Code** (plugin marketplace):

```
/plugin marketplace add bjhale/skills
/plugin install momus@bjhale-skills
```

**Other agents**, via the [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add bjhale/skills
```

**Manually**, link them into your personal (or a project's `.claude/skills/`)
skills directory:

```bash
for s in skills/*/; do ln -s "$PWD/$s" ~/.claude/skills/"$(basename "$s")"; done
```

The results script needs only Python 3 (stdlib `sqlite3`).
