# AGENTS.md

How agents work in this repository. It applies to Claude Code (through
`.claude/CLAUDE.md`, which imports this file) and to any agent that reads
`AGENTS.md`. The pass-through is not a root `CLAUDE.md` because the repository
root is also the plugin root, and `claude plugin validate . --strict` rejects a
`CLAUDE.md` there.

## The project

`good-commit` is a plugin for Claude Code, Antigravity and GitHub Copilot CLI.
Its guard skill keeps commit messages readable for people while an agent writes
them. Its review skill starts a reviewer agent that reads the messages of commits
that are not pushed, and gives replacement messages. The structure follows the
sibling plugins [good-readme](https://github.com/peterblazejewicz/good-readme-plugin)
and [cupid](https://github.com/peterblazejewicz/cupid-plugin).

| Path | Public | Purpose |
|---|---|---|
| `.claude-plugin/plugin.json` | yes | Plugin manifest |
| `LICENSE`, `ATTRIBUTIONS.md` | yes | MIT License for the plugin; credits for the sources and the eval inputs |
| `skills/guard/`, `skills/review/`, `agents/reviewer.md` | yes | The plugin |
| `antigravity/` | yes | The plugin for Antigravity: copies of the guard, `LICENSE` and `ATTRIBUTIONS.md`, its own review skill and reviewer agent |
| `copilot/` | yes | The plugin for GitHub Copilot CLI, laid out like `antigravity/` |
| `evals/` | yes | Test cases, scripts and results |
| `README.md`, `AGENTS.md`, `.claude/CLAUDE.md` | yes | Documentation and agent instructions |
| `docs/` | **no** | Local working material. Git-ignored. |
| `evals/results/`, `evals/suite/` | **no** | Eval output and built cases. Git-ignored. |

Public files never refer to anything in `docs/`, to a particular machine, or to
personal paths.

The marketplace `blazejewicz` is in
[blazejewicz-plugins](https://github.com/peterblazejewicz/blazejewicz-plugins).
Its two lists, for Claude Code and Copilot, install a fixed release tag.

## Git

- **Do not commit unless the user asks.** Never push, force-update a branch, or
  rewrite pushed history without an explicit request.
- **Our own commits follow the guard:** title about 50 characters and within 72,
  no type prefix, references on the last line of the body, a short body only when
  the reader needs it.
- Before staging, read `git status` and make sure nothing from `docs/`,
  `evals/results/` or `evals/suite/` is included.

## Changing the plugin

- **Keep the guard short.** It has no reference files. Its text is in context
  every time an agent commits, so every line costs.
- **Measure before growing.** A new rule needs a result that shows an effect.
- **Shorter is not the goal; readable is.** A change must not lose the reason for
  a fix, a breaking change, a removed name or a changed default.
- **The guard never touches** what is staged, how commits are split, or history.
  The review never amends by itself.
- **Fidelity.** Credit a rule to a source only if the source states it. No source
  tests how well people read a given length.
- **Keep `antigravity/` and `copilot/` in step.** A change to the guard, the
  review procedure, `LICENSE` or `ATTRIBUTIONS.md` goes into both folders too.
  Then run `python -I evals/check_ports.py`,
  `claude plugin validate . --strict` and
  `agy plugin validate --strict antigravity`.
- **Docs for people** (`README.md`) follow the good-readme guard.

## Releasing

1. Raise the version in the three manifests, and the tag in the README's
   Antigravity command. The tag must be `v` and the same version.
2. When the change is on `main`, tag that commit `v<version>`. The user pushes
   both.
3. Then set `ref` to the new tag in both lists of blazejewicz-plugins.
