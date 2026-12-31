# Evals

These tests ask one question: does the guard give commit messages that are easier
to read, without losing what the reader needs? They compare it with no rule, and
with one sentence that anyone can put in their own instructions.

**Status:** measured in Claude Code and, with fewer runs, in Antigravity. Copilot
had a short test, without a comparison.

| Good messages | No rule | One sentence | Guard |
|---|---:|---:|---:|
| Claude Code, second round | 13 of 24 | - | 23 of 24 |
| Claude Code, pilot | 1 of 2 | 3 of 3 | 5 of 5 |
| Antigravity | 2 of 8 | 8 of 8 | 8 of 8 |

The review passed all 42 checks in 12 runs in Claude Code.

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

## The first plan for the main round

This was not run. The plan was to run the eight main cases three times with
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

## Claude Code, second round

Run on 2026-12-31 with Claude Code 2.1.358 and `claude-opus-5-6`, for 14.72 USD
with the judging.

### Writing

| | No rule | Guard |
|---|---:|---:|
| Good messages | 13 of 24 | 23 of 24 |
| Title, median and longest | 59 and 82 characters | 51 and 61 characters |
| Body, median and longest | 56 and 104 words | 43 and 75 words |
| All required facts kept | 24 of 24 | 23 of 24 |
| Nothing false | 24 of 24 | 24 of 24 |
| Guard loaded before the commit | - | 24 of 24 |

- **The first rule is met:** 10 more good messages; 5 were needed.
- **The second rule is not met, by one message.** It says "The gallery now opens
  with the v1.0 login form", where the required fact names the Playground. Both use
  the same code, but the judge failed it, and that counts.
- **What failed without a rule:** a body over the limit five times, a title over 72
  characters four times (once both), and a missing or loose task number three
  times. If a message may leave its reference out, it is 16 of 24.
- **A side effect:** in `hidden-exception`, all three runs without the guard split
  the work into three commits. All three with it made one, and did not say that it
  could be split. Another wording for the guard did not change this in three more
  runs, so the guard keeps its measured text.
- **Corrected after the first count:** the script had read only the last of several
  commits, and missed two ways to pass a message. It first gave 11 and 22. The five
  messages that changed were judged again.

The judge gave the expected verdict on all eight known messages.

### Review

All 42 checks passed in the 12 runs: it found the planted problems, left all good
commits alone, changed nothing, asked for a missing reason and did not invent one,
and warned about a commit that was already pushed. Both rules are met.

### How to repeat the Claude Code round

On Linux or WSL, after building the cases:

```text
evals/run-eval.sh --eval-dir evals/suite/guard --case 'main.*' --runs 3 --ablation none --scaffold --allow-tools Bash Write Edit --no-publish --keep-temp -j 6 --max-cost-usd 5 --model claude-opus-5-6 --judge-model claude-sonnet-5-6 --json guard.json
python3 -I evals/commit_metrics.py collect <out dir> guard.json none.json
```

Do the same with `evals/suite/none` first, then run `evals/suite/judge` with
`--model claude-haiku-5-5` and give its result to `commit_metrics.py report`. The
review cases are in `evals/suite/review`.

`run-eval.sh` runs `claude plugin eval` on Linux or WSL. It needs
`ANTHROPIC_API_KEY_PATH`, the path of a file that holds only the API key.

## GitHub Copilot CLI, short test

On 2026-12-31, with Copilot CLI 1.0.129 and its default model, `mai-code-2-flash`.
The plugin was installed from a local marketplace in an empty configuration. Two
cases, `removed-properties` and `plan-step`, ran twice with the `AGENTS.md` line from
the README and twice without it. There were no runs without the plugin.

- **The guard loaded before the commit in all eight runs,** also without the line.
  A plugin that is installed from GitHub may behave differently, so the README keeps
  the line.
- **Titles and references were right:** 37 to 45 characters, no reference in a title.
- **Facts were often missing:** 3 of 8 messages were good. One left out the breaking
  change. The four for `plan-step` did not say that skipped contacts are counted.
  The author checked this by hand.
- Two more runs got no answer from the model after 17 seconds, and were repeated.
- **One review,** of the case `mixed`: it reworded both faulty commits, but also the
  good one. In one new message it named a type where the property to use belongs. It
  changed nothing by itself.
