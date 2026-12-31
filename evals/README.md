# Evals

These tests ask one question: does the guard give commit messages that are easier
to read, without losing what the reader needs? The one-sentence rule that anyone
can put in their own instructions is the real competitor, so the guard has to beat
that too.

**Status:** Antigravity has a first small result. Claude Code and Copilot are not
measured yet.

## Cases

`cases.toml` holds 12 cases. Seven use real changes from
[Blazejewicz.A2Ui](https://github.com/peterblazejewicz/blazejewicz.a2ui); the
others use the small projects in `fixtures/`. In each case the agent gets a git
repository and has to commit. In two cases the guard should not load at all.

Build them with a local clone of A2Ui:

```text
python3 -I evals/build_cases.py <path to the A2Ui clone>
```

## What counts as a good message

Fixed before the runs:

- The title has at most 72 characters and no issue, work item or task number.
- References are on the last line of the body, above trailers such as
  `Co-Authored-By`.
- The body has at most 75 words, or 120 for a merge. Reference lines and trailers
  do not count.
- Every fact listed for the case is there, and nothing in it is false.
- It has no test counts.

## Antigravity, first result

Four cases, two runs each with the plugin and two without, 16 in total
(2026-12-31, `agy` 1.6.6, its default model):

| | Without the plugin | With the plugin |
|---|---:|---:|
| Good messages | 2 of 8 | 8 of 8 |
| Title, median and longest | 62.5 and 76 characters | 51 and 55 characters |
| Body, median and longest | 63.5 and 115 words | 27.5 and 54 words |
| Required facts kept | 8 of 8 | 8 of 8 |
| Guard read before the commit | - | 8 of 8 |

Of the six messages that failed, three had a body over the limit, one had a title
over 72 characters, one had the task number in the title, and one had it at the
end of a sentence and not on a line of its own.

What this does not show:

- It is a small test: four cases, three of them from one project.
- The author of the guard checked the facts by hand and knew which messages came
  from which side.
- Other plugins were installed in both groups. One has its own commit rules, with
  type prefixes. All eight runs without the guard read it, and six of the eight
  with it.
- The one-sentence rule was not tested here.

Each run was a fresh copy of the case, with `antigravity/` copied to
`.agents/plugins/good-commit/` for the runs with the plugin:

```text
agy -p "<the case's prompt>" --output-format stream-json --sandbox --mode accept-edits
```

## Claude Code, planned

Three groups: the guard, one sentence (`line` in `cases.toml`), and no rule. A
short pilot comes first, to see whether the guard loads at the end of a task and
what a run costs. Then the eight main cases run three times with the guard and
three times with the sentence, 24 runs for each, and a second round makes it 48.
`claude-opus-5-6` writes, and `claude-sonnet-5-6` checks the facts.

The decision was fixed before any run:

- The guard has at least 10 more good messages out of 48: publish.
- It has 1 to 9 more: the owner decides.
- It is not ahead after the first 24, and Antigravity shows no gain: stop.
- In every case, the guard must not lose more facts than the sentence does, and
  must not give a false reason.

`run-eval.sh` runs `claude plugin eval` on Linux or WSL. It needs
`ANTHROPIC_API_KEY_PATH`, the path of a file that holds only the API key.
