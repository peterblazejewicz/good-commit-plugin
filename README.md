# good-commit

Helps AI coding agents write commit messages that people can read.

An agent that commits has just done the work, so it tells you about the work:
every file it touched, the tests it ran, the steps of its plan. Or it puts all of
that in the title. Months later, someone who reads the log wants to know two
things: what changed, and why. This plugin for Claude Code, GitHub Copilot CLI
and Antigravity works on that in two ways:

- **The guard** gives the agent a short set of rules when it is about to commit.
- **The review** reads the messages of commits that you have not pushed yet, and
  gives you better ones to amend them with. You start it. It changes nothing by
  itself.

## Install

This is an early version.

### Claude Code

```text
/plugin install good-commit --marketplace peterblazejewicz/blazejewicz-plugins
```

On Claude Code older than 2.1.275, use two steps:

```text
/plugin marketplace add peterblazejewicz/blazejewicz-plugins
/plugin install good-commit@blazejewicz
```

### GitHub Copilot CLI

```text
copilot plugin marketplace add peterblazejewicz/blazejewicz-plugins
copilot plugin install good-commit@blazejewicz
```

Copilot may not load the guard by itself. Add this line to your repository's
`AGENTS.md`:

```markdown
- Before you commit or draft a commit message, use the good-commit `guard` skill and follow it.
```

### Antigravity

```text
agy plugin install https://github.com/peterblazejewicz/good-commit-plugin/tree/v0.1.0/antigravity
```

## What it asks for

- **A title** that names one change, in about 50 characters and within 72.
- **No references in the title.** Issue, work item and task numbers go on the last
  line of the body, such as `Refs: #123`, above lines such as `Co-Authored-By`.
  GitHub and Azure DevOps link them from there too.
- **No body when the diff says it all.** Otherwise a short one: the reason first,
  then what changes for people who use the code. A breaking change, a removed name
  or a changed default is always mentioned.
- **No type prefix** such as `feat:` or `fix:`, unless you or your repository ask
  for it, for example with commitlint or Commitizen. If only your past commits use
  one, the agent asks you once whether to keep it.

What you ask for in the chat, and a written rule in your repository, always win.

## Use

- **The guard** loads by itself when the agent is about to commit or drafts a
  message. In Claude Code and Antigravity, it loaded before the commit in every test
  run. With the guard, Claude sometimes puts several changes into one commit where it
  would otherwise make separate ones. Ask for separate commits if you want them.
- **`/good-commit:review`** reviews the commits that are not pushed yet. The command
  is the same in all three tools.
  `/good-commit:review main..HEAD` reviews a range. For each commit that needs it,
  you get a complete new message and the way to apply it. You can then ask the
  agent to apply them.

Do not reword commits that others may already have: that rewrites shared history.
The review warns you about commits that are already on a remote branch.

## Does it help?

| Good messages | Without the guard | With the guard |
|---|---:|---:|
| Claude Code | 13 of 24 | 23 of 24 |
| Antigravity | 2 of 8 | 8 of 8 |

A good message has a title within 72 characters, a short body, its references on
the last line, and every fact that the reader needs. The review was tested in 12
runs in Claude Code: it found the problems we had planted and left the good commits
alone.

Copilot had only a short test, without a comparison. The guard loaded in all 8 runs,
but with Copilot's default model only 3 of the 8 messages had every fact that the
reader needs. In its one review, it also reworded a commit that was fine. Read its
suggestions with more care.

In smaller tests, one sentence about commit messages in the agent's instructions
did as well as the guard, with longer titles. In Claude Code and Antigravity, the
plugin saves you from editing instructions, and you can switch it off.
[evals/README.md](evals/README.md) has the details and the limits of these tests.

## License

[MIT](LICENSE). See [ATTRIBUTIONS.md](ATTRIBUTIONS.md) for the sources behind the
rules.
