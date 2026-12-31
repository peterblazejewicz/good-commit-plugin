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

**Status:** not released yet.

## Does it help?

| Good messages | Without the guard | With the guard |
|---|---:|---:|
| Claude Code | 13 of 24 | 23 of 24 |
| Antigravity | 2 of 8 | 8 of 8 |

A good message has a title within 72 characters, a short body, its references on
the last line, and every fact that the reader needs. The review was tested in 12
runs in Claude Code: it found the problems we had planted and left the good commits
alone. Copilot is not tested yet.

In smaller tests, one sentence about commit messages in the agent's instructions
did as well as the guard, with longer titles. The plugin saves you from editing
instructions, and you can switch it off.
[evals/README.md](evals/README.md) has the details and the limits of these tests.

## What it asks for

- **A title** that names one change, in about 50 characters and within 72.
- **No references in the title.** Issue, work item and task numbers go on the last
  line of the body, such as `Refs: #123`. GitHub and Azure DevOps link them from
  there too.
- **No body when the diff says it all.** Otherwise a short one: the reason first,
  then what changes for people who use the code. A breaking change, a removed name
  or a changed default is always mentioned.
- **No type prefix** such as `feat:` or `fix:`, unless your repository asks for
  it, for example with commitlint or Commitizen.

What you ask for in the chat, and a written rule in your repository, always win.

## Use

- **The guard** loads by itself when the agent is about to commit or drafts a
  message. It did in all test runs in Claude Code and Antigravity. Copilot is not
  tested yet. With the guard, Claude sometimes puts several changes into one commit
  where it would otherwise make separate ones. Ask for separate commits if you want
  them.
- **`/good-commit:review`** reviews the commits that are not pushed yet.
  `/good-commit:review main..HEAD` reviews a range. For each commit that needs it,
  you get a complete new message and the way to apply it. You can then ask the
  agent to apply them.

Do not reword commits that others may already have: that rewrites shared history.
The review warns you about commits that are already on a remote branch.

## Try it

From a local copy of this repository:

```text
claude --plugin-dir /path/to/good-commit-plugin
agy plugin install /path/to/good-commit-plugin/antigravity
```

After the first release, Antigravity installs it from GitHub:

```text
agy plugin install https://github.com/peterblazejewicz/good-commit-plugin/tree/v0.1.0/antigravity
```

## License

[MIT](LICENSE). See [ATTRIBUTIONS.md](ATTRIBUTIONS.md) for the sources behind the
rules.
