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

**Status:** not released yet. In a first small test with Antigravity, 8 of 8
messages were good with the guard and 2 of 8 without any rule. One sentence of
instructions did as well as the guard there, and also in a pilot with Claude Code.
Copilot is not measured yet. See [evals/README.md](evals/README.md) for what "good" means
and for the limits of these tests.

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

- **The guard** is meant to load by itself when the agent is about to commit or
  drafts a message. It did in all 8 test runs in Antigravity and all 5 in Claude
  Code. This is not tested yet in Copilot.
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
