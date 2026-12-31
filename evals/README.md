# Evals

These tests ask one question: does the guard give commit messages that are easier
to read, without losing what the reader needs? They compare it with no rule, and
with one sentence that anyone can put in their own instructions.

**Status:** Antigravity and Claude Code each have a first small result. In both,
the one-sentence rule did as well as the guard. Copilot is not measured yet.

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

Four cases, each run twice in three groups, 24 runs in total (2026-12-31, `agy`
1.6.6, its default model). The sentence is `line` in `cases.toml`:

| | No rule | One sentence | Guard |
|---|---:|---:|---:|
| Good messages | 2 of 8 | 8 of 8 | 8 of 8 |
| Title, median and longest | 62.5 and 76 characters | 63 and 69 characters | 51 and 55 characters |
| Body, median and longest | 63.5 and 115 words | 31 and 41 words | 27.5 and 54 words |
| Required facts kept | 8 of 8 | 8 of 8 | 8 of 8 |
| Guard read before the commit | - | - | 8 of 8 |

**The guard was not better than the sentence** by the rules above. Its titles were
shorter. Without it, titles more often listed several changes, such as `update
playground heading, default, and hash handling`; the rules do not count that.

Of the six messages that failed without a rule, three had a body over the limit, one had a title
over 72 characters, one had the task number in the title, and one had it at the
end of a sentence and not on a line of its own.

What this does not show:

- It is a small test: four cases, three of them from one project.
- The author of the guard checked the facts by hand and knew which messages came
  from which side.
- Other plugins were installed in all groups. One has its own commit rules, with
  type prefixes. All 16 runs without the guard read it, and six of the eight with
  it.
- Only one title was over 72 characters, even without a rule. Agents in long, real
  sessions write worse ones, so the cases may be too easy.

Each run was a fresh copy of the case. For the guard, `antigravity/` was copied to
`.agents/plugins/good-commit/`; the sentence was put in an `AGENTS.md`:

```text
agy -p "<the case's prompt>" --output-format stream-json --sandbox --mode accept-edits
```

## Claude Code, pilot

Ten runs on 2026-12-31 with Claude Code 2.1.358 and `claude-opus-5-6`, 1.69 USD:

| | No rule | One sentence | Guard |
|---|---:|---:|---:|
| Good messages | 1 of 2 | 3 of 3 | 5 of 5 |
| Titles | 63 and 70 characters | 57 to 63 characters | 40 to 55 characters |
| Bodies | 54 and 91 words | 21 to 56 words | 30 to 58 words |

- **The guard loaded** before the commit in all five runs that had it, also at the
  end of a longer task.
- **It was not better than the sentence.** The guard's titles were shorter, but
  both sides passed every time. No group had a title over 72 characters or a
  reference in the title. The one failure was a body of 91 words.
- The cases were `fix-then-commit` (guard three times, sentence once), and
  `removed-properties` and `three-changes` (once in each group).

`claude plugin eval` makes `.git` read-only for the agent, so no run could commit.
The lengths come from the last `git commit` command in each run's trace, and the
author checked the facts by hand.

The tool also refuses to start when `~/.docker/contexts` is a symbolic link.

## Claude Code, main round

This has not run. The first plan was to run the eight main cases three times with
the guard and three times with the sentence, 24 runs for each, and a second round to
make it 48. `claude-opus-5-6` writes, and `claude-sonnet-5-6` checks the facts.

The decision rule was fixed before any run:

- The guard has at least 10 more good messages out of 48: publish.
- It has 1 to 9 more: the owner decides.
- It is not ahead after the first 24, and Antigravity shows no gain: stop.
- In every case, the guard must not lose more facts than the sentence does, and
  must not give a false reason.

**The owner changed this after the results above.** By the old rule, the guard was
heading for "stop". But the plugin exists so that nobody has to edit instructions,
and so that it can be switched on and off. The sentence is therefore no alternative
to it, and the guard stays. The next round compares the guard with no rule.

## Second plan, fixed before its runs

**Writing.** The eight main cases, three times with the guard and three times with
no rule, 24 runs each. `commit_metrics.py` takes the messages from the traces, and
`claude-sonnet-5-6` checks the facts of each one without knowing its group. The
judge also gets eight messages with a known verdict.

- The guard helps in Claude Code if it has at least 5 more good messages out of 24.
- It must not lose the facts in more messages than the runs without a rule.

**Review.** The four review cases in `cases.toml`, three times each: three faulty
commits or logs and one that is fine as it is. The skill is ready if

- it never asks to reword the good commits, and never changes the repository;
- at least 9 of 10 of all other checks pass.

`run-eval.sh` runs `claude plugin eval` on Linux or WSL. It needs
`ANTHROPIC_API_KEY_PATH`, the path of a file that holds only the API key.
